# step 4 refs and head

code is in regit/refs.py and regit/revs.py
tests are in tests/test_04_refs.py

## what we wanted to know

hashes are hard to remember
what is a branch really
what is HEAD

## what we found

a ref is a file whose content is a hash
a branch is a ref in refs/heads
a tag is a ref in refs/tags

```
.regit/refs/heads/main     41ab9c...
```

that is the whole branch
about 41 bytes
this is why making a branch in git is instant and free
you only write a new small file

## HEAD

HEAD is the place you are at now
it is a file with one line

```
ref: refs/heads/main
```

this is a symbolic ref
it points to a branch name and not to a hash
when you commit
we find the branch that HEAD names and move that branch to the new commit

if HEAD holds a bare hash then you are in detached HEAD
commits still work but no branch moves along with them

```mermaid
graph LR
  HEAD -.-> main
  main --> C3[commit 3]
  C3 --> C2[commit 2]
  topic --> C2
```

source is the pro git chapter on git references

## names and back steps

rev-parse turns a word into a hash
it tries these in order

1 the word HEAD
2 a ref with that exact name or under refs or tags or heads or remotes
3 a short hash

then it reads the endings

- ~2 means go to the first parent two times
- ^ means the first parent
- ^2 means the second parent which only a merge commit has

## packed refs

real git can also keep many refs in one file called packed-refs to save space
we only read that file
we do not write it
so repos made by real git still work for us

## what we built

- resolve follows ref lines until it finds a hash
- head_state tells if we are on a branch or detached
- update_ref writes a new file in a safe way by writing to a lock file and renaming it
- list_refs walks the folder
- rev_parse
- commands rev-parse update-ref symbolic-ref show-ref branch

## how we checked

real git reads our HEAD and branch files
rev-parse gives the same answers
symbolic-ref gives the same answer

## what surprised us

git moves a branch by overwriting one tiny file
the atomic rename matters
if two people write at once you never see half a hash

## open question

real git also keeps a reflog
that is a log of where each ref used to point
we skip it and we will say so at the end
