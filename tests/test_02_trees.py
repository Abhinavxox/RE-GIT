from .helpers import Sandbox


class Trees(Sandbox):
    def make_project(self):
        self.write("README", "hi\n")
        self.write("run.sh", "#!/bin/sh\n", mode=0o755)
        self.write("src/main.py", "print(1)\n")
        self.write("src/util/a.py", "a\n")
        self.write("src/util.py", "same prefix as util folder\n")  # tests the sort rule
        self.write("z", "z\n")
        self.write("empty_dir_marker/.keep", "")

    def test_tree_hash_matches_git(self):
        self.make_project()
        self.rg("init")
        ours = self.rg("write-tree-dir")
        # real git: add everything to its own index then write-tree
        # (real git does not know .regit is special so we tell it to skip it)
        self.write(".regit/info/exclude", ".regit\n")
        self.git("add", "-A")
        theirs = self.git("write-tree")
        self.assertEqual(ours, theirs)

    def test_real_git_can_read_our_tree(self):
        self.make_project()
        self.rg("init")
        t = self.rg("write-tree-dir")
        listing = self.git("ls-tree", t)
        self.assertIn("100755 blob", listing)
        self.assertIn("040000 tree", listing)
        self.assertEqual(self.rg("ls-tree", t), listing)

    def test_ls_tree_recursive(self):
        self.make_project()
        self.rg("init")
        t = self.rg("write-tree-dir")
        self.assertEqual(self.rg("ls-tree", "-r", t), self.git("ls-tree", "-r", t))

    def test_folder_sorts_with_slash(self):
        # src/util.py must come before src/util/ because "." is before "/"
        self.make_project()
        self.rg("init")
        t = self.rg("write-tree-dir")
        src = [l for l in self.rg("ls-tree", t).splitlines() if l.endswith("\tsrc")][0].split()[2]
        names = [l.split("\t")[1] for l in self.rg("ls-tree", src).splitlines()]
        self.assertEqual(names, ["main.py", "util.py", "util"])

    def test_same_folder_same_tree(self):
        self.make_project()
        self.rg("init")
        self.assertEqual(self.rg("write-tree-dir"), self.rg("write-tree-dir"))
