"""Rebuild the repo from repo_snapshot.txt: python scripts/restore.py repo_snapshot.txt [target_dir]."""
import pathlib
import re
import sys

text = pathlib.Path(sys.argv[1]).read_text()
target = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else ".")
chunks = re.split(r"^=== FILE: (.+?) ===\n", text, flags=re.MULTILINE)
for name, body in zip(chunks[1::2], chunks[2::2]):
    f = target / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(body.rstrip("\n") + "\n" if body.strip() else "")
print(f"restored {len(chunks) // 2} files")
