import os
from .helpers import Sandbox

LATER = {"GIT_AUTHOR_DATE": "2026-12-03T21:00:00+05:30", "GIT_COMMITTER_DATE": "2026-12-03T21:00:00+05:30"}


class Everyday(Sandbox):
    def start(self):
        self.write(".regit/info/exclude", ".regit\n")
        self.write("a.txt", "one\ntwo\nthree\n")
        self.write("src/b.py", "print(1)\n")
        self.rg("init")
        self.rg("add", ".")
        self.rg("commit", "-m", "first")

    def test_commit_matches_real_git_hash(self):
        self.start()
        head = self.rg("rev-parse", "HEAD")
        # the same commit made by real git from the same index gives the same hash
        tree = self.git("write-tree")
        self.assertEqual(head, self.git("commit-tree", tree, "-m", "first"))
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        self.git("fsck")

    def test_second_commit_and_log(self):
        self.start()
        self.write("a.txt", "one\nTWO\nthree\n")
        self.rg("add", "a.txt")
        self.rg("commit", "-m", "second\n\nmore words", env=LATER)
        self.assertEqual(self.rg("log"), self.git("log"))
        self.assertEqual(self.rg("log", "--oneline"), self.git("log", "--oneline"))
        self.assertEqual(self.rg("log", "-n", "1", "--oneline").count("\n"), 0)

    def test_nothing_to_commit(self):
        self.start()
        r = self.rg("commit", "-m", "again", check=False)
        self.assertEqual(r, "")  # error goes to stderr

    def test_status_short_matches_git(self):
        self.start()
        self.assertEqual(self.rg("status", "-s"), "")
        self.write("a.txt", "one\nchanged\nthree\n")      # modified not staged
        self.write("new.txt", "x\n")
        self.rg("add", "new.txt")                          # staged new file
        self.write("src/c.py", "c\n")                      # untracked inside a tracked folder
        self.write("docs/readme", "d\n")                   # untracked folder
        os.remove(self.p("src/b.py"))                      # deleted not staged
        ours = self.rg("status", "-s")
        self.assertEqual(ours, self.git("status", "--porcelain"))
        self.assertIn("?? docs/", ours)

    def test_staged_modification_and_delete(self):
        self.start()
        self.write("a.txt", "z\n")
        self.rg("add", "a.txt")
        os.remove(self.p("src/b.py"))
        self.rg("add", "src")
        self.assertEqual(self.rg("status", "-s"), self.git("status", "--porcelain"))
        self.assertEqual(self.rg("status", "-s"), "M  a.txt\nD  src/b.py")

    def test_diff_matches_git(self):
        self.start()
        self.write("a.txt", "zero\none\nTWO\nthree\nfour\n")
        self.write("src/b.py", "print(1)\nprint(2)\n")
        self.assertEqual(self.rg("diff"), self.git("diff"))
        self.rg("add", ".")
        self.assertEqual(self.rg("diff"), "")
        self.assertEqual(self.rg("diff", "--cached"), self.git("diff", "--cached"))

    def test_diff_new_deleted_and_far_apart_changes(self):
        self.start()
        lines = "".join("line %d\n" % i for i in range(1, 41))
        self.write("long.txt", lines)
        self.rg("add", ".")
        self.rg("commit", "-m", "long", env=LATER)
        edited = lines.replace("line 3\n", "line three\n").replace("line 35\n", "line thirty five\n")
        self.write("long.txt", edited)
        self.write("fresh.txt", "new\n")
        self.rg("add", "fresh.txt")
        os.remove(self.p("a.txt"))
        self.assertEqual(self.rg("diff"), self.git("diff"))
        self.assertEqual(self.rg("diff", "--cached"), self.git("diff", "--cached"))
        self.assertIn("@@", self.rg("diff"))

    def test_diff_between_commits_and_show(self):
        self.start()
        first = self.rg("rev-parse", "HEAD")
        self.write("a.txt", "one\ntwo\nthree\nfour\n")
        self.rg("add", "a.txt")
        self.rg("commit", "-m", "second", env=LATER)
        second = self.rg("rev-parse", "HEAD")
        self.assertEqual(self.rg("diff", first, second), self.git("diff", first, second))
        self.assertEqual(self.rg("show"), self.git("show"))

    def test_no_newline_at_end(self):
        self.start()
        self.write("a.txt", "one\ntwo\nthree")
        self.assertEqual(self.rg("diff"), self.git("diff"))
