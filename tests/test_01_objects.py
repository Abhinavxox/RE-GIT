import os
from .helpers import Sandbox


class ObjectStore(Sandbox):
    def test_hash_matches_git(self):
        self.write("a.txt", "hello world\n")
        self.write("empty", "")
        self.write("bin", bytes(range(256)))
        self.rg("init")
        for name in ("a.txt", "empty", "bin"):
            ours = self.rg("hash-object", name)
            theirs = self.realgit("hash-object", name)
            self.assertEqual(ours, theirs, name)

    def test_known_hash(self):
        # the famous hash of the empty blob
        self.write("empty", "")
        self.assertEqual(self.rg("hash-object", "empty"), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")

    def test_write_then_real_git_reads_it(self):
        self.write("a.txt", "hello world\n")
        self.rg("init")
        sha = self.rg("hash-object", "-w", "a.txt")
        self.assertTrue(os.path.exists(self.p(".regit", "objects", sha[:2], sha[2:])))
        self.assertEqual(self.git("cat-file", "-p", sha), "hello world")
        self.assertEqual(self.git("cat-file", "-t", sha), "blob")

    def test_cat_file(self):
        self.write("a.txt", "hello world\n")
        self.rg("init")
        sha = self.rg("hash-object", "-w", "a.txt")
        self.assertEqual(self.rg("cat-file", "-p", sha), "hello world")
        self.assertEqual(self.rg("cat-file", "-t", sha), "blob")
        self.assertEqual(self.rg("cat-file", "-s", sha), "12")
        self.assertEqual(self.rg("cat-file", "-p", sha[:7]), "hello world")  # short hash

    def test_real_git_object_readable_by_us(self):
        self.write("a.txt", "from real git\n")
        self.rg("init")
        sha = self.git("hash-object", "-w", "a.txt")
        self.assertEqual(self.rg("cat-file", "-p", sha), "from real git")

    def test_same_content_same_object(self):
        self.write("a.txt", "same\n")
        self.write("b.txt", "same\n")
        self.rg("init")
        self.assertEqual(self.rg("hash-object", "-w", "a.txt"), self.rg("hash-object", "-w", "b.txt"))
