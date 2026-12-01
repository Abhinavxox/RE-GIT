"""refs are names for hashes. a branch is a file that holds one hash

    .regit/HEAD                  ref: refs/heads/main    (says which branch we are on)
    .regit/refs/heads/main       3b18e5...               (the branch itself)
"""
import os

from .repo import RegitError


def _read(path):
    with open(path) as f:
        return f.read().strip()


def packed_refs(repo):
    refs = {}
    path = repo.path("packed-refs")
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line and line[0] not in "#^":
                sha, _, name = line.partition(" ")
                refs[name] = sha
    return refs


def resolve(repo, name):
    """follow ref: lines until we reach a hash. returns None if the ref does not exist"""
    for _ in range(10):
        path = repo.path(name)
        if os.path.isfile(path):
            text = _read(path)
        elif name in packed_refs(repo):
            return packed_refs(repo)[name]
        else:
            return None
        if text.startswith("ref: "):
            name = text[5:]
        else:
            return text
    raise RegitError("ref loop at " + name)


def head_state(repo):
    """returns ('branch', refs/heads/x) or ('detached', hash)"""
    text = _read(repo.path("HEAD"))
    if text.startswith("ref: "):
        return "branch", text[5:]
    return "detached", text


def current_branch(repo):
    kind, value = head_state(repo)
    return value[len("refs/heads/"):] if kind == "branch" else None


def head_commit(repo):
    kind, value = head_state(repo)
    return resolve(repo, value) if kind == "branch" else value


def set_head_branch(repo, branch):
    _write(repo.path("HEAD"), "ref: refs/heads/%s\n" % branch)


def set_head_detached(repo, sha):
    _write(repo.path("HEAD"), sha + "\n")


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".lock"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def update_ref(repo, name, sha):
    """move a ref. if HEAD is detached and name is HEAD we move HEAD itself"""
    if name == "HEAD":
        kind, value = head_state(repo)
        if kind == "branch":
            name = value
        else:
            set_head_detached(repo, sha)
            return
    _write(repo.path(name), sha + "\n")


def delete_ref(repo, name):
    path = repo.path(name)
    if os.path.exists(path):
        os.remove(path)
    # remove empty parent folders so refs/heads/a/b does not leave a/ behind
    parent = os.path.dirname(path)
    stop = repo.path("refs")
    while parent.startswith(stop) and parent != stop and not os.listdir(parent):
        os.rmdir(parent)
        parent = os.path.dirname(parent)


def list_refs(repo, prefix="refs/"):
    found = {k: v for k, v in packed_refs(repo).items() if k.startswith(prefix)}
    base = repo.path(prefix.rstrip("/"))
    for root, _, files in os.walk(base):
        for f in files:
            if f.endswith(".lock"):
                continue
            full = os.path.join(root, f)
            name = os.path.relpath(full, repo.gitdir).replace(os.sep, "/")
            found[name] = _read(full)
    return dict(sorted(found.items()))
