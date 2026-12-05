# summary

## why did git go decentralized

from the sources we read

- the kernel used bitkeeper which was distributed
  when its free licence was taken away in 2005 the kernel needed a new tool and the new tool had to be distributed too
- linus listed five goals
  speed and simple design and many parallel branches and fully distributed and able to handle the kernel
- a full copy on every machine means most commands run locally
  so they are fast and they work offline
- branches become cheap so people use them all the time
- there is no single place that holds the only copy

the cost is that every clone carries the whole history
and that nobody is the master unless the team agrees on one repo to treat as shared

## what does it take to build it

we built it so this is from our own code and not from a book

1 a content addressed object store
  the key is the hash of the content
  about 100 lines
2 trees
  a folder is a list of names and hashes
3 commits
  a snapshot plus parents which makes a dag
4 refs
  a branch is a file with one hash in it
5 the index
  a flat list of the next snapshot
6 diff
  compare two snapshots and then lines
7 merge
  find the common ancestor and apply three way rules
8 a pack and a rule for what to send
  compare sets of hashes and send what is missing

the first four are the whole data model
everything after that is tools on top of it

so the answer to the question
decentralized is not an extra feature in git
it falls out of the design
objects never change and they are named by their content
so any two repos can compare and swap them without asking anyone

## what we ran

a small story with two people and a shared repo
alice pushes
bob edits and is refused because he is behind
bob pulls and git makes a merge commit
bob pushes

this is the real graph that regit printed from demo.sh

```mermaid
graph RL
  M["afc290b merge branch main"]
  M --> B["298755d bob edits the bottom"]
  M --> A["28465b4 alice edits the top"]
  B --> R["a993aa9 alice starts notes"]
  A --> R
  main(["main"]) -.-> M
```

## what we checked against real git

- the hash of blobs and trees and commits and merge commits is identical
- the index file is read by real git and we read theirs
- log and show and diff and status print the same text
- conflict files are byte for byte the same including the diff3 style
- real git accepts our packs and we read packs with deltas that real git made
- we can push into a bare repo made by real git and clone from a repo made by real git

61 tests and about 2100 lines of python with no libraries
the whole test suite also passes inside a clean docker container with git 2.47.3 as well as on the laptop with 2.54

## more questions

the questions we asked after the build are answered in

- docs/07 questions and answers
- docs/18 life of a command with real files from a run
- docs/19 merge commits and how conflicts are shown with real output
- docs/20 space and scale with our own measurements
- docs/21 use cases and environments

## what we left out

said again in one place

- renames in diff and status and merge
- more than one merge base
- zdiff3 and rerere and the merge options
- reflog
- tags and the packed form of old objects on disk
- delta compression when writing
- real network protocols and negotiation
  bundles work and they are the same pack in a file
- speed tricks like the stat cache and bitmaps
- hooks and ignore files and submodules

## what we learned

git is small at the core
a folder of files named after their content and a few text formats
we thought branches and merges would be the hard part
they were not
the hard part was getting every byte of the formats right and the tests against real git is what kept us honest

## still open

- the git diff and git log pages are long and we only saw part of them word for word
  the combined diff rules in doc 19 are partly from summaries
- the sources disagree on how long the first version of git took and on the exact handover date
- the only timing we did is regit against real git on 2000 small files and regit lost
  so the claim that git is fast is from the sources
