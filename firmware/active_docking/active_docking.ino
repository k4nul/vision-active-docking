/*
 * Prototype P0-P2: Arduino UNO R3 / classic Nano, 4 x logic-level MOSFET drivers.
 * Outputs: N=D3, S=D9, E=D10, W=D11. Fans use separate 5V supply.
 * Protocol $ARM,seq*XX / $F,seq,N,S,E,W*XX / $STOP,seq*XX plus '\n'.
 * XX = XOR of ASCII payload bytes; response @ACK,seq or @ERR,reason.
 * On malformed input, 300ms command loss or reset -> ALL OFF and DISARM.
 */
#include <Arduino.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

const uint8_t FAN_PINS[4] = {3, 9, 10, 11};
const unsigned long WATCHDOG_MS = 300UL;
const uint8_t MAX_LINE = 80;
char lineBuffer[MAX_LINE];
uint8_t lineUsed = 0;
bool overflowed = false;
bool armed = false;
unsigned long lastFanAt = 0UL;

void allOff() {
  for (uint8_t i = 0; i < 4; ++i) analogWrite(FAN_PINS[i], 0);
}

void disarm(const char *reason) {
  allOff();
  armed = false;
  Serial.print(F("@ERR,"));
  Serial.println(reason);
}

bool parseUint(const char *p, unsigned int maximum, unsigned int *value) {
  if (!p || !*p) return false;
  unsigned long n = 0;
  while (*p) {
    if (*p < '0' || *p > '9') return false;
    n = n * 10UL + (unsigned long)(*p++ - '0');
    if (n > maximum) return false;
  }
  *value = (unsigned int)n;
  return true;
}

void acknowledge(unsigned int seq) {
  Serial.print(F("@ACK,"));
  Serial.println(seq);
}

void handleLine(char *line) {
  if (line[0] != '$') { disarm("FRAME"); return; }
  char *asterisk = strchr(line, '*');
  if (!asterisk || strlen(asterisk + 1) != 2) { disarm("FRAME"); return; }
  uint8_t checksum = 0;
  for (char *p = line + 1; p < asterisk; ++p) checksum ^= (uint8_t)*p;
  char expected[3];
  snprintf(expected, sizeof(expected), "%02X", checksum);
  if (asterisk[1] != expected[0] || asterisk[2] != expected[1]) {
    disarm("CHECKSUM"); return;
  }
  *asterisk = '\0';
  char *save = NULL;
  char *token[7];
  uint8_t count = 0;
  char *part = strtok_r(line + 1, ",", &save);
  while (part && count < 7) {
    token[count++] = part;
    part = strtok_r(NULL, ",", &save);
  }
  if (part || count < 2) { disarm("FIELDS"); return; }
  unsigned int seq;
  if (!parseUint(token[1], 65535, &seq)) { disarm("SEQ"); return; }
  if (strcmp(token[0], "STOP") == 0 && count == 2) {
    allOff(); armed = false; acknowledge(seq); return;
  }
  if (strcmp(token[0], "ARM") == 0 && count == 2) {
    allOff(); armed = true; lastFanAt = millis(); acknowledge(seq); return;
  }
  if (strcmp(token[0], "F") == 0 && count == 6) {
    if (!armed) { disarm("NOT_ARMED"); return; }
    unsigned int duty[4];
    for (uint8_t i = 0; i < 4; ++i) {
      if (!parseUint(token[i + 2], 100, &duty[i])) {
        disarm("DUTY"); return;
      }
    }
    for (uint8_t i = 0; i < 4; ++i)
      analogWrite(FAN_PINS[i], (int)((duty[i] * 255UL + 50UL) / 100UL));
    lastFanAt = millis();
    acknowledge(seq);
    return;
  }
  disarm("COMMAND");
}

void setup() {
  // Keep MOSFET control low before pin mode switches to OUTPUT.
  for (uint8_t i = 0; i < 4; ++i) {
    digitalWrite(FAN_PINS[i], LOW);
    pinMode(FAN_PINS[i], OUTPUT);
  }
  allOff();
  Serial.begin(115200);
  Serial.println(F("@READY,1"));
}

void loop() {
  // Bound serial work, so the watchdog is checked even under a byte flood.
  uint8_t processed = 0;
  while (Serial.available() > 0 && processed++ < 32) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      if (overflowed) disarm("OVERFLOW");
      else if (lineUsed > 0) {
        lineBuffer[lineUsed] = '\0';
        handleLine(lineBuffer);
      }
      lineUsed = 0;
      overflowed = false;
    } else if (!overflowed) {
      if (lineUsed + 1 < MAX_LINE) lineBuffer[lineUsed++] = c;
      else overflowed = true;
    }
  }
  if (armed && (unsigned long)(millis() - lastFanAt) > WATCHDOG_MS)
    disarm("TIMEOUT");
}
