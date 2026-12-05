# what we learned

the surprises and the mistakes
this is the part of the project that is only ours

## things that were different from what we thought

- a branch is not a copy of anything
  it is a 41 byte file
- a conflict is not an object
  it is three blobs in the index and a text file with markers
- commit does not look at your files
  add already stored them
  commit only writes trees and one commit and moves a file
- git does not store changes
  it stores whole files and finds the savings later when it packs
  our 200 commit test went from 334 KB to 87 KB only after gc
- the size problem is also a file count problem
  600 tiny files used 2400 KB of disk blocks for 334 KB of data
- a rename is not stored
  git guesses it when you look and the default cutoff is 50 percent similar
- sharing is small
  fetch and push are comparing sets of hashes and sending one pack
- the team shape is not in git
  the kernel way and the github way use the same fetch and merge and push

## mistakes our tests caught

each one was a place where we were sure and wrong
real git as the answer key is what found them

| what we got wrong | how we found out |
|---|---|
| tree sort order for a folder that shares a prefix with a file | the tree hash was different from real git |
| the text after the numbers in a diff hunk header | one extra word in the diff output |
| a blank line inside a log message is four spaces and not empty | log did not match |
| cat-file only took hashes and not names like HEAD | a merge test could not read HEAD |
| the label after the bars in the diff3 style is the short hash of the merge base | we ran real git once and looked |
| the tests counted real git .git files because .regit is not special to it | a tree hash was different until we told git to skip the folder |
| our own test listed objects with a wrong split and said a pack was missing three objects | we looked at which three they were and they were the root trees |

two of those were mistakes in the tests and not in the code
that happens and it is why we looked at each failure before changing anything

## where sources did not agree

- how long the first version of git took and when it was handed over
  we kept the dates loose
- how many loose objects trigger gc and how long unreachable objects live
  the book says about 7000 and a few months
  the reference page says 6700 and 2 weeks
  we used the reference page
- the merge pages in the book still say recursive and the engine is now called ort

## where we are less sure

- the combined diff rules are from summaries of long pages
- the rename answer that git does not store them is from blog posts and the official faq says nothing about renames
- we never tested a sha1 collision and regit only knows sha1
- the speed numbers are one run on one laptop with 2000 files

## what we would do next

- write a combined diff so that show on a merge works
- write deltas when making packs
- keep the stat times so status is fast
- read old objects out of packs so we can open any real repo
- rename detection

## the one thing to remember

git is a small idea
files named after their content and a graph of snapshots
branches and merges and sharing all fall out of it
