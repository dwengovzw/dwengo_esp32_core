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
- `esp32/libraries/LiquidCrystal_AIP31068/`: driver for the board's LCD
  (AIP31068, I2C 0x3E), version 1.0.5 by Andriy Golovnya. Changed here: the I2C
  constructor takes the bus as an optional fourth argument (the LCD is on
  `Wire1`; upstream always uses `Wire`), `architectures=esp32` so this copy
  wins over an installed upstream copy, and the `CustomChars` example's
  `clock` array is renamed (it clashed with libc `clock()`).
- `esp32/libraries/SoftSPIB/`: version 1.1.1, unchanged; LiquidCrystal_AIP31068's
  SPI variant includes it.
- `esp32/libraries/DwenguinoWIFI/`: the DwenguinoWIFI API of the original Dwenguino
  (which drove an ESP-01 module with AT commands) on the built-in WiFi; see
  [WiFi](#wifi).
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

### Pins of the original Dwenguino

The v3 has the same EXP connector as the original Dwenguino (v2.0). `D0` .. `D23`
are the v3 pins on the connector pins of the original board's Arduino pins 0 .. 23,
so code and expansion boards that use these names drive the same connector pins:

| Name | EXP | v3 | | Name | EXP | v3 |
| --- | --- | --- | --- | --- | --- | --- |
| `D0` (`RX`) | 35 | GPIO44 | | `D12` (`MISO`) | 11 | GPIO13 |
| `D1` (`TX`) | 33 | GPIO43 | | `D13` (`LED13`, `SCK`) | 9 | GPIO12 |
| `D2` (`MOSI`) | 31 | GPIO11 | | `D14` (`SCL`) | 7 | GPIO34 |
| `D3` | 29 | GPIO14 | | `D15` (`SDA`) | 5 | GPIO35 |
| `D4` | 27 | GPIO15 | | `D16` (`SW_N`) | 36 | GPIO36 |
| `D5` | 25 | GPIO16 | | `D17` (`SW_E`) | 34 | GPIO37 |
| `D6` | 23 | GPIO17 | | `D18` (`SW_S`) | 32 | GPIO38 |
| `D7` | 21 | GPIO18 | | `D19` (`SW_W`) | 30 | GPIO39 |
| `D8` | 19 | GPIO21 | | `D20` (`LCD_BL`) | 28 | TCA9555 P13 |
| `D9` | 17 | GPIO26 | | `D21` (`EXP_P12`) | 26 | TCA9555 P12 |
| `D10` (`SS`) | 15 | GPIO10 | | `D22` (`EXP_P11`) | 24 | TCA9555 P11 |
| `D11` | 13 | GPIO33 | | `D23` (`EXP_P10`) | 22 | TCA9555 P10 |

`D20` .. `D23` are expander pins: digital only. The expansion-board names of the
original variant are defined on the same connector pins: `RGB_1_R/G/B` (`D11`,
`D14`, `D15`), `RGB_2_R/G/B` (`A6`, `A5`, `A4`), `RGB_3_R/G/B` (`A3`, `A2`, `A1`),
`SERVO_3` .. `SERVO_6` (`D19` .. `D16`), `SOUND_1` (`A4`), `SONAR_1_TRIG/ECHO`
(`A1`, `A0`), `SONAR_2_TRIG/ECHO` (`A3`, `A2`), and `PIN_SPI_MOSI/MISO/SCK/SS`.

### PWM

`analogWrite()`, `tone()`, `Servo` and the DC motors all use the LEDC peripheral:
**8 channels** (one per pin) and **4 timers** (one per frequency) for the whole
board. Servos (50 Hz), motors (20 kHz), `analogWrite()` (1 kHz) and `tone()` each
use their own frequency. A ninth PWM pin does not work; `Servo` and `DCMotor`
then print a message on `Serial`. An RGB LED takes three channels.

With `Dwenguino.h`, PWM pins behave as on the original Dwenguino:
`pinMode(pin, OUTPUT)` leaves a running PWM signal alone (in the ESP32 core it
would stop it), and `digitalWrite()` stops it.

## LCD

The 16x2 LCD (AIP31068) is on `Wire1` at 0x3E; its backlight is `LCD_BL`.
With `Dwenguino.h`, `initDwenguino()` sets it up and `dwenguinoLCD` is ready
(`dwenguinoLCD.print(...)`, `setCursor(col, row)`, `backlightOn()`).
Sketches that do not call `initDwenguino()` use the library directly:

```cpp
#include <Dwenguino.h>                    // for LCD_BL on the expander
#include <LiquidCrystal_AIP31068_I2C.h>

LiquidCrystal_AIP31068_I2C lcd(0x3E, 16, 2, Wire1);

void setup() {
  lcd.init();                             // not begin(): init() selects 8-bit mode
  pinMode(LCD_BL, OUTPUT);
  digitalWrite(LCD_BL, HIGH);
  lcd.print("Hello, world!");
}
```

See the `HelloWorld_Dwenguino_v3` example.

## Examples

**File > Examples > DwengoCompatibilityLayer > Explore** has one sketch per
part of the board:

| Example | Shows |
| --- | --- |
| `01_LEDs` | `LED13`, `LED0` .. `LED7` and the `LEDS` register |
| `02_Buttons` | the five buttons, press counting |
| `03_LCD` | text, numbers, backlight, custom characters, bar graph, cursor, scrolling |
| `04_Buzzer` | a tune with `Pitches.h`, the buttons as a piano (needs JP1) |
| `05_Servos` | both servos, turned with the buttons |
| `06_Motors` | both DC motors, speed with the buttons, `MOT_FAULT` |
| `07_AnalogInputs` | `A0` .. `A7` on the LCD, LEDs and Serial Plotter |
| `08_System` | supply voltage (`PIN_VIN_SENSE`), chip temperature, chip, memory, MAC |
| `09_TouchInputs` | `A0` .. `A7` as touch pads |
| `10_I2CScanner` | devices on `Wire` (Qwiic) and `Wire1` (expander, LCD) |
| `11_ExpanderPins` | `EXP_P10` .. `EXP_P12` on the header |
| `12_SerialPort` | `Serial0` on J8, bridged to USB `Serial` |
| `13_WiFiScan` | WiFi networks around, browsed with the buttons |
| `14_BoardTest` | a guided test of the whole board, step by step |

`Welcome`, `Buttons` and `Motors` are the original Dwenguino examples.

## WiFi

`DwenguinoWIFI` keeps the API of the original Dwenguino's library, so its
programs build unchanged:

```cpp
#include <Dwenguino.h>
#include <DwenguinoWIFI.h>

DwenguinoWIFI wifi("network name", "password");

void light(const char* query, char* result) {   // GET /light?...
  snprintf(result, MAX_RESPONSE_LENGTH, "%d", analogRead(A0));
}

void setup() {
  initDwenguino();
  wifi.setupESP();                              // connect, start the server on port 80
  wifi.routeManager.addRouteHandler("light", light);
  dwenguinoLCD.print(wifi.localIP().toString());
}

void loop() {
  wifi.handleHTTPRequest();
}
```

`sendCommand()` and `respondToClient()` (AT commands to the ESP-01) do nothing
on the v3. See the `SensorServer` example.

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
4. Update the index, commit and push it (Pages serves the pushed `main`):

   ```sh
   python3 scripts/release.py index
   git add package_dwengo_esp32_index.json && git commit -m "Release <version>"
   git push origin main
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
SoftSPIB is BSD-licensed (`LICENSE.md`). LiquidCrystal_AIP31068 has no license
file upstream (red-scorp/LiquidCrystal_AIP31068); get its author's permission or
a license before publishing a release that bundles it.
