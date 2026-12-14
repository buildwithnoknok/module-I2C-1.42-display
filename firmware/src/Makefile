PROJECT = display_firmware
SOURCES = display_firmware.c
TARGET  = display_firmware

TARGET_MCU ?= CH32V003

# Link the application at the 0x1400 offset so it runs under the shared noknok
# I2C bootloader (which owns the low 4 KB of flash). See app.ld.
LINKER_SCRIPT := app.ld

# Release linker pin (DEV-362, see firmware/BUILD.md): if the side-by-side RISC-V binutils 2.41
# from tools/install_release_binutils.sh is installed, gcc uses its as + ld (-B). Hosts without it
# (e.g. the old Pi4, whose system binutils already is 2.41) build exactly as before.
# Override: make RELEASE_BINUTILS=/other/dir   or   make RELEASE_BINUTILS=   (system binutils).
RELEASE_BINUTILS ?= /opt/riscv-binutils-2.41/bin
ifneq ($(RELEASE_BINUTILS),)
ifneq ($(wildcard $(RELEASE_BINUTILS)/ld),)
EXTRA_CFLAGS += -B$(RELEASE_BINUTILS)/
endif
endif

include ../ch32fun/ch32fun.mk

# Default target builds the offset-linked image (flashed over I2C, not SWD).
# `make flash` still does a one-off SWD flash for bench bring-up if needed.
all   : build
flash : cv_flash
clean : cv_clean
