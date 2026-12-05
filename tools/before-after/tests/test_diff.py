import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from PIL import Image

from before_after import changed_blocks, compose, merge_blocks, row_hashes


def solid(rows, color=(255, 255, 255), width=20):
    return Image.new("RGB", (width, rows), color)


def stack(*parts):
    out = Image.new("RGB", (parts[0].width, sum(p.height for p in parts)))
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height
    return out


class Blocks(unittest.TestCase):
    def test_identical_images_have_no_blocks(self):
        a = stack(solid(50), solid(10, (200, 0, 0)), solid(50))
        self.assertEqual(changed_blocks(a, a.copy()), [])

    def test_inserted_block_is_one_block_and_rest_is_not_changed(self):
        before = stack(solid(100, (10, 10, 10)), solid(100, (50, 50, 50)))
        after = stack(solid(100, (10, 10, 10)), solid(30, (0, 0, 255)), solid(100, (50, 50, 50)))
        blocks = changed_blocks(before, after)
        self.assertEqual(len(blocks), 1)
        tag, i1, i2, j1, j2 = blocks[0]
        self.assertEqual(tag, "insert")
        self.assertEqual((j1, j2), (100, 130))
        self.assertEqual(i1, i2)

    def test_replaced_block_is_one_block(self):
        before = stack(solid(100, (10, 10, 10)), solid(20, (255, 0, 0)), solid(100, (50, 50, 50)))
        after = stack(solid(100, (10, 10, 10)), solid(20, (0, 255, 0)), solid(100, (50, 50, 50)))
        blocks = changed_blocks(before, after)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0][0], "replace")

    def test_two_far_apart_changes_are_two_blocks(self):
        base = [solid(300, (v, v, v)) for v in (10, 40, 70)]
        before = stack(base[0], solid(10, (255, 0, 0)), base[1], solid(10, (255, 0, 0)), base[2])
        after = stack(base[0], solid(10, (0, 255, 0)), base[1], solid(10, (0, 0, 255)), base[2])
        self.assertEqual(len(merge_blocks(changed_blocks(before, after), gap=60)), 2)

    def test_near_changes_merge(self):
        a = [("replace", 100, 110, 100, 110), ("replace", 130, 140, 130, 140)]
        self.assertEqual(merge_blocks(a, gap=60), [("replace", 100, 140, 100, 140)])

    def test_only_blank_rows_added_or_removed_is_not_a_change(self):
        top, bottom = solid(100, (10, 10, 10)), solid(100, (50, 50, 50))
        before = stack(top, solid(80), bottom)
        after = stack(top, solid(50), bottom)
        self.assertEqual(changed_blocks(before, after), [])
        self.assertEqual(changed_blocks(after, before), [])

    def test_different_widths_do_not_crash(self):
        self.assertIsInstance(changed_blocks(solid(40, width=20), solid(40, width=30)), list)


class Compose(unittest.TestCase):
    def test_compose_makes_one_image_with_both_sides(self):
        before = stack(solid(100), solid(100, (50, 50, 50)))
        after = stack(solid(100), solid(30, (0, 0, 255)), solid(100, (50, 50, 50)))
        block = changed_blocks(before, after)[0]
        img = compose(before, after, block, margin=20)
        self.assertGreater(img.width, 2 * before.width)
        self.assertLess(img.height, after.height)

    def test_row_hashes_length(self):
        self.assertEqual(len(row_hashes(solid(7))), 7)


if __name__ == "__main__":
    unittest.main()


class Snapshot(unittest.TestCase):
    def test_new_snapshot_keeps_the_pictures(self):
        import tempfile
        import before_after as ba

        tmp = tempfile.mkdtemp()
        os.environ["BEFORE_AFTER_HOME"] = tmp
        root = os.path.join(tmp, "repo")
        os.makedirs(root)
        subprocess = __import__("subprocess")
        subprocess.run(["git", "init", "-q"], cwd=root)
        open(os.path.join(root, "a.html"), "w").write("<p>x</p>")
        payload = {"session_id": "s"}
        out = os.path.join(ba.session_dir(payload), "out")
        os.makedirs(out)
        open(os.path.join(out, "keep.png"), "w").write("x")
        ba.snapshot(root, payload)
        self.assertTrue(os.path.exists(os.path.join(out, "keep.png")))
