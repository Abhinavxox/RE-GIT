# space and scale

how much space does it take
what can git not handle
we measured what we could with our own code and read the docs for the rest

the script is experiments/space.py and its output is in experiments/output-space.txt
the numbers below are from one run on one laptop and we say so

## how much space does history take

a repo with 200 commits
one file of 25 KB and in each commit one line changes

| way of storing | size |
|---|---|
| every snapshot written out in full | 5202 KB |
| regit loose objects | 334 KB in 600 files |
| the same objects in one pack without deltas | 331 KB |
| real git after gc | 87 KB in 5 files |

so
- zlib alone takes 5200 KB down to 334 KB
- deltas take it down again to 87 KB which is about 4 times smaller
- from raw to packed it is about 60 times smaller

the 600 objects are 200 commits and 200 trees and 200 blobs
every commit made one new blob because the file changed

## the disk block trap

the same loose objects use 2400 KB of disk blocks
the files are tiny and each one takes a whole block of 4 KB on this disk
so the repo is 334 KB of data and 2400 KB of disk
after gc real git uses 100 KB of blocks

so on disk the pack matters more than the delta
fewer larger files waste less space
that is a second reason for packs and not only compression

## what one small edit adds

we changed one line in the 25 KB file and looked at the new objects

| object | content | on disk |
|---|---|---|
| blob | 27947 bytes | 1163 bytes |
| tree | 35 bytes | 52 bytes |
| commit | 166 bytes | 133 bytes |

the blob is a whole new copy of the file
zlib shrinks it a lot because the text repeats
the tree and commit are tiny
git does not store the change
it stores the new file and finds the savings later when it packs

## how git saves space

1 the same content is stored once
  100 files with the same text gave 1 blob and 1 tree in our test
2 an unchanged file or folder is not stored again
  the new tree points to the old blob
3 zlib on every object
4 packs
  many objects in one file with an index so it can find them
5 deltas inside packs
  a similar object is stored as a recipe built from another one
  the pro git book example is a 22 KB file with one added line
  the older version shrank to a 9 byte delta against the newer one
  the newest version is kept whole because it is the one most often read
  in that example gc brought 15 KB of loose objects down to 7 KB

real git looks for similar names and sizes to pick the base for a delta
regit never writes a delta so it cannot do number 5

## when does git clean up

git gc does the packing
these defaults come from the git gc page

| setting | default | meaning |
|---|---|---|
| gc.auto | 6700 | loose objects that trigger an automatic gc |
| gc.autoPackLimit | 50 | packs that trigger one |
| gc.pruneExpire | 2 weeks | unreachable objects younger than this are kept |
| gc.reflogExpire | 90 days | how long the reflog remembers |
| gc.reflogExpireUnreachable | 30 days | for entries whose commits are gone |

the pro git book says about 7000 loose objects and a few months for pruning
the reference page says 6700 and 2 weeks so the book is rounded or old
we trust the reference page

gc also moves refs into one packed refs file
and a push to a server can trigger packing too

regit has no gc
every object stays a loose file forever

## so what can git not handle well

### many large binary files

git keeps every version of every file in history
a binary file that cannot be merged and changes often adds its full size again each time
delta helps for some formats and not for others
the partial clone page lists large binary assets as one of the two main wastes
git lfs is the usual answer
it keeps the big file outside the normal objects and stores a small pointer in git
it only affects new files and moving old ones needs a history rewrite with git lfs migrate
the lfs readme gives no size limits

### a deleted big file is not deleted

the book has an example
a 5 MB tarball was added and removed in the next commit
the repo stayed at about 4.8 MB because the old commit still points to it
and every clone has to download it
the fix is to rewrite history with filter branch and then gc
that brings it down to 8 KB in the example

this follows from what we built
a commit holds a tree and a tree holds blob hashes
to remove a blob every commit that reaches it must change
and then every commit after it changes too because their parent hashes change
so everybody has to rebase or reclone

### very large repos

the docs for partial clone say a full clone of a very large repo can take hours or days and use more than 100 GiB
their example is 500000 folders and 3.5 million files per commit
where a developer needs only a narrow part

the tools git added for this

| tool | what it does |
|---|---|
| shallow clone with depth | only the last few commits of history |
| partial clone with a filter such as blob none | trees and commits now and blobs on demand from the server |
| sparse checkout | only some folders in the work folder |
| commit graph | a file that makes history walks faster |
| git maintenance | runs gc and other tasks in the background |
| scalar | sets all this up for big repos |

limits the docs state
- partial clone needs the other side to be reachable when a missing object is needed
- fetching missing objects one by one is slow
- sparse checkout is still marked experimental in its page
- shallow and partial clone are different things
  shallow cuts the number of commits and partial cuts the number of blobs and trees

### many files in the work folder

status has to check every file
git avoids reading them by comparing size and time with what the index saved
we measured our version which does not do that

| 2000 small files | regit | real git |
|---|---|---|
| add | 0.32 s | 0.04 s |
| status | 0.16 s | 0.04 s |

both include starting the program
regit hashes every file on every status
real git is 4 to 8 times faster here and the gap grows with more files
this is our own measure on a small case and not a claim about big repos

### a big diff in our code

our diff builds a table of size lines in old times lines in new
two files of 20000 lines would need 400 million cells
real git uses a smarter algorithm
we reason this from the code and we did not run it

## is there a hard limit

we did not find a size limit on any of the pages we read
the limits are practical
time to clone and disk and how long status takes
the docs talk about 100 GiB clones and about repos with millions of files as the hard cases

## what we did not measure

- network time
- memory
- repos bigger than a few hundred files
- how real git compares with other tools
- the claim that git is fast is from the sources and the speed test above only measures our own code against it

## what surprised us

a repo is small mostly because of packs and deltas
not because of the snapshot model
the snapshot model alone gave a repo that is 4 times bigger and has 120 times more files than after gc in our test
