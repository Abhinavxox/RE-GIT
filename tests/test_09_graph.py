from .helpers import Sandbox

T2 = {"GIT_AUTHOR_DATE": "2026-12-05T11:00:00+05:30", "GIT_COMMITTER_DATE": "2026-12-05T11:00:00+05:30"}


class Graph(Sandbox):
    def test_graph_shows_merge_with_two_parents(self):
        self.write(".regit/info/exclude", ".regit\n")
        self.write("f", "1\n2\n3\n")
        self.rg("init")
        self.rg("add", ".")
        self.rg("commit", "-m", "base")
        self.rg("checkout", "-b", "topic")
        self.write("g", "g\n")
        self.rg("add", ".")
        self.rg("commit", "-m", "on topic", env=T2)
        self.rg("checkout", "main")
        self.write("h", "h\n")
        self.rg("add", ".")
        self.rg("commit", "-m", "on main", env=T2)
        self.rg("merge", "topic", env=T2)
        g = self.rg("graph")
        merge = self.rg("rev-parse", "HEAD")[:7]
        self.assertTrue(g.startswith("graph RL"))
        self.assertEqual(g.count("n%s -->" % merge), 2)       # two parents
        self.assertEqual(g.count(" --> "), 4)                 # topic to base, main to base, merge to both
