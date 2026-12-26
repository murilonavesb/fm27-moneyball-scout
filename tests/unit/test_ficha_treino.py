"""Ficha de treino de cada jogador, com bytes no mesmo formato do save."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scouting"))
import build_moneyball as bm


def marks(index, *v):
    return struct.pack("<IBI", index + 1, 1, len(v)) + struct.pack(f"<{len(v)}f", *v)


def weeks(index, *slots):
    return struct.pack("<II", index + 1, len(slots)) + b"".join(struct.pack("<4H", 0x8000 | 100 + 7 * i, 2027, 5, s) + bytes(15) for i, s in enumerate(slots))


class PlayerTraining(unittest.TestCase):
    own = {"a": 32289, "b": 33360, "c": 34242}

    def test_reads_marks_slot_and_group(self):
        data = b"\7" * 9 + struct.pack("<3I", 2, 32290, 33361) + b"\0" * 5 + marks(32289, 6.8, 0, 7.25, 8) + weeks(32289, 9, 10) + weeks(33360, 2 | 256)
        got = bm._parse_player_training(data, self.own)
        self.assertEqual(got["a"], {"notas": [6.8, None, 7.2, 8.0], "vaga": 10, "mentoria": ["b"]})
        self.assertEqual(got["b"], {"vaga": 2, "mentoria": ["a"]})
        self.assertEqual(got["c"], {})

    def test_group_with_a_stranger_is_ignored(self):
        self.assertEqual(bm._parse_player_training(struct.pack("<3I", 2, 32290, 99), self.own)["a"], {})

    def test_cut_section_does_not_break(self):
        data = marks(32289, 7, 7) + weeks(32289, 1, 2)
        for n in range(len(data)):
            bm._parse_player_training(data[:n], self.own)


if __name__ == "__main__":
    unittest.main()
