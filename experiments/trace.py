"""life of a command. run a small story and show exactly what changed inside the .regit folder after each command
python3 experiments/trace.py"""
import hashlib
import os
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = dict(os.environ, PYTHONPATH=HERE, GIT_AUTHOR_NAME="demo", GIT_AUTHOR_EMAIL="d@x", GIT_COMMITTER_NAME="demo",
           GIT_COMMITTER_EMAIL="d@x", GIT_AUTHOR_DATE="2026-12-05T12:00:00+05:30", GIT_COMMITTER_DATE="2026-12-05T12:00:00+05:30",
           GIT_CONFIG_GLOBAL=os.devnull)


def snapshot(gitdir):
    snap = {}
    for root, _, names in os.walk(gitdir):
        for n in names:
            p = os.path.join(root, n)
            rel = os.path.relpath(p, gitdir)
            snap[rel] = open(p, "rb").read()
    return snap


def describe(rel, data):
    if rel.startswith("objects/") and "/" in rel[8:]:
        raw = zlib.decompress(data)
        kind, _, body = raw.partition(b"\0")
        sha = rel[8:10] + rel[11:]
        what = kind.decode().split()[0]
        extra = ""
        if what == "blob":
            extra = repr(body[:40].decode("utf-8", "replace"))
        elif what == "commit":
            extra = repr(body.split(b"\n\n", 1)[1].decode().strip())
        elif what == "tree":
            names, i = [], 0
            while i < len(body):
                sp = body.index(b" ", i)
                nul = body.index(b"\0", sp)
                names.append(body[sp + 1:nul].decode())
                i = nul + 21
            extra = "entries " + " ".join(names)
        return "%s %s  %d bytes  %s" % (what, sha[:7], len(data), extra)
    if rel == "index":
        return "index  %d bytes  entries %d" % (len(data), int.from_bytes(data[8:12], "big"))
    return "%s  %r" % (rel, data.decode("utf-8", "replace").strip())


def run(cwd, *cmd, label=None):
    return subprocess.run(list(cmd), cwd=cwd, env=ENV, capture_output=True).stdout.decode().strip()


def main():
    work = tempfile.mkdtemp(prefix="regit-trace-")
    hub = work + "-hub.git"
    os.makedirs(work, exist_ok=True)
    gitdir = os.path.join(work, ".regit")

    def rg(*args, cwd=work):
        before = snapshot(gitdir) if os.path.isdir(gitdir) else {}
        out = run(cwd, sys.executable, "-m", "regit", *args)
        after = snapshot(gitdir) if os.path.isdir(gitdir) else {}
        print("\n$ regit %s" % " ".join(args))
        if out and args[0] in ("commit", "merge", "checkout", "push"):
            print("  output   " + out.split("\n")[0])
        changed = [r for r in sorted(after) if before.get(r) != after[r]]
        gone = [r for r in sorted(before) if r not in after]
        for r in changed:
            print("  %s %s" % ("new    " if r not in before else "changed", describe(r, after[r])))
        for r in gone:
            print("  removed %s" % r)
        if not changed and not gone:
            print("  nothing inside .regit changed")

    def write(name, text):
        with open(os.path.join(work, name), "w") as f:
            f.write(text)

    rg("init")
    write("a.txt", "one\n")
    rg("add", "a.txt")
    rg("commit", "-m", "first")
    write("a.txt", "one\ntwo\n")
    write("b.txt", "bee\n")
    rg("add", ".")
    rg("commit", "-m", "second")
    rg("branch", "topic")
    rg("checkout", "topic")
    write("c.txt", "sea\n")
    rg("add", "c.txt")
    rg("commit", "-m", "on topic")
    rg("checkout", "main")
    write("a.txt", "one\ntwo\nthree\n")
    rg("add", "a.txt")
    rg("commit", "-m", "on main")
    rg("merge", "topic")
    run(work, sys.executable, "-m", "regit", "init", "--bare", hub)
    rg("remote", "add", "origin", hub)
    rg("push", "origin", "main")
    rg("status", "-s")
    print("\nin the hub (a bare repo) after the push")
    hub_snap = snapshot(hub)
    print("  objects", len([r for r in hub_snap if r.startswith("objects/") and "/" in r[8:]]),
          " refs/heads/main = " + hub_snap["refs/heads/main"].decode().strip()[:7])


main()
