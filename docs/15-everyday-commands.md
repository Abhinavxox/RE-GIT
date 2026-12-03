# step 6 commit log status diff

code is in regit/diff.py regit/status.py regit/history.py and the commands in regit/cli.py
tests are in tests/test_06_commands.py

## what we wanted to know

what does git really do when we type commit
how does git know what changed if it stores snapshots

## commit

commit is only these steps

1 turn the index into trees and get the root tree hash
2 make a commit object with that tree and the current commit as parent
3 write the new hash into the branch that HEAD points to

nothing is copied and nothing is compared
the files were stored as blobs back when we ran add
so commit is fast and its cost does not grow with the size of the project

if we are in the middle of a merge there is also a file called MERGE_HEAD
then the commit gets a second parent and the file is removed

## log

log starts at a commit and follows the parent links
a commit with two parents leads to two paths
git shows the newest first by commit time
we keep a heap of commits to visit and always take the newest
a seen set stops us from showing a commit twice when two paths meet

## the problem of changes

git stores snapshots
so a diff is not stored anywhere
git finds it when you ask by comparing two snapshots

step one is easy because the trees are shared
if a path has the same hash on both sides we skip it
only the paths with different hashes need a look inside

step two is the lines
we need to find which lines are the same in both versions
the lines that are not the same were removed or added

## longest common subsequence

take the lines of the old file and the new file
the longest list of lines that appears in both in the same order is the lcs
everything outside of it is a change

we fill a table where each cell says how long the lcs is for the tails of both files
then we walk the table and collect the matched lines

```
old   a b c d
new   a x c d

lcs   a c d
so b was removed and x was added
```

source is the usual textbook lcs and the git docs say that git uses myers
myers finds the same kind of answer with much less work
our table needs memory for size of old times size of new so it is only fine for small files
we trim equal lines at both ends first which helps a lot in practice

when there are several equally good answers
git and our code can pick different ones
the tests use cases where the answer is clear

## hunks

a unified diff shows each change with 3 lines around it
if two changes are close their blocks join
the header line says where the block starts and how long it is on each side

```
@@ -32,7 +32,7 @@ line 31
```

the text after the numbers is the nearest line above the block that looks like a title
git does this to show you which function you are in
by default a title line starts with a letter or an underscore or a dollar sign

## status

status compares three things

```mermaid
graph LR
  H[last commit] -- staged --> I[index] -- not staged --> W[work folder]
```

- last commit against the index gives changes to be committed
- index against the work folder gives changes not staged
- files in the work folder that the index does not know are untracked

a folder where everything is untracked is shown as one line with a slash

this is the slow part of git
it has to look at every file in the folder
git uses the stat times saved in the index to skip files that did not change
we hash every file instead

## what we built

- commit log status diff show
- a diff engine with lcs and hunks
- diff between work folder and index and between index and last commit and between two commits
- binary files are shown as differ and we also handle a file with no newline at the end

## how we checked

the commit hash is the same as one made by real git commit-tree on the same index
log and log --oneline and show print exactly what real git prints
status in the short form matches git status --porcelain with staged changes and deleted files and untracked folders
diff matches git diff for changes far apart and new files and deleted files and a missing newline at the end
git fsck is happy

## what we do not do

- rename detection
  git shows a moved file as a rename and we show a delete and an add
- no color and no pager

## what surprised us

the hunk title line
we only found it because our test failed with one extra word
