# journal

## nov 25
set up the project
read the short history of git
git came out of the bitkeeper break in 2005

## nov 26
collected sources
saw that sources disagree on dates so we keep dates loose

## nov 27
wrote why central became distributed
every clone is a full copy and most commands are local
marked what is our own guess and what is sourced

## nov 28
mapped the insides
blob tree commit and the dag
listed what we still do not know

## nov 29
wrote the plan
next is the object store

## nov 29 night
built the object store
the hash is sha1 of the header plus the content and the empty file hash is the same in every repo on earth
real git reads our objects

## nov 30
trees
a folder sorts as if it ended with a slash and we only got that right because our test had util.py next to util
write tree from a folder matches git

## dec 1
commits and refs
a commit is a snapshot and its parents so the history is a dag
a branch is one small file
asked what happens if two people write at once and the answer is the atomic rename

## dec 2
the index
62 bytes fixed and then the name and then padding to 8
the times in it are a cache that makes status fast
git stores a whole snapshot in it and not changes

## dec 3
commit log status diff
a diff is never stored and git finds it when asked
we used the textbook lcs and real git uses myers
the hunk title line was the one thing our test caught

## dec 4
checkout and merge and then packs and sharing
the merge commit hash matched real git which felt good
read how modern git handles conflicts and wrote it down with sources
fetch and push is only comparing hashes and sending one pack
the decentralized part is small once the objects exist

## dec 5
wrote the graph command and the demo and the summary
full test run passes
docker daemon was off so the clean room run is not done

## dec 5 late
asked more questions
how a conflict looks on screen and how much space a repo takes and where git is used
ran real experiments and put the output in the docs
added bundles and the conflict views to regit and checked them against real git
wrote the questions and answers doc so every question lives in one place
