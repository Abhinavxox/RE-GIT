# history

small research on where git came from

## before git

early tools kept history in one central place
one server held the truth
people checked files out and sent changes back
cvs and subversion worked like this
subversion was made to replace cvs and got popular in the mid 2000s

## the linux kernel and bitkeeper

the linux kernel began using bitkeeper in 2002
bitkeeper was a proprietary tool but it was distributed
it was free of charge for the kernel
this was the first time kernel people had a distributed tool

## 2005 the break

in 2005 the kernel community and the company behind bitkeeper fell out
the free licence was taken away
one account says it started when andrew tridgell tried to reverse engineer bitkeeper
the licence did not allow cloning it
so the kernel needed a new tool fast

## linus builds git

linus wanted something better than bitkeeper but not the same as it
he mainly built it for his own needs
first commit was on april 7 2005 and it was already made with git itself
he says it took about 10 days until he could use it for the kernel
sources do not agree on exact start and length so we say about a week or two

## the goals

from the pro git book

1 speed
2 simple design
3 strong support for non linear work with thousands of parallel branches
4 fully distributed
5 handle huge projects like the kernel

one detail he gave
applying 50 to 100 patches should take about half a minute
slow tools are not ok for a big project

## handover

linus gave the project to junio hamano in 2005
sources say end of june and around august so we say mid 2005
junio still runs it today

## what to take from this

git was not made in a lab
it was made fast to fix a real pain
the pain was speed and a tool that could be taken away
that is why it is distributed and why it is fast

see sources.md for links
