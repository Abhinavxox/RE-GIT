"""a tree is a folder. a list of (mode name hash)

on disk each entry is
    "<mode in octal> <name>" NUL <20 raw bytes of the hash>
entries are sorted by name but a folder sorts as if its name ended with a slash
"""
import os

from . import objects

IGNORE = (".regit", ".git")
DIR_MODE = 0o40000


def sort_key(entry):
    mode, name, _ = entry
    key = os.fsencode(name)
    return key + b"/" if mode == DIR_MODE else key


def format_tree(entries):
    """entries is a list of (mode int, name str, hash hex)"""
    out = b""
    for mode, name, sha in sorted(entries, key=sort_key):
        out += ("%o " % mode).encode() + os.fsencode(name) + b"\0" + bytes.fromhex(sha)
    return out


def parse_tree(data):
    entries = []
    i = 0
    while i < len(data):
        space = data.index(b" ", i)
        nul = data.index(b"\0", space)
        mode = int(data[i:space], 8)
        name = os.fsdecode(data[space + 1:nul])
        sha = data[nul + 1:nul + 21].hex()
        entries.append((mode, name, sha))
        i = nul + 21
    return entries


def write_tree_from_dir(repo, folder):
    """walk a real folder and store it. empty folders are skipped like git does"""
    entries = []
    for name in sorted(os.listdir(folder)):
        if name in IGNORE:
            continue
        path = os.path.join(folder, name)
        if os.path.isdir(path) and not os.path.islink(path):
            sub = write_tree_from_dir(repo, path)
            if sub:
                entries.append((DIR_MODE, name, sub))
        else:
            sha = objects.write_object(repo, "blob", objects.file_content(path))
            entries.append((objects.file_mode(path), name, sha))
    if not entries:
        return None
    return objects.write_object(repo, "tree", format_tree(entries))


def flatten(repo, tree_sha, prefix=""):
    """tree to a flat dict  path -> (mode, hash)  following folders down"""
    result = {}
    kind, data = objects.read_object(repo, tree_sha)
    for mode, name, sha in parse_tree(data):
        path = prefix + name
        if mode == DIR_MODE:
            result.update(flatten(repo, sha, path + "/"))
        else:
            result[path] = (mode, sha)
    return result


def pretty_tree(data):
    lines = []
    for mode, name, sha in parse_tree(data):
        kind = "tree" if mode == DIR_MODE else ("commit" if mode == 0o160000 else "blob")
        lines.append("%06o %s %s\t%s" % (mode, kind, sha, name))
    return "\n".join(lines) + "\n"
