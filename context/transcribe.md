# Transcribe — only user-provided material

Read score-format.md for the canonical interchange structure. Inspect one page/system at a time; zoom/crop from supplied material where available without inventing content. Record actual visual evidence, not assumptions based on a song title or familiarity. Do not search for a score, fetch missing music or reconstruct an unreadable phrase.

1. Identify staff layout, clefs, key signatures, meter, pickup, tempo/directions, printed part/voice labels and transposition if explicit. Maintain clef/key/meter state and measure boundaries.
2. Read each actual notehead, octave, accidental, duration, dots, rests, beams, tuplets, ties and voice/stem assignment. Convert sounding pitch to MIDI (C4=60; account for explicitly established written-vs-sounding transposition). Reset accidentals according to notation and propagate ties correctly. Keep distinct voices, even when pitches cross. Omit rests from event arrays but preserve their timing and measure lengths.
3. Determine exact rational beat positions and durations before converting to integer ticks. Never silently round: choose a resolution that exactly represents the actual rhythms, within the schema limit. Preserve simultaneous notes and merge tied same-pitch durations only when the tie is visible/confirmed. Do not treat a slur as a tie.
4. Record each note's source page, system and measure; mark unclear pitches, rhythm, ties, parts or repeat instructions in unresolved. Use no guessed event for an unreadable note. If tempo is not stated, use a clearly disclosed 120 BPM default (or user-requested tempo), not a claim about the original score.
5. Do a second visual pass against the source, voice by voice. Compare note count, pitch, onset, duration, bars, simultaneous chords and missing rests. Resolve discrepancies from the visible source or ask for a focused retake. Structural validation is not a substitute for this visual pass.

If repeat signs/voltas, ambiguous continuation or multiple pages exist, load continuity before finalizing. Otherwise proceed directly to part choice (only if requested), then validation. Do not ask a user to transcribe every note if the image is readable.
