# step 3 commits

code is in regit/commits.py and regit/config.py
tests are in tests/test_03_commits.py

## what we wanted to know

a tree is a snapshot
so where do the message the author and the history come from

## what we found

a commit is a small text object
it points to one tree and to zero or more parent commits
it adds who when and why

source is the pro git chapter on git objects

## the exact format

```
tree 9f2c...
parent 41ab...
author abhinav <a@example.com> 1795100000 +0530
committer abhinav <a@example.com> 1795100000 +0530

the message
```

- first commit has no parent line
- a normal commit has one
- a merge commit has two
- time is seconds since 1970 and then the timezone as plus or minus hhmm
- there is a blank line and then the message

that is all
a commit is not stored as a diff
it points at a full snapshot and the parent pointer gives the order

## the graph

each commit names its parent by hash
the parent can never point back at the child because the child hash is made from the parent hash
so the graph has no cycles
it is a directed acyclic graph or dag

```mermaid
graph RL
  C3[commit 3] --> C2[commit 2]
  C2 --> C1[commit 1]
  M[merge commit] --> C3
  M --> B[commit on a side branch]
  B --> C2
```

this is also why history cannot be changed quietly
if you change an old commit its hash changes
then every commit after it changes too

## author and committer

there are two lines because they can differ
the author wrote the change
the committer put it into the repo
this happens when someone applies a patch from someone else

## dates

we read dates from GIT_AUTHOR_DATE and GIT_COMMITTER_DATE
this is how real git works too
we use it to get the same hash as real git in tests
we also use it to fix the date of the commit on this project

## config

the author name comes from the environment first and then the config file
the config file is plain text with sections

```
[user]
	name = abhinav
[remote "origin"]
	url = ../other
```

we wrote a tiny reader and writer for it
we need it now for the user and later for remotes

## what we built

- format_commit and parse_commit
- parse_date for iso dates and for the raw git form
- commit_tree
- commands commit-tree and config

## how we checked

the hash of our commit is the same as real git commit-tree
this holds for a first commit and a merge commit with two parents
a date with a +05:30 timezone shows the right local time in real git log

## what surprised us

there is no commit number
the hash is the only identity
so many people can commit at once with nothing to hand out numbers
this fits a decentralized tool
