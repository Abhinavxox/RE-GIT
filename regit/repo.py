"""a repo is just a folder with objects refs and HEAD inside"""
import os

DIRNAME = ".regit"


class RegitError(Exception):
    pass


class Repo:
    def __init__(self, gitdir, worktree=None):
        self.gitdir = gitdir
        self.worktree = worktree  # None means bare

    def path(self, *parts):
        return os.path.join(self.gitdir, *parts)


def init(path, bare=False):
    path = os.path.abspath(path)
    gitdir = path if bare else os.path.join(path, DIRNAME)
    for d in ("objects", "refs/heads", "refs/tags"):
        os.makedirs(os.path.join(gitdir, d), exist_ok=True)
    head = os.path.join(gitdir, "HEAD")
    if not os.path.exists(head):
        with open(head, "w") as f:
            f.write("ref: refs/heads/main\n")
    cfg = os.path.join(gitdir, "config")
    if not os.path.exists(cfg):
        with open(cfg, "w") as f:
            f.write("[core]\n\trepositoryformatversion = 0\n\tfilemode = true\n")
            f.write("\tbare = %s\n" % ("true" if bare else "false"))
    return Repo(gitdir, None if bare else path)


def open_repo(path):
    """open a repo at an exact path. works for normal and bare ones"""
    path = os.path.abspath(path)
    for inner_name in (DIRNAME, ".git"):  # we can also talk to a real git repo if its objects are loose
        inner = os.path.join(path, inner_name)
        if os.path.isdir(inner):
            return Repo(inner, path)
    if os.path.isfile(os.path.join(path, "HEAD")) and os.path.isdir(os.path.join(path, "objects")):
        return Repo(path, None)
    raise RegitError("no regit repo at " + path)


def find(start="."):
    """walk up the folders until we see a .regit"""
    cur = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(cur, DIRNAME)):
            return Repo(os.path.join(cur, DIRNAME), cur)
        parent = os.path.dirname(cur)
        if parent == cur:
            raise RegitError("not a regit repo (no .regit here or above)")
        cur = parent
