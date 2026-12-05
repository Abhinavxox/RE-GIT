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
- the diff3 conflict style through merge.conflictStyle
- merge3 for lines

## how we checked

we made the same history in two copies of one repo
then one merge with regit and one with real git
the merge commit has the same hash in both
so the tree and the parents and the message are the same
for a conflict the file with markers is byte for byte the same as the one real git wrote
and the index stages match

## how real git handles conflicts

what we built is the idea
what git does today is more careful in a few ways

### what git does when a merge stops

this part regit does the same
- HEAD stays where it was and MERGE_HEAD is set to the other side
- clean paths are already updated in the index and the folder
- each conflicting path has stage 1 base and stage 2 ours and stage 3 theirs in the index
- the file in the folder holds the result with markers
- you fix and add and commit or you run merge --abort

git also writes a ref called AUTO_MERGE that points to the folder state with the markers
that gives tools a way to show what git did on its own versus what you changed

### how you look at a conflict

- ls-files -u lists the three stages
- show :1:file and :2:file and :3:file print base and ours and theirs
- diff during a conflict prints a combined diff that shows both sides at once
- log --merge lists only the commits from both sides that touch the conflicted files
- checkout --ours file or --theirs file takes one side whole which is handy for binary files
- checkout --conflict=diff3 file puts the markers back if you messed them up

### conflict styles

default style shows only two sides
the diff3 style adds the original text in the middle

```
<<<<<<< HEAD
MAIN
||||||| ff54ccf
l2
=======
TOPIC
>>>>>>> topic
```

with the base visible you can see what each side really changed
and not just what they ended up with
many people turn it on for good with merge.conflictStyle
we did that in regit and it prints the same file as real git
the label after the bars is the short hash of the merge base

there is also zdiff3
it is diff3 but it moves lines that are the same on both sides out of the conflict when they sit at the start or the end
so the conflict block is smaller
we do not do zdiff3

### the ort strategy

since git 2.33 the default merge engine is called ort
it replaced recursive
- it finds renames by default
  if one side renames a file and the other edits it the edit follows the file and there is no conflict
  git does not use detected copies
- it can handle moves of whole folders too
  we only found that in a mailing list post and not in the main docs so we say so with care
- when there is more than one merge base it first merges those bases into one fake base and uses that as the base
  this gives fewer conflicts and fewer wrong merges
- it uses the histogram diff algorithm by default for merges
- it has options
  -Xours and -Xtheirs pick a side only for the hunks that conflict and still merge the rest
  options to ignore whitespace changes
  rename threshold or no renames at all
  renormalize for files that have different line ending rules on each side
- the other kind called the ours strategy is not the same as the ours option
  it records a merge and takes nothing from the other branch

### rerere

the name means reuse recorded resolution
if you turn it on git remembers how you fixed a conflict
the next time the same conflict shows up it applies the same fix on its own
this is useful when you merge a branch many times or rebase it
it works by matching the text of the conflict so it can fail if a file already looks like it has markers
we do not do rerere

### undoing a merge

- merge --abort goes back to before the merge
- if the merge commit exists only on your machine then reset --hard back one commit
- if it was already shared then revert the merge commit
  but then merging that branch again will not bring the old work back until you revert the revert

what the user sees on screen during a conflict is in doc 19

sources for this part are in sources.md
the git merge page and the merge strategies page and the pro git chapter on advanced merging and the rerere chapter
one thing we did not read in full is the page on how conflicts are presented
the git merge page points to it
what we wrote about zdiff3 comes from the config docs and the patch that added it

## what we do not do

- rename detection so a rename on one side and an edit on the other is a conflict for us
- file against folder conflicts
- more than one merge base
  we pick the first
- merging more than two branches at once
- zdiff3 and rerere and the -X options
- whitespace options and line ending rules
- the AUTO_MERGE ref

## what surprised us

the hard part is not the merge
it is knowing what to compare
once the history is a dag the merge rules are just a small table
