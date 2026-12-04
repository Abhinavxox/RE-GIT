"""the commands that change the work folder. commit checkout reset merge"""
import os

from . import commits, config, history, index, merge as mergemod, objects, refs, revs, status, trees
from .repo import RegitError


# commit

def do_commit(r, message):
    """index to tree then a commit object then move the branch"""
    tree = index.write_tree(r)
    head = refs.head_commit(r)
    parents = [head] if head else []
    merge_head = r.path("MERGE_HEAD")
    if os.path.exists(merge_head):
        parents.append(open(merge_head).read().strip())
    elif head and commits.read_commit(r, head)["tree"] == tree:
        raise RegitError("nothing to commit")
    sha = commits.commit_tree(r, tree, parents, message)
    refs.update_ref(r, "HEAD", sha)
    for f in ("MERGE_HEAD", "MERGE_MSG"):
        if os.path.exists(r.path(f)):
            os.remove(r.path(f))
    return sha, head is None


# touching the work folder

def write_worktree_file(r, path, mode, data):
    full = os.path.join(r.worktree, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    if os.path.lexists(full):
        os.remove(full)
    if mode == 0o120000:
        os.symlink(os.fsdecode(data), full)
    else:
        with open(full, "wb") as f:
            f.write(data)
        os.chmod(full, 0o755 if mode == 0o100755 else 0o644)


def remove_worktree_file(r, path):
    full = os.path.join(r.worktree, path)
    if os.path.lexists(full):
        os.remove(full)
    folder = os.path.dirname(full)
    while folder != r.worktree and os.path.isdir(folder) and not os.listdir(folder):
        os.rmdir(folder)
        folder = os.path.dirname(folder)


def checkout_tree(r, new_tree):
    """move the work folder and the index from the tree of HEAD to another tree
    local changes that are not in the way are kept. local changes that are in the way stop us"""
    cur = status.head_files(r)
    new = trees.flatten(r, new_tree)
    st = status.compute(r)
    local = set(st["staged"]) | set(st["unstaged"]) | set(st["unmerged"]) | set(st["untracked"])
    for path in set(cur) | set(new):
        if cur.get(path) != new.get(path) and path in local:
            raise RegitError("local changes to %s would be lost. commit them first" % path)
    entries = index.read(r)
    for path in sorted(set(cur) | set(new)):
        if cur.get(path) == new.get(path):
            continue
        if path in new:
            mode, sha = new[path]
            write_worktree_file(r, path, mode, objects.read_object(r, sha)[1])
            entries[(path, 0)] = index.entry_for_file(r, path, write_blob=False)
        else:
            remove_worktree_file(r, path)
            entries.pop((path, 0), None)
    index.write(r, entries)


def switch_to(r, target, create=None):
    """checkout. target is a branch name or any commit"""
    if create:
        if refs.resolve(r, "refs/heads/" + create):
            raise RegitError("branch %s already exists" % create)
        sha = revs.rev_parse(r, target or "HEAD")
        if sha != refs.head_commit(r):
            checkout_tree(r, commits.read_commit(r, sha)["tree"])
        refs.update_ref(r, "refs/heads/" + create, sha)
        refs.set_head_branch(r, create)
        return "switched to a new branch " + create
    branch_sha = refs.resolve(r, "refs/heads/" + target)
    sha = branch_sha or revs.rev_parse(r, target)
    checkout_tree(r, commits.read_commit(r, sha)["tree"])
    if branch_sha:
        refs.set_head_branch(r, target)
        return "switched to branch " + target
    refs.set_head_detached(r, sha)
    return "HEAD is now at %s (detached)" % sha[:7]


def hard_reset(r, sha):
    """make branch index and work folder all look like commit sha. throws local changes away"""
    new = trees.flatten(r, commits.read_commit(r, sha)["tree"])
    entries = index.read(r)
    for (path, _stage) in list(entries):
        if path not in new:
            remove_worktree_file(r, path)
    fresh = {}
    for path, (mode, blob) in new.items():
        write_worktree_file(r, path, mode, objects.read_object(r, blob)[1])
        fresh[(path, 0)] = index.entry_for_file(r, path, write_blob=False)
    index.write(r, fresh)
    refs.update_ref(r, "HEAD", sha)
    for f in ("MERGE_HEAD", "MERGE_MSG"):
        if os.path.exists(r.path(f)):
            os.remove(r.path(f))


# merge

def merge_base(r, a, b):
    """newest commit that both sides can reach. when there are several we take the first we see"""
    reach_a = history.ancestors(r, a)
    for sha, _ in history.walk(r, [b]):
        if sha in reach_a:
            return sha
    return None


def merge(r, name, message=None):
    their = revs.rev_parse(r, name)
    ours = refs.head_commit(r)
    if ours is None:
        raise RegitError("nothing to merge into. no commits yet")
    st = status.compute(r)
    if st["staged"] or st["unstaged"] or st["unmerged"]:
        raise RegitError("commit or discard your changes before merging")
    if their in history.ancestors(r, ours):
        return "already up to date"
    if ours in history.ancestors(r, their):
        checkout_tree(r, commits.read_commit(r, their)["tree"])
        refs.update_ref(r, "HEAD", their)
        return "fast forward to " + their[:7]
    base = merge_base(r, ours, their)
    if base is None:
        raise RegitError("these histories share no commit. refusing to merge")

    def files(sha):
        return trees.flatten(r, commits.read_commit(r, sha)["tree"])
    fb, fo, ft = files(base), files(ours), files(their)
    is_branch = refs.resolve(r, "refs/heads/" + name) is not None
    label = "HEAD"
    style = config.get(r, "merge.conflictstyle", "merge")   # merge or diff3 like real git
    entries = index.read(r)
    conflicts = []

    def blob(entry):
        return objects.read_object(r, entry[1])[1] if entry else b""

    for path in sorted(set(fb) | set(fo) | set(ft)):
        b, o, t = fb.get(path), fo.get(path), ft.get(path)
        if o == t or t == b:
            continue                       # nothing to do. our side already has the answer
        if o == b:                         # only they changed it
            if t is None:
                remove_worktree_file(r, path)
                entries.pop((path, 0), None)
            else:
                write_worktree_file(r, path, t[0], blob(t))
                entries[(path, 0)] = index.entry_for_file(r, path, write_blob=False)
            continue
        # both sides changed this path in different ways
        if o is None or t is None:         # one deleted it and the other edited it
            kept = o or t
            write_worktree_file(r, path, kept[0], blob(kept))
            conflict = True
            data, mode = blob(kept), kept[0]
        else:
            data, conflict = mergemod.merge_files(blob(b), blob(o), blob(t), label, name, style, base[:7])
            mode = t[0] if o[0] == (b or o)[0] else o[0]
            write_worktree_file(r, path, mode, data)
        if conflict:
            conflicts.append(path)
            entries.pop((path, 0), None)
            for stage, side in ((1, b), (2, o), (3, t)):
                if side:
                    entries[(path, stage)] = index.entry_from_tree(side[0], side[1], path)._replace(stage=stage)
        else:
            entries[(path, 0)] = index.entry_for_file(r, path)
    index.write(r, entries)
    message = message or (("Merge branch '%s'\n" if is_branch else "Merge commit '%s'\n") % name)
    if conflicts:
        with open(r.path("MERGE_HEAD"), "w") as f:
            f.write(their + "\n")
        with open(r.path("MERGE_MSG"), "w") as f:
            f.write(message + "\nconflicts\n" + "".join("\t%s\n" % c for c in conflicts))
        raise RegitError("conflict in: %s\nfix the files then  regit add  them and  regit commit" % ", ".join(conflicts))
    with open(r.path("MERGE_HEAD"), "w") as f:
        f.write(their + "\n")
    sha, _ = do_commit(r, message)
    return "merged into a new commit " + sha[:7]
