"""Decode the base64 blood models into .dat files for TarnishGfxInjector.

Usage: python tools/unpack_gfx.py [output-dir]
Output dir defaults to the gfx folder next to this script.
"""
import base64
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
gfx_dir = os.path.join(here, "..", "gfx")
out_dir = sys.argv[1] if len(sys.argv) > 1 else gfx_dir

for name in ("blood_drop.dat", "blood_splat.dat"):
    src = os.path.join(gfx_dir, name + ".b64")
    dst = os.path.join(out_dir, name)
    with open(src, "r", encoding="ascii") as f:
        data = base64.b64decode(f.read())
    with open(dst, "wb") as f:
        f.write(data)
    print("wrote {} ({} bytes)".format(dst, len(data)))
