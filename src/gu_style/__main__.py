"""python3 -m gu_style check|css|reset FILE   (reset keeps a backup)"""
import os
import sys

from . import Store, generate

if len(sys.argv) != 3 or sys.argv[1] not in ("check", "css", "reset"):
    sys.exit(__doc__)
cmd, path = sys.argv[1:]
s = Store(path)
for p in s.problems:
    print("warning:", p, file=sys.stderr)
if cmd == "css":
    print(generate(s.data)["css"], end="")
elif cmd == "reset":
    if os.path.exists(path):
        import shutil
        shutil.copy2(path, path + ".before-reset")
    s.reset()
    s.save()
