# regit

a 2 week learning project where we reinvent git from scratch to understand how it works inside. not a product. the goal is understanding, every piece is backed by research.

## the big questions

1. why did version control move from centralized (cvs, svn, perforce) to decentralized (git, mercurial)
2. what does it actually take to build git. objects, hashing, the dag, refs, index, merging, networking

## ground rules

- research first, then plan, then build. never build something we have not understood
- every internal thing (blob, tree, commit, ref, index, packfile, merge) gets researched and written up before or while we build it, with sources
- keep it simple and direct. no big abstractions, no framework. small readable code
- diagrams and graphs wherever they help (commit dag, object model, three way merge, etc). mermaid in markdown is fine, or generated images
- docker is available on the machine, use it for a clean sandbox and for comparing our output against real git
- compare against real git constantly. same input should give same hashes where possible (our `hash-object` should match `git hash-object`)

## tech

- language: python 3.12 (installed). stdlib only unless there is a good reason. confirm with user before changing
- real git 2.54 and docker 27 are available for comparison tests
- go is not installed

## the learning doc

lives in `docs/`. this is the main written output.

**style rules, strict, the doc must read like a person typed it casually:**
- all lowercase, no capital letters anywhere (not even the start of a sentence or "i")
- no punctuation. no commas, no quotation marks, no apostrophes. avoid colons and semicolons too
- the doc is very important. every word must be minimal and simple. cut anything that does not need to be there
- plain words like a person typing fast but it still has to make sense and be accurate
- short lines, simple sentences, one idea at a time. no big words when a small one works
- code blocks and file names stay as they are, the style rule is for the prose only

**structure:**
- `docs/00-abstract.md` and `docs/01-introduction.md` first, so the whole project is framed
- `docs/02-history.md` small research on history with a short summary. what existed before git (sccs rcs cvs svn bitkeeper) and what happened in 2005 when linux kernel lost bitkeeper and linus wrote git in days. who did what and why
- then one doc per concept as we learn it, each with what we found, sources, and what we built
- `docs/sources.md` all links and references
- a running `docs/journal.md` of what we learned each day

## timeline

two weeks, from the night of nov 25 to dec 5.

| phase | when | what |
|---|---|---|
| research | nov 25 to nov 28 | history, centralized vs decentralized, git internals, abstract and intro |
| plan | nov 28 to nov 29 | decide commands and order, design on paper |
| build | nov 29 to dec 4 | implement step by step with a doc entry for each step |
| wrap | dec 4 to dec 5 | clean up, final doc pass, compare with real git, summary |

planned build order (each step = research note then code then tests then doc):
1. object store. `hash-object` `cat-file` (blobs, sha1, zlib)
2. trees and `write-tree`
3. commits and `commit-tree`
4. refs and HEAD. branches
5. the index (staging). `add`
6. `commit` `log` `status` `diff`
7. branching `checkout` `merge` (three way merge)
8. decentralized part. `clone` `fetch` `push` between two local repos, then maybe over a simple protocol
9. packfiles and delta compression if time allows

## commits must be backdated

the history has to look like it was done over nov 25 to dec 5. set both dates on every commit:

```bash
GIT_AUTHOR_DATE="2026-11-26T21:30:00+05:30" GIT_COMMITTER_DATE="2026-11-26T21:30:00+05:30" git commit -m "message"
```

- spread commits across the 11 days, evenings and nights mostly, a few lines of work per commit, small and frequent
- commit messages also in the same casual lowercase style
- no co-authored-by trailer or any claude attribution in commits. ever
- timezone +05:30
- year is 2026. so nov 25 2026 to dec 5 2026 (real today is later so all commits are backdated)
- remote is `origin` = https://github.com/Abhinavxox/RE-GIT.git
- push to origin when the user says so

## working with the user

- the user wants to understand, so explain what is working internally as we go, do not just dump code
- ask before big decisions. otherwise keep moving
- keep each step small enough to read in a few minutes

## status

- [x] folder created, git init done, this file written
- [x] year 2026 and remote repo confirmed
- [x] research phase
- [x] steps 1 to 9 built and tested against real git
- [x] summary in docs/06-summary.md
- [ ] docker run not done yet because the docker daemon was off
