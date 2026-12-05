"""sharing between repos. clone fetch push pull

a remote here is another repo on the same machine
the idea is the same as over a network
    1 ask the other side what refs it has
    2 work out which objects only one side has
    3 send those objects in one pack
    4 move the refs
"""
import os

from . import bundle, commits, config, history, objects, pack, refs, repo as repomod, revs, trees, workflow
from .repo import RegitError


def get_url(r, name):
    url = config.get(r, "remote.%s.url" % name)
    if not url:
        raise RegitError("no remote called " + name)
    return url


def add_remote(r, name, path):
    config.set_value(r, "remote.%s.url" % name, os.path.abspath(path))
    config.set_value(r, "remote.%s.fetch" % name, "+refs/heads/*:refs/remotes/%s/*" % name)


def list_remotes(r):
    names = []
    for section, key, value in config.get_all(r, "remote"):
        if key == "url":
            names.append((section.split(".", 1)[1], value))
    return names


def reachable(r, tips):
    """every object (commits trees blobs) you can get to from the tips"""
    seen, stack = set(), list(tips)
    while stack:
        sha = stack.pop()
        if sha in seen:
            continue
        seen.add(sha)
        kind, data = objects.read_object(r, sha)
        if kind == "commit":
            info = commits.parse_commit(data)
            stack.append(info["tree"])
            stack += info["parents"]
        elif kind == "tree":
            stack += [s for mode, _, s in trees.parse_tree(data) if mode != 0o160000]
    return seen


def send_objects(sender, receiver, tips):
    """a pack with what the receiver is missing"""
    have = reachable(receiver, [s for s in refs.list_refs(receiver).values() if objects.has_object(receiver, s)])
    missing = reachable(sender, tips) - have
    return pack.build(sender, sorted(missing)), len(missing)


def open_remote(url):
    return repomod.open_repo(url)


def fetch(r, name):
    if os.path.isfile(get_url(r, name)):          # a bundle file works like a remote that is offline
        n, _ = bundle.unbundle(r, get_url(r, name), name)
        return "unpacked %d objects from the bundle" % n
    other = open_remote(get_url(r, name))
    heads = refs.list_refs(other, "refs/heads/")
    blob, count = send_objects(other, r, list(heads.values()))   # the other side builds the pack
    pack.unpack(r, blob)                                            # we unpack it
    for ref, sha in heads.items():
        refs.update_ref(r, "refs/remotes/%s/%s" % (name, ref[len("refs/heads/"):]), sha)
    return "fetched %d objects from %s" % (count, name)


def push(r, name, branch, force=False):
    other = open_remote(get_url(r, name))
    ref = "refs/heads/" + branch
    mine = refs.resolve(r, ref)
    if not mine:
        raise RegitError("no local branch " + branch)
    theirs = refs.resolve(other, ref)
    if other.worktree and refs.head_state(other) == ("branch", ref):
        raise RegitError("%s has %s checked out. push to a bare repo instead" % (name, branch))
    if theirs and theirs != mine and not force:
        if not objects.has_object(r, theirs) or theirs not in history.ancestors(r, mine):
            raise RegitError("rejected. the remote has work you do not have. fetch and merge first (or use --force)")
    blob, count = send_objects(r, other, [mine])
    pack.unpack(other, blob)
    refs.update_ref(other, ref, mine)
    refs.update_ref(r, "refs/remotes/%s/%s" % (name, branch), mine)
    return "pushed %d objects. %s is now at %s" % (count, branch, mine[:7])


def clone_bundle(src, dst):
    dst = os.path.abspath(dst)
    r = repomod.init(dst)
    add_remote(r, "origin", src)
    n, branch = bundle.unbundle(r, src, "origin")
    tip = refs.resolve(r, "refs/remotes/origin/%s" % branch) if branch else None
    if tip:
        refs.update_ref(r, "refs/heads/" + branch, tip)
        refs.set_head_branch(r, branch)
        workflow.hard_reset(r, tip)
        config.set_value(r, "branch.%s.remote" % branch, "origin")
        config.set_value(r, "branch.%s.merge" % branch, "refs/heads/" + branch)
    return r, "cloned the bundle %s into %s (%d objects)" % (src, dst, n)


def clone(src, dst):
    if os.path.isfile(src):
        return clone_bundle(src, dst)
    other = open_remote(src)
    dst = os.path.abspath(dst)
    if os.path.exists(dst) and os.listdir(dst):
        raise RegitError("%s is not empty" % dst)
    r = repomod.init(dst)
    add_remote(r, "origin", other.worktree or other.gitdir)
    fetch(r, "origin")
    kind, value = refs.head_state(other)
    branch = value[len("refs/heads/"):] if kind == "branch" else None
    tip = refs.resolve(r, "refs/remotes/origin/%s" % branch) if branch else None
    if tip:
        refs.update_ref(r, "refs/heads/" + branch, tip)
        refs.set_head_branch(r, branch)
        workflow.hard_reset(r, tip)
        config.set_value(r, "branch.%s.remote" % branch, "origin")
        config.set_value(r, "branch.%s.merge" % branch, "refs/heads/" + branch)
        return r, "cloned %s into %s" % (src, dst)
    return r, "cloned an empty repo"


def pull(r, name=None):
    branch = refs.current_branch(r)
    if not branch:
        raise RegitError("pull needs a branch. you are on a detached HEAD")
    name = name or config.get(r, "branch.%s.remote" % branch) or "origin"
    first = fetch(r, name)
    tip = refs.resolve(r, "refs/remotes/%s/%s" % (name, branch))
    if not tip:
        raise RegitError("%s has no branch %s" % (name, branch))
    text = "Merge branch '%s' of %s\n" % (branch, get_url(r, name))
    return first + "\n" + workflow.merge(r, "refs/remotes/%s/%s" % (name, branch), message=text)
