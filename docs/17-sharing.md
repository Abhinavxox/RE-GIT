# step 8 packs clone fetch push

code is in regit/pack.py and regit/remote.py
tests are in tests/test_08_sharing.py

this is the decentralized part
the whole reason we started

## what we wanted to know

if every copy is a full repo
how do two copies share work without a central server

## what we found

nothing special is needed
because objects are named by their content two repos can compare names and swap only what the other side is missing
a ref is just a name for a hash so sharing a branch means copying objects and then moving one small file

the steps for fetch

1 ask the other side for its branches and their hashes
2 work out which objects we do not have
3 the other side puts them in one pack and sends it
4 we unpack the pack
5 we move our remote tracking refs like origin/main

push is the same in the other direction
and there the remote moves its own branch file

```mermaid
sequenceDiagram
  participant B as bob
  participant H as shared repo
  B->>H: what branches do you have
  H-->>B: main at 41ab
  B->>B: objects reachable from 41ab minus what I have
  H-->>B: one pack with the missing objects
  B->>B: unpack and move origin/main
```

## what is missing

work out the objects the other side lacks
we do a simple thing
collect every object reachable from the tips we want and remove every object reachable from what the receiver already has
real git has a negotiation where both sides talk about commits they have to skip most of the walking
ours is correct and slow on big histories

## remote tracking refs

after a fetch we keep origin/main as a ref under refs/remotes
this is our last known copy of their main
it does not move until we fetch again
so you can see what you have and what they have and they can differ
that is the heart of the model

```mermaid
graph LR
  A[origin/main] --> C2[commit 2]
  M[main] --> C3[commit 3]
  C3 --> C2
```

## push rules

push is refused if the remote branch has a commit that we do not have in our history
that would throw away their work
you fetch and merge first and then push
we also refuse to push into the branch that is checked out in a normal repo because the folder there would not match
people push to a bare repo for this reason
a bare repo has no work folder and only the .git part

## pull

pull is fetch and then merge of origin/main into our branch
that is it
there is no extra machinery
if we only added nothing then it is a fast forward
if both moved there is a merge commit with two parents
so the dag is how two people can work at the same time

## the pack format

objects travel as a pack

```
PACK  version 2  count
object header  zlib data
object header  zlib data
...
sha1 of everything above
```

the header is the type in 3 bits and then the size spread over as many bytes as it needs
the first byte holds 4 bits of the size
each next byte holds 7 more and its top bit says if there is another one

inside the pack there is no "blob 12" header
the type is already in the object header

source is the pack format document and we checked it against real git

## deltas

real git also stores an object as a delta of another similar object
for example a big file where one line changed is stored as a recipe
copy this range from the base and insert these new bytes and copy that range
this is why real packs are small
and why a git repo with a long history is smaller than the sum of its snapshots

there are two kinds
- ofs delta where the base is earlier in the same pack and the header says how far back
- ref delta where the base is named by hash

we read both and we never write them
our packs hold whole objects
so ours are bigger but the format is valid

## what we built

- pack build and parse and apply_delta
- fetch push clone pull
- remote add and remote
- bare repos with init --bare
- pack-objects and unpack-objects commands

## how we checked

- real git index-pack accepts a pack we made
- we unpack a pack made by real git that has a real delta in it
  we confirmed with verify-pack that it has a delta chain
  and every object came out with the right hash
- alice and bob and a shared bare repo
  both change the same file in different places
  bob is refused when he pushes
  he pulls and gets a real merge and then pushes
  alice pulls with a fast forward
  real git fsck is happy for all three repos
- we push into a bare repo made by real git and real git can read it
- we clone from a normal repo made by real git

## what we do not do

- no network
  only paths on the same machine
  the idea is the same and a real server just carries the same pack over ssh or http
- no tags
- reading packs from disk
  real git keeps old objects in pack files with an index
  regit only reads loose objects so it cannot open a repo that real git has packed with gc
- no negotiation and no delta writing
- no shallow clones and no submodules

## what surprised us

how little there is
sharing is just comparing sets of hashes and sending a file
the hard parts are the object format and the dag
once those exist a decentralized tool almost comes for free
