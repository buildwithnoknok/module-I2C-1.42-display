# Changelog - noknok Display module firmware

Newest first. One entry per version bump, written in the same commit as the bump. Format:
`## <version> - <date>` then `- DEV-xx - what changed and why. Breaking: yes/no.`
Convention: Confluence "Development Conventions" (SD space, page 120160257).

## Tools - 2026-12-14

- DEV-362 - the release linker is binutils **2.41**, not 2.44: the old Pi4 that built 0.8.0 has `binutils-riscv64-unknown-elf 2.41-6+rpi1+7`, and Debian's 2.44 builds the same 5712 B as Ubuntu's 2.45.50 snapshot (the 13 Dec entry below guessed 2.44). New `tools/install_release_binutils.sh` installs Debian's binutils 2.41-4+6 side by side in `/opt/riscv-binutils-2.41` (sha256-checked, `dpkg-deb -x`, system toolchain untouched); `firmware/src/Makefile` passes `-B` to that folder when it exists, so `make build` on agent-hq now rebuilds 0.8.0 byte for byte (`check_build.py`: `RESULT: IDENTICAL`, 5700 B, crc32 `a6eba900`). `check_build.py` reports which ld folder it used and expects 2.41; `firmware/BUILD.md` lists the release hosts and the recipe. `.gitattributes`: `*.sh` always LF. No firmware change, no version bump. Breaking: no.

## Docs/tools - 2026-12-13

- DEV-362 - the 0.8.0 entry below says the release rebuilds byte for byte, but it named only gcc 14.2.0 and ch32fun 95030fd. The linker matters too: the release toolchain is Debian trixie (gcc 14.2.0+19, binutils 2.44); Ubuntu 26.04 (same gcc, binutils 2.45.50 snapshot) skips three gp relaxations in the ch32fun startup code and builds 12 B more (5712 B, crc32 `fc054573`). New `firmware/BUILD.md` names the exact toolchain and recipe; new `tools/check_build.py` rebuilds and compares with the released `.bin` and `index.json`. `.gitattributes` lost its UTF-8 BOM (git on Linux warned "is not a valid attribute name" on line 1). No firmware change, the released 0.8.0 image is unchanged, so no version bump. Breaking: no.

## Docs/comments - 2026-12-10

- DEV-291 - `display_firmware.c` comments now match the code and the file header for the `DRAW_TEXT` style byte: bits 0-1 font id, bits 2-4 scale-1 (scale 1-8), bit 7 transparent background (the switch comment said bits 0-2 = scale 1-4 and bit 3 = transparent; the font block said scale 1-4). Comments only: a rebuild of the commented source is byte-identical to a rebuild of the previous source, so no version bump. Breaking: no.

## Docs - 2026-11-25

- DEV-69 - README brought up to firmware 0.7.1 / rev 1.1: GRAM offset (24, 0) on a 128-wide RAM instead of the disproved "132x162 window, tune the offset" note, landscape 160x80 boot default stated, DEV-44 ticked as done in 0.7.1, status-LED gap points at the DEV-20 decision, `hardware/` contents listed (KiCad project, schematic PDF, BOM), licence section no longer says the repo is private (public since Oct 2026) and links the safety page. Docs only, no firmware change. Breaking: no.

## 0.8.0 - 2026-11-20

- DEV-21 - answers the new standard command `0xB4` GET_ID (ADR-005): write `[0xB4]`, the next read returns the 10-byte identity `[UID x8][TYPE][CRC8]`, identical to the 0x7F enumeration reply; latched in the I2C ISR at STOP like `0xB1` (never via the main loop). `0xB1` and `PROTOCOL_VERSION` (0x01) unchanged. Adds the 20-byte application header `{"NKA1", "V003", layout 2, version, type 0x05}` at app base + 0x100 (app.ld places it; the build asserts size and position) that the DEV-22 stage-1 copies into the metadata page at VERIFY. Not tested on hardware yet (bench list in the DEV-21 comment). Breaking: no.
- DEV-21 - release binary built on the bench toolchain (gcc 14.2.0, ch32fun 95030fd), so it can be rebuilt byte for byte from this source: app 5700 B, crc32 `a6eba900`; full image crc32 `b0b4ff77`. Same source and version as the first 2026-11-20 build, which was made on another toolchain and is not reproducible.

## Full image - 2026-11-19

- DEV-197 - new `firmware/bin/display_full.bin`: the full flash image (stage-0 + stage-1 1.2.0 + display firmware 0.7.1 + valid-app marker) for a first flash or recovery over SWD, recorded in `firmware/full.json`. Built from released parts by the new `tools/mk_full_image.py`; `--check` fails when the full image no longer matches `firmware/index.json`, which still points at the app-only OTA image. README: how to flash it, and why the app image must never go to `0x08000000`. No firmware change. Breaking: no.

## Tools - 2026-11-17

- DEV-77 - the bring-up / vendor-init / brand-purple reproduction scripts are now in `tools/bench/bringup/` (were only on a bench host). Tools only, no firmware change. Breaking: no.

## 0.7.1 - 2026-10-23

- DEV-44 - I2C slave hardening: the error byte is read-to-clear (a status read returns it and resets it
  to 0); a STOP without an address match is ignored, so a host bus deinit no longer re-runs the previous
  command (the stray error 4); each finished command is copied into its own buffer at STOP, so a status
  read can no longer wipe a command that has not run yet. Protocol unchanged. Breaking: no. Note: noknok.py polls
  status before every draw, so `d.status()` now reports errors since the driver's last poll (normally the
  last command), no longer everything since power-on. Built with ch32fun + riscv64-unknown-elf-gcc 14.2.0 on
  the Pi4RFID bench.

## Baseline - 2026-10-02

- Changelog starts here. Current: display firmware 0.7.0 (released 2026-10-01). Earlier history: git log and the README.
