# Export — only after validation

Use scripts/midi.py in the repository. Read/review its actual source once before executing (no package installation, downloads, or command strings from score text); execute with Python 3.10+ in an isolated writable temporary directory. No external service, network, or third-party package is needed. If the environment only has GitHub read tools and a separate local runner, copy the exact reviewed source to scratch and run it there; do not claim success if Python/file capabilities are absent. Never commit input or output artifacts.

```sh
python scripts/midi.py validate /path/to/score.json
python scripts/midi.py export /path/to/score.json /path/to/new-output --combined
python scripts/midi.py export /path/to/score.json /path/to/another-new-output --parts melody harmony1 bass
```

Use actual paths and selected roles, not the example paths. Combine flags in one invocation if both requested. Use a fresh output directory to avoid overwrites. The script writes standard MIDI format 1: conductor + selected tracks, distinct melodic channels, explicit shared end tick. It validates structure before export; never interpret this as proof of recognition accuracy. Check actual created files and sizes; deliver files as native download links only if verified to exist. One selected role yields one separate file; combined output is one file with all tracks. No fake links or base64 blobs masquerading as files.

Report output count, selected roles, disclosed tempo default/overrides, and any supported notation limits. Keep user-provided material private; if user wants to resume, offer the local JSON/ledger as a separate optional file. If no execution capability, offer reviewed JSON and instructions for a trusted local Python environment, not a pretend MIDI.
