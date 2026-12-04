"""three way merge

two people start from the same file (the base) and each change it
we keep what only one side changed and we flag what both changed differently

for text we use the lcs from diff.py
lines that stayed the same in the base and in both sides are anchor points
the pieces between two anchors are the only places where something can conflict
"""
from . import diff


def merge3(base, ours, theirs, label_ours="HEAD", label_theirs="theirs", style="merge", label_base="base"):
    """base ours theirs are lists of lines. returns (merged lines, had_conflict)"""
    ma = dict(diff.matches(base, ours))
    mb = dict(diff.matches(base, theirs))
    anchors = [i for i in sorted(ma) if i in mb] + [len(base)]
    out, conflict = [], False
    pb = po = pt = 0
    for i in anchors:
        ai = ma.get(i, len(ours)) if i < len(base) else len(ours)
        bi = mb.get(i, len(theirs)) if i < len(base) else len(theirs)
        cb, co, ct = base[pb:i], ours[po:ai], theirs[pt:bi]
        if co == ct:           # both did the same thing or nothing
            out += co
        elif co == cb:         # only they changed it
            out += ct
        elif ct == cb:         # only we changed it
            out += co
        else:                  # both changed it in different ways
            conflict = True
            out += _block(co, ct, label_ours, label_theirs, cb if style == "diff3" else None, label_base)
        if i < len(base):
            out.append(base[i])
            pb, po, pt = i + 1, ai + 1, bi + 1
    return out, conflict


def _block(ours, theirs, label_ours, label_theirs, base=None, label_base="base"):
    """with base given we also show the original text (the diff3 style)"""
    def fix(lines):
        if lines and not lines[-1].endswith("\n"):
            return lines[:-1] + [lines[-1] + "\n"]
        return lines
    middle = ["||||||| %s\n" % label_base] + fix(base) if base is not None else []
    return (["<<<<<<< %s\n" % label_ours] + fix(ours) + middle + ["=======\n"] + fix(theirs)
            + [">>>>>>> %s\n" % label_theirs])


def merge_files(base, ours, theirs, label_ours, label_theirs, style="merge", label_base="base"):
    """same but on bytes. returns (bytes, had_conflict). binary files always conflict unless trivial"""
    if ours == theirs:
        return ours, False
    if ours == base:
        return theirs, False
    if theirs == base:
        return ours, False
    if diff.is_binary(base) or diff.is_binary(ours) or diff.is_binary(theirs):
        return ours, True
    lines, conflict = merge3(diff.split_lines(base), diff.split_lines(ours), diff.split_lines(theirs),
                             label_ours, label_theirs, style, label_base)
    return "".join(lines).encode("utf-8", "surrogateescape"), conflict
