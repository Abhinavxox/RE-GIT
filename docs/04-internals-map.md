# internals map

what is inside a git repo
this is the map for the build

## the core idea

git is a content addressable filesystem
that means a simple key value store
the value is some data
the key is the hash of that data
so same content always gives same key

## three objects

- blob is the content of a file
  no name no folder just bytes
- tree is a folder
  a list of names that point to blobs or other trees
- commit points to one tree
  it also has a message an author a time and its parents

## the graph

each commit points to its parent
so commits make a graph
a commit with two parents is a merge
the graph has no loops so it is a dag

```mermaid
graph LR
  C3[commit 3] --> C2[commit 2]
  C2 --> C1[commit 1]
  C3 --> T3[tree]
  T3 --> B1[blob]
  T3 --> T4[tree]
  T4 --> B2[blob]
```

## things we still need to learn

- what exactly is hashed and in what format
- how objects are stored on disk
- what a branch is
- what the index is
- how a merge finds the common ancestor
- how two repos share objects

each one gets its own note when we build it
