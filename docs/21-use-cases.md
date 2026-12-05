# use cases and environments

where git is used and how it works inside in each place
the design is the same everywhere
what changes is who pushes to whom

the sources are the pro git chapters on distributed workflows and the server protocols and hooks
and the git bundle page

## 1 one person on one laptop

no server at all
add and commit and branch all work on local files
the history is a safety net and a lab book
branches are free so you try an idea on a branch and throw it away

inside
only the first four steps of our build are used
objects and trees and commits and refs

## 2 a small team with one shared repo

this is called the centralized workflow in the book
one hub repo
everybody clones from it and pushes to it
a second person who pushes late is refused until they fetch and merge
the book says this scales to hundreds of developers with branches

inside
the hub is a bare repo
push sends a pack and moves a branch file
the refusal is the check that the old tip is an ancestor of the new one
we built exactly this and the alice and bob story in demo.sh runs it

## 3 open source with forks and pull requests

the integration manager workflow
- everyone has their own public copy
- the official repo is changed only by the maintainer
- a contributor pushes a topic branch to their own copy and asks the maintainer to pull
- the maintainer adds the contributor as a remote and fetches and looks and merges and pushes

the book says github and gitlab work this way
a fork is just a clone that lives on a public server
a pull request is a message that says please fetch this branch
the website adds comments and buttons and the git part is a fetch and a merge

experiments/workflows.sh runs this with regit
dana pushes feature x to her public repo
the manager adds dana as a remote and fetches
and merges dana/feature x
because main did not move that merge was a fast forward

inside
remote add and fetch and merge and push
nothing new

## 4 the linux kernel

the dictator and lieutenants workflow
- developers rebase their topic branches onto the main branch
- lieutenants merge those into their own branches
- the dictator merges the lieutenants branches into the reference repo
- everybody pulls from the reference repo

this is a tree of trust
each level has its own repo and its own review
git has no idea who is a lieutenant
it is only a habit of who pulls from whom
that is the strong point of the decentralized model
the shape of the team is not in the tool

the kernel is also why git exists

## 5 a company with review and rules

a private managed team
people push feature branches to a shared server
only the integrators change the main branch

git supports this with hooks
a hook is a script that git runs on an event
- pre commit runs on your machine before a commit and a bad exit stops it
  for example linting or tests
  client hooks are not copied on clone so each person sets them up
- pre receive runs on the server once per push and a bad exit rejects everything in the push
  for example reject a push that is not a fast forward or check who may push
- post receive runs after the push and cannot stop it
  for example send an email or tell a build server

inside
a hook is a file in the hooks folder of the repo
git runs it and looks at the exit code
we did not build hooks

## 6 build servers and deploys

a build server only needs to read the code
so it fetches the tip of a branch
for speed it can clone with a depth and take only the last commit
a shallow clone has the same objects for that commit and none of the history
the book shows post receive as the place to tell a build server a push happened
the pages we read have no deploy example so we say no more

inside
fetch with a limit on how far back the walk goes

## 7 no network at all

git can still move work
a bundle is a repo in one file
it is the same pack that goes over the wire and a header with the refs
you copy the file on a stick or in an email and clone from it or fetch from it
you cannot push into a bundle
the docs say a bundle holds refs and commits only and not the index or stash or config or hooks

regit has bundle create and clone from a bundle and fetch from a bundle
real git accepts our bundles and we read the ones real git makes
the test copies a bundle to a second machine folder and updates it later with another bundle

inside
the same pack code as fetch and push
we write full bundles
real git can also write incremental ones with a list of commits the receiver must already have
we read those and do not write them

## 8 the transports

how the pack travels

| way | good for |
|---|---|
| a path on the same machine or a shared drive | teams on one network drive |
| ssh | self hosted with logins |
| smart http | the usual choice now and it passes firewalls |
| the git protocol on port 9418 | fast anonymous read of public projects and no encryption |
| dumb http | static files and read only and old |

the data is the same
only the carrier changes
we only built the first one

## 9 branching styles

two habits the book names
- long running branches
  main holds stable code
  another branch like develop or next is for testing
  work moves up as it settles
- topic branches
  short and for one thing
  made and deleted many times a day

inside
both are only ref files so the cost is the same
the difference is only what people agree to do

## 10 where git is a poor fit

from the space notes
- large binary files that change often
- repos with millions of files without sparse or partial clone
- anything that needs to lock a file so two people never edit it
  git merges and does not lock
  we only know that from the design and not from a page we read
- secrets
  once a password is in a commit it is in every clone
  removing it means rewriting history

## what to remember

the use cases are all the same four moves
make objects and move a ref and send a pack and merge
the team shape sits outside the tool
