"""compare three things  HEAD (last commit)  the index  the work folder

    HEAD  --(staged changes)-->  index  --(unstaged changes)-->  work folder
"""
import os

from . import commits, index as indexmod, objects, refs, trees


def head_files(repo):
    sha = refs.head_commit(repo)
    if not sha:
        return {}
    return trees.flatten(repo, commits.read_commit(repo, sha)["tree"])


def index_files(repo):
    return {p: (e.mode, e.sha) for (p, s), e in indexmod.read(repo).items() if s == 0}


def worktree_files(repo, tracked):
    """hash the files in the work folder. returns  path -> (mode, sha)  and the raw bytes by hash"""
    files, data = {}, {}
    for path in indexmod.list_worktree(repo):
        full = os.path.join(repo.worktree, path)
        content = objects.file_content(full)
        sha = objects.hash_bytes("blob", content)
        files[path] = (objects.file_mode(full), sha)
        data[sha] = content
    return files, data


def compute(repo):
    head = head_files(repo)
    entries = indexmod.read(repo)
    idx = {p: (e.mode, e.sha) for (p, s), e in entries.items() if s == 0}
    unmerged = sorted({p for (p, s) in entries if s})
    work, data = worktree_files(repo, idx)

    staged = {}
    for path in sorted(set(head) | set(idx)):
        if path not in idx:
            staged[path] = "D"
        elif path not in head:
            staged[path] = "A"
        elif head[path] != idx[path]:
            staged[path] = "M"
    unstaged = {}
    for path in sorted(idx):
        if path not in work:
            unstaged[path] = "D"
        elif work[path] != idx[path]:
            unstaged[path] = "M"
    tracked = set(idx) | set(unmerged)
    untracked = sorted(p for p in work if p not in tracked)
    return {"head": head, "index": idx, "work": work, "data": data, "staged": staged,
            "unstaged": unstaged, "untracked": untracked, "unmerged": unmerged}


def collapse_untracked(repo, untracked, tracked):
    """git prints a folder with only untracked files as one line  dir/"""
    tracked_dirs = set()
    for p in tracked:
        parts = p.split("/")
        for i in range(1, len(parts)):
            tracked_dirs.add("/".join(parts[:i]))
    shown = []
    for p in untracked:
        parts = p.split("/")
        name = p
        for i in range(1, len(parts)):
            d = "/".join(parts[:i])
            if d not in tracked_dirs:
                name = d + "/"
                break
        if name not in shown:
            shown.append(name)
    return shown


def short_lines(repo, st):
    lines = []
    paths = sorted(set(st["staged"]) | set(st["unstaged"]) | set(st["unmerged"]))
    for p in paths:
        if p in st["unmerged"]:
            lines.append("UU " + p)
        else:
            lines.append("%s%s %s" % (st["staged"].get(p, " "), st["unstaged"].get(p, " "), p))
    for p in collapse_untracked(repo, st["untracked"], set(st["index"]) | set(st["unmerged"])):
        lines.append("?? " + p)
    return lines


def is_dirty(repo, st=None):
    st = st or compute(repo)
    return bool(st["staged"] or st["unstaged"] or st["unmerged"])
