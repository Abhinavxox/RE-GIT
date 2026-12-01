"""a tiny reader and writer for the git config format

    [core]
        bare = false
    [remote "origin"]
        url = ../other
"""
import os
import re

SECTION = re.compile(r'^\[\s*([^\s"\]]+)(?:\s+"([^"]*)")?\s*\]$')


def parse(path):
    """returns a list of (section, key, value). section is like core or remote.origin"""
    items = []
    if not os.path.exists(path):
        return items
    section = None
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line[0] in "#;":
                continue
            m = SECTION.match(line)
            if m:
                section = m.group(1).lower() + ("." + m.group(2) if m.group(2) is not None else "")
            elif "=" in line and section:
                k, _, v = line.partition("=")
                items.append((section, k.strip().lower(), v.strip()))
    return items


def split_key(dotted):
    parts = dotted.split(".")
    if len(parts) < 2:
        raise ValueError("key needs a section like user.name")
    return ".".join(parts[:-1]), parts[-1].lower()


def get(repo, dotted, default=None):
    section, key = split_key(dotted)
    section = section.split(".", 1)
    section = section[0].lower() + ("." + section[1] if len(section) > 1 else "")
    value = default
    files = [os.path.expanduser("~/.gitconfig"), repo.path("config")] if repo else [os.path.expanduser("~/.gitconfig")]
    for path in files:  # later files win
        for s, k, v in parse(path):
            if s == section and k == key:
                value = v
    return value


def get_all(repo, section_prefix):
    """every key in sections that start with section_prefix, for example remote"""
    found = []
    for s, k, v in parse(repo.path("config")):
        if s == section_prefix or s.startswith(section_prefix + "."):
            found.append((s, k, v))
    return found


def set_value(repo, dotted, value):
    section, key = split_key(dotted)
    sec = section.split(".", 1)
    header = "[%s]" % sec[0] if len(sec) == 1 else '[%s "%s"]' % (sec[0], sec[1])
    path = repo.path("config")
    lines = open(path).read().splitlines() if os.path.exists(path) else []
    out, in_sec, done = [], False, False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("["):
            if in_sec and not done:
                out.append("\t%s = %s" % (key, value))
                done = True
            in_sec = stripped == header
        elif in_sec and "=" in stripped and stripped.split("=")[0].strip().lower() == key:
            line = "\t%s = %s" % (key, value)
            done = True
        out.append(line)
    if not done:
        if not in_sec:
            out.append(header)
        out.append("\t%s = %s" % (key, value))
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")
