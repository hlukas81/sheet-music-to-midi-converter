# Sheet Music to MIDI — bring your own LLM

Turn photographs of sheet music you provide into synchronized MIDI files, without installing a dedicated app.

**Start:** connect an image-capable LLM with file/code execution to this repository and say:

> Read AGENTS.md and follow its routing instructions. I want to convert sheet music to MIDI.

Upload or photograph your pages in your LLM interface. Choose one combined MIDI file or select individual Melody, Harmony 1, Harmony 2, Harmony 3 and Bass files as available. The LLM reads only the context needed for the current operation. GitHub holds instructions and the MIDI encoder, not your scores.

No account, hosting or paid processing service is provided by this project. Your LLM may process images in the cloud; check its privacy settings. If your LLM cannot read images or execute code, it cannot complete the whole workflow. Repository access is required while private.

## Scope and status

- Context-first workflow; printed Western notation initially.
- Dependency-free Python MIDI validation and export; no package install or network calls needed for the encoder.
- Recognition quality depends on the LLM; real-image recognition has not yet been benchmarked.
- [AGENTS.md](AGENTS.md) is the only runtime entry point.
- The original Android plan is archived under [docs/android-plan.md](docs/android-plan.md); do not load it for conversions.
- [Maintainer test notes](docs/testing.md) are not runtime context.
