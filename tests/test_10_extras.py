import os
import subprocess
from . import helpers
from .helpers import Sandbox

T2 = {"GIT_AUTHOR_DATE": "2026-12-05T21:00:00+05:30", "GIT_COMMITTER_DATE": "2026-12-05T21:00:00+05:30"}
T3 = {"GIT_AUTHOR_DATE": "2026-12-05T22:00:00+05:30", "GIT_COMMITTER_DATE": "2026-12-05T22:00:00+05:30"}


class ConflictViews(Sandbox):
    def conflict(self):
        self.write(".regit/info/exclude", ".regit\n")
        self.write("f.txt", "a\nb\nc\n")
        self.rg("init")
        self.rg("add", ".")
        self.rg("commit", "-m", "base")
        self.rg("branch", "topic")
        self.write("f.txt", "a\nMAIN\nc\n")
        self.rg("add", ".")
        self.rg("commit", "-m", "main", env=T2)
        self.rg("checkout", "topic")
        self.write("f.txt", "a\nTOPIC\nc\n")
        self.rg("add", ".")
        self.rg("commit", "-m", "topic", env=T2)
        self.rg("checkout", "main")
        self.rg("merge", "topic", check=False, env=T3)

    def test_stages_like_real_git(self):
        self.conflict()
        self.assertEqual(self.rg("ls-files", "-u"), self.git("ls-files", "-u"))
        for n, text in ((1, "a\nb\nc"), (2, "a\nMAIN\nc"), (3, "a\nTOPIC\nc")):
            self.assertEqual(self.rg("cat-file", "-p", ":%d:f.txt" % n), text)
            self.assertEqual(self.git("show", ":%d:f.txt" % n), text)

    def test_first_parent_and_merges_like_real_git(self):
        self.conflict()
        self.write("f.txt", "a\nBOTH\nc\n")
        self.rg("add", "f.txt")
        self.rg("commit", "-m", "resolved", env=T3)
        self.assertEqual(self.rg("log", "--first-parent", "--oneline"), self.git("log", "--first-parent", "--oneline"))
        self.assertEqual(self.rg("log", "--merges", "--oneline"), self.git("log", "--merges", "--oneline"))
        self.assertEqual(self.rg("log", "--oneline").count("\n"), 3)
        self.assertEqual(self.rg("log", "--first-parent", "--oneline").count("\n"), 2)


class Bundles(Sandbox):
    def make(self):
        self.write(".regit/info/exclude", ".regit\n")
        self.write("a.txt", "one\n" * 40)
        self.rg("init")
        self.rg("add", ".")
        self.rg("commit", "-m", "first")
        self.write("a.txt", "one\n" * 40 + "two\n")
        self.rg("add", ".")
        self.rg("commit", "-m", "second", env=T2)

    def test_real_git_accepts_our_bundle_and_clones_it(self):
        self.make()
        self.rg("bundle", "create", self.p("x.bundle"), "main")
        self.git("bundle", "verify", self.p("x.bundle"))
        out = self.dir + "-realclone"
        self.addCleanup(__import__("shutil").rmtree, out, True)
        subprocess.run(["git", "clone", "-q", self.p("x.bundle"), out], check=True, env=helpers.ENV, capture_output=True)
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=out, env=helpers.ENV, capture_output=True).stdout.decode().strip()
        self.assertEqual(head, self.rg("rev-parse", "HEAD"))

    def test_we_clone_a_bundle_made_by_real_git(self):
        self.write("r.txt", "real\n" * 100)
        self.realgit("init", "-q", "-b", "main")
        self.realgit("add", ".")
        self.realgit("commit", "-q", "-m", "one")
        self.write("r.txt", "real\n" * 100 + "more\n")
        self.realgit("commit", "-q", "-a", "-m", "two", env=T2)
        self.realgit("bundle", "create", self.p("y.bundle"), "main", "HEAD")
        out = self.dir + "-ourclone"
        self.addCleanup(__import__("shutil").rmtree, out, True)
        self.rg("clone", self.p("y.bundle"), out)
        self.assertEqual(self.rg("rev-parse", "HEAD", cwd=out), self.realgit("rev-parse", "HEAD"))
        self.assertEqual(open(out + "/r.txt").read(), "real\n" * 100 + "more\n")

    def test_offline_update_by_bundle(self):
        self.make()
        self.rg("bundle", "create", self.p("one.bundle"), "main")
        other = self.dir + "-offline"
        self.addCleanup(__import__("shutil").rmtree, other, True)
        self.rg("clone", self.p("one.bundle"), other)
        self.write("a.txt", "three\n")
        self.rg("add", ".")
        self.rg("commit", "-m", "third", env=T3)
        self.rg("bundle", "create", self.p("one.bundle"), "main")    # carry the new file over on a stick
        self.rg("fetch", cwd=other)
        self.assertEqual(self.rg("rev-parse", "origin/main", cwd=other), self.rg("rev-parse", "HEAD"))
        self.rg("pull", cwd=other)
        self.assertEqual(open(other + "/a.txt").read(), "three\n")
