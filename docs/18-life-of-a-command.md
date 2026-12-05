# life of a command

what really changes on disk when we run a command
this is the best way to see how it works inside

experiments/trace.py runs a small story and prints what is new or changed inside the .regit folder after each command
the output is in experiments/output-trace.txt and this is a cut down copy

## the story

```
$ regit init
  new     HEAD  'ref: refs/heads/main'
  new     config  '[core] repositoryformatversion = 0 ...'

$ regit add a.txt
  new     index  104 bytes  entries 1
  new     blob 5626abf  19 bytes  'one\n'

$ regit commit -m first
  new     tree 20e50a0  50 bytes  entries a.txt
  new     commit a2bbb75  108 bytes  'first'
  new     refs/heads/main  'a2bbb755a0c8...'

$ regit add .
  changed index  176 bytes  entries 2
  new     blob 814f4a4  23 bytes  'one\ntwo\n'
  new     blob af9c6fd  19 bytes  'bee\n'

$ regit commit -m second
  new     commit dec8127  137 bytes  'second'
  new     tree ee57fed  76 bytes  entries a.txt b.txt
  changed refs/heads/main  'dec812731ae2...'

$ regit branch topic
  new     refs/heads/topic  'dec812731ae2...'

$ regit checkout topic
  changed HEAD  'ref: refs/heads/topic'

$ regit merge topic        (after both branches got a commit)
  new     commit 87f34b6  176 bytes  "Merge branch 'topic'"
  new     tree e602de3  102 bytes  entries a.txt b.txt c.txt
  changed refs/heads/main  '87f34b6dcc2f...'

$ regit push origin main
  new     refs/remotes/origin/main  '87f34b6dcc2f...'
  the hub got 15 objects and its refs/heads/main moved
```

## what each command does inside

| command | writes objects | moves a ref | touches the index | touches the work folder |
|---|---|---|---|---|
| init | none | makes HEAD | no | no |
| add | blobs | none | yes | no |
| commit | trees and one commit | the branch HEAD names | no | no |
| branch | none | makes one ref | no | no |
| checkout branch | none | HEAD | yes | yes for files that differ |
| merge fast forward | none | the branch | yes | yes |
| merge true | trees and a commit | the branch | yes | yes |
| push | on the other repo | their branch and our origin ref | no | no |
| fetch | into our store | refs under refs/remotes | no | no |
| status and diff and log | none | none | no | no |

things to notice

- add is where the content gets stored
  by the time you commit the blobs are already there
  commit only writes trees and one small commit
- the first add of a file wrote 19 bytes for a 4 byte file
  that is the header and the zlib wrapper and it does not matter once files get bigger
- the second commit wrote only 2 new objects
  the blob for a.txt was new
  b.txt was new
  but the first tree and the old blob stayed as they were
- branch topic wrote nothing but a 41 byte file
- checkout did not write any object
  it only changed HEAD and the index and the files
- the merge of topic created no new blob for c.txt
  the blob already existed because topic made it
  the merge only needed a new tree and a new commit
- commands that only read like status and log changed nothing inside .regit
  that is how we know they are safe to run any time

## a commit is cheap

the three objects of one commit in this story were 50 and 108 and 19 bytes
the cost of a commit does not depend on the size of the project
it depends on how many folders on the path to the changed files had to be rewritten

## the same story in other words

1 files become blobs when you add them
2 the index remembers which blob goes under which name
3 commit turns the index into trees and points a commit at the top tree
4 the branch file moves to the new commit
5 everything else is reading

if we remember only this the rest of git is variations on it
