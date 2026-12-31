"""Write repo_snapshot.txt: every text source file preceded by '=== FILE: path ==='."""
import pathlib
import sys

SKIP = {".git", "__pycache__", ".pytest_cache", ".ruff_cache", "cassettes"}
root = pathlib.Path(".")
out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "repo_snapshot.txt")
parts = []
for p in sorted(root.rglob("*")):
    if p.is_file() and not (SKIP & set(p.parts)) and p != out and p.suffix in {
            ".py", ".yaml", ".yml", ".md", ".txt", ".json", ".toml", "", ".example"} and p.stat().st_size < 300_000:
        parts.append(f"=== FILE: {p} ===\n{p.read_text()}")
out.write_text("\n".join(parts))
print(f"{len(parts)} files -> {out}")
