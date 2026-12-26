"""Finished card pictures on disk: one folder per code version, with a size limit (swccg-guild/work#1855).

    <data>/cache/renders/<code version>/<key>.<format>  and  <key>.boxes.json

A deploy that changes how cards are drawn makes every older picture useless. They used to stay for ever:
4.5 GB on 26 Dec 2026. Now the server deletes the pictures of other versions when it starts, and the least
recently used ones when the folder grows over its limit. Every picture here can be drawn again.

Only this folder and the old flat files `r-<sha1>.*` are ever deleted. The other files in the cache folder
stay untouched: `up-*` are pictures people uploaded; `art-*`, `scan-*` and `sym-*` are downloaded or made once.
"""
from __future__ import annotations
import json, os, re, shutil, sys, tempfile, threading
from pathlib import Path

LIMIT = int(float(os.environ.get("CARDMAKER_RENDER_CACHE_MB") or 1024) * 1024 * 1024)
OLD_FLAT = re.compile(r"r-[0-9a-f]{40}\.(?:png|webp|boxes\.json)")


class RenderCache:
    def __init__(self, cache: Path, version: str, limit: int = LIMIT):
        if not re.fullmatch(r"[0-9a-zA-Z]{6,40}", version):
            raise ValueError("a code version is needed to name the cache folder")
        self.cache, self.root = Path(cache), Path(cache) / "renders"
        self.dir, self.limit, self.lock = self.root / version, limit, threading.Lock()
        self.dir.mkdir(parents=True, exist_ok=True)
        self.size = 0

    def clean(self) -> int:
        """At start: delete the pictures of other versions and the old flat ones. Returns the bytes freed."""
        freed = 0
        for p in list(self.root.iterdir()):
            if p == self.dir or p.is_symlink() or not p.is_dir():
                continue
            freed += sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
            shutil.rmtree(p, ignore_errors=True)
        with os.scandir(self.cache) as entries:
            old = [e for e in entries if OLD_FLAT.fullmatch(e.name) and e.is_file(follow_symlinks=False)]
        for e in old:
            freed += e.stat(follow_symlinks=False).st_size
            Path(e.path).unlink(missing_ok=True)
        for p in self.dir.glob(".part-*"):   # left by a process that was stopped while writing
            p.unlink(missing_ok=True)
        with self.lock:
            self._shrink()
        return freed

    def _paths(self, key: str, fmt: str) -> tuple[Path, Path]:
        return self.dir / f"{key}.{fmt}", self.dir / f"{key}.boxes.json"

    def get(self, key: str, fmt: str) -> tuple[bytes, dict] | None:
        picture, boxes = self._paths(key, fmt)
        try:
            data = picture.read_bytes()
            os.utime(picture)   # used now: goes last when room is needed
        except OSError:
            return None
        try:
            return data, json.loads(boxes.read_text())
        except (OSError, ValueError):
            return data, {}

    def put(self, key: str, fmt: str, data: bytes, boxes: dict) -> None:
        """Never fails a render: a full disk only means the picture is drawn again next time."""
        picture, box = self._paths(key, fmt)
        try:
            for path, content in ((box, json.dumps(boxes).encode()), (picture, data)):
                fd, tmp = tempfile.mkstemp(prefix=".part-", dir=self.dir)
                try:
                    with os.fdopen(fd, "wb") as f:
                        f.write(content)
                    os.replace(tmp, path)   # a reader sees the whole file or none
                except BaseException:
                    Path(tmp).unlink(missing_ok=True)
                    raise
                with self.lock:
                    self.size += len(content)
        except OSError as e:
            print("render cache: not saved:", e, file=sys.stderr)
        with self.lock:
            if self.size > self.limit:
                self._shrink()

    def _shrink(self) -> None:
        """Count the folder again; over the limit, delete the longest unused pictures down to 90 %."""
        sets: dict[str, list] = {}
        for p in self.dir.iterdir():
            if p.name.startswith("."):
                continue
            try:
                st = p.stat()
            except OSError:
                continue
            row = sets.setdefault(p.name.split(".", 1)[0], [0.0, 0, []])
            row[0], row[1] = max(row[0], st.st_mtime), row[1] + st.st_size
            row[2].append(p)
        self.size = sum(row[1] for row in sets.values())
        if self.size <= self.limit:
            return
        for _, size, files in sorted(sets.values(), key=lambda row: row[0]):
            if self.size <= self.limit * 0.9:
                break
            for p in files:
                p.unlink(missing_ok=True)
            self.size -= size
