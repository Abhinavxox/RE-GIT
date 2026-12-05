"""turn words like HEAD main~2 or a3f9 into a full hash"""
import re

from . import commits, objects, refs
from .repo import RegitError

HEX = re.compile(r"^[0-9a-f]{4,40}$")


def parents_of(repo, sha):
    return commits.read_commit(repo, sha)["parents"]


def rev_parse(repo, spec):
    staged = re.match(r"^:(?:([0-3]):)?(.+)$", spec)
    if staged:  # :2:file is the version of file in index stage 2 (ours during a merge)
        from . import index
        entry = index.read(repo).get((staged.group(2), int(staged.group(1) or 0)))
        if not entry:
            raise RegitError("%s is not in the index" % spec)
        return entry.sha
    m = re.match(r"^([^~^]+)((?:[~^]\d*)*)$", spec)
    if not m:
        raise RegitError("cannot understand " + spec)
    base, suffix = m.group(1), m.group(2)
    sha = resolve_name(repo, base)
    for op, num in re.findall(r"([~^])(\d*)", suffix):
        n = int(num) if num else 1
        if op == "~":      # n steps back along first parents
            for _ in range(n):
                sha = _parent(repo, sha, 1, spec)
        else:              # ^2 means the second parent. ^0 is the commit itself
            if n > 0:
                sha = _parent(repo, sha, n, spec)
    return sha


def _parent(repo, sha, n, spec):
    ps = parents_of(repo, sha)
    if len(ps) < n:
        raise RegitError("%s has no parent number %d" % (sha[:7], n))
    return ps[n - 1]


def resolve_name(repo, name):
    if name == "HEAD":
        sha = refs.head_commit(repo)
        if sha is None:
            raise RegitError("HEAD points to nothing yet. no commits")
        return sha
    for pattern in ("%s", "refs/%s", "refs/tags/%s", "refs/heads/%s", "refs/remotes/%s", "refs/remotes/%s/HEAD"):
        sha = refs.resolve(repo, pattern % name)
        if sha:
            return sha
    if HEX.match(name):
        return objects.expand_prefix(repo, name)
    raise RegitError("unknown name " + name)
