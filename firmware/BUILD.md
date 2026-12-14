# Building the Display firmware (and rebuilding a release byte for byte)

The released app image `firmware/bin/display_firmware.bin` (version, size and crc32 in
`firmware/index.json`) can be rebuilt byte for byte from the source in `firmware/src/` - but only with
the exact toolchain below. Another toolchain still builds working firmware, just not the same bytes.

## Release toolchain (0.8.0)

| Part | Version |
|------|---------|
| Compiler | `gcc-riscv64-unknown-elf` **14.2.0+19** (Debian / Raspberry Pi OS / Ubuntu package, all the same) |
| Assembler / linker | RISC-V binutils **2.41** (release host: Raspberry Pi OS package `2.41-6+rpi1+7`; Debian `2.41-4+6` gives the same bytes) |
| ch32fun | commit **95030fd** (github.com/cnlohr/ch32fun), no local changes to tracked files |
| Build command | `make build` in `firmware/src/` (flags come from `ch32fun.mk`: `-Os -flto -march=rv32ec -mabi=ilp32e`, linked with `app.ld` at 0x1400) |

Result for 0.8.0: **5700 B, crc32 `a6eba900`**.

The release was built on the old Raspberry Pi 4 bench host (`noknok`, Raspberry Pi OS / Debian 13), whose
binutils is 2.41. An earlier version of this file (13 Dec 2026) guessed 2.44 from the Debian trixie package
set; that was wrong: 2.44 also gives 5712 B (checked 14 Dec 2026). binutils 2.41 and 2.43.1 give the
identical image; 2.44 and the 2.45.50 snapshot do not.

## Release build hosts

| Host | How it gets binutils 2.41 | Status |
|------|---------------------------|--------|
| Old Pi4 `noknok` (Raspberry Pi OS, arm64) | system package `binutils-riscv64-unknown-elf 2.41-6+rpi1+7` | built 0.8.0 |
| agent-hq (Ubuntu 26.04, x86_64) | side-by-side install in `/opt/riscv-binutils-2.41` (below); system binutils stays 2.45.50 for every other build | `RESULT: IDENTICAL` 14 Dec 2026 |

## Recipe (any x86_64 Debian / Ubuntu host)

```sh
sudo apt install gcc-riscv64-unknown-elf libnewlib-dev make git python3 curl
git clone https://github.com/cnlohr/ch32fun.git ~/ch32fun-95030fd
git -C ~/ch32fun-95030fd checkout 95030fd
git clone https://github.com/buildwithnoknok/module-I2C-1.42-display.git
cd module-I2C-1.42-display
sudo sh tools/install_release_binutils.sh        # once per host: binutils 2.41 into /opt, nothing else touched
python3 tools/check_build.py --ch32fun ~/ch32fun-95030fd/ch32fun
```

`tools/install_release_binutils.sh` downloads Debian's `binutils-riscv64-unknown-elf_2.41-4+6_amd64.deb` from
snapshot.debian.org, checks its sha256 and unpacks it with `dpkg-deb -x` into `/opt/riscv-binutils-2.41`
(no apt, no dpkg database entry, nothing in `/usr` replaced). It adds `/opt/riscv-binutils-2.41/bin/` with
the plain tool names (`as`, `ld`, ...). Undo: `sudo rm -rf /opt/riscv-binutils-2.41`.

`firmware/src/Makefile` passes `-B/opt/riscv-binutils-2.41/bin/` to gcc whenever that folder holds `ld`, so a
plain `make build` uses the release assembler and linker. Without the folder (e.g. on the old Pi4) the build is
unchanged. Override with `make RELEASE_BINUTILS=/other/bin` or `make RELEASE_BINUTILS=` (system binutils).

`tools/check_build.py` copies `firmware/src` next to your ch32fun checkout, runs `make build`, prints
the gcc / ld (and which ld folder) / ch32fun versions it used and compares the result with the released `.bin`
and `index.json`. Expected last line: `RESULT: IDENTICAL`. Exit code 0 = identical, 1 = differs,
2 = build error.

## Known traps

- **binutils version matters, not only gcc.** Ubuntu 26.04 ships the same gcc 14.2.0+19 but a binutils
  2.45.50 development snapshot (`2.45.50.20251209`); Debian trixie ships 2.44. Neither applies three gp-relative
  relaxations in the ch32fun startup code (the `la` of `_eusrstack`, `_ebss` and `_edata`), so each
  stays an `auipc`+`addi` pair: 3 x 4 B = **12 B more (5712 B, crc32 `fc054573`)**. Passing
  `-Wl,--relax` or `-Wl,--relax-gp` does not change that. Same source, same behaviour on the module,
  different bytes. This was DEV-362. The fix is the side-by-side 2.41 above, not a different gcc.
- **Line endings do not matter.** A checkout with `core.autocrlf=true` (CRLF sources) builds the same
  bytes; checked for 0.8.0. Binary files are protected by `.gitattributes` (`*.bin binary`).
- **ch32fun commit matters.** A newer ch32fun changes the startup code and the bytes.
- Only the app image (`display_firmware.bin`) is built here. The full SWD image
  (`display_full.bin`) is assembled from released parts with `tools/mk_full_image.py`.

## For a new release

Build the release `.bin` on the release toolchain above, run `tools/check_build.py` once more from a
fresh clone after the commit, and name the toolchain in the CHANGELOG entry. If the release toolchain
ever changes, update the table here in the same commit.
