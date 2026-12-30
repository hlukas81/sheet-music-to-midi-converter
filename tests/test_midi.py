import copy
import importlib.util
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("midi", Path(__file__).resolve().parents[1] / "scripts/midi.py")
midi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(midi)

def fixture():
    # Isolated synthetic MIDI test events, not a musical work.
    source = {"page": 1, "system": 1, "measure": "1"}
    return {"version": 1, "title": "Test", "ppq": 960, "end_tick": 3840,
            "tempo": [{"tick": 0, "us_per_quarter": 500000}, {"tick": 1920, "us_per_quarter": 600000}],
            "meter": [{"tick": 0, "numerator": 4, "denominator": 4}],
            "key": [{"tick": 0, "fifths": -2, "minor": False}],
            "tracks": [{"id": "a", "name": "A", "notes": [{"tick": 960, "duration": 960, "pitch": 60, "source": source}]},
                       {"id": "b", "name": "B", "notes": [{"tick": 0, "duration": 320, "pitch": 40, "source": source}]}],
            "roles": {"melody": "a", "bass": "b"}, "source_reviewed": True, "unresolved": []}

def decode(data):
    assert data[:4] == b"MThd"
    length, fmt, count, ppq = struct.unpack(">IHHH", data[4:14])
    assert length == 6 and fmt == 1
    pos = 14
    tracks = []
    for _ in range(count):
        assert data[pos:pos + 4] == b"MTrk"
        size = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        cursor = pos + 8
        limit = cursor + size
        events = []
        tick = 0
        def read_vlq():
            nonlocal cursor
            val = 0
            while True:
                b = data[cursor]
                cursor += 1
                val = (val << 7) | (b & 127)
                if b < 128:
                    return val
        while cursor < limit:
            tick += read_vlq()
            status = data[cursor]
            cursor += 1
            if status == 255:
                kind = data[cursor]
                cursor += 1
                n = read_vlq()
                events.append((tick, status, kind, data[cursor:cursor+n]))
                cursor += n
            else:
                events.append((tick, status, data[cursor], data[cursor+1]))
                cursor += 2
        assert cursor == limit
        tracks.append(events)
        pos = limit
    assert pos == len(data)
    return ppq, tracks

class MidiTests(unittest.TestCase):
    def test_combined_and_split_synchronized(self):
        s = fixture()
        ppq, combined = decode(midi.encode(s))
        _, split = decode(midi.encode(s, {"a"}))
        self.assertEqual(ppq, 960)
        self.assertEqual(len(combined), 3)
        self.assertEqual(split, combined[:2])
        self.assertEqual([t[-1][0] for t in combined], [3840]*3)
        self.assertIn((960, 0x90, 60, 80), split[1])
        self.assertIn((1920, 0x80, 60, 0), split[1])
        self.assertIn((0, 0x91, 40, 80), combined[2])
        self.assertIn((1920, 255, 81, (600000).to_bytes(3, "big")), combined[0])

    def test_export_files_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "output"
            paths = midi.export(fixture(), out, True, ["melody", "bass"])
            self.assertEqual([p.name for p in paths], ["Test_Combined.mid", "Test_Melody.mid", "Test_Bass.mid"])
            self.assertTrue(all(decode(p.read_bytes())[1] for p in paths))
            with self.assertRaises(ValueError):
                midi.export(fixture(), out, True, [])

    def test_unresolved_blocks(self):
        s = fixture()
        s["unresolved"] = ["unreadable"]
        with self.assertRaises(ValueError): midi.validate(s)

    def test_review_required(self):
        s = fixture()
        s["source_reviewed"] = False
        with self.assertRaises(ValueError): midi.validate(s)

    def test_overlap_and_out_of_range(self):
        s = fixture()
        s["tracks"][0]["notes"].append(copy.deepcopy(s["tracks"][0]["notes"][0]))
        with self.assertRaises(ValueError): midi.validate(s)
        s["tracks"][0]["notes"].pop()
        s["tracks"][0]["notes"][0]["pitch"] = 128
        with self.assertRaises(ValueError): midi.validate(s)

    def test_bad_role(self):
        s = fixture()
        s["roles"]["harmony1"] = "missing"
        with self.assertRaises(ValueError): midi.validate(s)

    def test_velocity_combined_and_split(self):
        s = fixture()
        s["tracks"][0]["notes"][0]["velocity"] = 64
        s["tracks"][1]["notes"][0]["velocity"] = 96
        _, combined = decode(midi.encode(s))
        _, split = decode(midi.encode(s, {"a"}))
        self.assertIn((960, 0x90, 60, 64), combined[1])
        self.assertIn((0, 0x91, 40, 96), combined[2])
        self.assertIn((1920, 0x80, 60, 0), combined[1])
        self.assertEqual(split, combined[:2])

    def test_invalid_velocity(self):
        for value in (0, 128, -1, True, 64.0, "64", None):
            with self.subTest(value=value):
                s = fixture()
                s["tracks"][0]["notes"][0]["velocity"] = value
                with self.assertRaises(ValueError):
                    midi.validate(s)

    def test_vlq(self):
        self.assertEqual(midi.vlq(128), b"\x81\x00")
        self.assertEqual(midi.vlq(0x0fffffff), b"\xff\xff\xff\x7f")

    def test_chord_and_same_tick_retrigger(self):
        s = fixture()
        source = s["tracks"][0]["notes"][0]["source"]
        s["tracks"][0]["notes"] = [
            {"tick": 120, "duration": 120, "pitch": 60, "source": source},
            {"tick": 0, "duration": 240, "pitch": 64, "source": source},
            {"tick": 0, "duration": 120, "pitch": 60, "source": source},
        ]
        _, tracks = decode(midi.encode(s))
        note_events = [e for e in tracks[1] if e[1] != 255]
        self.assertCountEqual(note_events[:2], [(0, 0x90, 60, 80), (0, 0x90, 64, 80)])
        self.assertEqual(note_events[2:4], [(120, 0x80, 60, 0), (120, 0x90, 60, 80)])
        self.assertCountEqual(note_events[4:], [(240, 0x80, 60, 0), (240, 0x80, 64, 0)])

    def test_same_pitch_across_channels(self):
        s = fixture()
        s["tracks"][1]["notes"] = [copy.deepcopy(s["tracks"][0]["notes"][0])]
        _, combined = decode(midi.encode(s))
        _, bass = decode(midi.encode(s, {"b"}))
        self.assertIn((960, 0x90, 60, 80), combined[1])
        self.assertIn((960, 0x91, 60, 80), combined[2])
        self.assertEqual(bass, [combined[0], combined[2]])

    def test_partial_overlap_rejected(self):
        s = fixture()
        note = copy.deepcopy(s["tracks"][0]["notes"][0])
        note["tick"] += 100
        s["tracks"][0]["notes"].append(note)
        with self.assertRaises(ValueError):
            midi.validate(s)

    def test_conductor_metadata_and_trailing_rest(self):
        s = fixture()
        s["meter"].append({"tick": 1920, "numerator": 6, "denominator": 8})
        s["key"].append({"tick": 1920, "fifths": 3, "minor": True})
        _, tracks = decode(midi.encode(s))
        self.assertIn((0, 255, 88, bytes([4, 2, 24, 8])), tracks[0])
        self.assertIn((1920, 255, 88, bytes([6, 3, 24, 8])), tracks[0])
        self.assertIn((0, 255, 89, bytes([254, 0])), tracks[0])
        self.assertIn((1920, 255, 89, bytes([3, 1])), tracks[0])
        self.assertTrue(all(track[-1] == (3840, 255, 47, b"") for track in tracks))

    def test_channel_limit_and_percussion_channel_skipped(self):
        s = fixture()
        note = s["tracks"][0]["notes"][0]
        s["roles"] = {}
        s["tracks"] = [{"id": str(i), "name": str(i), "notes": [copy.deepcopy(note)]}
                       for i in range(15)]
        _, tracks = decode(midi.encode(s))
        channels = [next(e[1] & 15 for e in track if e[1] & 0xF0 == 0x90)
                    for track in tracks[1:]]
        self.assertEqual(channels, [i for i in range(16) if i != 9])
        s["tracks"].append({"id": "15", "name": "15", "notes": [copy.deepcopy(note)]})
        with self.assertRaises(ValueError):
            midi.validate(s)

    def test_malformed_score_boundaries(self):
        changes = [
            ("ppq", 0), ("ppq", 32768), ("ppq", True), ("end_tick", 0),
            ("tempo", []), ("tempo", [{"tick": 1, "us_per_quarter": 500000}]),
            ("meter", [{"tick": 0, "numerator": 4, "denominator": 3}]),
            ("key", [{"tick": 0, "fifths": 8, "minor": False}]),
            ("roles", {"melody": "a", "bass": "a"}), ("tracks", []),
        ]
        for field, value in changes:
            with self.subTest(field=field, value=value):
                s = fixture()
                s[field] = value
                with self.assertRaises(ValueError):
                    midi.validate(s)

    def test_out_of_bounds_note_time(self):
        for tick, duration in [(3840, 1), (3839, 2), (-1, 1), (0, 0)]:
            with self.subTest(tick=tick, duration=duration):
                s = fixture()
                s["tracks"][0]["notes"][0].update(tick=tick, duration=duration)
                with self.assertRaises(ValueError):
                    midi.validate(s)

    def test_invalid_export_creates_no_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "output"
            with self.assertRaises(ValueError):
                midi.export(fixture(), out, True, ["harmony1"])
            self.assertFalse(out.exists())
            with self.assertRaises(ValueError):
                midi.export(fixture(), out, True, ["melody", "melody"])
            self.assertFalse(out.exists())

    def test_duplicate_json_fields_and_size_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "score.json"
            path.write_text('{"version":1,"version":1}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate JSON field"):
                midi.load(path)
            with path.open("wb") as f:
                f.truncate(16_000_001)
            with self.assertRaisesRegex(ValueError, "exceeds"):
                midi.load(path)

    def test_cli_validation_and_export(self):
        import json

        script = Path(__file__).resolve().parents[1] / "scripts/midi.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            score = root / "score.json"
            score.write_text(json.dumps(fixture()), encoding="utf-8")
            valid = subprocess.run([sys.executable, str(script), "validate", str(score)],
                                   capture_output=True, text=True)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            out = root / "out"
            exported = subprocess.run([sys.executable, str(script), "export", str(score),
                                       str(out), "--combined", "--parts", "bass"],
                                      capture_output=True, text=True)
            self.assertEqual(exported.returncode, 0, exported.stderr)
            self.assertEqual({p.name for p in out.iterdir()}, {"Test_Combined.mid", "Test_Bass.mid"})
            self.assertEqual((out / "Test_Combined.mid").read_bytes(), midi.encode(fixture()))
            self.assertEqual((out / "Test_Bass.mid").read_bytes(), midi.encode(fixture(), {"b"}))
            score.write_text("{}", encoding="utf-8")
            invalid = subprocess.run([sys.executable, str(script), "validate", str(score)],
                                     capture_output=True, text=True)
            self.assertEqual(invalid.returncode, 1)
            self.assertIn("Error:", invalid.stderr)

if __name__ == "__main__":
    unittest.main()

