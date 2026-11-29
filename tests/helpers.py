"""test helpers. real git is the answer key
our repo folder is .regit and its layout matches git so real git can read it
with  git --git-dir=.regit  """
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ENV = dict(os.environ)
ENV.update({
    "GIT_AUTHOR_NAME": "tester", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "tester", "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_AUTHOR_DATE": "2026-11-29T21:00:00+05:30",
    "GIT_COMMITTER_DATE": "2026-11-29T21:00:00+05:30",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
    "PYTHONPATH": ROOT, "HOME": "/nonexistent",
})


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="regit-test-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def write(self, name, text="", mode=None):
        path = self.p(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(text if isinstance(text, bytes) else text.encode())
        if mode:
            os.chmod(path, mode)
        return path

    def read(self, name):
        with open(self.p(name), "rb") as f:
            return f.read()

    def rg(self, *args, cwd=None, env=None, check=True, raw=False):
        e = dict(ENV)
        e.update(env or {})
        r = subprocess.run([sys.executable, "-m", "regit", *args], cwd=cwd or self.dir,
                           env=e, capture_output=True)
        if check and r.returncode != 0:
            raise AssertionError("regit %s failed\n%s" % (" ".join(args), r.stderr.decode()))
        return r.stdout if raw else r.stdout.decode().strip()

    def git(self, *args, cwd=None, env=None, raw=False):
        """real git pointed at our .regit folder"""
        base = cwd or self.dir
        e = dict(ENV)
        e.update(env or {})
        cmd = ["git", "--git-dir=" + os.path.join(base, ".regit"), "--work-tree=" + base, *args]
        r = subprocess.run(cmd, cwd=base, env=e, capture_output=True)
        if r.returncode != 0:
            raise AssertionError("git %s failed\n%s" % (" ".join(args), r.stderr.decode()))
        return r.stdout if raw else r.stdout.decode().strip()

    def realgit(self, *args, cwd=None, env=None):
        """plain git in its own .git folder"""
        e = dict(ENV)
        e.update(env or {})
        r = subprocess.run(["git", *args], cwd=cwd or self.dir, env=e, capture_output=True)
        if r.returncode != 0:
            raise AssertionError("git %s failed\n%s" % (" ".join(args), r.stderr.decode()))
        return r.stdout.decode().strip()
