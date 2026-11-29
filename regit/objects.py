"""the object store. a key value store where the key is the hash of the value

an object on disk is
    zlib( "<type> <size>" + NUL + content )
and its name is sha1 of the same bytes before compression
"""
import hashlib
import os
import zlib

from .repo import RegitError

KINDS = ("blob", "tree", "commit", "tag")


def encode(kind, data):
    return ("%s %d" % (kind, len(data))).encode() + b"\0" + data


def hash_bytes(kind, data):
    return hashlib.sha1(encode(kind, data)).hexdigest()


def object_path(repo, sha):
    return repo.path("objects", sha[:2], sha[2:])


def has_object(repo, sha):
    return os.path.exists(object_path(repo, sha))


def write_object(repo, kind, data):
    sha = hash_bytes(kind, data)
    path = object_path(repo, sha)
    if os.path.exists(path):  # same content same name so nothing to do
        return sha
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp%d" % os.getpid()
    with open(tmp, "wb") as f:
        f.write(zlib.compress(encode(kind, data)))
    os.replace(tmp, path)
    return sha


def read_object(repo, sha):
    path = object_path(repo, sha)
    if not os.path.exists(path):
        raise RegitError("object not found " + sha)
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
    header, _, data = raw.partition(b"\0")
    kind, size = header.decode().split(" ")
    if int(size) != len(data):
        raise RegitError("corrupt object " + sha)
    return kind, data


def expand_prefix(repo, prefix):
    """turn a short hash into the full one"""
    if len(prefix) == 40:
        return prefix
    if len(prefix) < 4:
        raise RegitError("hash too short " + prefix)
    folder = repo.path("objects", prefix[:2])
    found = []
    if os.path.isdir(folder):
        for name in os.listdir(folder):
            if (prefix[:2] + name).startswith(prefix):
                found.append(prefix[:2] + name)
    if not found:
        raise RegitError("no object starts with " + prefix)
    if len(found) > 1:
        raise RegitError("short hash is ambiguous " + prefix)
    return found[0]


def all_objects(repo):
    root = repo.path("objects")
    for d in sorted(os.listdir(root)):
        if len(d) == 2 and os.path.isdir(os.path.join(root, d)):
            for name in sorted(os.listdir(os.path.join(root, d))):
                if len(name) == 38:
                    yield d + name


def file_mode(path):
    """git only knows 3 file modes. normal executable and symlink"""
    if os.path.islink(path):
        return 0o120000
    return 0o100755 if os.stat(path).st_mode & 0o111 else 0o100644


def file_content(path):
    if os.path.islink(path):
        return os.fsencode(os.readlink(path))
    with open(path, "rb") as f:
        return f.read()
