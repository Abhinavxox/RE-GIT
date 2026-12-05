"""how much space does a repo take and where does it go. run  python3 experiments/space.py

we make a repo with a lot of history and measure it four ways
    raw        every snapshot written out in full (what a naive backup of each version costs)
    loose      regit as it is. one zlib file per object
    regit pack all objects in one pack but with no deltas (what regit can write)
    real git   the same repo after  git gc  (packs with deltas)
real git can open our repo folder so the last one is a fair comparison on the same objects
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from regit import index, objects, pack, refs, repo as repomod, workflow  # noqa: E402

os.environ.update(GIT_AUTHOR_NAME="x", GIT_AUTHOR_EMAIL="x@x", GIT_COMMITTER_NAME="x", GIT_COMMITTER_EMAIL="x@x",
                  GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")


def folder_bytes(path):
    apparent = blocks = files = 0
    for root, _, names in os.walk(path):
        for n in names:
            st = os.stat(os.path.join(root, n))
            apparent += st.st_size
            blocks += st.st_blocks * 512
            files += 1
    return apparent, blocks, files


def kb(n):
    return "%.1f KB" % (n / 1024)


def history_test(commits=200, lines=400):
    random.seed(7)
    work = tempfile.mkdtemp(prefix="regit-space-")
    r = repomod.init(work)
    text = ["line %04d with some ordinary words to make it look like code or prose\n" % i for i in range(lines)]
    raw = 0
    for c in range(commits):
        i = random.randrange(len(text))
        text[i] = "line %04d edited in commit %d to change one line only\n" % (i, c)
        data = "".join(text)
        raw += len(data)
        with open(os.path.join(work, "big.txt"), "w") as f:
            f.write(data)
        os.environ["GIT_AUTHOR_DATE"] = os.environ["GIT_COMMITTER_DATE"] = "%d +0000" % (1796000000 + c * 60)
        index.add(r, [os.path.join(work, "big.txt")])
        workflow.do_commit(r, "commit %d\n" % c)
    n_objects = len(list(objects.all_objects(r)))
    apparent, blocks, files = folder_bytes(r.path("objects"))
    whole_pack = len(pack.build(r, list(objects.all_objects(r))))
    copy = work + "-gc"
    shutil.copytree(r.gitdir, copy)
    subprocess.run(["git", "--git-dir=" + copy, "gc", "--quiet"], check=True)
    git_apparent, git_blocks, git_files = folder_bytes(os.path.join(copy, "objects"))
    print("## history of %d commits. one file of %s. one line changes in each commit" % (commits, kb(len(data))))
    print("objects in the store              %d (%d commits + %d trees + %d blobs)" % (n_objects, commits, commits, commits))
    print("raw snapshots added up            %s" % kb(raw))
    print("regit loose objects (bytes)       %s in %d files" % (kb(apparent), files))
    print("regit loose objects (disk blocks) %s" % kb(blocks))
    print("regit pack without deltas         %s" % kb(whole_pack))
    print("real git after gc (bytes)         %s in %d files" % (kb(git_apparent), git_files))
    print("real git after gc (disk blocks)   %s" % kb(git_blocks))
    print("ratio raw / real git gc           %.0f to 1" % (raw / git_apparent))
    print("ratio regit loose / real git gc   %.0f to 1" % (apparent / git_apparent))
    shutil.rmtree(work, True)
    shutil.rmtree(copy, True)


def dedupe_test():
    work = tempfile.mkdtemp(prefix="regit-dedupe-")
    r = repomod.init(work)
    for i in range(100):
        with open(os.path.join(work, "copy%03d.txt" % i), "w") as f:
            f.write("exactly the same text in every file\n" * 100)
    index.add(r, [work])
    index.write_tree(r)
    objs = list(objects.all_objects(r))
    kinds = [objects.read_object(r, o)[0] for o in objs]
    print("\n## 100 files with identical content")
    print("files in the folder               100")
    print("blobs stored                      %d" % kinds.count("blob"))
    print("trees stored                      %d" % kinds.count("tree"))
    shutil.rmtree(work, True)


def cost_of_one_commit():
    work = tempfile.mkdtemp(prefix="regit-onecommit-")
    r = repomod.init(work)
    data = ["line %04d with some ordinary words to make it look like code or prose\n" % i for i in range(400)]
    with open(os.path.join(work, "big.txt"), "w") as f:
        f.write("".join(data))
    index.add(r, [work])
    workflow.do_commit(r, "one\n")
    before = set(objects.all_objects(r))
    data[10] = "ONE LINE CHANGED\n"
    with open(os.path.join(work, "big.txt"), "w") as f:
        f.write("".join(data))
    index.add(r, [work])
    workflow.do_commit(r, "two\n")
    new = set(objects.all_objects(r)) - before
    print("\n## what one small edit adds to the store")
    for sha in sorted(new):
        kind, content = objects.read_object(r, sha)
        print("%-7s %5d bytes of content  %5d bytes on disk" % (kind, len(content), os.path.getsize(objects.object_path(r, sha))))
    shutil.rmtree(work, True)


def speed_test(files=2000):
    work = tempfile.mkdtemp(prefix="regit-speed-")
    for i in range(files):
        d = os.path.join(work, "d%02d" % (i % 40))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "f%04d.txt" % i), "w") as f:
            f.write("file number %d\n" % i * 20)
    env = dict(os.environ, PYTHONPATH=HERE)

    def timed(cmd, **kw):
        best = 1e9
        for _ in range(3):
            t = time.time()
            subprocess.run(cmd, cwd=work, env=env, capture_output=True, **kw)
            best = min(best, time.time() - t)
        return best
    subprocess.run([sys.executable, "-m", "regit", "init"], cwd=work, env=env, capture_output=True)
    add_ours = timed([sys.executable, "-m", "regit", "add", "."])
    status_ours = timed([sys.executable, "-m", "regit", "status", "-s"])
    subprocess.run(["git", "init", "-q"], cwd=work, env=env)
    add_git = timed(["git", "add", "."])
    status_git = timed(["git", "status", "--porcelain"])
    print("\n## speed on %d small files (best of 3 runs, includes process start)" % files)
    print("add     regit %.2fs   real git %.2fs" % (add_ours, add_git))
    print("status  regit %.2fs   real git %.2fs" % (status_ours, status_git))
    print("regit hashes every file on every status. real git skips files whose size and time did not change")
    shutil.rmtree(work, True)


if __name__ == "__main__":
    history_test()
    dedupe_test()
    cost_of_one_commit()
    speed_test()
