This repository contains raw [ASCII-tab](https://en.wikipedia.org/wiki/ASCII_tab).
The songs and the format documentation are published as a [website](https://vaclavblazej.github.io/tabs/), built automatically from this repository.

*To report problems please open a [new issue](https://github.com/vaclavblazej/tabs/issues/new). I welcome pull requests with new songs (see requirement below).*

---

## New songs

To add a new song or propose changes [create a fork](https://github.com/vaclavblazej/tabs/fork), edit your version, and then create a pull request.

Songs are `.tab` files.
For consistency, follow the [tab format](docs/tab_format.md) and the [header reference](https://vaclavblazej.github.io/tabs/docs/tab-header.html) (schema: [docs/tab-header.schema.json](docs/tab-header.schema.json)).
An existing song in the same directory is a good model.

* Full songs go in the directory for their language under *songs* (English songs in *songs/english*).
* Melodies / solos (without the rest of the song) go in *melodies*.

## Symbols

Symbols for ASCII-tab from Wikipedia

```
Symbol 	Technique
h 	hammer on
p 	pull off
b 	bend string up
r 	release bend
/ 	slide up
\ 	slide down
v 	vibrato (sometimes written as ~)
t 	right hand tap
s 	legato slide
S 	shift slide
* 	natural harmonic
[n] 	artificial harmonic
n(n) 	tapped harmonic
tr 	trill
T 	tap
TP 	tremolo picking
PM 	palm muting (also written as _)
\n/ 	tremolo arm dip; n = amount to dip
\n 	tremolo arm down
n/ 	tremolo arm up
/n\ 	tremolo arm inverted dip
= 	hold bend; also acts as connecting device for hammers/pulls
<> 	volume swell (louder/softer)
x 	on rhythm slash represents muted slash
o 	on rhythm slash represents single note slash
·/. 	pick slide
```

## Guitar theory

* [Neck patterns](https://www.youtube.com/watch?v=uZg1p2GkUg0)
* [Chord names](https://www.pianochord.org/)

Given the main note of the major scale (1M) or of the minor scale (1m) the following pattern gives which chords are major, minor, or diminished.

```
A|-*m----*m-*M----*M---|
E|-1m----*d-1M---------|
```

C maj
```
  0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15
e|*--*-----5-----*-----*--1-----*-----*--4-----5-|
B|*--1-----*-----*--4-----5-----*-----*--1-----*-|
G|5-----*-----*--1-----*-----*--4-----5-----*----|
D|*-----*--4-----5-----*-----*--1-----*-----*--4-|
A|*-----*--1-----*-----*--4-----5-----*-----*--1-|
E|*--*-----5-----*-----*--1-----*-----*--4-----5-|
```

* maj - prima, tercie, kvinta
* min - tercie-1
* sus2 - tercie-2
* sus4 - tercie+1
* aug - kvinta+1
* dim - tercie-1, kvinta-1
* 7 - ++septima
* 7maj - ++septima+1
