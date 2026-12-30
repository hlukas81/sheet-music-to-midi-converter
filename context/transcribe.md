# Transcribe and check the source

Inspect each page/system, zooming as needed. Read actual clefs, key, meter, tempo, part/stem labels, sounding pitches (C4=60), accidentals, rests, chords, note lengths, dots, tuplets, ties and visible dynamics (including hairpins). Preserve voice identity, crossings, pickups and simultaneous notes. Reset accidentals correctly. Distinguish ties from slurs; merge only confirmed tied notes. Account for explicit transposing instruments. Use a shared absolute timeline, not independently concatenated tracks. Use exact rational durations, then integer ticks at a resolution that represents them exactly.

**Dynamics:** Map explicit ppp/pp/p/mp/mf/f/ff/fff to approximate MIDI velocities 24/36/48/64/80/96/112/124. Carry the level forward until changed; default to 80 if unmarked. Respect explicit staff/voice scope; shared piano markings apply to both hands unless indicated otherwise. For a visible crescendo/diminuendo, interpolate linearly across its span at each note onset toward the next explicit dynamic; if no endpoint is marked, move one level in the indicated direction and disclose the approximation. Do not invent hairpins or accents; do not change pitch, rhythmic timing or note-off durations to simulate dynamics. Never use velocity 0 for a note-on.

Cross-check each voice against the source a second time: pitches, rhythm, rest coverage, measure durations (pickup exceptions), page order, end position, dynamic scope and changes. For chords check elapsed time, not the sum of simultaneous notes. Resolve unclear notes or passages with specific page/system/measure questions or retakes. Do not invent events; unresolved issues block export. If the user explicitly authorizes omitting unreadable measures, exclude them from the agreed scope, record the omission, and flag any ambiguous timing (close the gap or leave silence) for the user. Do not treat an omitted measure as transcribed. If no printed tempo, use 120 BPM or the user's preference and disclose it. Keep a compact record of measure positions and unresolved issues while working; no separate ledger file required.

## Local JSON contract (version 1)

Create one JSON object containing:

- `version`: 1; `title`: nonblank text; `ppq`: integer 1–32767, prefer 960 if all rhythms exact; `end_tick`: positive global length including trailing rests. All ticks absolute from zero.
- `tempo`: ordered objects e.g. `{"tick":0,"us_per_quarter":500000}` (120 BPM); mandatory at tick zero; subsequent changes as shown/confirmed; values 1–16777215.
- `meter`: ordered objects e.g. `{"tick":0,"numerator":4,"denominator":4}`; mandatory at zero. Denominator power of two ≤128. Do not guess unreadable meter.
- Optional `key`: ordered `{"tick":0,"fifths":0,"minor":false}` objects (fifths −7…7); only known major/minor signatures.
- `tracks`: 1–15 objects `{"id":"v1","name":"Soprano","notes":[]}`; stable unique IDs. Each note: `{"tick":0,"duration":960,"pitch":60,"source":{"page":1,"system":1,"measure":"1"}}`. Integer ticks/duration/pitch; positive duration, pitch 0–127; no identical-pitch overlap within a track. Optional note field `velocity` is integer 1–127; omit for default 80. Rests are gaps; at least one note overall.
- Optional `roles`: role-to-track-ID mapping, e.g. `{"melody":"v1"}`; allowed keys melody, harmony1, harmony2, harmony3, bass. Only existing distinct nonempty tracks.
- `unresolved`: list of issue descriptions, empty only after resolution; `source_reviewed`: true only after checking the actual supplied source. Reset review on note edits. Structural validation does not establish transcription accuracy.

Store only the final reviewed JSON locally. Route to output selection when ready.
