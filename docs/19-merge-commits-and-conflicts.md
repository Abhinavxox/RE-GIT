# merge commits and how conflicts are shown

two questions we kept asking
what is a merge commit really
and when there is a conflict what does git show us and how do we read it

everything below is real output
experiments/conflict_demo.sh makes the conflict with regit and then asks real git to show it
real git can open our .regit folder so this is what a normal git user would see
the raw output is in experiments/output-conflict.txt

## the setup

a file with 6 lines
main changes line b
topic changes line b and also the last line
that is a real conflict on line b and a clean change at the end

```
base   title  line a  line b          line c  line d  end
main   title  line a  MAIN CHANGE     line c  line d  end
topic  title  line a  TOPIC CHANGE    line c  line d  end by topic
```

## what is a merge commit

a merge commit is an ordinary commit with two parent lines

```
tree 0cf4d7c0...
parent 91103a96...      the branch we were on  (first parent)
parent 6cbb5192...      the branch we merged   (second parent)
author ...
committer ...

fix the conflict by hand
```

nothing else is special
it points to one tree like any commit
the tree is the merged result and it is a full snapshot
the two parent lines are what make the history a graph and not a line

```
*   e3ab25f fix the conflict by hand
|\
| * 6cbb519 topic edits line b and the end
* | 91103a9 main edits line b
|/
* 759bc2d base
```

the order of the parents matters
the first parent is the branch you were on when you ran merge
so if you follow only first parents you see the history of main as main saw it
and the merged branches show up as one single step

```
git log --first-parent    e3ab25f  91103a9  759bc2d
git log --merges          e3ab25f
```

regit has both and the output is the same as real git

## fast forward is not a merge commit

if main has nothing new then merging topic only moves the main file to the topic commit
no commit is made
so the history stays a straight line
there is a merge commit only when both sides moved

## what git shows for a merge commit

a note on how sure we are
the git diff page and the git log page are very long and our tool only gave us part of the text word for word
the combined diff rules below are from a summary of the page and the real output next to them is what we saw ourselves
so the output is solid and the wording of the rules is less so
the one line we did read word for word says that diff of a merge and show of a merge give the same combined diff

show on a merge commit does not print the diff against each parent
it prints a combined diff and only for the parts that you changed by hand

```
diff --cc f.txt
index 65eb3df,75d28bf..a9c5f74
--- a/f.txt
+++ b/f.txt
@@@ -1,6 -1,6 +1,6 @@@
  title
  line a
- MAIN CHANGE
 -TOPIC CHANGE
++BOTH CHANGES
  line c
  line d
- end
+ end by topic
```

how to read it

- @@@ means two parents
  the count of at signs is one more than the number of parents
- the header has one old range per parent and then the new range
- each line has two columns at the start one for each parent
- a minus in column one means the line is in the first parent and gone in the result
- a minus in column two means it is in the second parent and gone in the result
- a plus in a column means the line is in the result and was not in that parent
- ++ means the line is new compared to both parents
  that is the hand fix BOTH CHANGES
- a line with a space in both columns is the same everywhere

the docs say the combined diff lists only files that changed compared to all parents
so a file is left out when the result matches at least one parent
so a clean merge that just took everything from the two sides shows no diff at all
that is why show on a clean merge looks empty

if we want a plain diff against one parent
git show --diff-merges=first-parent shows what the merge brought into main

```
 f.txt | 4 ++--
 t.txt | 1 +
```

regit show prints the diff against the first parent only
it does not do the combined diff
the format is more complex and we only learned to read it

## what git does when a merge hits a conflict

the steps are the same as in step 7 notes
this part is what you can look at

### 1 the merge says it stopped

```
regit: conflict in: f.txt
```

real git also stops here and tells you to fix the conflicts and commit the result
HEAD did not move
no merge commit exists yet

### 2 status says what is wrong

real git status on our repo

```
On branch main
You have unmerged paths.
  (fix conflicts and run "git commit")
  (use "git merge --abort" to abort the merge)

Changes to be committed:
	new file:   t.txt

Unmerged paths:
  (use "git add <file>..." to mark resolution)
	both modified:   f.txt
```

two lists
files that merged cleanly are already staged
t.txt came from topic and nobody touched it
the file with the conflict is under unmerged paths
both modified means both sides changed it
the hints change by the operation and for a rebase it says continue and skip and abort

regit status -s says UU f.txt which is the short form of the same thing

### 3 the file has the markers

```
title
line a
<<<<<<< HEAD
MAIN CHANGE
=======
TOPIC CHANGE
>>>>>>> topic
line c
line d
end by topic
```

the last line merged on its own
the bit between the markers is the part git could not decide
the top part is what HEAD has and the bottom part is what topic has
the label after the arrows is the name we merged

### 4 the index keeps all three versions

```
100644 cb2c072f... 1	f.txt     base
100644 65eb3dff... 2	f.txt     ours  HEAD
100644 75d28bff... 3	f.txt     theirs
```

this is the real answer to how git knows
the conflict is not only in the file
the index has three entries for the one path and no normal entry
each is a blob that is already in the store
you can print any of them

```
git show :1:f.txt    the base
git show :2:f.txt    ours
git show :3:f.txt    theirs
```

regit has ls-files -u and it reads the :N:path form too and both match real git
this is also the reason commit refuses to run
an index with stages is not a snapshot yet

### 5 diff shows both sides at once

```
diff --cc f.txt
index 65eb3df,75d28bf..0000000
@@@ -1,6 -1,6 +1,10 @@@
  title
  line a
++<<<<<<< HEAD
 +MAIN CHANGE
++=======
+ TOPIC CHANGE
++>>>>>>> topic
  line c
  line d
- end
+ end by topic
```

this is the same combined format
for a conflict it compares the file in the folder with stage 2 and stage 3
the lines starting with plus in column one are in the folder and not in ours
and the markers show as ++ because they are new to both
as you edit the file and the markers go away this diff gets shorter
the gitmergeconflicts page does not mention the combined diff at all
we read it fully and it covers markers and status and diff3 and ours and theirs and AUTO_MERGE and show :1: :2: :3: and log --merge
it does name git diff --check which finds markers you forgot to remove
the combined diff for a conflict comes from the git diff docs and from running it ourselves

### 6 log shows who caused it

```
git log --merge --oneline
91103a9 main edits line b
6cbb519 topic edits line b and the end
```

it lists only the commits from both sides that touched the conflicted files
the docs also say to add --patch to see the changes

### 7 you fix it

edit the file and remove the markers
git add f.txt
the add removes stages 1 2 3 and puts one normal entry in
then commit makes the merge commit with both parents because MERGE_HEAD is there
or merge --abort to go back

there is also git mergetool which opens a tool that shows base and ours and theirs side by side
we do not have one
it only needs the three blobs from the index so a tool is easy to write

## how modern git makes it nicer

doc 16 has the longer version with sources
this is the short version of what the user sees

- the default merge engine is ort since 2.33
  it finds renames so an edit on one side and a rename on the other does not conflict
- with many merge bases it merges the bases first
  so you see fewer fake conflicts
- diff3 and zdiff3 styles show the original text in the middle of the markers
  that is the quickest way to understand what each side did
- rerere remembers a fix and applies it next time
- git writes a ref named AUTO_MERGE
  git diff AUTO_MERGE shows what you changed after git stopped
  that separates what git did from what you did
- status prints the next command for the thing you are doing
  continue or skip or abort
- merge --abort and merge --continue and merge --quit exist
  and the docs warn that abort may not restore messy uncommitted changes
- the -X ours and -X theirs options resolve only the conflicting hunks and still merge the rest

a limit that the docs say plainly
git only sees overlapping edits to the same lines
a merge can be clean and still break the program
tests are the check for that and not git

## what regit shows and what it does not

| thing | regit |
|---|---|
| markers in the file | yes same as git |
| diff3 style | yes |
| status says UU | yes |
| index stages and ls-files -u and show :N:file | yes |
| log --first-parent and --merges | yes |
| merge --abort | yes |
| combined diff for merge commits and conflicts | no |
| log --merge | no |
| AUTO_MERGE | no |
| mergetool | no |
| hints for continue and skip | no |

## what surprised us

there is no special conflict object anywhere
a conflict is three blobs in the index and a text file with markers and a file called MERGE_HEAD
when the three blobs are replaced by one the conflict is over
