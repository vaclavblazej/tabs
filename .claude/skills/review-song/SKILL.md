---
name: review-song
description: Help the owner review one song tab towards `complete`. Assess whether the song is well known enough for the collection, prepare suggestions for every todo and missing header field (capo, pitch, tuning, key, time, tempo, source, missing chords), have the owner confirm each, then apply only the confirmed ones. Use when the owner asks to review a song, continue the review, or do the "next song".
---

# Review a song

The owner reviews songs one at a time. You do the research and suggest
changes; the owner confirms or corrects them. Nothing goes into a file
without the owner's confirmation. Don't commit; the owner commits.

Read `AGENTS.md` and the parts of `docs/tab_format.md` you need before editing.

## 1. Pick the song

- If the owner names a song, use it (match the filename loosely).
- Otherwise take the first tab that isn't `complete`, skipping symlinks:

  ```sh
  for f in songs/czech/*.tab songs/english/*.tab extras/*/*.tab; do
    [ -L "$f" ] || grep -q '^  state: complete' "$f" || { echo "$f"; break; }
  done
  ```

## 2. Gather what's left

- Read the whole tab: header, `status.todo`, `source`, `media`, `notes`.
- Run `python3 scripts/check_headers.py "FILE"` and
  `python3 scripts/code/convert.py < "FILE" > /dev/null` (warnings on stderr).
- The work list = the todo items + checker warnings + format warnings.

## 3. Does the song belong here?

`songs/` holds only songs well known in Czechia: Czech/Slovak songs most
Czechs know, and English songs that are popular among Czechs (sung around
campfires, at parties, played on Czech radio). Fringe songs don't belong.
`extras/` (songs the owner likes that few others would look for, and
melodies for practicing) takes anything; skip this step for it.

Assess it from evidence: chart positions in Czechia (e.g. IFPI ČR / Rádio
Top 100), presence in Czech songbooks and chord sites (supermusic.cz,
pisnicky-akordy.cz, velkyzpevnik.cz, and how many versions and views the song
has there), radio airplay, view counts of the recordings. Give a short verdict
(well known / borderline / fringe) with the reasons. If it is borderline or
fringe, say so first, before any other suggestion, so the owner can decide
whether to keep it, move it to `extras/` or drop it. Never move or delete
a file yourself.

## 4. Research suggestions

For each item, find a suggestion and the evidence behind it. Use web search
and fetch pages (the `source` and `media` links first). Never invent a value.
If you find nothing reliable, say so and leave the item for the owner.

- **tempo / time**: tempo databases (e.g. songbpm, tunebat, getsongbpm),
  sheet music, other tabs. A chord without a duration mark lasts a whole
  bar (`.` = 2 beats, `;` = 3, `'` = 1, `"` = ½), so check the suggestion against
  how the tab uses duration marks. Watch for
  half/double-time and for 6/8 vs. 3/4. Say when sources disagree.
- **key**: the key the tab's chords are written in (usually the chord the
  song resolves to, often its first and last chord). Suggest it from the
  chords themselves, not from the recording's key.
- **capo / pitch / tuning**: find the recording's key (key databases, other
  tabs, tutorials) and compare it with the key the tab's chords are written
  in. Capo shifts the shapes up; pitch -1 means strings tuned a semitone down
  (Eb standard). Show the reasoning: "recording in F#m, tab in Em shapes →
  capo 2 or pitch …".
- **missing source**: search for the tab online (distinctive lyric lines plus
  "chords"/"akordy"; for Czech songs try e.g. supermusic.cz, pisnicky-akordy.cz,
  velkyzpevnik.cz). Suggest a source whose chords and lyrics match the file.
  If none matches, suggest a `note` and let the owner phrase it.
- **source `used` / `changes`**: compare the tab with the source page.
- **chords missing above lyrics**: suggest chords from the other occurrences
  of the same section in the file, or from the source. Show the exact lines
  with aligned chords.
- **"check copied chords"** and similar todos: compare with the source and
  list the differences.
- **missing artist**: find who wrote/performed it, or suggest `traditional`.
- **media**: if the tab has no recording, suggest one (the original studio
  version).
- **"review the whole tab against the recording"**: only the owner can do
  this by listening. Don't suggest removing it; ask the owner when everything
  else is done.

## 5. Present and confirm

Show a compact list: each item with the suggested value or edit, the source
link(s) and how sure you are. Then let the owner confirm, change or skip
each item (AskUserQuestion with up to 4 questions per call, or ask for a
reply to the numbered list). Include the media link so the owner can check
by ear.

## 6. Apply the confirmed changes

- Edit only what the owner confirmed. Follow `AGENTS.md`: keep whitespace and
  chord columns, YAML header order as in other files.
- Remove each todo item that is now done. Reword a partly done item to what
  is left.
- Set `state: complete` (and remove `todo`) only when the owner says the
  whole tab is checked and nothing is left. If only defaults were checked,
  keep `review`; if parts are known to be missing, `incomplete`.
- Run the checker and `convert.py` again; there must be no new warnings.
- Show `git diff --stat` and a short summary. Don't commit.

Then offer the next song.
