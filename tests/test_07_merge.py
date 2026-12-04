import os
import shutil
from . import helpers
from .helpers import Sandbox

T = {"GIT_AUTHOR_DATE": "2026-12-04T10:00:00+05:30", "GIT_COMMITTER_DATE": "2026-12-04T10:00:00+05:30"}
T2 = {"GIT_AUTHOR_DATE": "2026-12-04T11:00:00+05:30", "GIT_COMMITTER_DATE": "2026-12-04T11:00:00+05:30"}
T3 = {"GIT_AUTHOR_DATE": "2026-12-04T12:00:00+05:30", "GIT_COMMITTER_DATE": "2026-12-04T12:00:00+05:30"}


class Merge3Unit(Sandbox):
    def test_merge3_pure(self):
        from regit.merge import merge3
        base = ["a\n", "b\n", "c\n", "d\n"]
        ours = ["a\n", "B\n", "c\n", "d\n"]
        theirs = ["a\n", "b\n", "c\n", "D\n"]
        self.assertEqual(merge3(base, ours, theirs), (["a\n", "B\n", "c\n", "D\n"], False))
        same_spot = ["a\n", "X\n", "c\n", "d\n"]
        merged, bad = merge3(base, ours, same_spot, "HEAD", "topic")
        self.assertTrue(bad)
        self.assertEqual(merged, ["a\n", "<<<<<<< HEAD\n", "B\n", "=======\n", "X\n", ">>>>>>> topic\n", "c\n", "d\n"])
        self.assertEqual(merge3(base, ours, ours), (ours, False))


class Checkout(Sandbox):
    def start(self):
        self.write(".regit/info/exclude", ".regit\n")
        self.write("a.txt", "one\n")
        self.rg("init")
        self.rg("add", ".")
        self.rg("commit", "-m", "base", env=T)

    def test_branch_switching_changes_files(self):
        self.start()
        self.rg("checkout", "-b", "topic")
        self.assertEqual(self.rg("symbolic-ref", "HEAD"), "refs/heads/topic")
        self.write("a.txt", "two\n")
        self.write("new/n.txt", "n\n")
        self.rg("add", ".")
        self.rg("commit", "-m", "topic work", env=T2)
        self.rg("checkout", "main")
        self.assertEqual(self.read("a.txt"), b"one\n")
        self.assertFalse(os.path.exists(self.p("new")))   # empty folder is cleaned up too
        self.rg("checkout", "topic")
        self.assertEqual(self.read("a.txt"), b"two\n")
        self.assertEqual(self.rg("status", "-s"), self.git("status", "--porcelain"))
        self.assertEqual(self.rg("status", "-s"), "")

    def test_detached_head(self):
        self.start()
        first = self.rg("rev-parse", "HEAD")
        self.write("a.txt", "two\n")
        self.rg("add", ".")
        self.rg("commit", "-m", "two", env=T2)
        self.rg("checkout", first)
        self.assertEqual(self.read("a.txt"), b"one\n")
        self.assertEqual(self.read(".regit/HEAD").decode().strip(), first)

    def test_refuses_to_lose_local_changes(self):
        self.start()
        self.rg("checkout", "-b", "topic")
        self.write("a.txt", "two\n")
        self.rg("add", ".")
        self.rg("commit", "-m", "two", env=T2)
        self.rg("checkout", "main")
        self.write("a.txt", "mine\n")
        self.rg("checkout", "topic", check=False)
        self.assertEqual(self.rg("symbolic-ref", "HEAD"), "refs/heads/main")
        self.assertEqual(self.read("a.txt"), b"mine\n")


class Merging(Sandbox):
    def fork(self, base="l1\nl2\nl3\nl4\nl5\n"):
        self.write(".regit/info/exclude", ".regit\n")
        self.write("f.txt", base)
        self.rg("init")
        self.rg("add", ".")
        self.rg("commit", "-m", "base", env=T)
        self.rg("branch", "topic")

    def on_main(self, name, text, when=T2):
        self.write(name, text)
        self.rg("add", ".")
        self.rg("commit", "-m", "main " + name, env=when)

    def on_topic(self, name, text, when=T2):
        self.rg("checkout", "topic")
        self.write(name, text)
        self.rg("add", ".")
        self.rg("commit", "-m", "topic " + name, env=when)
        self.rg("checkout", "main")

    def clone_dir(self, dst):
        shutil.copytree(self.dir, dst)

    def test_fast_forward(self):
        self.fork()
        self.on_topic("g.txt", "g\n")
        topic = self.rg("rev-parse", "topic")
        self.rg("merge", "topic")
        self.assertEqual(self.rg("rev-parse", "HEAD"), topic)
        self.assertEqual(self.read("g.txt"), b"g\n")

    def test_already_up_to_date(self):
        self.fork()
        self.assertIn("up to date", self.rg("merge", "topic"))

    def test_clean_merge_same_commit_as_real_git(self):
        self.fork()
        self.on_main("f.txt", "l1\nMAIN\nl3\nl4\nl5\n")
        self.on_topic("f.txt", "l1\nl2\nl3\nl4\nTOPIC\n", T3)
        other = self.dir + "-git"
        self.clone_dir(other)
        self.addCleanup(shutil.rmtree, other, True)
        self.rg("merge", "topic", env=T3)
        self.assertEqual(self.read("f.txt"), b"l1\nMAIN\nl3\nl4\nTOPIC\n")
        self.git("merge", "--no-edit", "topic", cwd=other, env=T3)
        # same tree and same commit hash as real git
        self.assertEqual(self.rg("rev-parse", "HEAD"), self.git("rev-parse", "HEAD", cwd=other))
        self.assertEqual(self.rg("cat-file", "-p", "HEAD"), self.git("cat-file", "-p", "HEAD", cwd=other))
        self.assertEqual(len(self.rg("cat-file", "-p", "HEAD").split("parent ")) - 1, 2)
        self.assertEqual(self.rg("status", "-s"), "")
        self.git("fsck")

    def test_files_added_on_both_sides(self):
        self.fork()
        self.on_main("m.txt", "m\n")
        self.on_topic("t.txt", "t\n")
        self.rg("merge", "topic")
        self.assertEqual(self.rg("ls-files").splitlines(), ["f.txt", "m.txt", "t.txt"])

    def test_delete_on_one_side(self):
        self.fork()
        self.write("gone.txt", "x\n")
        self.rg("add", ".")
        self.rg("commit", "-m", "gone", env=T2)
        self.rg("branch", "t2")
        self.rg("checkout", "t2")
        os.remove(self.p("gone.txt"))
        self.rg("add", "gone.txt")
        self.rg("commit", "-m", "remove", env=T3)
        self.rg("checkout", "main")
        self.on_main("other.txt", "o\n", T3)
        self.rg("merge", "t2")
        self.assertFalse(os.path.exists(self.p("gone.txt")))

    def test_conflict_markers_and_stages(self):
        self.fork()
        self.on_main("f.txt", "l1\nMAIN\nl3\nl4\nl5\n")
        self.on_topic("f.txt", "l1\nTOPIC\nl3\nl4\nl5\n", T3)
        other = self.dir + "-git"
        self.clone_dir(other)
        self.addCleanup(shutil.rmtree, other, True)
        self.rg("merge", "topic", check=False, env=T3)
        import subprocess
        subprocess.run(["git", "--git-dir=" + other + "/.regit", "--work-tree=" + other, "merge", "topic"],
                       cwd=other, env=dict(helpers.ENV, **T3), capture_output=True)
        text = self.read("f.txt")
        self.assertEqual(text, b"l1\n<<<<<<< HEAD\nMAIN\n=======\nTOPIC\n>>>>>>> topic\nl3\nl4\nl5\n")
        with open(other + "/f.txt", "rb") as f:
            self.assertEqual(text, f.read())          # real git writes the same file
        self.assertEqual(self.rg("ls-files", "-s"), self.git("ls-files", "--stage"))
        self.assertIn("1\tf.txt", self.rg("ls-files", "-s"))   # base ours theirs
        self.assertIn("3\tf.txt", self.rg("ls-files", "-s"))
        self.assertEqual(self.rg("status", "-s"), "UU f.txt")
        # cannot commit while unmerged
        self.assertEqual(self.rg("commit", "-m", "x", check=False), "")
        # fix it, add it, commit
        self.write("f.txt", "l1\nBOTH\nl3\nl4\nl5\n")
        self.rg("add", "f.txt")
        self.rg("commit", "-m", "resolved", env=T3)
        self.assertEqual(len(self.rg("cat-file", "-p", "HEAD").split("parent ")) - 1, 2)
        self.assertFalse(os.path.exists(self.p(".regit/MERGE_HEAD")))
        self.git("fsck")

    def test_abort(self):
        self.fork()
        self.on_main("f.txt", "l1\nMAIN\nl3\nl4\nl5\n")
        self.on_topic("f.txt", "l1\nTOPIC\nl3\nl4\nl5\n", T3)
        self.rg("merge", "topic", check=False, env=T3)
        self.rg("merge", "--abort")
        self.assertEqual(self.read("f.txt"), b"l1\nMAIN\nl3\nl4\nl5\n")
        self.assertEqual(self.rg("status", "-s"), "")

    def test_merge_base_is_found_in_a_longer_history(self):
        self.fork()
        self.on_main("a", "1\n")
        self.on_main("b", "2\n", T3)
        self.on_topic("c", "3\n")
        from regit import repo, workflow
        r = repo.open_repo(self.dir)
        base = workflow.merge_base(r, self.rg("rev-parse", "main"), self.rg("rev-parse", "topic"))
        self.assertEqual(base, self.rg("rev-parse", "main~2"))

    def test_diff3_style_shows_the_base_like_real_git(self):
        self.fork()
        self.on_main("f.txt", "l1\nMAIN\nl3\nl4\nl5\n")
        self.on_topic("f.txt", "l1\nTOPIC\nl3\nl4\nl5\n", T3)
        other = self.dir + "-git"
        self.clone_dir(other)
        self.addCleanup(shutil.rmtree, other, True)
        self.rg("config", "merge.conflictStyle", "diff3")
        self.rg("merge", "topic", check=False, env=T3)
        import subprocess
        subprocess.run(["git", "--git-dir=" + other + "/.regit", "--work-tree=" + other, "-c", "merge.conflictStyle=diff3",
                        "merge", "topic"], cwd=other, env=dict(helpers.ENV, **T3), capture_output=True)
        with open(other + "/f.txt", "rb") as f:
            theirs = f.read()
        self.assertIn(b"||||||| ", theirs)
        self.assertEqual(self.read("f.txt"), theirs)
