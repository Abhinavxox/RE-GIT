# plan

each step is research then code then test then note
we end each step by comparing with real git

| step | what | what we learn | when |
|---|---|---|---|
| 1 | hash object and cat file | sha1 zlib and the object format | nov 29 |
| 2 | trees | how folders are stored | nov 30 |
| 3 | commits | parents and the graph | dec 1 |
| 4 | refs and head | what a branch really is | dec 1 |
| 5 | index and add | what staging means | dec 2 |
| 6 | commit log status diff | the everyday commands | dec 3 |
| 7 | checkout and merge | common ancestor and three way merge | dec 4 |
| 8 | clone fetch push | the decentralized part | dec 4 |
| 9 | wrap up | final pass and comparison | dec 5 |

packfiles came in step 8 because clone and push need them
we read deltas and we write whole objects

## rules

python only standard library
small files and simple code
a test for each step using real git as the answer key

## what happened

all 9 steps are done
the notes for each step are docs/10 to docs/17
the step 7 notes also got a long section on how modern git handles conflicts
