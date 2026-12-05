# questions and answers

every question we asked along the way with a short answer
the long answers are in the other docs and each answer says where
where we did not read a source or did not build something we say so

## the basics

**what is git in one line**
a store of snapshots named by their content plus a graph of commits and a few small files that name places in the graph
doc 04 and 10

**is git a database**
sort of
the core is a key value store where the key is the hash of the value
it is files in folders and there is no server and no query language
doc 10

**what is a hash and why does git use one**
a hash is a fingerprint of some bytes
git names every object by the sha1 of its content
so the name proves the content and the same content always has the same name
doc 10

**can two different files get the same hash**
in theory yes
the git hash function page says a practical sha1 collision was shown on 23 february 2017
and that git 2.13.0 and later use a hardened sha1 by default which is not vulnerable to that attack but sha1 is still weak
in late 2018 the project picked sha256 as the next hash
a repo can be moved over on its own and a sha256 repo can still talk to sha1 servers
we read those parts word for word on the page
we did not test any of it and regit only uses sha1

**does git store changes or snapshots**
snapshots
each commit points to a full tree
unchanged files are shared because they have the same hash
the small size later comes from packs and deltas
doc 11 and 20

**what are blob tree and commit**
a blob is file content with no name
a tree is a folder as a list of names and hashes
a commit is a tree plus parents plus who and when and why
doc 10 and 11 and 12

**what is a branch**
a file with one hash in it
that is why making one is instant
doc 13

**what is HEAD and what is detached HEAD**
HEAD is a file that normally says which branch you are on
if it holds a hash instead you are detached and new commits are not on any branch
doc 13

**what is the index**
a binary file with the full list of the next snapshot
add writes to it and commit reads it
doc 14

**what is a bare repo**
a repo with only the git part and no work folder
people push to bare repos because there is no checked out branch to break
doc 17

## history and sharing

**why did git become decentralized**
the kernel lost its free distributed tool bitkeeper in 2005 and Linus wanted speed and many branches and a fully distributed design
and a full copy on every machine makes most commands local and fast and works offline
doc 02 and 03 and 06

**what is the difference between fetch and pull**
fetch copies objects and moves the origin refs
pull is fetch and then a merge
doc 17

**what is origin slash main**
our last known copy of their main
it only moves when we fetch
doc 17

**why was my push refused**
the other side has commits you do not have
the rule is that the old tip must be an ancestor of what you send
so fetch and merge first
doc 17

**how does git know what to send**
it collects every object reachable from what you send and removes every object reachable from what the other side has
real git talks back and forth to do this faster
doc 17

**can git work without a network**
yes
all history is local
and a bundle moves work on a file
doc 21

## merges and conflicts

**what is a merge commit**
a commit with two parent lines
doc 19

**what is a fast forward**
moving a branch forward when nothing else happened
no new commit
doc 16 and 19

**how does git show a conflict**
markers in the file and three versions of the file in the index and status saying unmerged and a combined diff
doc 19 has real output

**how does modern git handle conflicts**
the ort engine finds renames and merges many bases and there are the diff3 and zdiff3 styles and rerere and AUTO_MERGE
doc 16 and 19

**how does git know a file was renamed**
it does not store renames
it compares file content when you ask and calls a deleted file and an added file a rename if they are similar enough
the git diff page says the default similarity is 50 percent and that the number can be changed with the dash M option
the part about not storing renames is from blog posts and a mailing list thread
the official faq page has no word about renames and we checked
so a rename plus big edits in one commit may not be seen as a rename
regit does not do this

**what does a merge do when both sides changed the same line**
it stops and asks
doc 16

## space and size

**how much space does a repo take**
in our test 200 commits of a 25 KB file with one line changed each took 87 KB after gc and 334 KB before
doc 20

**why are many small files a problem**
each takes a whole disk block
our 334 KB of loose objects used 2400 KB on disk
doc 20

**can git handle big files and huge repos**
big binary files and repos with millions of files are the hard cases
there are tools for them like lfs and partial clone and sparse checkout
doc 20

**if i delete a file is it gone**
not from history
every old commit still points to it
removing it for good means rewriting history
doc 20

**what is gc**
it packs loose objects and removes unreachable old ones
doc 20

**what happens if i change an old commit**
its hash changes and so does every commit after it
that is how git notices history was rewritten
doc 12 and 20

## how it works inside

**what really happens when i run commit**
the index becomes trees and a commit is written and one branch file moves
doc 15 and 18

**which files change inside the repo folder for each command**
doc 18 has the real list from a run

**who uses git and how**
solo and shared hub and forks and pull requests and the kernel way and company teams with hooks and build servers and offline bundles
doc 21

## about regit

**is regit like git**
the formats are the same so real git can read our repo and we can read most of theirs
the commands are a small part of git

**what can regit not do**
renames and zdiff3 and rerere and tags and reflog and gc and delta writing and hooks and reading packed old objects and real network protocols and the stat cache
doc 06 and 20

**how do we know it is right**
61 tests compare our output with real git byte for byte
