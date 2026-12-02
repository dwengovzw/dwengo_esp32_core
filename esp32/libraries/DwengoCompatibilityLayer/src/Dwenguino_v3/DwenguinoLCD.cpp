/* ---------------------------------------------------------------------------
        Dwenguino Compatibility Layer - Dwenguino v3 (ESP32-S3)
* --------------------------------------------------------------------------- */

#include <Wire.h>
#include "../DwenguinoLCD.h"
#include "DwenguinoExpander.h"

BufferedLCD dwenguinoLCD;

namespace {

// AiP31068L control byte: a command byte or a run of data bytes follows
const uint8_t CONTROL_COMMAND = 0x80;
const uint8_t CONTROL_DATA = 0x40;

const size_t MAX_DATA_PER_TRANSFER = 32;

}  // namespace

void BufferedLCD::send(uint8_t control, const uint8_t *data, size_t size) {
  dwenguino::privateBusBegin();
  Wire1.beginTransmission(DWENGUINO_LCD_I2C_ADDRESS);
  Wire1.write(control);
  Wire1.write(data, size);
  Wire1.endTransmission();
}

void BufferedLCD::begin(uint8_t cols, uint8_t rows, uint8_t charsize) {
  (void)cols;
  _numlines = rows;
  _displayfunction = LCD_4BITMODE | LCD_5x8DOTS | (rows > 1 ? LCD_2LINE : LCD_1LINE);
  if (charsize != LCD_5x8DOTS && rows == 1) {
    _displayfunction |= LCD_5x10DOTS;
  }

  // The controller needs 40 ms after power-up
  uint32_t now = millis();
  if (now < 50) {
    delay(50 - now);
  }

  // Function set three times, as in the HD44780 initialization sequence
  for (uint8_t i = 0; i < 3; i++) {
    command(LCD_FUNCTIONSET | _displayfunction);
    delay(5);
  }

  _displaycontrol = LCD_DISPLAYON | LCD_CURSOROFF | LCD_BLINKOFF;
  display();
  clear();
  _displaymode = LCD_ENTRYLEFT | LCD_ENTRYSHIFTDECREMENT;
  command(LCD_ENTRYMODESET | _displaymode);
}

void BufferedLCD::clear() {
  command(LCD_CLEARDISPLAY);
  delayMicroseconds(2000);
}

void BufferedLCD::home() {
  command(LCD_RETURNHOME);
  delayMicroseconds(2000);
}

void BufferedLCD::setCursor(uint8_t col, uint8_t row) {
  const uint8_t row_offsets[] = {0x00, 0x40, 0x14, 0x54};
  if (row >= _numlines) {
    row = _numlines - 1;
  }
  command(LCD_SETDDRAMADDR | (col + row_offsets[row]));
}

void BufferedLCD::noDisplay() {
  _displaycontrol &= ~LCD_DISPLAYON;
  command(LCD_DISPLAYCONTROL | _displaycontrol);
}

void BufferedLCD::display() {
  _displaycontrol |= LCD_DISPLAYON;
  command(LCD_DISPLAYCONTROL | _displaycontrol);
}

void BufferedLCD::noCursor() {
  _displaycontrol &= ~LCD_CURSORON;
  command(LCD_DISPLAYCONTROL | _displaycontrol);
}

void BufferedLCD::cursor() {
  _displaycontrol |= LCD_CURSORON;
  command(LCD_DISPLAYCONTROL | _displaycontrol);
}

void BufferedLCD::noBlink() {
  _displaycontrol &= ~LCD_BLINKON;
  command(LCD_DISPLAYCONTROL | _displaycontrol);
}

void BufferedLCD::blink() {
  _displaycontrol |= LCD_BLINKON;
  command(LCD_DISPLAYCONTROL | _displaycontrol);
}

void BufferedLCD::scrollDisplayLeft() {
  command(LCD_CURSORSHIFT | LCD_DISPLAYMOVE | LCD_MOVELEFT);
}

void BufferedLCD::scrollDisplayRight() {
  command(LCD_CURSORSHIFT | LCD_DISPLAYMOVE | LCD_MOVERIGHT);
}

void BufferedLCD::leftToRight() {
  _displaymode |= LCD_ENTRYLEFT;
  command(LCD_ENTRYMODESET | _displaymode);
}

void BufferedLCD::rightToLeft() {
  _displaymode &= ~LCD_ENTRYLEFT;
  command(LCD_ENTRYMODESET | _displaymode);
}

void BufferedLCD::autoscroll() {
  _displaymode |= LCD_ENTRYSHIFTINCREMENT;
  command(LCD_ENTRYMODESET | _displaymode);
}

void BufferedLCD::noAutoscroll() {
  _displaymode &= ~LCD_ENTRYSHIFTINCREMENT;
  command(LCD_ENTRYMODESET | _displaymode);
}

void BufferedLCD::createChar(uint8_t location, uint8_t charmap[]) {
  location &= 0x7;
  command(LCD_SETCGRAMADDR | (location << 3));
  send(CONTROL_DATA, charmap, 8);
}

void BufferedLCD::backlightOn(void) {
  dwenguino::expanderWrite(LCD_BL, HIGH);
}

void BufferedLCD::backlightOff(void) {
  dwenguino::expanderWrite(LCD_BL, LOW);
}

void BufferedLCD::command(uint8_t value) {
  send(CONTROL_COMMAND, &value, 1);
}

size_t BufferedLCD::write(uint8_t value) {
  send(CONTROL_DATA, &value, 1);
  return 1;
}

size_t BufferedLCD::write(const uint8_t *buffer, size_t size) {
  for (size_t done = 0; done < size; done += MAX_DATA_PER_TRANSFER) {
    size_t chunk = size - done < MAX_DATA_PER_TRANSFER ? size - done : MAX_DATA_PER_TRANSFER;
    send(CONTROL_DATA, buffer + done, chunk);
  }
  return size;
}
