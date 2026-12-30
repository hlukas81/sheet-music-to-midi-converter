import copy
import importlib.util
import struct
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

if __name__ == "__main__":
    unittest.main()
