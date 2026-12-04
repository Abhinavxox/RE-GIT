import os
import subprocess
from . import helpers
from .helpers import Sandbox

T = {"GIT_AUTHOR_DATE": "2026-12-04T16:00:00+05:30", "GIT_COMMITTER_DATE": "2026-12-04T16:00:00+05:30"}
T2 = {"GIT_AUTHOR_DATE": "2026-12-04T17:00:00+05:30", "GIT_COMMITTER_DATE": "2026-12-04T17:00:00+05:30"}
T3 = {"GIT_AUTHOR_DATE": "2026-12-04T18:00:00+05:30", "GIT_COMMITTER_DATE": "2026-12-04T18:00:00+05:30"}


class Packs(Sandbox):
    def test_our_pack_is_accepted_by_real_git(self):
        self.write("a.txt", "hello\n" * 50)
        self.write("b/c.txt", "c\n")
        self.rg("init")
        self.rg("add", ".")
        self.rg("commit", "-m", "x")
        shas = self.git("rev-list", "--objects", "--all").split("\n")
        shas = "\n".join(l.split()[0] for l in shas)
        pack = subprocess.run(["python3", "-m", "regit", "pack-objects"], input=shas.encode(), cwd=self.dir,
                              env=helpers.ENV, capture_output=True).stdout
        self.assertEqual(pack[:4], b"PACK")
        with open(self.p("x.pack"), "wb") as f:
            f.write(pack)
        # index-pack checks every object and the checksum. it fails loudly if anything is off
        subprocess.run(["git", "index-pack", self.p("x.pack")], check=True, capture_output=True, env=helpers.ENV)
        self.assertTrue(os.path.exists(self.p("x.idx")))

    def test_we_read_a_pack_with_deltas_made_by_real_git(self):
        lines = "".join("this is line number %d of a longish file\n" % i for i in range(300))
        self.write("big.txt", lines)
        self.realgit("init", "-q", "-b", "main")
        self.realgit("add", ".")
        self.realgit("commit", "-q", "-m", "one")
        self.write("big.txt", lines.replace("number 150 ", "number ONE-FIFTY "))
        self.realgit("commit", "-q", "-a", "-m", "two")
        pack = subprocess.run(["git", "pack-objects", "--stdout", "--revs", "--depth=50"], input=b"HEAD\n", cwd=self.dir,
                              env=helpers.ENV, capture_output=True).stdout
        # prove the pack really has a delta in it. verify-pack needs an idx so we make one
        with open(self.p("d.pack"), "wb") as f:
            f.write(pack)
        subprocess.run(["git", "index-pack", self.p("d.pack")], check=True, capture_output=True, env=helpers.ENV)
        verbose = subprocess.run(["git", "verify-pack", "-v", self.p("d.idx")], capture_output=True, env=helpers.ENV).stdout.decode()
        self.assertRegex(verbose, r"chain length = 1")
        self.rg("init", "elsewhere")
        env = os.path.join(self.dir, "elsewhere")
        out = subprocess.run(["python3", "-m", "regit", "unpack-objects"], input=pack, cwd=env,
                             env=helpers.ENV, capture_output=True)
        self.assertEqual(out.returncode, 0, out.stderr.decode())
        want = {line.split()[0] for line in self.realgit("rev-list", "--objects", "HEAD").splitlines()}
        found = {d + n for d in os.listdir(env + "/.regit/objects") if len(d) == 2 for n in os.listdir(env + "/.regit/objects/" + d)}
        self.assertEqual(found, want)


class Sharing(Sandbox):
    def alice(self):
        self.write(".regit/info/exclude", ".regit\n")
        self.write("a.txt", "one\ntwo\nthree\n")
        self.rg("init")
        self.rg("add", ".")
        self.rg("commit", "-m", "first", env=T)

    def test_clone_makes_a_full_copy(self):
        self.alice()
        self.rg("clone", self.dir, self.dir + "-bob")
        self.addCleanup(__import__("shutil").rmtree, self.dir + "-bob", True)
        bob = self.dir + "-bob"
        self.assertEqual(self.rg("rev-parse", "HEAD", cwd=bob), self.rg("rev-parse", "HEAD"))
        self.assertEqual(open(bob + "/a.txt").read(), "one\ntwo\nthree\n")
        self.assertEqual(self.rg("rev-parse", "origin/main", cwd=bob), self.rg("rev-parse", "HEAD"))
        self.assertEqual(self.rg("remote", cwd=bob), "origin\t" + os.path.abspath(self.dir))
        self.assertEqual(self.rg("status", "-s", cwd=bob), "")
        self.git("fsck", cwd=bob)

    def test_two_people_and_a_shared_bare_repo(self):
        import shutil
        hub = self.dir + "-hub.git"
        alice, bob = self.dir + "-a", self.dir + "-b"
        for d in (hub, alice, bob):
            self.addCleanup(shutil.rmtree, d, True)
        self.rg("init", "--bare", hub)
        os.makedirs(alice)
        self.rg("init", cwd=alice)
        self.rg("remote", "add", "origin", hub, cwd=alice)
        with open(alice + "/a.txt", "w") as f:
            f.write("l1\nl2\nl3\nl4\n")
        self.rg("add", ".", cwd=alice)
        self.rg("commit", "-m", "alice first", env=T, cwd=alice)
        self.assertIn("pushed", self.rg("push", "origin", "main", cwd=alice))
        # the shared repo is a normal repo. real git can read it
        self.assertEqual(self.realgit("--git-dir=" + hub, "log", "--format=%s", "main"), "alice first")
        self.rg("clone", hub, bob)
        # both change the same file in different places and alice pushes first
        with open(alice + "/a.txt", "w") as f:
            f.write("ALICE\nl2\nl3\nl4\n")
        self.rg("add", ".", cwd=alice)
        self.rg("commit", "-m", "alice two", env=T2, cwd=alice)
        self.rg("push", cwd=alice)
        with open(bob + "/a.txt", "w") as f:
            f.write("l1\nl2\nl3\nBOB\n")
        self.rg("add", ".", cwd=bob)
        self.rg("commit", "-m", "bob one", env=T2, cwd=bob)
        # bob is behind so the push is refused
        res = self.rg("push", cwd=bob, check=False)
        self.assertEqual(res, "")
        self.assertEqual(self.realgit("--git-dir=" + hub, "log", "--format=%s", "main").split("\n")[0], "alice two")
        # bob pulls. a real merge happens because both moved
        self.rg("pull", env=T3, cwd=bob)
        self.assertEqual(open(bob + "/a.txt").read(), "ALICE\nl2\nl3\nBOB\n")
        self.assertIn("pushed", self.rg("push", cwd=bob))
        self.assertEqual(self.realgit("--git-dir=" + hub, "rev-parse", "main"), self.rg("rev-parse", "HEAD", cwd=bob))
        # alice gets it with a fast forward
        self.rg("pull", cwd=alice)
        self.assertEqual(self.rg("rev-parse", "HEAD", cwd=alice), self.rg("rev-parse", "HEAD", cwd=bob))
        self.assertEqual(self.rg("log", "--oneline", cwd=alice).count("\n"), 3)
        for d in (alice, bob):
            self.git("fsck", cwd=d)
        self.realgit("--git-dir=" + hub, "fsck")

    def test_push_into_a_real_git_bare_repo_and_clone_from_real_git(self):
        import shutil
        hub = self.dir + "-realhub.git"
        real = self.dir + "-real"
        self.addCleanup(shutil.rmtree, hub, True)
        self.addCleanup(shutil.rmtree, real, True)
        self.realgit("init", "-q", "--bare", "-b", "main", hub)
        self.alice()
        self.rg("remote", "add", "origin", hub)
        self.assertIn("pushed", self.rg("push", "origin", "main"))
        self.assertEqual(self.realgit("--git-dir=" + hub, "rev-parse", "main"), self.rg("rev-parse", "HEAD"))
        # and the other way. a normal repo made by real git whose objects are loose
        os.makedirs(real)
        self.realgit("init", "-q", "-b", "main", cwd=real)
        with open(real + "/r.txt", "w") as f:
            f.write("real\n")
        self.realgit("add", ".", cwd=real)
        self.realgit("commit", "-q", "-m", "from real git", cwd=real, env=T)
        out = self.dir + "-copy"
        self.addCleanup(shutil.rmtree, out, True)
        self.rg("clone", real, out)
        self.assertEqual(open(out + "/r.txt").read(), "real\n")
        self.assertEqual(self.rg("rev-parse", "HEAD", cwd=out), self.realgit("rev-parse", "HEAD", cwd=real))
