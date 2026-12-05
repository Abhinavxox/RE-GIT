"""the command line. each command is a function called cmd_<name>"""
import argparse
import os
import sys

from . import bundle, commits, config, diff, history, index, objects, refs, pack, remote, repo as repomod, revs, status, trees, workflow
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
    sha = revs.rev_parse(r, a.object)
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
    sha = revs.rev_parse(r, a.tree)
    if objects.read_object(r, sha)[0] == "commit":  # a commit means its tree
        sha = commits.read_commit(r, sha)["tree"]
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


def cmd_rev_parse(argv):
    p = argparse.ArgumentParser(prog="regit rev-parse")
    p.add_argument("spec", nargs="+")
    a = p.parse_args(argv)
    r = repomod.find()
    for spec in a.spec:
        out(revs.rev_parse(r, spec) + "\n")


def cmd_update_ref(argv):
    p = argparse.ArgumentParser(prog="regit update-ref")
    p.add_argument("ref")
    p.add_argument("value", nargs="?")
    p.add_argument("-d", action="store_true", help="delete")
    a = p.parse_args(argv)
    r = repomod.find()
    if a.d:
        refs.delete_ref(r, a.ref)
    else:
        refs.update_ref(r, a.ref, revs.rev_parse(r, a.value))


def cmd_symbolic_ref(argv):
    p = argparse.ArgumentParser(prog="regit symbolic-ref")
    p.add_argument("name")
    p.add_argument("target", nargs="?")
    a = p.parse_args(argv)
    r = repomod.find()
    if a.target:
        if a.name != "HEAD" or not a.target.startswith("refs/heads/"):
            raise RegitError("only  HEAD refs/heads/<name>  is supported")
        refs.set_head_branch(r, a.target[len("refs/heads/"):])
    else:
        kind, value = refs.head_state(r)
        if kind != "branch":
            raise RegitError("HEAD is not a symbolic ref")
        out(value + "\n")


def cmd_show_ref(argv):
    r = repomod.find()
    for name, sha in refs.list_refs(r).items():
        out("%s %s\n" % (sha, name))


def cmd_branch(argv):
    p = argparse.ArgumentParser(prog="regit branch")
    p.add_argument("name", nargs="?")
    p.add_argument("start", nargs="?", default="HEAD")
    p.add_argument("-d", action="store_true", help="delete")
    a = p.parse_args(argv)
    r = repomod.find()
    cur = refs.current_branch(r)
    if not a.name:
        for name in refs.list_refs(r, "refs/heads/"):
            short = name[len("refs/heads/"):]
            out("%s %s\n" % ("*" if short == cur else " ", short))
        return
    ref = "refs/heads/" + a.name
    if a.d:
        if a.name == cur:
            raise RegitError("cannot delete the branch you are on")
        refs.delete_ref(r, ref)
        return
    if refs.resolve(r, ref):
        raise RegitError("branch %s already exists" % a.name)
    refs.update_ref(r, ref, revs.rev_parse(r, a.start))


def cmd_add(argv):
    p = argparse.ArgumentParser(prog="regit add")
    p.add_argument("paths", nargs="+")
    a = p.parse_args(argv)
    index.add(worktree_repo(), a.paths)


def worktree_repo():
    r = repomod.find()
    if r.worktree is None:
        raise RegitError("this needs a work tree")
    return r


def cmd_ls_files(argv):
    p = argparse.ArgumentParser(prog="regit ls-files")
    p.add_argument("-s", action="store_true", help="show mode hash and stage")
    p.add_argument("-u", action="store_true", help="only the unmerged files (stage 1 base 2 ours 3 theirs)")
    a = p.parse_args(argv)
    r = repomod.find()
    for (path, stage), e in sorted(index.read(r).items()):
        if a.u and not stage:
            continue
        out(("%06o %s %d\t%s\n" % (e.mode, e.sha, stage, path)) if (a.s or a.u) else path + "\n")


def cmd_write_tree(argv):
    out(index.write_tree(repomod.find()) + "\n")


def cmd_commit(argv):
    p = argparse.ArgumentParser(prog="regit commit")
    p.add_argument("-m", help="message")
    a = p.parse_args(argv)
    r = worktree_repo()
    message = a.m
    if message is None and os.path.exists(r.path("MERGE_MSG")):
        message = open(r.path("MERGE_MSG")).read()
    if message is None:
        raise RegitError("give a message with -m")
    sha, root = workflow.do_commit(r, message)
    branch = refs.current_branch(r) or "detached HEAD"
    out("[%s%s %s] %s\n" % (branch, " (root-commit)" if root else "", sha[:7], message.strip().split("\n")[0]))


def cmd_log(argv):
    p = argparse.ArgumentParser(prog="regit log")
    p.add_argument("rev", nargs="?", default="HEAD")
    p.add_argument("--oneline", action="store_true")
    p.add_argument("--first-parent", action="store_true", help="at a merge follow only the branch you were on")
    p.add_argument("--merges", action="store_true", help="only merge commits")
    p.add_argument("-n", type=int, default=0)
    a = p.parse_args(argv)
    r = repomod.find()
    shown = 0
    for sha, info in history.walk(r, [revs.rev_parse(r, a.rev)], first_parent=a.first_parent):
        if a.merges and len(info["parents"]) < 2:
            continue
        if a.oneline:
            out("%s %s\n" % (sha[:7], info["message"].split("\n")[0]))
        else:
            out(("\n" if shown else "") + history.format_log_entry(sha, info))
        shown += 1
        if a.n and shown >= a.n:
            break


def cmd_status(argv):
    p = argparse.ArgumentParser(prog="regit status")
    p.add_argument("-s", "--short", action="store_true")
    a = p.parse_args(argv)
    r = worktree_repo()
    st = status.compute(r)
    if a.short:
        for line in status.short_lines(r, st):
            out(line + "\n")
        return
    branch = refs.current_branch(r)
    out("on branch %s\n" % branch if branch else "HEAD detached at %s\n" % (refs.head_commit(r) or "")[:7])
    names = {"A": "new file", "M": "modified", "D": "deleted"}
    if st["unmerged"]:
        out("\nunmerged paths (fix then add)\n")
        for p_ in st["unmerged"]:
            out("\tboth modified:   %s\n" % p_)
    if st["staged"]:
        out("\nchanges to be committed\n")
        for p_, c in st["staged"].items():
            out("\t%s:   %s\n" % (names[c], p_))
    if st["unstaged"]:
        out("\nchanges not staged for commit\n")
        for p_, c in st["unstaged"].items():
            out("\t%s:   %s\n" % (names[c], p_))
    if st["untracked"]:
        out("\nuntracked files\n")
        for p_ in status.collapse_untracked(r, st["untracked"], set(st["index"]) | set(st["unmerged"])):
            out("\t%s\n" % p_)
    if not (st["staged"] or st["unstaged"] or st["untracked"] or st["unmerged"]):
        out("\nnothing to commit. work folder is clean\n")


def cmd_diff(argv):
    p = argparse.ArgumentParser(prog="regit diff")
    p.add_argument("--cached", action="store_true", help="index against the last commit")
    p.add_argument("revs", nargs="*")
    a = p.parse_args(argv)
    r = repomod.find()
    if len(a.revs) == 2:
        old = trees.flatten(r, commits.read_commit(r, revs.rev_parse(r, a.revs[0]))["tree"])
        new = trees.flatten(r, commits.read_commit(r, revs.rev_parse(r, a.revs[1]))["tree"])
        out(diff.diff_maps(r, old, new))
        return
    st = status.compute(r)
    if a.cached:
        out(diff.diff_maps(r, st["head"], st["index"]))
    else:
        # work folder against index. only files the index knows about
        work = {k: v for k, v in st["work"].items() if k in st["index"]}
        out(diff.diff_maps(r, st["index"], work, st["data"]))


def cmd_show(argv):
    p = argparse.ArgumentParser(prog="regit show")
    p.add_argument("rev", nargs="?", default="HEAD")
    a = p.parse_args(argv)
    r = repomod.find()
    sha = revs.rev_parse(r, a.rev)
    info = commits.read_commit(r, sha)
    out(history.format_log_entry(sha, info) + "\n")
    new = trees.flatten(r, info["tree"])
    old = trees.flatten(r, commits.read_commit(r, info["parents"][0])["tree"]) if info["parents"] else {}
    out(diff.diff_maps(r, old, new))


def cmd_checkout(argv):
    p = argparse.ArgumentParser(prog="regit checkout")
    p.add_argument("-b", help="make this new branch and switch to it")
    p.add_argument("target", nargs="?")
    a = p.parse_args(argv)
    r = worktree_repo()
    if not a.b and not a.target:
        raise RegitError("checkout what")
    out(workflow.switch_to(r, a.target, create=a.b) + "\n")


def cmd_reset(argv):
    p = argparse.ArgumentParser(prog="regit reset")
    p.add_argument("--hard", action="store_true", required=True)
    p.add_argument("rev", nargs="?", default="HEAD")
    a = p.parse_args(argv)
    r = worktree_repo()
    workflow.hard_reset(r, revs.rev_parse(r, a.rev))


def cmd_merge(argv):
    p = argparse.ArgumentParser(prog="regit merge")
    p.add_argument("name", nargs="?")
    p.add_argument("--abort", action="store_true")
    a = p.parse_args(argv)
    r = worktree_repo()
    if a.abort:
        if not os.path.exists(r.path("MERGE_HEAD")):
            raise RegitError("no merge to abort")
        workflow.hard_reset(r, refs.head_commit(r))
        return
    if not a.name:
        raise RegitError("merge what")
    out(workflow.merge(r, a.name) + "\n")


def cmd_pack_objects(argv):
    """read object hashes from stdin and write a pack to stdout"""
    r = repomod.find()
    shas = [line.strip() for line in sys.stdin.read().split() if line.strip()]
    out(pack.build(r, shas))


def cmd_unpack_objects(argv):
    """read a pack from stdin and store the objects"""
    r = repomod.find()
    n = len(pack.unpack(r, sys.stdin.buffer.read()))
    out("unpacked %d objects\n" % n)


def cmd_remote(argv):
    p = argparse.ArgumentParser(prog="regit remote")
    p.add_argument("action", nargs="?", default="list", choices=["add", "list"])
    p.add_argument("name", nargs="?")
    p.add_argument("url", nargs="?")
    a = p.parse_args(argv)
    r = repomod.find()
    if a.action == "add":
        remote.add_remote(r, a.name, a.url)
    else:
        for name, url in remote.list_remotes(r):
            out("%s\t%s\n" % (name, url))


def cmd_clone(argv):
    p = argparse.ArgumentParser(prog="regit clone")
    p.add_argument("src")
    p.add_argument("dst")
    a = p.parse_args(argv)
    out(remote.clone(a.src, a.dst)[1] + "\n")


def cmd_fetch(argv):
    p = argparse.ArgumentParser(prog="regit fetch")
    p.add_argument("name", nargs="?", default="origin")
    a = p.parse_args(argv)
    out(remote.fetch(repomod.find(), a.name) + "\n")


def cmd_push(argv):
    p = argparse.ArgumentParser(prog="regit push")
    p.add_argument("name", nargs="?", default="origin")
    p.add_argument("branch", nargs="?")
    p.add_argument("--force", "-f", action="store_true")
    a = p.parse_args(argv)
    r = repomod.find()
    branch = a.branch or refs.current_branch(r)
    if not branch:
        raise RegitError("say which branch to push")
    out(remote.push(r, a.name, branch, a.force) + "\n")


def cmd_pull(argv):
    p = argparse.ArgumentParser(prog="regit pull")
    p.add_argument("name", nargs="?")
    a = p.parse_args(argv)
    out(remote.pull(worktree_repo(), a.name) + "\n")


def cmd_graph(argv):
    """print the commit graph of all branches as mermaid text"""
    r = repomod.find()
    heads = refs.list_refs(r, "refs/heads/")
    labels = {}
    for name, sha in heads.items():
        labels.setdefault(sha, []).append(name[len("refs/heads/"):])
    head = refs.head_commit(r)
    if head and refs.current_branch(r) is None:
        labels.setdefault(head, []).append("HEAD")
    out(history.mermaid(r, list(heads.values()) or ([head] if head else []), labels))


def cmd_bundle(argv):
    p = argparse.ArgumentParser(prog="regit bundle")
    p.add_argument("action", choices=["create", "verify"])
    p.add_argument("file")
    p.add_argument("branches", nargs="*")
    a = p.parse_args(argv)
    if a.action == "create":
        r = repomod.find()
        out("bundled %d branches\n" % bundle.create(r, a.file, a.branches or [refs.current_branch(r)]))
    else:
        listed, needs, body = bundle.read(a.file)
        for sha, name in listed:
            out("%s %s\n" % (sha, name))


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

