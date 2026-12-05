"""walking and printing the commit graph"""
import datetime
import heapq

from . import commits

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def walk(repo, starts, first_parent=False):
    """every commit reachable from starts. newest first like git log"""
    seen, heap, order = set(), [], 0
    infos = {}

    def push(sha):
        nonlocal order
        if sha in seen:
            return
        seen.add(sha)
        infos[sha] = commits.read_commit(repo, sha)
        heapq.heappush(heap, (-commits.commit_time(infos[sha]), order, sha))
        order += 1

    for s in starts:
        push(s)
    while heap:
        _, _, sha = heapq.heappop(heap)
        yield sha, infos[sha]
        for p in (infos[sha]["parents"][:1] if first_parent else infos[sha]["parents"]):
            push(p)


def ancestors(repo, sha):
    return {s for s, _ in walk(repo, [sha])}


def format_date(ident):
    """ident is 'Name <mail> 1795100000 +0530'. prints like  Thu Nov 26 21:30:00 2026 +0530"""
    _, ts, tz = ident.rsplit(" ", 2)
    sign = 1 if tz[0] == "+" else -1
    offset = datetime.timedelta(hours=int(tz[1:3]), minutes=int(tz[3:5])) * sign
    dt = datetime.datetime.fromtimestamp(int(ts), datetime.timezone(offset))
    return "%s %s %d %s %d %s" % (DAYS[dt.weekday()], MONTHS[dt.month - 1], dt.day,
                                  dt.strftime("%H:%M:%S"), dt.year, tz)


def format_log_entry(sha, info):
    author = info["author"].rsplit(" ", 2)[0]
    text = "commit %s\n" % sha
    if len(info["parents"]) > 1:
        text += "Merge: %s\n" % " ".join(p[:7] for p in info["parents"])
    text += "Author: %s\nDate:   %s\n\n" % (author, format_date(info["author"]))
    for line in info["message"].rstrip("\n").split("\n"):
        text += "    %s\n" % line
    return text


def mermaid(repo, tips, labels):
    """the commit graph as mermaid text. labels is  sha -> list of ref names"""
    lines = ["graph RL"]
    for sha, info in walk(repo, tips):
        title = info["message"].split("\n")[0].replace('"', "'")
        lines.append('  n%s["%s %s"]' % (sha[:7], sha[:7], title))
        for p in info["parents"]:
            lines.append("  n%s --> n%s" % (sha[:7], p[:7]))
    for sha, names in labels.items():
        for name in names:
            lines.append('  %s(["%s"]) -.-> n%s' % (name.replace("/", "_").replace("-", "_"), name, sha[:7]))
    return "\n".join(lines) + "\n"
