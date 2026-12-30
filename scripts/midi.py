"""Offline MIDI encoder for the version-1 score contract; standard library only."""
import argparse
import json
import re
import struct
import sys
from pathlib import Path
from typing import Any

ROLES = {"melody": "Melody", "harmony1": "Harmony1", "harmony2": "Harmony2",
         "harmony3": "Harmony3", "bass": "Bass"}
CHANNELS = [n for n in range(16) if n != 9]
MAX_TICK = 0x0FFFFFFF

Score = dict[str, Any]
Event = tuple[int, int, bytes]

def require(ok: object, message: str) -> None:
    if not ok:
        raise ValueError(message)

def integer(value: Any, lo: int, hi: int, field: str) -> int:
    require(type(value) is int and lo <= value <= hi, f"Invalid {field}: expected integer {lo}..{hi}")
    return value

def fields(obj: Any, mandatory: tuple[str, ...], optional: tuple[str, ...] = ()) -> None:
    require(isinstance(obj, dict), "Expected object")
    require(set(mandatory) <= obj.keys() <= set(mandatory) | set(optional),
            f"Invalid fields; expected {mandatory}, optionally {optional}")

def sequence(value: Any, field: str) -> list[Any]:
    require(isinstance(value, list), f"{field} must be a list")
    return value

def label(value: Any, field: str) -> None:
    require(isinstance(value, str) and 0 < len(value.strip()) <= 200, f"Invalid {field}")

def validate(score: Any) -> Score:
    fields(score, ("version", "title", "ppq", "end_tick", "tempo", "meter", "tracks",
                   "unresolved", "source_reviewed"), ("key", "roles"))
    integer(score["version"], 1, 1, "version")
    label(score["title"], "title")
    integer(score["ppq"], 1, 32767, "ppq")
    end = integer(score["end_tick"], 1, MAX_TICK, "end_tick")
    require(score["source_reviewed"] is True, "Source review required")
    require(score["unresolved"] == [], "Unresolved transcription issues block export")
    for kind, specs in (
        ("tempo", ("tick", "us_per_quarter")),
        ("meter", ("tick", "numerator", "denominator")),
        ("key", ("tick", "fifths", "minor")),
    ):
        events = sequence(score.get(kind, []), kind)
        if kind != "key":
            require(bool(events), f"{kind} requires a tick-zero marker")
        previous = -1
        for event in events:
            fields(event, specs)
            tick = integer(event["tick"], 0, end - 1, kind + " tick")
            require(tick > previous, f"{kind} ticks must be unique and ordered")
            if previous == -1 and kind != "key":
                require(tick == 0, f"{kind} must start at zero")
            previous = tick
            if kind == "tempo":
                integer(event["us_per_quarter"], 1, 16777215, "tempo")
            elif kind == "meter":
                integer(event["numerator"], 1, 255, "meter numerator")
                d = integer(event["denominator"], 1, 128, "meter denominator")
                require(d & (d - 1) == 0, "Meter denominator must be a power of two")
            else:
                integer(event["fifths"], -7, 7, "key fifths")
                require(type(event["minor"]) is bool, "Key minor must be boolean")
    tracks = sequence(score["tracks"], "tracks")
    require(1 <= len(tracks) <= len(CHANNELS), "Expected 1..15 tracks")
    ids, playable = set(), set()
    for track in tracks:
        fields(track, ("id", "name", "notes"))
        label(track["id"], "track id")
        label(track["name"], "track name")
        require(track["id"] not in ids, "Duplicate track ID")
        ids.add(track["id"])
        intervals: dict[int, list[tuple[int, int]]] = {}
        for note in sequence(track["notes"], "notes"):
            fields(note, ("tick", "duration", "pitch", "source"), ("velocity",))
            t = integer(note["tick"], 0, end - 1, "note tick")
            length = integer(note["duration"], 1, end - t, "note duration")
            pitch = integer(note["pitch"], 0, 127, "pitch")
            integer(note.get("velocity", 80), 1, 127, "velocity")
            source = note["source"]
            fields(source, ("page", "system", "measure"))
            integer(source["page"], 1, 1000000, "source page")
            integer(source["system"], 1, 1000000, "source system")
            label(source["measure"], "source measure")
            intervals.setdefault(pitch, []).append((t, t + length))
        if intervals:
            playable.add(track["id"])
        for spans in intervals.values():
            spans.sort()
            require(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])),
                    f'Overlapping same-pitch notes in {track["id"]}')
    require(bool(playable), "No notes to export")
    roles = score.get("roles", {})
    require(isinstance(roles, dict) and roles.keys() <= ROLES.keys(), "Unknown role")
    require(all(isinstance(v, str) and v in playable for v in roles.values()),
            "Roles must identify existing nonempty tracks")
    require(len(set(roles.values())) == len(roles), "One track cannot map to multiple roles")
    return score

def vlq(n: int) -> bytes:
    integer(n, 0, MAX_TICK, "MIDI delta")
    result = [n & 127]
    while n >> 7:
        n >>= 7
        result.insert(0, (n & 127) | 128)
    return bytes(result)

def meta(kind: int, data: bytes) -> bytes:
    return bytes([255, kind]) + vlq(len(data)) + data

def chunk(events: list[Event], end: int, name: str) -> bytes:
    ordered = [(0, -1, meta(3, name.encode("utf-8")))] + events
    ordered.sort(key=lambda e: (e[0], e[1]))
    last = 0
    data = bytearray()
    for tick, _, payload in ordered:
        data.extend(vlq(tick - last) + payload)
        last = tick
    data.extend(vlq(end - last) + meta(47, b""))
    return b"MTrk" + struct.pack(">I", len(data)) + bytes(data)

def encode(score: Score, selected: set[str] | None = None) -> bytes:
    validate(score)
    end = score["end_tick"]
    conductor: list[Event] = []
    for e in score["tempo"]:
        conductor.append((e["tick"], 0, meta(81, e["us_per_quarter"].to_bytes(3, "big"))))
    for e in score["meter"]:
        conductor.append((e["tick"], 1, meta(88, bytes([e["numerator"], e["denominator"].bit_length() - 1, 24, 8]))))
    for e in score.get("key", []):
        conductor.append((e["tick"], 2, meta(89, struct.pack("bB", e["fifths"], int(e["minor"])))))
    chunks = [chunk(conductor, end, "Conductor")]
    for channel, track in zip(CHANNELS, score["tracks"]):
        if selected is not None and track["id"] not in selected:
            continue
        events: list[Event] = []
        for n in track["notes"]:
            events.append((n["tick"], 1, bytes([0x90 | channel, n["pitch"], n.get("velocity", 80)])))
            events.append((n["tick"] + n["duration"], 0, bytes([0x80 | channel, n["pitch"], 0])))
        chunks.append(chunk(events, end, track["name"]))
    require(len(chunks) > 1, "No selected tracks")
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), score["ppq"]) + b"".join(chunks)

def export(score: Score, output: str | Path, combined: bool, roles: list[str]) -> list[Path]:
    validate(score)
    require(combined or roles, "Choose --combined or --parts")
    require(len(roles) == len(set(roles)), "Duplicate selected role")
    mapping = score.get("roles", {})
    require(all(r in mapping for r in roles), "Selected role not available")
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", score["title"]).strip("_-")[:80] or "Score"
    files: dict[str, bytes] = {}
    if combined:
        files[stem + "_Combined.mid"] = encode(score)
    for role in roles:
        files[stem + "_" + ROLES[role] + ".mid"] = encode(score, {mapping[role]})
    output = Path(output)
    require(not output.exists() and not output.is_symlink(), "Choose a new output directory")
    output.mkdir()
    for name, data in files.items():
        path = output / name
        with path.open("xb") as f:
            f.write(data)
    return [output / n for n in files]

def load(path: str | Path) -> Any:
    path = Path(path)
    require(path.stat().st_size <= 16_000_000, "Score JSON exceeds 16 MB")
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj = {}
        for k, v in pairs:
            require(k not in obj, f"Duplicate JSON field: {k}")
            obj[k] = v
        return obj
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("validate")
    check.add_argument("score")
    write = sub.add_parser("export")
    write.add_argument("score")
    write.add_argument("output")
    write.add_argument("--combined", action="store_true")
    write.add_argument("--parts", nargs="+", choices=tuple(ROLES), default=[])
    args = parser.parse_args()
    try:
        score = validate(load(args.score))
        if args.command == "validate":
            print("Structure valid; this does not establish transcription accuracy.")
        else:
            for path in export(score, args.output, args.combined, args.parts):
                print(f"{path} ({path.stat().st_size} bytes)")
    except (ValueError, OSError, UnicodeError, RecursionError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

