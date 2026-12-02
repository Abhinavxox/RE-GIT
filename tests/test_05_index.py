import os
import struct
from .helpers import Sandbox


class Index(Sandbox):
    def project(self):
        self.write("README", "hi\n")
        self.write("run.sh", "#!/bin/sh\n", mode=0o755)
        self.write("src/main.py", "print(1)\n")
        self.write("src/util/a.py", "a\n")
        self.rg("init")

    def test_real_git_reads_our_index(self):
        self.project()
        self.rg("add", ".")
        ours = self.git("ls-files", "--stage")
        self.assertIn("100755", ours)
        self.assertEqual(ours, self.rg("ls-files", "-s"))
        self.write(".regit/info/exclude", ".regit\n")
        # real git thinks every file is new and staged, so our index is understood
        self.assertEqual(self.git("status", "--porcelain"), "A  README\nA  run.sh\nA  src/main.py\nA  src/util/a.py")

    def test_we_read_an_index_written_by_real_git(self):
        self.project()
        self.git("add", "-A")
        self.assertEqual(self.rg("ls-files", "-s"), self.git("ls-files", "--stage"))

    def test_write_tree_matches_git(self):
        self.project()
        self.rg("add", ".")
        self.assertEqual(self.rg("write-tree"), self.git("write-tree"))

    def test_index_file_layout(self):
        self.project()
        self.rg("add", "README")
        data = self.read(".regit/index")
        self.assertEqual(data[:4], b"DIRC")
        self.assertEqual(struct.unpack(">II", data[4:12]), (2, 1))
        # one entry: 62 fixed bytes + 6 byte name + 4 nul padding = 72 bytes and then 20 byte checksum
        self.assertEqual(len(data), 12 + 72 + 20)

    def test_all_files_are_added_with_folders_walked(self):
        self.project()
        self.rg("add", ".")
        self.assertEqual(self.rg("ls-files").splitlines(), ["README", "run.sh", "src/main.py", "src/util/a.py"])

    def test_add_picks_up_changes_and_deletes(self):
        self.project()
        self.rg("add", ".")
        before = self.rg("ls-files", "-s")
        self.write("README", "changed\n")
        self.rg("add", "README")
        self.assertNotEqual(before, self.rg("ls-files", "-s"))
        os.remove(self.p("src/main.py"))
        self.rg("add", "src")
        self.assertNotIn("src/main.py", self.rg("ls-files"))
        self.assertEqual(self.rg("ls-files"), self.git("ls-files"))

    def test_long_and_odd_names_padding(self):
        for n in range(1, 12):  # every padding length from 1 to 8 gets used
            self.write("f" * n, "x\n")
        self.rg("init")
        self.rg("add", ".")
        self.assertEqual(self.rg("ls-files", "-s"), self.git("ls-files", "--stage"))
        self.git("fsck")
