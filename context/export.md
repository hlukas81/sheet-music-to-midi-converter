# Export

**Stop unless the user has explicitly selected the combined file, named the separate parts, or both, and approved any omitted source material.** “Generate files” without named choices is insufficient. Do not export an unsolicited sample or automatically select every part. If omitted measures are authorized, confirm whether to close the timing gap or retain silence when ambiguous; apply the same choice to every track. Report all omissions.

Use the reviewed [scripts/midi.py](../scripts/midi.py) source, Python 3.10+ and private scratch files. No installs or network calls. If GitHub access is separate from execution, copy the exact reviewed script into scratch. The encoder validates the score automatically, including source-review flag and unresolved issues.

```sh
python scripts/midi.py export score.json new-output --combined
python scripts/midi.py export score.json new-output --parts melody harmony1 bass
```

Use actual paths and selected roles. Both flags may be used in one invocation. Use a new output directory; no overwrite. Errors: correct the relevant source/context issue and retry; never clear unresolved issues just to export.

Return only verified existing downloadable MIDI files, stating the roles and disclosed tempo defaults. One combined file includes all tracks; each selected part yields one synchronized file with the same tempo map and end tick. Visible dynamics are approximated using note-on velocity (default 80 when unmarked); report inferred hairpin endpoints. Sustained-note dynamics, pedal and articulation/slur performance are not encoded. If Python/file tools are unavailable, provide the reviewed JSON and local command instead of claiming files exist.
