from .helpers import Sandbox


class Commits(Sandbox):
    def setup_repo(self):
        self.write("a.txt", "one\n")
        self.rg("init")
        return self.rg("write-tree-dir")

    def test_commit_hash_matches_git(self):
        tree = self.setup_repo()
        ours = self.rg("commit-tree", tree, "-m", "first")
        theirs = self.git("commit-tree", tree, "-m", "first")
        self.assertEqual(ours, theirs)  # same tree same author same date same message

    def test_parents_and_dag(self):
        tree = self.setup_repo()
        c1 = self.rg("commit-tree", tree, "-m", "first")
        c2 = self.rg("commit-tree", tree, "-p", c1, "-m", "second", env={"GIT_COMMITTER_DATE": "2026-11-30T21:00:00+05:30", "GIT_AUTHOR_DATE": "2026-11-30T21:00:00+05:30"})
        text = self.rg("cat-file", "-p", c2)
        self.assertIn("tree " + tree, text)
        self.assertIn("parent " + c1, text)
        self.assertEqual(self.git("cat-file", "-p", c2), text)

    def test_merge_commit_has_two_parents(self):
        tree = self.setup_repo()
        a = self.rg("commit-tree", tree, "-m", "a")
        b = self.rg("commit-tree", tree, "-m", "b")
        m = self.rg("commit-tree", tree, "-p", a, "-p", b, "-m", "merge")
        self.assertEqual(self.rg("cat-file", "-p", m).count("\nparent "), 2)
        self.assertEqual(m, self.git("commit-tree", tree, "-p", a, "-p", b, "-m", "merge"))

    def test_date_is_parsed_with_timezone(self):
        tree = self.setup_repo()
        c = self.rg("commit-tree", tree, "-m", "x", env={"GIT_AUTHOR_DATE": "2026-11-26T21:30:00+05:30", "GIT_COMMITTER_DATE": "2026-11-26T21:30:00+05:30"})
        self.assertIn(" +0530", self.rg("cat-file", "-p", c))
        self.assertEqual(self.git("log", "-1", "--format=%ad", "--date=iso", c), "2026-11-26 21:30:00 +0530")

    def test_config_roundtrip(self):
        self.rg("init")
        self.rg("config", "user.name", "abc")
        self.rg("config", "remote.origin.url", "../x")
        self.assertEqual(self.rg("config", "user.name"), "abc")
        self.assertEqual(self.rg("config", "remote.origin.url"), "../x")
        self.assertEqual(self.git("config", "remote.origin.url"), "../x")
