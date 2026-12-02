# Dwengo ESP32 Arduino Core

Arduino Boards Manager package for Dwengo's ESP32 boards, currently the
**Dwenguino v3** (ESP32-S3-MINI-1-N8, 8 MB flash, no PSRAM, TinyUF2 bootloader).

The platform is Espressif's [arduino-esp32](https://github.com/espressif/arduino-esp32)
release pinned in `release.json`, with Dwengo's boards, variants and libraries
laid over it. Only the files that differ from upstream live in this repository.

## Install

1. In Arduino IDE open **File > Preferences** and add to *Additional boards manager URLs*:

   ```
   https://dwengovzw.github.io/dwengo_esp32_core/package_dwengo_esp32_index.json
   ```

2. **Tools > Board > Boards Manager**, search for *Dwengo ESP32 Boards*, install.
3. Select **Tools > Board > Dwengo ESP32 Boards > Dwenguino v3**.

With arduino-cli:

```sh
arduino-cli core update-index --additional-urls https://dwengovzw.github.io/dwengo_esp32_core/package_dwengo_esp32_index.json
arduino-cli core install dwengo:esp32 --additional-urls https://dwengovzw.github.io/dwengo_esp32_core/package_dwengo_esp32_index.json
arduino-cli compile -b dwengo:esp32:dwenguino_v3 MySketch
```

The package installs only the ESP32-S3 tools (compiler, ESP32-S3 libraries,
esptool, gdb/openocd, file system tools), not those of the other Espressif chips.

## Uploading

- **Arduino upload:** over the board's USB port. The IDE resets the board into
  the ROM bootloader (1200 baud touch) and esptool writes the sketch. It also
  writes the TinyUF2 bootloader, so the board keeps its UF2 drive.
  If a sketch hangs the USB port: hold **C**, press **RESET**, release **C**,
  then upload (select the port that appears).
- **UF2:** every build also produces `<sketch>.ino.uf2`
  (*Sketch > Export Compiled Binary*). Press **RESET**, then **S** within half a
  second: the `DWENGUINO3` drive appears; copy the `.uf2` file onto it.

## Repository contents

- `esp32/boards.txt`: the board definitions (replaces upstream's `boards.txt`).
- `esp32/variants/dwenguino_v3/`: pin map (`pins_arduino.h`) and the TinyUF2
  binaries written at upload (`bootloader-tinyuf2.bin`, `tinyuf2.bin`).
- `esp32/libraries/DwengoCompatibilityLayer/`: the Dwenguino API
  (`Dwenguino.h`, `DwenguinoLCD.h`, `DwenguinoMotor.h`, `Pitches.h`).
- `esp32/libraries/Servo/`: the Arduino `Servo` API on the ESP32 LEDC peripheral.
- `release.json`: package version, upstream arduino-esp32 version, GitHub
  repository and the tools the package depends on.
- `scripts/release.py`: builds the release archive and updates the index.
- `package_dwengo_esp32_index.json`: the Boards Manager index (created by `scripts/release.py index`).

## Dwenguino v3 pins

| Function | Pin |
| --- | --- |
| Buttons `SW_N`, `SW_E`, `SW_S`, `SW_W`, `SW_C` (active low, `PRESSED`) | GPIO36, 37, 38, 39, 0 |
| `LED13` / `LED_BUILTIN` | GPIO12 |
| `LED0` .. `LED7`, `LEDS` register | TCA9555 port 0 |
| `LCD_BL`, `MOT_FAULT`, `EXP_P10` .. `EXP_P12` | TCA9555 port 1 |
| `MOTOR_1_0`, `MOTOR_2_0` (PWM) | GPIO45, 46 |
| `MOTOR_1_1`, `MOTOR_2_1` (direction) | TCA9555 P15, P14 |
| `SERVO_1`, `SERVO_2` | GPIO40, 41 |
| `BUZZER` (jumper JP1) | GPIO42 |
| `Wire` (`SDA`, `SCL`): Qwiic, EXP5/EXP7 | GPIO35, 34 |
| `Wire1` (`SDA1`, `SCL1`): expander 0x20, LCD 0x3E | GPIO47, 48 |
| `Serial0` (`TX`, `RX`): J8 | GPIO43, 44 |
| `SPI` (`SS`, `MOSI`, `SCK`, `MISO`) | GPIO10, 11, 12, 13 |
| `A0` .. `A7` | GPIO1 .. 8 |
| `PIN_VIN_SENSE` (VIN / `VIN_SENSE_RATIO`) | GPIO9 |

`Serial` is the USB port. Expander pins are numbered from 128
(`DWENGUINO_EXPANDER_PIN(port, bit)`); once a sketch includes `Dwenguino.h`,
`pinMode()`, `digitalWrite()` and `digitalRead()` reach them through I2C, so
they must not be used from interrupts.

Existing Dwenguino programs build unchanged when they use the symbolic names
(`LED0`, `SW_N`, `MOTOR_1_0`, `SERVO_1`, ...). Programs with the old board's
pin numbers (`digitalWrite(13, ...)`, `32 + n` for the LEDs) need `LED13` and
`LED0 + n` instead.

## Publishing a release

One-time setup: enable GitHub Pages for this repository (branch `main`, folder
`/`), so the index is served at the URL above.

1. Set `version` in `release.json` (and `upstream.version` to move to a newer
   arduino-esp32; check that the names in `tools` are still its tool dependencies).
2. Build the archive:

   ```sh
   python3 scripts/release.py build
   ```

   It downloads the upstream release (checked against Espressif's index),
   applies the overlay and writes `dist/dwengo-esp32-<version>.tar.bz2`.
3. Create the GitHub release `<version>` and attach that archive.
4. Update the index and commit it:

   ```sh
   python3 scripts/release.py index
   git add package_dwengo_esp32_index.json && git commit -m "Release <version>"
   ```

To test a release before publishing, serve `dist/` locally and point the
Boards Manager at it:

```sh
python3 scripts/release.py index --url-base http://127.0.0.1:8765 --output dist/package_dwengo_esp32_index.json
(cd dist && python3 -m http.server 8765)
arduino-cli core install dwengo:esp32 --additional-urls http://127.0.0.1:8765/package_dwengo_esp32_index.json
```

## Updating TinyUF2

After rebuilding TinyUF2 (`idf.py -C ports/espressif -DBOARD=dwenguino_v3 -B ports/espressif/build-dwenguino_v3 build`
in the tinyuf2 repository), copy its binaries into the variant:

```sh
cp <tinyuf2>/ports/espressif/build-dwenguino_v3/bootloader/bootloader.bin esp32/variants/dwenguino_v3/bootloader-tinyuf2.bin
cp <tinyuf2>/ports/espressif/build-dwenguino_v3/tinyuf2.bin esp32/variants/dwenguino_v3/tinyuf2.bin
```

The partition table is upstream's `tinyuf2-partitions-8MB.csv`, the same as
TinyUF2's `partitions-8MB.csv`.

## USB IDs

`0x303A:0x7002` in `boards.txt` and `pins_arduino.h` is a placeholder. Replace
it (and the one in TinyUF2's `board.h`) once a PID is allocated.

## License

arduino-esp32 is LGPL-2.1 (its `LICENSE.md` is included in each release
archive). The Dwenguino library is LGPL-2.1, like the original Dwenguino library.
