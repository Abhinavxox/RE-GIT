# step 7 checkout and merge

code is in regit/workflow.py and regit/merge.py
tests are in tests/test_07_merge.py

## checkout

checkout moves us from one commit to another
the work folder and the index must follow

we do not delete everything and write it again
we compare the tree we are on with the tree we want
only the paths that differ are touched

- path only in the new tree gets written
- path only in the old tree gets removed and empty folders are cleaned
- path with the same hash in both is left alone

if a path that must change also has local edits then we stop
git does the same so you never lose work by switching
local edits on other files come with you

at the end HEAD changes
if the target is a branch name HEAD points to the branch
if it is a hash or a tag HEAD holds the hash and we are detached

## a branch costs nothing

checkout -b only writes a small file and moves HEAD
no files are copied
this is the answer to why branches are cheap in git and were expensive in the old tools

## merge

merge brings the work of another branch into ours

there are three cases

1 their commit is already in our history
  nothing to do
2 our commit is in their history
  fast forward
  we just move our branch to their commit and update the files
  no new commit
3 both sides have new commits
  a real merge and we need the common ancestor

```mermaid
graph RL
  O[ours] --> B[base]
  T[theirs] --> B
  M[merge commit] --> O
  M --> T
```

## finding the common ancestor

we collect every ancestor of our commit into a set
then we walk back from their commit newest first
the first commit we see that is in the set is the merge base

this is simple and it works for normal histories
when two branches merged into each other several times there can be more than one best ancestor
git handles that with a recursive strategy and we do not
we pick the first one and say so

## the three way rule

with base and ours and theirs we can tell who changed what
for each path

| base | ours | theirs | result |
|---|---|---|---|
| same | same | same | keep |
| same | changed | same | take ours |
| same | same | changed | take theirs |
| same | changed | changed the same way | take it |
| same | changed | changed differently | merge the lines |
| gone | gone | any | take theirs |

with only two versions you could not know if a line was added by one or deleted by the other
the base is what makes that clear
this is why git needs the dag

## merging lines

for a single file we use the same lcs as diff
we match base against ours and base against theirs
a base line that is matched in both is an anchor
it did not change on either side

between two anchors there is a piece from each side
- if both pieces are equal then take it
- if only one differs from the base then take that one
- if both differ from the base and from each other then it is a conflict

this is the classic diff3 idea

## conflicts

on a conflict we write both pieces into the file

```
l1
<<<<<<< HEAD
MAIN
=======
TOPIC
>>>>>>> topic
l3
```

the index records the three versions of the path
as stage 1 for base and 2 for ours and 3 for theirs
the normal entry for that path is removed
and that is why commit refuses to run and status shows UU

we also write two files in the repo folder
MERGE_HEAD has the other commit
it tells the next commit to have two parents
MERGE_MSG keeps the message

you fix the file and run add
add clears the stages and then commit makes the merge commit
merge --abort puts everything back to HEAD

## what we built

- checkout and checkout -b
- reset --hard
- merge with fast forward and clean merge and conflicts and abort
- merge3 for lines

## how we checked

we made the same history in two copies of one repo
then one merge with regit and one with real git
the merge commit has the same hash in both
so the tree and the parents and the message are the same
for a conflict the file with markers is byte for byte the same as the one real git wrote
and the index stages match

## what we do not do

- rename detection so a rename on one side and an edit on the other is a conflict for us
- file against folder conflicts
- more than one merge base
- merging more than two branches at once

## what surprised us

the hard part is not the merge
it is knowing what to compare
once the history is a dag the merge rules are just a small table
