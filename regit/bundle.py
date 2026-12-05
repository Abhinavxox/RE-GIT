"""a bundle is a repo in one file. made for carrying work to a machine that has no network

    # v2 git bundle
    -<hash> comment            optional. objects the receiver must already have (for incremental bundles)
    <hash> HEAD
    <hash> refs/heads/main
    (blank line)
    a pack with all the objects

it is the same pack that goes over the wire in fetch and push. just saved in a file
we write full bundles and we read full and incremental ones
"""
import os

from . import objects, pack, refs
from .repo import RegitError

MAGIC = b"# v2 git bundle\n"


def create(r, path, branches):
    from .remote import reachable  # same walk that fetch uses
    heads = []
    for name in branches:
        sha = refs.resolve(r, "refs/heads/" + name)
        if not sha:
            raise RegitError("no branch " + name)
        heads.append(("refs/heads/" + name, sha))
    header = MAGIC
    current = refs.head_state(r)
    if current[0] == "branch":
        for ref, sha in heads:
            if ref == current[1]:
                header += ("%s HEAD\n" % sha).encode()
    for ref, sha in heads:
        header += ("%s %s\n" % (sha, ref)).encode()
    body = pack.build(r, sorted(reachable(r, [s for _, s in heads])))
    with open(path, "wb") as f:
        f.write(header + b"\n" + body)
    return len(heads)


def read(path):
    """returns (refs as a list of (hash, name), prerequisites as hashes, the pack bytes)"""
    data = open(path, "rb").read()
    if not data.startswith(MAGIC):
        raise RegitError("not a bundle (only v2 is supported)")
    head, _, body = data[len(MAGIC):].partition(b"\n\n")
    listed, needs = [], []
    for line in head.decode().split("\n"):
        if line.startswith("-"):
            needs.append(line[1:41])
        elif line:
            sha, _, name = line.partition(" ")
            listed.append((sha, name))
    return listed, needs, body


def unbundle(r, path, remote_name):
    listed, needs, body = read(path)
    for sha in needs:
        if not objects.has_object(r, sha):
            raise RegitError("this bundle needs commit %s which we do not have" % sha[:7])
    n = len(pack.unpack(r, body))
    for sha, name in listed:
        if name.startswith("refs/heads/"):
            refs.update_ref(r, "refs/remotes/%s/%s" % (remote_name, name[len("refs/heads/"):]), sha)
    head = next((sha for sha, name in listed if name == "HEAD"), None)
    branch = next((name[len("refs/heads/"):] for sha, name in listed if name.startswith("refs/heads/") and sha == head), None)
    return n, branch
