# centralized vs decentralized

why did git move away from the central model

## centralized

one server has the full history
you commit straight to the server
so commit and publish are the same step
subversion works like this

## decentralized

every machine has the full history
you commit on your own machine
publishing is a separate step
git and mercurial work like this

## what changes

- fetching other peoples work and merging it are two steps in git
  so you can commit without merging first
- branches are cheap
  branching and merging become normal daily things
- most commands run locally so they are fast
  only push and fetch use the network
- you can work offline
- no single place holds the only backup
  every clone is a full copy

## our own thinking

this part is our inference and not from a source
if the server is needed for most commands then a slow network makes everything slow
git needs the network only for sharing
that fits the goals linus set which were speed and fully distributed

## what it costs

this is also our inference so we test it later
every clone carries all history so it can be big
there is no single master copy unless people agree on one
so teams pick one repo as the shared one by habit

## question for the build

what must exist inside a repo so that any copy can stand on its own
the answer is the object store and that is where we start building
