"""Every module of ours that the service imports is in the image: .dockerignore leaves out what it does not name."""
import ast, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class DockerModules(unittest.TestCase):
    def test_imported_modules_are_let_in(self):
        allowed = {l[1:-3] for l in (REPO / ".dockerignore").read_text().split() if l.startswith("!") and l.endswith(".py")}
        todo, seen = [*(REPO / "webapp").glob("*.py"), REPO / "render.py", REPO / "build_vs.py"], set()
        while todo:
            for n in ast.walk(ast.parse(todo.pop().read_text(encoding="utf-8"))):
                for m in [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""] if isinstance(n, ast.ImportFrom) else []:
                    f = REPO / f"{m}.py"
                    if m not in seen and f.exists() and not (REPO / "webapp" / f"{m}.py").exists():
                        seen.add(m); todo.append(f)
        seen.discard("ovs_sets")   # only when build_vs.py runs as a script
        self.assertLessEqual(seen, allowed); self.assertIn("paint_mix", seen)


if __name__ == "__main__":
    unittest.main()
