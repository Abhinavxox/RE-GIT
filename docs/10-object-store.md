# step 1 the object store

code is in regit/objects.py and regit/repo.py
tests are in tests/test_01_objects.py

## what we wanted to know

where does git put your files
what is the thing we call a hash

## what we found

git is a key value store
you give it content and it gives back a key
the key is the sha1 of the content
this is called content addressable storage

source is the pro git chapter on git objects

## the exact format

git does not hash the raw file
it adds a small header first

```
blob 12\0hello world\n
```

the header is the type then a space then the size in bytes then a zero byte
then the content comes right after

the key is sha1 of all of that

```
sha1("blob 12\0hello world\n") = 3b18e512dba79e4c8300dd08aeb37f8e728b8dad
```

the empty file is just "blob 0" and its hash is
e69de29bb2d1d6434b8b29ae775ad8c2e48c5391
every git repo on earth has this one

## how it sits on disk

the same bytes are compressed with zlib
the file name is the hash
first two letters become a folder and the other 38 are the file name

```
.regit/objects/3b/18e512dba79e4c8300dd08aeb37f8e728b8dad
```

two folder levels because some filesystems get slow with too many files in one folder

## what this gives us for free

- same content is stored once
  two files with the same text point to one blob
- the name checks the content
  if one byte changes the hash changes so we can tell something is broken
- objects never change
  a new version is a new object
  so writing is safe and copying between repos is simple

the file name is not in a blob
the name lives in the tree and that is step 2

## what we built

- hash_bytes makes the key
- write_object compresses and stores it and skips it if it is already there
- read_object reads it back and checks the size in the header
- expand_prefix lets you type a short hash
- commands init hash-object cat-file

## how we checked

our hash is the same as git hash-object for text empty and binary files
real git can read objects we wrote
we can read objects real git wrote
the repo folder is named .regit but inside it has the same layout as .git so real git can open it with --git-dir

## what surprised us

there is no database
it is just files named after their content
