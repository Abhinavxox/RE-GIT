# sources

## history
- pro git book short history of git https://git-scm.com/book/en/v2/Getting-Started-A-Short-History-of-Git
- github blog git turns 20 q and a with linus torvalds https://github.blog/2025-04-07-git-turns-20-a-qa-with-linus-torvalds/
- linux journal a git origin story https://www.linuxjournal.com/node/1339955
- heise git turns 20 https://heise.de/-10340526
- red gate how we ended up with git https://www.red-gate.com/simple-talk/sysadmin/devops/how-we-ended-up-with-git

## centralized vs distributed
- wikipedia distributed version control https://en.wikipedia.org/wiki/Distributed_version_control
- cacm making sense of revision control systems https://cacm.acm.org/practice/making-sense-of-revision-control-systems

## internals
- pro git book git objects https://git-scm.com/book/en/v2/Git-Internals-Git-Objects
- git magic secrets revealed https://crypto.stanford.edu/~blynn/gitmagic/ch08.html
- princeton content addressable storage and git https://www.cs.princeton.edu/courses/archive/fall23/cos316/notes/Content%20Addressable%20Storage%20&%20Git.pdf

## merge and conflicts
- git merge strategies https://git-scm.com/docs/merge-strategies
- git merge https://git-scm.com/docs/git-merge
- pro git advanced merging https://git-scm.com/book/en/v2/Git-Tools-Advanced-Merging
- pro git rerere https://git-scm.com/book/en/v2/Git-Tools-Rerere
- git rerere https://git-scm.com/docs/git-rerere
- git config merge section for conflictStyle https://git-scm.com/docs/merge-config
- git merge conflicts page which git merge points to and which we did not read https://git-scm.com/docs/gitmergeconflicts

## index pack and protocol
- git index format https://git-scm.com/docs/index-format
- git pack format https://git-scm.com/docs/gitformat-pack

## merge commits and how conflicts are shown
- git merge conflicts page https://git-scm.com/docs/gitmergeconflicts
- git diff tree page with the combined diff format https://git-scm.com/docs/git-diff-tree
- pro git basic branching and merging https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging
- git log page for first parent and merges https://git-scm.com/docs/git-log

## space and scale
- pro git packfiles https://git-scm.com/book/en/v2/Git-Internals-Packfiles
- pro git maintenance and data recovery https://git-scm.com/book/en/v2/Git-Internals-Maintenance-and-Data-Recovery
- git gc https://git-scm.com/docs/git-gc
- partial clone https://git-scm.com/docs/partial-clone
- git sparse checkout https://git-scm.com/docs/git-sparse-checkout
- git clone https://git-scm.com/docs/git-clone
- git lfs readme https://github.com/git-lfs/git-lfs/blob/main/README.md
- scalar https://git-scm.com/docs/scalar
- commit graph https://git-scm.com/docs/git-commit-graph
- git maintenance https://git-scm.com/docs/git-maintenance

## use cases
- pro git distributed workflows https://git-scm.com/book/en/v2/Distributed-Git-Distributed-Workflows
- pro git the protocols https://git-scm.com/book/en/v2/Git-on-the-Server-The-Protocols
- git bundle https://git-scm.com/docs/git-bundle
- pro git branching workflows https://git-scm.com/book/en/v2/Git-Branching-Branching-Workflows
- pro git hooks https://git-scm.com/book/en/v2/Customizing-Git-Git-Hooks
- pro git contributing to a project https://git-scm.com/book/en/v2/Distributed-Git-Contributing-to-a-Project

## hashes and renames
- hash function transition https://git-scm.com/docs/hash-function-transition
- renames are inferred and not stored. only blog posts and mailing list text and not the official faq
  https://lornajane.net/posts/2026/git-renames-are-not-renames
  https://oleb.net/2025/git-file-renaming/

## checked at the end
- git diff for the combined diff format and the rename threshold https://git-scm.com/docs/git-diff
  the page is long and we only got part of it word for word
- git faq https://git-scm.com/docs/gitfaq
  read in full and it has nothing on renames
- gitmergeconflicts read in full
  it does not mention diff --cc or checkout --conflict or rerere
- hash function transition read word for word for the sha1 part
