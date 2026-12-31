"""A matching outer box alone cannot detect face or costume pops at boundaries."""

from pathlib import Path
from statistics import mean
import sys
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from palette import frame
from validate import validate_neutral_transitions


class TransitionTests(unittest.TestCase):
    def setUp(self):
        self.sheet = Image.open(ROOT / "pets/eyjafjalla/spritesheet.webp").convert("RGBA")

    def test_front_actions_share_idle_entry_and_exit(self):
        validate_neutral_transitions(self.sheet)

    def test_walk_brings_feet_together_twice_on_a_level_baseline(self):
        for row in (1, 2):
            with self.subTest(row=row):
                spans, ground = [], []
                for col in range(8):
                    # Below the cape only the boots contribute to the silhouette.
                    boots = frame(self.sheet, row, col).crop((0, 187, 192, 208))
                    mask = boots.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
                    left, _, right, bottom = mask.getbbox()
                    spans.append(right - left)
                    ground.append(bottom)
                self.assertLessEqual(max(ground) - min(ground), 1)
                self.assertLess(max(spans[2], spans[6]), min(spans[0], spans[4]) * .75)
                self.assertLess(spans[7], min(spans[0], spans[4]))

    def test_wave_sweeps_outward_between_raised_poses(self):
        def palm_x(tile):
            xs = []
            for y in range(86, 115):
                for x in range(30, 66):
                    r, g, b, a = tile.getpixel((x, y))
                    if a > 230 and r > 235 and g > 205 and b > 180:
                        xs.append(x)
            self.assertTrue(xs, "Missing raised hand")
            return mean(xs)

        self.assertGreaterEqual(palm_x(frame(self.sheet, 3, 1)) - palm_x(frame(self.sheet, 3, 2)), 8)

    def test_face_change_with_unchanged_silhouette_is_rejected(self):
        tile = frame(self.sheet, 6, 5)
        before = tile.getchannel("A").getbbox()
        face = tile.crop((72, 76, 120, 104))
        tile.paste(face, (73, 76))
        self.assertEqual(before, tile.getchannel("A").getbbox())
        self.sheet.paste(tile, (5 * 192, 6 * 208))
        with self.assertRaisesRegex(AssertionError, "Neutral transition mismatch: 6/5"):
            validate_neutral_transitions(self.sheet)

    def test_neutral_cursor_pose_cannot_diverge_from_idle(self):
        tile = frame(self.sheet, 0, 6)
        r, g, b, a = tile.getpixel((96, 88))
        self.assertGreater(a, 0)
        tile.putpixel((96, 88), (max(0, r - 12), g, b, a))
        self.sheet.paste(tile, (6 * 192, 0))
        with self.assertRaisesRegex(AssertionError, "Neutral transition mismatch: 0/6"):
            validate_neutral_transitions(self.sheet)


if __name__ == "__main__":
    unittest.main()
