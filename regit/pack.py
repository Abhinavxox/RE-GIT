"""packfiles. many objects in one stream. this is what travels between repos

    "PACK" version(4 bytes = 2) count(4 bytes)
    for each object
        a header with the type and the size   (variable length. 3 bits of type and then the size in pieces)
        zlib( the object content )              (no "blob 12" header here. the type is in the pack header)
    sha1 of everything above

git can also store an object as a delta. a recipe that builds it from another object
    ofs delta (type 6)  the base is earlier in the same pack at a given distance
    ref delta (type 7)  the base is named by its hash
we can read both but we only write whole objects. that is bigger but simpler
"""
import hashlib
import struct
import zlib

from . import objects
from .repo import RegitError

TYPE_NUM = {"commit": 1, "tree": 2, "blob": 3, "tag": 4}
NUM_TYPE = {v: k for k, v in TYPE_NUM.items()}


def _header(num, size):
    byte = (num << 4) | (size & 0xF)
    size >>= 4
    out = bytearray()
    while size:
        out.append(byte | 0x80)
        byte = size & 0x7F
        size >>= 7
    out.append(byte)
    return bytes(out)


def build(repo, shas):
    """make a pack from objects in repo. returns bytes"""
    shas = list(shas)
    body = b"PACK" + struct.pack(">II", 2, len(shas))
    for sha in shas:
        kind, data = objects.read_object(repo, sha)
        body += _header(TYPE_NUM[kind], len(data)) + zlib.compress(data)
    return body + hashlib.sha1(body).digest()


def apply_delta(base, delta):
    i = 0

    def varint():
        nonlocal i
        shift = n = 0
        while True:
            c = delta[i]
            i += 1
            n |= (c & 0x7F) << shift
            shift += 7
            if not c & 0x80:
                return n

    if varint() != len(base):
        raise RegitError("delta does not fit its base")
    target = varint()
    out = bytearray()
    while i < len(delta):
        c = delta[i]
        i += 1
        if c & 0x80:                      # copy a piece of the base
            off = size = 0
            for k in range(4):
                if c & (1 << k):
                    off |= delta[i] << (8 * k)
                    i += 1
            for k in range(3):
                if c & (0x10 << k):
                    size |= delta[i] << (8 * k)
                    i += 1
            out += base[off:off + (size or 0x10000)]
        elif c:                           # insert new bytes that follow
            out += delta[i:i + c]
            i += c
        else:
            raise RegitError("bad delta")
    if len(out) != target:
        raise RegitError("delta gave the wrong size")
    return bytes(out)


def parse(repo, data):
    """read a pack and return a list of (type, content). resolves deltas"""
    if data[:4] != b"PACK" or hashlib.sha1(data[:-20]).digest() != data[-20:]:
        raise RegitError("bad pack")
    version, count = struct.unpack(">II", data[4:12])
    if version != 2:
        raise RegitError("only pack version 2")
    pos = 12
    at = {}       # start offset -> (type, content)   for ofs deltas
    pending = []  # deltas whose base we do not have yet
    result = []
    for _ in range(count):
        start = pos
        c = data[pos]
        pos += 1
        num, size, shift = (c >> 4) & 7, c & 0xF, 4
        while c & 0x80:
            c = data[pos]
            pos += 1
            size |= (c & 0x7F) << shift
            shift += 7
        base_ref = base_off = None
        if num == 6:
            c = data[pos]
            pos += 1
            off = c & 0x7F
            while c & 0x80:
                c = data[pos]
                pos += 1
                off = ((off + 1) << 7) | (c & 0x7F)
            base_off = start - off
        elif num == 7:
            base_ref = data[pos:pos + 20].hex()
            pos += 20
        d = zlib.decompressobj()
        content = d.decompress(data[pos:])
        pos = len(data) - len(d.unused_data)
        if len(content) != size:
            raise RegitError("pack object has the wrong size")
        if num in NUM_TYPE:
            at[start] = (NUM_TYPE[num], content)
            result.append(at[start])
        else:
            pending.append((start, base_off, base_ref, content))
    # deltas can point at other deltas so we go around until nothing is left
    by_hash = {objects.hash_bytes(k, v): (k, v) for k, v in result}
    while pending:
        later = []
        for start, base_off, base_ref, delta in pending:
            if base_off is not None:
                base = at.get(base_off)
            else:
                base = by_hash.get(base_ref)
                if base is None and objects.has_object(repo, base_ref):  # thin pack. base is in our store
                    base = objects.read_object(repo, base_ref)
            if base is None:
                later.append((start, base_off, base_ref, delta))
                continue
            made = (base[0], apply_delta(base[1], delta))
            at[start] = made
            by_hash[objects.hash_bytes(*made)] = made
            result.append(made)
        if len(later) == len(pending):
            raise RegitError("delta base is missing")
        pending = later
    return result


def unpack(repo, data):
    """store every object of a pack as a loose object. returns their hashes"""
    return [objects.write_object(repo, kind, content) for kind, content in parse(repo, data)]
