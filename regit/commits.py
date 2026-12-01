"""a commit points to one tree and to its parents

    tree <hash>
    parent <hash>          zero for the first commit and two for a merge
    author Name <mail> <unix time> <timezone>
    committer Name <mail> <unix time> <timezone>

    the message
"""
import datetime
import os
import re
import time

from . import config, objects
from .repo import RegitError


def parse_date(text):
    """accepts  '1764085800 +0530'  or an iso date like 2026-11-26T21:30:00+05:30"""
    if re.match(r"^\d+ [+-]\d{4}$", text):
        return text
    dt = datetime.datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.astimezone()
    off = dt.utcoffset()
    minutes = int(off.total_seconds() // 60)
    sign = "+" if minutes >= 0 else "-"
    minutes = abs(minutes)
    return "%d %s%02d%02d" % (int(dt.timestamp()), sign, minutes // 60, minutes % 60)


def now():
    off = -time.timezone if not time.localtime().tm_isdst else -time.altzone
    sign = "+" if off >= 0 else "-"
    off = abs(off) // 60
    return "%d %s%02d%02d" % (int(time.time()), sign, off // 60, off % 60)


def ident(repo, who):
    """who is AUTHOR or COMMITTER. env first then config"""
    name = os.environ.get("GIT_%s_NAME" % who) or config.get(repo, "user.name")
    mail = os.environ.get("GIT_%s_EMAIL" % who) or config.get(repo, "user.email")
    if not name or not mail:
        raise RegitError("who are you. run  regit config user.name  and  user.email")
    date = os.environ.get("GIT_%s_DATE" % who)
    return "%s <%s> %s" % (name, mail, parse_date(date) if date else now())


def format_commit(tree, parents, author, committer, message):
    lines = ["tree " + tree]
    lines += ["parent " + p for p in parents]
    lines += ["author " + author, "committer " + committer, "", message]
    if not message.endswith("\n"):
        lines[-1] += "\n"
    return "\n".join(lines).encode()


def parse_commit(data):
    head, _, message = data.decode(errors="replace").partition("\n\n")
    info = {"parents": [], "message": message}
    for line in head.split("\n"):
        key, _, value = line.partition(" ")
        if key == "parent":
            info["parents"].append(value)
        else:
            info[key] = value
    return info


def read_commit(repo, sha):
    kind, data = objects.read_object(repo, sha)
    if kind != "commit":
        raise RegitError("%s is a %s and not a commit" % (sha, kind))
    return parse_commit(data)


def commit_tree(repo, tree, parents, message):
    data = format_commit(tree, parents, ident(repo, "AUTHOR"), ident(repo, "COMMITTER"), message)
    return objects.write_object(repo, "commit", data)


def commit_time(info):
    return int(info["committer"].rsplit(" ", 2)[1])
