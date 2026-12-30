# Score contract v1

Local JSON, not Git. Use exactly these fields (optional arrays may be omitted). Example is an empty data-shape illustration, not a valid score:

```json
{
  "version": 1,
  "title": "User's title",
  "ppq": 960,
  "end_tick": 0,
  "tempo": [],
  "meter": [],
  "key": [],
  "tracks": [],
  "roles": {},
  "unresolved": [],
  "source_reviewed": false
}
```

- ppq = integer pulses per quarter, 1..32767; 960 preferred where exact. Use a common resolution divisible by denominators of all observed durations/onsets (including tuplets). No float ticks.
- end_tick = final global score length (positive). All ticks are absolute from zero. Rests are gaps. Include trailing silence. Every separate file retains the same end.
- tempo = sorted objects {"tick":0,"us_per_quarter":500000}; mandatory tick 0, then actual changes. Values 1..16777215. Default 120 BPM is 500000, disclose if not printed; use exact microsecond integer rounded from known BPM where needed.
- meter = sorted objects {"tick":0,"numerator":4,"denominator":4}; mandatory tick 0; denominator power of two <=128. Do not silently assume unreadable meter.
- key = optional ordered {"tick":0,"fifths":0,"minor":false}; fifths -7..7. Only include known major/minor signatures; skip unsupported modes rather than fabricate.
- tracks = 1..15 distinct {"id":"v1","name":"Soprano","notes":[...]}; assign IDs stable across pages, notes carry sounding pitch. Each note is {"tick":0,"duration":960,"pitch":60,"source":{"page":1,"system":1,"measure":"1"}}. Source measure may be a printed label or sequential identifier. All note values integer, duration >0, MIDI pitch 0..127. No overlapping instances of identical pitch on one track; merge confirmed ties, otherwise retain distinct voices. Empty/silent tracks allowed only if identified in score. At least one note overall.
- roles = optional map of melody, harmony1, harmony2, harmony3, bass to unique track IDs. Only mapped existing nonempty tracks can be exported separately.
- unresolved = array of human-readable specific issues; must be empty to export. Do not delete unresolved items just to pass validation. source_reviewed true only after actual visual cross-check or checking exact user-provided notation; reset on content edits until reviewed. These fields are attestations, not proof.

Keep a separate compact measure ledger with page/system, measure ID, actual start/end ticks, expected meter duration, per-voice coverage (notes/rests), and pickup exceptions. For repeated passages record playback occurrence. It feeds semantic validation; do not embed extra data in the MIDI contract. User edits require revalidation.
