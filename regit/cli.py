"""the command line. each command is a function called cmd_<name>"""
import argparse
import sys

from . import commits, config, objects, refs, repo as repomod, revs, trees
from .repo import RegitError


def out(data):
    if isinstance(data, str):
        data = data.encode()
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()


def cmd_init(argv):
    p = argparse.ArgumentParser(prog="regit init")
    p.add_argument("path", nargs="?", default=".")
    p.add_argument("--bare", action="store_true")
    a = p.parse_args(argv)
    r = repomod.init(a.path, bare=a.bare)
    out("made empty repo in %s\n" % r.gitdir)


def cmd_hash_object(argv):
    p = argparse.ArgumentParser(prog="regit hash-object")
    p.add_argument("file")
    p.add_argument("-w", action="store_true", help="also store it")
    p.add_argument("-t", default="blob", choices=objects.KINDS)
    a = p.parse_args(argv)
    data = objects.file_content(a.file)
    if a.w:
        sha = objects.write_object(repomod.find(), a.t, data)
    else:
        sha = objects.hash_bytes(a.t, data)
    out(sha + "\n")


def cmd_cat_file(argv):
    p = argparse.ArgumentParser(prog="regit cat-file")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("-p", action="store_true", help="pretty print")
    g.add_argument("-t", action="store_true", help="show type")
    g.add_argument("-s", action="store_true", help="show size")
    p.add_argument("object")
    a = p.parse_args(argv)
    r = repomod.find()
    sha = objects.expand_prefix(r, a.object)
    kind, data = objects.read_object(r, sha)
    if a.t:
        out(kind + "\n")
    elif a.s:
        out("%d\n" % len(data))
    else:
        out(pretty(kind, data))


def pretty(kind, data):
    if kind == "tree":
        return trees.pretty_tree(data)
    return data


def cmd_write_tree_dir(argv):
    """store a whole folder as trees and blobs. the first version of write-tree"""
    p = argparse.ArgumentParser(prog="regit write-tree-dir")
    p.add_argument("folder", nargs="?", default=".")
    a = p.parse_args(argv)
    sha = trees.write_tree_from_dir(repomod.find(a.folder), a.folder)
    if not sha:
        raise RegitError("folder is empty")
    out(sha + "\n")


def cmd_ls_tree(argv):
    p = argparse.ArgumentParser(prog="regit ls-tree")
    p.add_argument("tree")
    p.add_argument("-r", action="store_true", help="go into folders")
    a = p.parse_args(argv)
    r = repomod.find()
    sha = objects.expand_prefix(r, a.tree)
    if a.r:
        for path, (mode, h) in sorted(trees.flatten(r, sha).items()):
            out("%06o blob %s\t%s\n" % (mode, h, path))
    else:
        out(trees.pretty_tree(objects.read_object(r, sha)[1]))


def cmd_config(argv):
    p = argparse.ArgumentParser(prog="regit config")
    p.add_argument("key")
    p.add_argument("value", nargs="?")
    a = p.parse_args(argv)
    r = repomod.find()
    if a.value is None:
        v = config.get(r, a.key)
        if v is None:
            return 1
        out(v + "\n")
    else:
        config.set_value(r, a.key, a.value)


def cmd_commit_tree(argv):
    p = argparse.ArgumentParser(prog="regit commit-tree")
    p.add_argument("tree")
    p.add_argument("-p", action="append", default=[], help="parent commit")
    p.add_argument("-m", required=True, help="message")
    a = p.parse_args(argv)
    r = repomod.find()
    tree = objects.expand_prefix(r, a.tree)
    parents = [revs.rev_parse(r, x) for x in a.p]
    out(commits.commit_tree(r, tree, parents, a.m) + "\n")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        names = sorted(n[4:].replace("_", "-") for n in globals() if n.startswith("cmd_"))
        out("regit commands\n  " + "\n  ".join(names) + "\n")
        return 0
    fn = globals().get("cmd_" + argv[0].replace("-", "_"))
    if fn is None:
        sys.stderr.write("regit: no command " + argv[0] + "\n")
        return 1
    try:
        return fn(argv[1:]) or 0
    except RegitError as e:
        sys.stderr.write("regit: %s\n" % e)
        return 1
