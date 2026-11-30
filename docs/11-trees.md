# step 2 trees

code is in regit/trees.py
tests are in tests/test_02_trees.py

## what we wanted to know

a blob has no name
so where do file names and folders live

## what we found

in a tree object
a tree is a folder
it is a list and each line has a mode a name and a hash
the hash points to a blob for a file or to another tree for a sub folder

source is the pro git chapter on git objects

## the exact format

each entry is stored as

```
<mode in octal> <name>\0<20 raw bytes of the hash>
```

the hash is raw bytes here and not 40 letters
so the tree is not readable as text
that is why cat-file needs a pretty print

modes git uses

| mode | meaning |
|---|---|
| 100644 | normal file |
| 100755 | executable file |
| 120000 | symlink |
| 40000 | folder |

the folder mode has no leading zero inside the object
ls-tree prints it with one as 040000 but the stored bytes are 40000

## the sort rule

entries are sorted by name
but a folder is sorted as if its name had a slash at the end

so these three sit in this order

```
main.py
util.py
util
```

because the dot comes before the slash
we got this wrong at first in our head
our test has a file util.py and a folder util side by side to catch it
if the order is wrong the tree hash is different from git and nobody can read the repo

## what this gives us

- change one file deep inside and only the trees on the way up change
  every other folder keeps the same hash so it is shared
- two folders with the same content have the same hash
  so comparing two whole projects is comparing two hashes
- a tree is a full snapshot
  it is not a diff

this is a big idea
git stores snapshots and not changes
the small size comes from sharing unchanged objects

```mermaid
graph TD
  R[root tree] --> A[README blob]
  R --> S[src tree]
  S --> M[main.py blob]
  S --> U[util tree]
  U --> UA[a.py blob]
```

## what we built

- format_tree and parse_tree
- write_tree_from_dir walks a real folder and stores everything
  empty folders are skipped because a tree with no entries is not stored
- flatten turns a tree into a plain list of paths which we need later for diff and merge
- commands write-tree-dir and ls-tree

write-tree-dir is a temporary command
the real write-tree will read the index and that comes in step 5

## how we checked

the tree hash from our code matches git write-tree for the same folder
this has executable files nested folders and the util.py trick
real git reads our trees with ls-tree
one test note
real git does not know .regit is special so we tell it to skip that folder

## what surprised us

a folder with no files does not exist for git
that is why people put a .keep file in empty folders
