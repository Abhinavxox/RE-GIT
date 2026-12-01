from .helpers import Sandbox


class Refs(Sandbox):
    def history(self):
        self.write("a.txt", "one\n")
        self.rg("init")
        tree = self.rg("write-tree-dir")
        c1 = self.rg("commit-tree", tree, "-m", "1")
        c2 = self.rg("commit-tree", tree, "-p", c1, "-m", "2")
        c3 = self.rg("commit-tree", tree, "-p", c2, "-m", "3")
        return c1, c2, c3

    def test_branch_is_a_file_with_a_hash(self):
        c1, c2, c3 = self.history()
        self.rg("update-ref", "refs/heads/main", c3)
        self.assertEqual(self.read(".regit/refs/heads/main").decode().strip(), c3)
        self.assertEqual(self.read(".regit/HEAD").decode().strip(), "ref: refs/heads/main")
        self.assertEqual(self.rg("rev-parse", "HEAD"), c3)
        self.assertEqual(self.git("rev-parse", "HEAD"), c3)

    def test_rev_parse_back_steps(self):
        c1, c2, c3 = self.history()
        self.rg("update-ref", "HEAD", c3)
        self.assertEqual(self.rg("rev-parse", "HEAD~1"), c2)
        self.assertEqual(self.rg("rev-parse", "HEAD~2"), c1)
        self.assertEqual(self.rg("rev-parse", "HEAD^"), c2)
        self.assertEqual(self.rg("rev-parse", "main~2"), c1)
        self.assertEqual(self.rg("rev-parse", c3[:8]), c3)

    def test_new_branch_is_just_a_new_pointer(self):
        c1, c2, c3 = self.history()
        self.rg("update-ref", "HEAD", c3)
        self.rg("branch", "topic", "HEAD~1")
        self.assertEqual(self.rg("rev-parse", "topic"), c2)
        self.assertEqual(self.rg("branch"), "* main\n  topic")
        self.assertEqual(self.git("branch", "--list"), "* main\n  topic")

    def test_delete_branch(self):
        c1, c2, c3 = self.history()
        self.rg("update-ref", "HEAD", c3)
        self.rg("branch", "topic")
        self.rg("branch", "-d", "topic")
        self.assertNotIn("topic", self.rg("branch"))

    def test_symbolic_ref_moves_head(self):
        c1, c2, c3 = self.history()
        self.rg("update-ref", "HEAD", c3)
        self.rg("symbolic-ref", "HEAD", "refs/heads/other")
        self.assertEqual(self.rg("symbolic-ref", "HEAD"), "refs/heads/other")
        self.assertEqual(self.git("symbolic-ref", "HEAD"), "refs/heads/other")
