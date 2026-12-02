"""the index (the staging area). one binary file  .regit/index

    "DIRC" version(4 bytes = 2) entry count(4 bytes)
    entries, sorted by path
    sha1 of everything above

every entry (62 bytes fixed then the path then 1 to 8 NUL bytes so the entry length is a multiple of 8)
    ctime sec, ctime nanosec, mtime sec, mtime nanosec, dev, ino, mode, uid, gid, size   (ten 4 byte numbers)
    20 byte hash of the blob
    2 byte flags. low 12 bits is the path length. bits 12 and 13 are the stage (0 normally, 1 2 3 during a merge conflict)
"""
import hashlib
import os
import struct
from collections import namedtuple

from . import objects, trees
from .repo import RegitError

Entry = namedtuple("Entry", "ctime ctime_ns mtime mtime_ns dev ino mode uid gid size sha stage path")
FIXED = struct.Struct(">10I20sH")  # 62 bytes


def read(repo):
    """returns a dict  (path, stage) -> Entry"""
    path = repo.path("index")
    if not os.path.exists(path):
        return {}
    data = open(path, "rb").read()
    if data[:4] != b"DIRC" or hashlib.sha1(data[:-20]).digest() != data[-20:]:
        raise RegitError("index is damaged")
    version, count = struct.unpack(">II", data[4:12])
    if version != 2:
        raise RegitError("only index version 2 is supported")
    entries, i = {}, 12
    for _ in range(count):
        f = FIXED.unpack_from(data, i)
        flags = f[11]
        length = flags & 0xFFF
        name_start = i + FIXED.size
        raw = data[name_start:name_start + length] if length < 0xFFF else data[name_start:data.index(b"\0", name_start)]
        e = Entry(*f[:10], f[10].hex(), (flags >> 12) & 3, os.fsdecode(raw))
        entries[(e.path, e.stage)] = e
        i += (FIXED.size + len(raw) + 8) & ~7
    return entries


def write(repo, entries):
    body = b""
    items = sorted(entries.values(), key=lambda e: (os.fsencode(e.path), e.stage))
    for e in items:
        raw = os.fsencode(e.path)
        flags = (e.stage << 12) | min(len(raw), 0xFFF)
        fixed = FIXED.pack(e.ctime, e.ctime_ns, e.mtime, e.mtime_ns, e.dev, e.ino, e.mode,
                           e.uid, e.gid, e.size, bytes.fromhex(e.sha), flags)
        entry = fixed + raw
        entry += b"\0" * (((len(entry) + 8) & ~7) - len(entry))
        body += entry
    data = b"DIRC" + struct.pack(">II", 2, len(items)) + body
    data += hashlib.sha1(data).digest()
    tmp = repo.path("index.lock")
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, repo.path("index"))


def entry_for_file(repo, relpath, write_blob=True):
    full = os.path.join(repo.worktree, relpath)
    data = objects.file_content(full)
    sha = objects.write_object(repo, "blob", data) if write_blob else objects.hash_bytes("blob", data)
    st = os.lstat(full)
    return Entry(int(st.st_ctime), st.st_ctime_ns % 10**9, int(st.st_mtime), st.st_mtime_ns % 10**9,
                 st.st_dev & 0xFFFFFFFF, st.st_ino & 0xFFFFFFFF, objects.file_mode(full),
                 st.st_uid, st.st_gid, st.st_size & 0xFFFFFFFF, sha, 0, relpath)


def entry_from_tree(mode, sha, path):
    return Entry(0, 0, 0, 0, 0, 0, mode, 0, 0, 0, sha, 0, path)


def list_worktree(repo, rel=""):
    """every file path (relative) under rel, skipping .regit and .git"""
    base = os.path.join(repo.worktree, rel)
    found = []
    if os.path.isfile(base) or os.path.islink(base):
        return [rel]
    for name in sorted(os.listdir(base)):
        if name in trees.IGNORE:
            continue
        r = os.path.join(rel, name) if rel else name
        full = os.path.join(repo.worktree, r)
        if os.path.isdir(full) and not os.path.islink(full):
            found += list_worktree(repo, r)
        else:
            found.append(r)
    return found


def add(repo, paths):
    """stage files. a path that no longer exists is removed from the index"""
    entries = read(repo)
    for p in paths:
        rel = os.path.relpath(os.path.abspath(p), repo.worktree)
        if rel.startswith(".."):
            raise RegitError("path is outside the repo " + p)
        rel = "" if rel == "." else rel
        full = os.path.join(repo.worktree, rel)
        if os.path.lexists(full):
            found = set(list_worktree(repo, rel))
        else:
            found = set()
        # anything we track under this path that is gone from disk is a delete
        for key in list(entries):
            tracked = key[0]
            under = rel == "" or tracked == rel or tracked.startswith(rel + "/")
            if under and tracked not in found:
                del entries[key]
        for f in found:
            for key in [k for k in entries if k[0] == f]:  # drops conflict stages too
                del entries[key]
            entries[(f, 0)] = entry_for_file(repo, f)
    write(repo, entries)


def write_tree(repo, entries=None):
    """build tree objects out of the flat index. folders come from the slashes in the paths"""
    entries = read(repo) if entries is None else entries
    if any(stage for (_, stage) in entries):
        raise RegitError("index has unmerged files. fix them and add them first")
    root = {}
    for (path, _), e in entries.items():
        node = root
        parts = path.split("/")
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = (e.mode, e.sha)
    return _store(repo, root)


def _store(repo, node):
    items = []
    for name, value in node.items():
        if isinstance(value, dict):
            items.append((trees.DIR_MODE, name, _store(repo, value)))
        else:
            items.append((value[0], name, value[1]))
    return objects.write_object(repo, "tree", trees.format_tree(items))


def read_tree(repo, tree_sha):
    """fill an index dict from a tree (used by checkout and merge)"""
    return {(p, 0): entry_from_tree(m, s, p) for p, (m, s) in trees.flatten(repo, tree_sha).items()}
