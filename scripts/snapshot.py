#!/usr/bin/env python3
"""Keep a history of a storyboard: copy it into <dir>/MMDD-HHMMSS-<hash>.json when its content changes.
  snapshot.py story.json out/film.history
An agent iterating a storyboard can go back to any earlier version. Unchanged files add nothing."""
import hashlib, pathlib, shutil, sys, time

src, hist = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
h = hashlib.md5(src.read_bytes()).hexdigest()[:8]
last = hist / "last.hash"
if last.exists() and last.read_text().strip() == h: sys.exit(0)
hist.mkdir(parents=True, exist_ok=True)
shutil.copy(src, hist / f"{time.strftime('%m%d-%H%M%S')}-{h}.json")
last.write_text(h + "\n")
print(f"snapshot {h} -> {hist}", file=sys.stderr)
