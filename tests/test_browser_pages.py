"""The render worker gives memory back: a page of its own for each card, no browser while nobody asks. No real browser."""
import importlib.util, os, sys, tempfile, threading, time, types, unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("CARDMAKER_DATA", tempfile.mkdtemp())
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "webapp"))

LOG: list = []


class Page:
    def close(self): LOG.append("page closed")


class Browser:
    def new_page(self, **size): LOG.append("page"); return Page()
    def close(self): LOG.append("browser closed")


class Playwright:
    chromium = types.SimpleNamespace(launch=lambda **k: LOG.append("browser") or Browser())
    def __enter__(self): return self
    def __exit__(self, *a): pass


FAKE = {"playwright": types.ModuleType("playwright"), "playwright.sync_api": types.SimpleNamespace(sync_playwright=Playwright)}


class BrowserPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake = patch.dict(sys.modules, FAKE); cls.fake.start()   # the worker starts with the module
        # a copy of its own: in a full run another test has loaded `server`, and its worker has the real browser
        spec = importlib.util.spec_from_file_location("server_browser_pages", REPO / "webapp/server.py")
        cls.server = server = importlib.util.module_from_spec(spec); spec.loader.exec_module(server)
        cls.drawn = patch.object(server.render, "screenshot_card", side_effect=lambda card, page: cls.draw(card)); cls.drawn.start()

    @classmethod
    def tearDownClass(cls):
        cls.drawn.stop(); cls.fake.stop()

    def ask(self, draw=lambda card: "picture"):
        type(self).draw = staticmethod(draw)
        done = {"ev": threading.Event()}
        self.server.JOBS.put(({"id": "x", "template": next(iter(self.server.render.TEMPLATES))}, done))
        self.assertTrue(done["ev"].wait(10))
        return done

    def test_pages_browser_crash_and_idle(self):
        with patch.object(self.server, "BROWSER_IDLE_S", 0.5):
            self.assertEqual(["picture", "picture"], [self.ask()["img"], self.ask()["img"]])
            self.assertEqual(["browser"] + ["page", "page closed"] * 2, LOG)

            tries = []
            def crashes_once(card):
                tries.append(1)
                if len(tries) == 1: raise RuntimeError("Page crashed")
                return "second try"
            LOG.clear()
            with patch("traceback.print_exc"):
                done = self.ask(crashes_once)
            self.assertEqual("second try", done["img"]); self.assertNotIn("err", done)
            self.assertEqual(["page", "browser closed", "browser", "page", "page closed"], LOG)

            LOG.clear(); end = time.time() + 5
            while not LOG and time.time() < end: time.sleep(0.05)
            self.assertEqual(["browser closed"], LOG)
            self.assertEqual("picture", self.ask()["img"])   # and it comes back


if __name__ == "__main__":
    unittest.main()
