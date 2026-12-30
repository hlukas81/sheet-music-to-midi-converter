# Archived: original Android plan

Superseded for runtime use by the context-first workflow. Kept for historical reference only.

# Sheet to MIDI — project plan

Status: Planning only (2026-12-29). Private GitHub repository: hlukas81/sheet-music-to-midi-converter. No app, security audit, or recognition benchmark has been completed.

## Product goal
Build a simple Android application that photographs one or more pages of user-provided printed sheet music, recognizes the notes and preserves musical timing, then exports one combined MIDI file or up to five separate synchronized musical parts. No accounts, subscriptions, advertising, or network-dependent processing.

## User workflow
1. Enter a song name and choose the number of pages to scan (minimum one; allow adjustment).
2. Capture each page with the phone camera; show progress (e.g. page 2 of 3). Crop, straighten, review, retake, reorder, or remove pages before recognition.
3. Recognize the pages in sequence, reporting progress and incomplete recognition explicitly.
4. Review detected voices/parts and, when necessary, correct their assignments. Offer a simple optional playback preview.
5. Select combined MIDI or separate files. For separate files, show normal, readable checkboxes for Melody, Harmony 1, Harmony 2, Harmony 3, and Bass. Selected labels must never be struck through. Clearly indicate unavailable or ambiguous parts and show the output count.
6. Generate and save/share the selected standard .mid files through Android's storage access framework. Suggested names: Song_Melody.mid, Song_Harmony1.mid, Song_Harmony2.mid, Song_Harmony3.mid, Song_Bass.mid.

## Music behavior
- Preserve original pitch, rhythm, tempo changes, rests, accidentals, key, meter, ties, and measure ordering to the extent recognized; handle repeat structures explicitly. Use a shared timeline so separately exported parts align, including initial silence.
- Prefer score-defined parts, staves and voice IDs over simplistic high/low pitch sorting; support voice crossing and multi-voice staves. If roles are ambiguous, allow assignment rather than labeling guesses as certain.
- Only extract notes present in the submitted source; do not invent harmonies or fill missing notation. Flag uncertain or unsupported passages.
- First version prioritizes printed Western notation, especially vocal or hymn-style arrangements and straightforward multi-voice scores. Handwriting and complex piano/orchestral scores are not promised; confirm actual target repertoire before locking scope.
- Internal representation: MusicXML or equivalent typed score model; explicit timing and voice identity. MIDI output should use standard SMF with correct tempo, note events, and duration; combined output can retain separate tracks.

## Architecture proposal
- Native Android UI and camera capture (CameraX or Android platform camera); simple three-stage scan, review, export experience.
- Local image preparation and OMR inference; evaluate a mobile-compatible engine before finalizing implementation.
- Parse and validate recognized score data, combine pages, map roles, then encode MIDI locally.
- Local temporary app-private files; user-controlled save location; delete captured images on request or after export according to a clear retention policy.
- Avoid a backend, login, external AI service, and broad storage permissions.
- Do not adopt an upstream app's UI wholesale; reuse reviewed recognition code only where appropriate.

## Candidate open-source projects
- Andromr: https://github.com/aicelen/Andromr — Android, multi-page scanning and MusicXML output, AGPL-3.0. A useful Android integration reference. Its build configuration currently includes INTERNET permission and Google Play Services ML Kit document scanner. Investigate/replace those dependencies rather than assuming offline claims are sufficient.
- homr: https://github.com/liebharc/homr — phone-photo-to-MusicXML recognition; evaluate mobile inference through Andromr. Review the exact source and model-weight/training-data licenses, including upstream LICENSE_FAQ.md, before selection or distribution.
- Audiveris: https://github.com/Audiveris/audiveris — AGPL-3.0 desktop OMR, useful as a comparison baseline; not a drop-in Android engine. Its official repository warns against unrelated audiveris.com and audiveris.net impersonation sites and potentially malicious installers. Do not visit or download from those sites.
- Oemer: https://github.com/BreezeWhite/oemer — Python OMR research/engine and baseline; not a direct Android integration. Review dependencies/checkpoint sources before any execution.
- Andromr's build instructions: https://github.com/aicelen/Andromr/blob/main/BUILDING.md
- Andromr build configuration: https://github.com/aicelen/Andromr/blob/main/buildozer.spec
- Android CameraX: https://developer.android.com/media/camera/camerax

These are verified source-project locations, not malware-free certifications. No dependency is approved yet. Use original, user-provided, or appropriately identified public-domain test scores only.

## Mandatory security gate
- Review source and build scripts before running them; isolate the build in a clean environment without personal credentials, signing keys, or other sensitive files.
- Pin upstream commits, dependencies, toolchain, and model hashes; obtain from verified official sources, document provenance and licenses, and inventory transitive dependencies. Scan for known vulnerabilities and suspicious behavior. Treat model artifacts as untrusted input.
- No INTERNET permission in the final merged Android manifest; verify that dependencies do not reintroduce it. Replace dynamic network-dependent scanning/model downloads; bundle verified model assets. No analytics, advertisements, or telemetry. No location, contacts, SMS, or unrelated permissions.
- Validate image and MusicXML parsing (size limits, malformed input, external entity resolution disabled, safe file paths). Test crash and low-memory behavior. Do not run scripts from unknown download sites.
- Build and test offline on an emulator and then a test phone, including airplane-mode scan/export and inspection of network activity and final permissions. Measure cold start, processing time, memory, accuracy, and APK size.
- Sign our own APK with a user-controlled signing key. Keep credentials and keys out of Git. Supply build provenance, APK SHA-256, dependency inventory and a release checklist. Open source and scans reduce risk, not eliminate it.
- Check all licenses before redistribution; confirm whether project will remain personal/private or later be distributed and under what license.

## Milestones
0. Private GitHub repository and initial plan (this commit). No upstream code or executables until reviewed.
1. Security and license evaluation: choose pinned candidate; review source/build/model provenance and assess whether a zero-network Android implementation is feasible. Record decision and risks.
2. Recognition proof of concept: scan synthetic/original or identified public-domain one- and multi-page scores on an emulator/test phone. Compare detected pitches, durations, voice assignments and missed notes to reference MusicXML. Establish realistic accuracy/latency targets from measurements.
3. Build MIDI core: deterministic fixtures, shared timing, correct note on/off, tempo, rests, ties, voices; verify combined and individual exports can be imported and stay synchronized. Test ambiguous parts and malformed XML.
4. Build minimal native Android capture/review/export screens, normal checkboxes, progress/errors/retakes, local storage and sharing.
5. Integrate reviewed OMR code and models; test from scan to MIDI offline. Measure device-specific limitations; fix critical issues before release.
6. Final security/release gate: clean signed build, manifest scrutiny, vulnerability checks, license notices, APK hash and install instructions. No release until security risks and recognition limitations are documented.

## Acceptance criteria
- One or more pages scanned in the user-selected order; individual retakes supported.
- Real recognition, not placeholder or fabricated notes. Clear errors and uncertain results.
- User can export a combined file or select any detected subset of melody, up to three harmonies, and bass. Selected checkbox labels remain readable.
- Exported MIDI files align on a common timeline and open in independent MIDI software.
- Full scan-to-export operation in airplane mode, with no Internet permission in the final manifest and no accounts.
- Tested against known reference scores and reviewed before an installable APK is supplied.

## Open decisions
- Primary intended repertoire (hymns/choir, piano, or general scores).
- Supported Android versions and actual test phones.
- Recognition engine and model license selection after audit.
- Accuracy targets and whether a minimal manual correction interface is needed.
- Distribution and licensing intent; private repository for planning by default.
