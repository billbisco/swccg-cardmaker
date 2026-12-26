"""The cache of finished pictures: old versions go, the limit holds, uploads are never touched (swccg-guild/work#1855)."""
import contextlib, io, os, sys, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "webapp"))
import render_cache  # noqa: E402
from render_cache import RenderCache  # noqa: E402

NOW, OLD = "abcdef012345", "0123456789ab"


class RenderCacheTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.cache = Path(t.name) / "cache"; self.cache.mkdir()

    def files(self):
        return sorted(str(p.relative_to(self.cache)) for p in self.cache.rglob("*") if p.is_file())

    def test_picture_and_places_come_back(self):
        c = RenderCache(self.cache, NOW)
        self.assertIsNone(c.get("k", "webp"))
        c.put("k", "webp", b"picture", {"w": 1})
        self.assertEqual((b"picture", {"w": 1}), c.get("k", "webp"))
        self.assertIsNone(c.get("k", "png"))
        self.assertIsNone(RenderCache(self.cache, OLD).get("k", "webp"))   # another version never sees it

    def test_start_deletes_other_versions_and_old_flat_files_only(self):
        keep = ["up-0123456789abcdef.img", "art-decipher-orig-1_1.png", "scan-Premiere_1.gif", "sym-abc.png",
                "r-notes.txt", "r-" + "a" * 40 + ".txt"]
        for name in keep + ["r-" + "a" * 40 + ".webp", "r-" + "a" * 40 + ".boxes.json", "r-" + "b" * 40 + ".png"]:
            (self.cache / name).write_bytes(b"12345")
        RenderCache(self.cache, OLD).put("old", "webp", b"old picture", {})
        c = RenderCache(self.cache, NOW); c.put("new", "webp", b"new picture", {})
        self.assertEqual(15 + len(b"old picture") + 2, c.clean())
        self.assertEqual(sorted(keep + [f"renders/{NOW}/new.boxes.json", f"renders/{NOW}/new.webp"]), self.files())
        self.assertEqual(len(b"new picture") + 2, c.size)
        self.assertEqual(0, c.clean())

    def test_a_link_in_the_folder_is_not_followed(self):
        other = self.cache.parent / "elsewhere"; other.mkdir(); (other / "file").write_text("x")
        c = RenderCache(self.cache, NOW); (c.root / "link").symlink_to(other, target_is_directory=True)
        c.clean()
        self.assertTrue((other / "file").exists())

    def test_limit_deletes_the_longest_unused_with_their_places(self):
        up = self.cache / "up-1.img"; up.write_bytes(b"x" * 5000)
        c = RenderCache(self.cache, NOW, limit=1000)
        for n in range(9):
            c.put(f"k{n}", "webp", b"x" * 100, {})
            for p in c.dir.glob(f"k{n}.*"):
                os.utime(p, (1000 + n, 1000 + n))
        self.assertIsNotNone(c.get("k0", "webp"))   # used again: the newest now
        c.put("last", "webp", b"x" * 100, {})
        self.assertLessEqual(c.size, 900)
        self.assertEqual(c.size, sum(p.stat().st_size for p in c.dir.iterdir()))
        self.assertIsNotNone(c.get("k0", "webp")); self.assertIsNotNone(c.get("last", "webp"))
        self.assertIsNone(c.get("k1", "webp")); self.assertFalse((c.dir / "k1.boxes.json").exists())
        self.assertTrue(up.exists())

    def test_a_thousand_pictures_stay_under_the_limit(self):
        c = RenderCache(self.cache, NOW, limit=50_000)
        for n in range(1000):
            c.put(f"k{n}", "webp", b"x" * 500, {"n": n})
        self.assertLessEqual(sum(p.stat().st_size for p in c.dir.iterdir()), 50_000)

    def test_full_disk_does_not_fail_the_picture(self):
        c = RenderCache(self.cache, NOW)
        with patch.object(render_cache.os, "replace", side_effect=OSError("No space left")), \
                contextlib.redirect_stderr(io.StringIO()):
            c.put("k", "webp", b"picture", {})
        self.assertIsNone(c.get("k", "webp")); self.assertEqual([], self.files())

    def test_readers_and_writers_together(self):
        c = RenderCache(self.cache, NOW, limit=3000); bad = []
        def work(t):
            for n in range(150):
                key = f"k{n % 12}"
                c.put(key, "webp", key.encode() * 60, {"key": key})
                hit = c.get(key, "webp")
                if hit and (hit[0] != key.encode() * 60 or hit[1] not in ({}, {"key": key})):
                    bad.append(hit)
        threads = [threading.Thread(target=work, args=(t,)) for t in range(6)]
        [t.start() for t in threads]; [t.join() for t in threads]
        self.assertEqual([], bad)
        c.clean(); self.assertLessEqual(c.size, 3000)

    def test_a_version_that_is_no_plain_name_is_refused(self):
        for version in ("", "..", "a/b", "../../up"):
            with self.assertRaises(ValueError):
                RenderCache(self.cache, version)


if __name__ == "__main__":
    unittest.main()
