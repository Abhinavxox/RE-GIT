"""finding what changed between two versions of a file

the idea is the longest common subsequence (lcs)
lines that are in both files in the same order are the ones that did not change
everything else was deleted or added

this is the simple textbook way (a table of size n times m)
real git uses the myers algorithm which is faster and uses less memory
for small files they find the same changes
"""
import os

from . import objects, trees


def matches(a, b):
    """pairs (i, j) with a[i] == b[j] that make the longest common subsequence"""
    n, m = len(a), len(b)
    start = 0
    while start < n and start < m and a[start] == b[start]:
        start += 1
    end = 0
    while end < n - start and end < m - start and a[n - 1 - end] == b[m - 1 - end]:
        end += 1
    A, B = a[start:n - end], b[start:m - end]
    # table[i][j] is the lcs length of A[i:] and B[j:]
    table = [[0] * (len(B) + 1) for _ in range(len(A) + 1)]
    for i in range(len(A) - 1, -1, -1):
        for j in range(len(B) - 1, -1, -1):
            if A[i] == B[j]:
                table[i][j] = table[i + 1][j + 1] + 1
            else:
                table[i][j] = max(table[i + 1][j], table[i][j + 1])
    pairs = [(k, k) for k in range(start)]
    i = j = 0
    while i < len(A) and j < len(B):
        if A[i] == B[j]:
            pairs.append((i + start, j + start))
            i += 1
            j += 1
        elif table[i + 1][j] >= table[i][j + 1]:
            i += 1
        else:
            j += 1
    pairs += [(n - end + k, m - end + k) for k in range(end)]
    return pairs


def edit_script(a, b):
    """list of (sign, index in a, index in b). sign is ' ' same, '-' removed, '+' added"""
    ops = []
    i = j = 0
    for mi, mj in matches(a, b) + [(len(a), len(b))]:
        while i < mi:
            ops.append(("-", i, None))
            i += 1
        while j < mj:
            ops.append(("+", None, j))
            j += 1
        if mi < len(a):
            ops.append((" ", i, j))
            i += 1
            j += 1
    return ops


def split_lines(data):
    return data.decode("utf-8", "surrogateescape").splitlines(keepends=True)


def _range(start, length):
    return str(start) if length == 1 else "%d,%d" % (start, length)


def function_context(a, first):
    """git writes the nearest line above the hunk that looks like a title (starts with a letter _ or $)"""
    for k in range(first - 1, -1, -1):
        if a[k][:1].isalpha() or a[k][:1] in "_$":
            return " " + a[k].rstrip()[:80]
    return ""


def hunks(a, b, context=3):
    """the @@ blocks of a unified diff, as a list of text lines"""
    ops = edit_script(a, b)
    changes = [k for k, o in enumerate(ops) if o[0] != " "]
    if not changes:
        return []
    groups, first, last = [], changes[0], changes[0]
    for k in changes[1:]:
        if k - last - 1 <= 2 * context:  # close enough to share context
            last = k
        else:
            groups.append((first, last))
            first = last = k
    groups.append((first, last))
    out = []
    for first, last in groups:
        seg = ops[max(0, first - context):min(len(ops), last + context + 1)]
        old = [o for o in seg if o[0] in " -"]
        new = [o for o in seg if o[0] in " +"]
        a_start = old[0][1] + 1 if old else 0
        b_start = new[0][2] + 1 if new else 0
        out.append("@@ -%s +%s @@%s\n" % (_range(a_start, len(old)), _range(b_start, len(new)),
                                       function_context(a, old[0][1] if old else 0)))
        for sign, i, j in seg:
            line = b[j] if sign == "+" else a[i]
            out.append(sign + line)
            if not line.endswith("\n"):
                out.append("\n\\ No newline at end of file\n")
    return out


def is_binary(data):
    return b"\0" in data[:8000]


def diff_files(path, old, new, old_mode=None, new_mode=None, context=3):
    """old and new are (mode, sha, data) or None when the file does not exist on that side"""
    head = "diff --git a/%s b/%s\n" % (path, path)
    if old is None:
        head += "new file mode %06o\n" % new[0]
    elif new is None:
        head += "deleted file mode %06o\n" % old[0]
    elif old[0] != new[0]:
        head += "old mode %06o\nnew mode %06o\n" % (old[0], new[0])
    if old and new and old[1] == new[1]:
        return head
    o_sha = old[1][:7] if old else "0" * 7
    n_sha = new[1][:7] if new else "0" * 7
    head += "index %s..%s" % (o_sha, n_sha)
    if old and new and old[0] == new[0]:
        head += " %06o" % old[0]
    head += "\n"
    old_data = old[2] if old else b""
    new_data = new[2] if new else b""
    if is_binary(old_data) or is_binary(new_data):
        return head + "Binary files %s and %s differ\n" % ("a/" + path if old else "/dev/null", "b/" + path if new else "/dev/null")
    head += "--- %s\n+++ %s\n" % ("a/" + path if old else "/dev/null", "b/" + path if new else "/dev/null")
    return head + "".join(hunks(split_lines(old_data), split_lines(new_data), context))


def diff_maps(repo, old, new, worktree_data=None):
    """old and new are dicts  path -> (mode, sha). returns the full diff text

    worktree_data holds the bytes for hashes that are not stored yet (files from the work folder)
    """
    worktree_data = worktree_data or {}

    def load(entry):
        if entry is None:
            return None
        mode, sha = entry
        data = worktree_data[sha] if sha in worktree_data else objects.read_object(repo, sha)[1]
        return (mode, sha, data)

    text = ""
    for path in sorted(set(old) | set(new)):
        if old.get(path) != new.get(path):
            text += diff_files(path, load(old.get(path)), load(new.get(path)))
    return text
