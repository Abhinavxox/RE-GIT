# regit

git rebuilt from scratch to see what happens inside
python only and no libraries

## try it

```
python3 -W ignore -m unittest discover -s tests -t . -v
sh demo.sh
```

experiments has the scripts that made the numbers and outputs in the docs

or in a clean room with real git inside

```
docker build -t regit .
docker run --rm regit
```

use it like git

```
export PYTHONPATH=$PWD
python3 -m regit init
python3 -m regit add .
python3 -m regit commit -m "hello"
python3 -m regit log
python3 -m regit graph
```

the repo folder is .regit and its layout is the same as .git so real git can read it with --git-dir=.regit

## read the notes

start with docs/00-abstract.md
then docs/06-summary.md

| doc | what |
|---|---|
| 00 abstract and 01 introduction | what and why |
| 02 history | where git came from |
| 03 central vs distributed | why decentralized |
| 04 internals map | the plan of the insides |
| 05 plan | the steps and dates |
| 06 summary | what we found |
| 07 questions | every question with a short answer |
| 08 what we learned | surprises and mistakes |
| 10 to 17 | one note per step |
| 18 life of a command | what changes on disk for each command |
| 19 merge commits and conflicts | real output from real git |
| 20 space and scale | our measurements and the limits |
| 21 use cases | team setups and offline |
| regit-report.pdf | the whole project as a short paper style report (source in docs/report) |
| journal | what we learned each day |
| sources | every link |

## what is in the code

| file | step |
|---|---|
| regit/objects.py | 1 object store |
| regit/trees.py | 2 trees |
| regit/commits.py and config.py | 3 commits |
| regit/refs.py and revs.py | 4 branches and names |
| regit/index.py | 5 staging |
| regit/diff.py status.py history.py | 6 diff status log |
| regit/workflow.py and merge.py | 7 checkout and merge |
| regit/pack.py and remote.py | 8 packs clone push |
| regit/bundle.py | offline sharing |
