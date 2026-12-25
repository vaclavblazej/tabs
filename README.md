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
* Songs I like that few others would look for go in *extras* under their language (*extras/czech*, *extras/english*).
* Melodies / solos (without the rest of the song) go in *extras/melodies*.

## Preview the website

Run `./run` with [`uv`](https://docs.astral.sh/uv/) installed. It opens the site in your browser and updates it whenever you save a file.

## Measure song layout

Run `python3 scripts/measure_layout.py` with `uv` and `agent-browser` installed.
Set up Chrome once with `agent-browser install`. The script builds a temporary
site and counts tabs fully visible on load. It also counts horizontal scrolling
in the tab and on the page.

| Device | Default browser viewports in CSS pixels |
|---|---|
| Phone | 360×680, 390×740, 414×800 |
| Tablet | 800×1180 portrait, 1280×700 landscape |
| Laptop | 1366×650, 1536×750, 3024×1964 |
| Desktop | 1920×920, 2560×1280, 3840×2160 (4K) |

The phone, tablet, and first two laptop presets use widths common in Czechia.
Their heights allow space for browser and system controls. The first two desktop
sizes are observed browser viewports. [Phone screens](https://gs.statcounter.com/screen-resolution-stats/mobile/czech-republic),
[tablet screens](https://gs.statcounter.com/screen-resolution-stats/tablet/czech-republic),
[desktop and laptop screens](https://gs.statcounter.com/screen-resolution-stats/desktop/czech-republic),
[browser viewport observations](https://screensize.net/reports/viewport-stats).

The 3024×1964 and 3840×2160 presets use the requested dimensions in CSS pixels.

Repeat `--viewport WIDTHxHEIGHT` to choose sizes, pass `--site DIR` to check
an existing build, or use `--json` to save results for comparison.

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
