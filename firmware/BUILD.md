# Building the Display firmware (and rebuilding a release byte for byte)

The released app image `firmware/bin/display_firmware.bin` (version, size and crc32 in
`firmware/index.json`) can be rebuilt byte for byte from the source in `firmware/src/` - but only with
the exact toolchain below. Another toolchain still builds working firmware, just not the same bytes.

## Release toolchain (0.8.0)

| Part | Version |
|------|---------|
| Host OS | Debian 13 "trixie" (the release was built on a Raspberry Pi 4 running it) |
| Compiler | `gcc-riscv64-unknown-elf` **14.2.0+19** (Debian package) |
| Assembler / linker | `binutils-riscv64-unknown-elf` **2.44** (Debian package `2.44-3+7+b1`) |
| ch32fun | commit **95030fd** (github.com/cnlohr/ch32fun), no local changes to tracked files |
| Build command | `make build` in `firmware/src/` (flags come from `ch32fun.mk`: `-Os -flto -march=rv32ec -mabi=ilp32e`, linked with `app.ld` at 0x1400) |

Result for 0.8.0: **5700 B, crc32 `a6eba900`**.

The 0.8.0 release notes named only gcc 14.2.0 and ch32fun 95030fd. The binutils line is what Debian
trixie ships with that gcc package; the Pi's own package list was not recorded at release time.
`tools/check_build.py` prints the versions it used, so the next check settles it.

## Recipe

On a Debian trixie machine (a Raspberry Pi, a PC or a `debian:trixie` container):

```sh
sudo apt install gcc-riscv64-unknown-elf binutils-riscv64-unknown-elf libnewlib-dev make git python3
git clone https://github.com/cnlohr/ch32fun.git ~/ch32fun-95030fd
git -C ~/ch32fun-95030fd checkout 95030fd
git clone https://github.com/buildwithnoknok/module-I2C-1.42-display.git
cd module-I2C-1.42-display
python3 tools/check_build.py --ch32fun ~/ch32fun-95030fd/ch32fun
```

`tools/check_build.py` copies `firmware/src` next to your ch32fun checkout, runs `make build`, prints
the gcc / ld / ch32fun versions it used and compares the result with the released `.bin` and
`index.json`. Expected last line: `RESULT: IDENTICAL`. Exit code 0 = identical, 1 = differs,
2 = build error.

## Known traps

- **binutils version matters, not only gcc.** Ubuntu 26.04 ships the same gcc 14.2.0+19 but a binutils
  2.45.50 development snapshot (`2.45.50.20251209`). That linker does not apply three gp-relative
  relaxations in the ch32fun startup code (the `la` of `_eusrstack`, `_ebss` and `_edata`), so each
  stays an `auipc`+`addi` pair: 3 x 4 B = **12 B more (5712 B, crc32 `fc054573`)**. Passing
  `-Wl,--relax` or `-Wl,--relax-gp` does not change that. Same source, same behaviour on the module,
  different bytes. This was DEV-362.
- **Line endings do not matter.** A checkout with `core.autocrlf=true` (CRLF sources) builds the same
  bytes; checked for 0.8.0. Binary files are protected by `.gitattributes` (`*.bin binary`).
- **ch32fun commit matters.** A newer ch32fun changes the startup code and the bytes.
- Only the app image (`display_firmware.bin`) is built here. The full SWD image
  (`display_full.bin`) is assembled from released parts with `tools/mk_full_image.py`.

## For a new release

Build the release `.bin` on the release toolchain above, run `tools/check_build.py` once more from a
fresh clone after the commit, and name the toolchain in the CHANGELOG entry. If the release toolchain
ever changes, update the table here in the same commit.
