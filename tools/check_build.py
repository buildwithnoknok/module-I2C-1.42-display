#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 noknok
"""Rebuild the Display firmware and compare it byte for byte with the released image.

What it does:
  1. copies firmware/src into a temporary folder next to a link to your ch32fun checkout,
  2. runs `make build` there (the normal ch32fun build, nothing changed),
  3. prints the toolchain it used (gcc, ld, ch32fun commit),
  4. compares the new display_firmware.bin with firmware/bin/display_firmware.bin and with the
     size / crc32 in firmware/index.json.

Run it on a Linux build host (Debian trixie recipe: firmware/BUILD.md):

    python3 tools/check_build.py --ch32fun ~/dev/ch32fun-95030fd/ch32fun

`--ch32fun` is the INNER ch32fun folder, the one that holds ch32fun.mk.
Exit code: 0 = identical, 1 = builds but differs, 2 = build or setup error.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SRC = os.path.join(REPO, "firmware", "src")
RELEASED = os.path.join(REPO, "firmware", "bin", "display_firmware.bin")
INDEX = os.path.join(REPO, "firmware", "index.json")

# The toolchain that produced the released image (firmware/BUILD.md).
RELEASE_LD = "2.44"
RELEASE_GCC = "14.2.0"
RELEASE_CH32FUN = "95030fd"


def first_line(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=False).stdout
        return out.splitlines()[0] if out else "(no output)"
    except OSError as exc:
        return "(not found: %s)" % exc


def ch32fun_commit(path):
    try:
        sha = subprocess.run(["git", "-C", path, "rev-parse", "--short=7", "HEAD"],
                             capture_output=True, text=True, check=True).stdout.strip()
        # Only tracked files count; the noknok build dirs inside a checkout are untracked.
        dirty = subprocess.run(["git", "-C", path, "status", "--porcelain", "--untracked-files=no"],
                               capture_output=True, text=True, check=True).stdout.strip()
        return sha + (" (tracked files modified!)" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "(not a git checkout)"


def crc(data):
    return format(zlib.crc32(data) & 0xFFFFFFFF, "08x")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ch32fun", required=True, help="inner ch32fun folder (holds ch32fun.mk)")
    ap.add_argument("--keep", action="store_true", help="keep the temporary build folder")
    args = ap.parse_args()

    ch32fun = os.path.abspath(os.path.expanduser(args.ch32fun))
    if not os.path.isfile(os.path.join(ch32fun, "ch32fun.mk")):
        print("ERROR: %s has no ch32fun.mk (give the INNER ch32fun folder)" % ch32fun)
        return 2

    gcc = first_line(["riscv64-unknown-elf-gcc", "--version"])
    ld = first_line(["riscv64-unknown-elf-ld", "--version"])
    fun = ch32fun_commit(os.path.dirname(ch32fun))
    print("gcc     : " + gcc)
    print("ld      : " + ld)
    print("ch32fun : " + fun)

    tmp = tempfile.mkdtemp(prefix="display_build_")
    try:
        app = os.path.join(tmp, "app")
        shutil.copytree(SRC, app)
        # The Makefile includes ../ch32fun/ch32fun.mk, so the link sits next to app/.
        os.symlink(ch32fun, os.path.join(tmp, "ch32fun"))
        res = subprocess.run(["make", "build"], cwd=app, capture_output=True, text=True)
        with open(os.path.join(tmp, "build.log"), "w") as f:
            f.write(res.stdout + res.stderr)
        built_path = os.path.join(app, "display_firmware.bin")
        if res.returncode != 0 or not os.path.isfile(built_path):
            print("ERROR: make build failed, log: %s" % os.path.join(tmp, "build.log"))
            args.keep = True
            return 2

        built = open(built_path, "rb").read()
        released = open(RELEASED, "rb").read()
        index = json.load(open(INDEX))
        print("index   : version %s, %d B, crc32 %s" % (index["version"], index["size"], index["crc32"]))
        print("released: %d B, crc32 %s" % (len(released), crc(released)))
        print("rebuilt : %d B, crc32 %s" % (len(built), crc(built)))

        if len(released) != index["size"] or crc(released) != index["crc32"]:
            print("WARNING: firmware/bin/display_firmware.bin does not match index.json (run tools/check_index.py)")

        if built == released:
            print("RESULT: IDENTICAL - the released image is reproduced byte for byte")
            return 0

        first = next((i for i, (a, b) in enumerate(zip(built, released)) if a != b), min(len(built), len(released)))
        print("RESULT: DIFFERENT - first difference at byte offset %d (0x%x)" % (first, first))
        if (" " + RELEASE_LD) not in ld or RELEASE_GCC not in gcc or not fun.startswith(RELEASE_CH32FUN):
            print("HINT: this toolchain is not the release toolchain (gcc %s + binutils %s, ch32fun %s)."
                  % (RELEASE_GCC, RELEASE_LD, RELEASE_CH32FUN))
            print("      binutils 2.45.50 snapshots (Ubuntu 26.04) skip three gp relaxations in the ch32fun")
            print("      startup code and give 12 B more. See firmware/BUILD.md.")
        return 1
    finally:
        if args.keep:
            print("build folder kept: " + tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
