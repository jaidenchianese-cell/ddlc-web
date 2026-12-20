#!/usr/bin/env python3
"""
Unpack a DDLC (Ren'Py 6.99.x) install: extract all .rpa archives into game/,
move the .rpa files to a backup folder, then decompile .rpyc -> .rpy with unrpyc.

Usage (inside the folder that contains DDLC.sh and game/):
    python3 unpack_ddlc.py [path/to/DDLC-1.1.1-pc]

Needs: python3, git, and internet access (only for the unrpyc download).
"""
import os, sys, zlib, pickle, shutil, subprocess

root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
game = os.path.join(root, "game")
backup = os.path.join(root, "..", "rpa-backup")
assert os.path.isdir(game), f"no game/ folder in {root}"


def extract(path, outdir):
    with open(path, "rb") as f:
        header = f.readline().split()
        assert header[0] == b"RPA-3.0", header
        offset, key = int(header[1], 16), int(header[2], 16)
        f.seek(offset)
        index = pickle.loads(zlib.decompress(f.read()), encoding="latin1")
        count = 0
        for name, entries in index.items():
            e = entries[0]
            off, length, prefix = e if len(e) == 3 else (*e, b"")
            off ^= key
            length ^= key
            if isinstance(prefix, str):
                prefix = prefix.encode("latin1")
            f.seek(off)
            data = prefix + f.read(length - len(prefix))
            assert len(data) == length, (name, len(data), length)
            dest = os.path.abspath(os.path.join(outdir, name))
            assert dest.startswith(os.path.abspath(outdir)), name  # no path escape
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as out:
                out.write(data)
            count += 1
    return count


archives = sorted(f for f in os.listdir(game) if f.endswith(".rpa"))
if not archives:
    print("No .rpa files found in game/ (already unpacked?)")
for a in archives:
    print(a, extract(os.path.join(game, a), game), "files")

os.makedirs(backup, exist_ok=True)
for a in archives:
    shutil.move(os.path.join(game, a), os.path.join(backup, a))
if archives:
    print("Moved archives to", os.path.abspath(backup))

# Decompile .rpyc -> .rpy
unrpyc_dir = os.path.join(root, "..", "unrpyc")
if not os.path.isdir(unrpyc_dir):
    subprocess.check_call(
        ["git", "clone", "https://github.com/CensoredUsername/unrpyc.git", unrpyc_dir]
    )
rc = subprocess.call(
    [sys.executable, os.path.join(unrpyc_dir, "unrpyc.py"), "-c", game]
)
if rc != 0:
    print(
        "\nunrpyc failed. Try the 'legacy' branch of the unrpyc repo "
        "(it needs Python 2.7), or paste the error and I'll help."
    )
n = sum(f.endswith(".rpy") for _, _, fs in os.walk(game) for f in fs)
print(f"\n.rpy files now in game/: {n}")
