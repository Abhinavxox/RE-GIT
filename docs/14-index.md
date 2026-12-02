# step 5 the index and add

code is in regit/index.py
tests are in tests/test_05_index.py

## what we wanted to know

what is staging
why do we run add before commit
why not commit the folder directly

## what we found

the index is a file that holds the next commit
it is a flat sorted list of every file path with its mode and blob hash
add puts a file there
commit turns the list into trees

so the index sits between the folder and the history

```mermaid
graph LR
  W[work folder] -- add --> I[index]
  I -- commit --> H[commit history]
  H -- checkout --> W
```

this is how you can change ten files but commit only three
the index is what you built so far for the next commit

source is the git index format document and we checked every byte against real git

## the exact format

one binary file at .regit/index

```
DIRC  version 2  number of entries
entry
entry
...
sha1 of everything above
```

an entry is

| part | size |
|---|---|
| ctime seconds and nanoseconds | 8 |
| mtime seconds and nanoseconds | 8 |
| dev and ino | 8 |
| mode | 4 |
| uid and gid | 8 |
| file size | 4 |
| blob hash | 20 |
| flags | 2 |
| path | as long as it is |
| zero padding | 1 to 8 bytes |

the fixed part is 62 bytes
the padding makes the whole entry a multiple of 8 bytes
the last 20 bytes of the file are a checksum so a broken index is noticed

the low 12 bits of flags are the path length
two more bits are the stage
stage is 0 for a normal file
during a merge conflict the same path can appear 3 times with stage 1 2 and 3
that is base ours and theirs
we use that in step 7

## why store ctime and mtime

this is a cache
git runs status many times a day
if the size and time of a file did not change then git skips reading and hashing it
that is why status is fast even in huge repos

we write these fields but our status does not use them yet
we hash everything to keep it simple
and we will say that in the final notes

## from flat list to trees

the index is flat
paths have slashes in them like src/util/a.py
write-tree splits the paths at the slashes
makes the nested folders
stores each folder as a tree object from the bottom up
and returns the root tree hash

## what we built

- read and write for the index file
- add which hashes files stores blobs and updates entries
  if a path is gone from the folder add removes it from the index
- write_tree builds trees from the index
- commands add ls-files write-tree

## how we checked

real git ls-files shows what we staged
real git status says all the files are new and staged
real git can read an index and we can read one made by real git
names of every length from 1 to 11 characters give the same result so all padding sizes work
git fsck finds nothing wrong
the tree from our write-tree has the same hash as git write-tree

## what surprised us

the index is not a list of changes
it is a full list of the whole next snapshot
