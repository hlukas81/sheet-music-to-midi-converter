# Validate — before every export

Confirm all requested pages are received and in order. Use the measure ledger to check expected durations (explicit pickups/partial bars are exceptions), each voice's onset/rest coverage, note durations, tuplets, accidentals, ties, voice crossings, end_tick, meter/tempo transitions, and any page/repeat continuation. Review actual visible source again wherever a discrepancy arose. If output split was requested, verify mappings correspond to actual score parts. Do not treat a meter-full sum of overlapping chord notes as voice duration.

Write only the validated score contract JSON to a private temporary working directory. Unresolved issues block generation. Give user a focused question/retake request with exact page, system and measure; never silently guess. Do not claim numerical recognition accuracy unless compared against independent ground truth.

Run the encoder's structural validation as described in export.md before writing MIDI. The validator checks data constraints, not image fidelity. If any check fails, return to the specific relevant layer rather than rereading all context. After passing, disclose defaults or unsupported metadata and ask for output choice only if not already given. No extra confirmation needed for a clear, supported choice.
