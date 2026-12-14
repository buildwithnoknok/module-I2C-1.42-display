#!/bin/sh
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 noknok
#
# Install the Display release linker (RISC-V binutils 2.41) SIDE BY SIDE, without touching the
# system toolchain. DEV-362.
#
# Why: the released Display 0.8.0 image was linked with binutils 2.41 (Raspberry Pi OS package
# 2.41-6+rpi1+7 on the old Pi4 "noknok"). binutils 2.44 (Debian trixie) and the 2.45.50 snapshot
# (Ubuntu 26.04) skip three gp relaxations in the ch32fun startup code and build 12 B more, so
# the release does not rebuild byte for byte with them. Debian's 2.41-4+6 package gives the
# identical image (checked on agent-hq, Ubuntu 26.04 x86_64, 14 Dec 2026; 2.43.1 also does).
#
# What it does (x86_64 / amd64 Linux only):
#   1. downloads binutils-riscv64-unknown-elf_2.41-4+6_amd64.deb from snapshot.debian.org,
#   2. checks its sha256,
#   3. unpacks it into $DEST (default /opt/riscv-binutils-2.41) with dpkg-deb -x (no apt, no dpkg
#      database entry, nothing in /usr is replaced),
#   4. creates $DEST/bin with unprefixed names (as, ld, ...) so gcc can use it with -B$DEST/bin/.
# firmware/src/Makefile adds that -B automatically when $DEST/bin/ld exists. Other builds on the
# host keep the system binutils. Undo: sudo rm -rf $DEST
#
# Usage:  sudo sh tools/install_release_binutils.sh [DEST]
set -eu

DEST="${1:-/opt/riscv-binutils-2.41}"
DEB="binutils-riscv64-unknown-elf_2.41-4+6_amd64.deb"
URL="https://snapshot.debian.org/file/4899f4468ebcc7997e0163e952b881600fcae7d8"
SHA256="9df8a67f099f8bae29b797d1391e8ab4426169f8efb21b041f26f764d80326e0"

if [ "$(dpkg --print-architecture 2>/dev/null || echo unknown)" != "amd64" ]; then
    echo "ERROR: this script installs the amd64 package only." >&2
    echo "       On a Raspberry Pi OS host check 'riscv64-unknown-elf-ld --version' (2.41 = release)." >&2
    exit 2
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
echo "downloading $DEB"
curl -fsSL -o "$TMP/$DEB" "$URL"
echo "$SHA256  $TMP/$DEB" | sha256sum -c -

mkdir -p "$DEST"
dpkg-deb -x "$TMP/$DEB" "$DEST"
mkdir -p "$DEST/bin"
for f in "$DEST"/usr/bin/riscv64-unknown-elf-*; do
    n="${f##*/riscv64-unknown-elf-}"
    ln -sf "../usr/bin/riscv64-unknown-elf-$n" "$DEST/bin/$n"
done
"$DEST/bin/ld" --version | head -n 1
echo "installed: $DEST/bin (gcc -B$DEST/bin/ uses this as + ld)"
