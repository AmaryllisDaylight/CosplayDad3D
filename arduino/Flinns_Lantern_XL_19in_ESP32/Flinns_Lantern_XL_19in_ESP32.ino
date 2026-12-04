/* ============================================================================
 *  CosplayDad3D -- Flinn's Lantern XL 19-Inch (8-Wrap / 60-LED ESP32 Firmware)
 * ============================================================================
 *  HOW TO USE THIS FILE (COPY & PASTE IN 10 SECONDS):
 *    1. Press Ctrl+A (Cmd+A on Mac), then Ctrl+C to copy this entire file!
 *    2. Open Arduino IDE -> File -> New Sketch.
 *    3. Press Ctrl+A then Delete to clear the blank starter template.
 *    4. Press Ctrl+V to paste, select Adafruit Sparkle Motion Mini + COM port,
 *       and click Upload (->)!
 *
 *  19-INCH XL HARDWARE & POWER SUMMARY:
 *    - Board     : Adafruit Sparkle Motion Mini ESP32 (#6160 / DigiKey 1528-6160-ND)
 *    - LED Strip : DC 5V WS2812B ECO RGB Strip, 60 LEDs/m, 10mm bare PCB (IP30)
 *                  Cut 60 LEDs (EXACTLY 1.00 meter / 39.4 in) for the 8-turn drum!
 *                  (CRITICAL: MUST BE DC 5V -- DO NOT USE 12V STRIPS!)
 *    - Wiring    : Strip +5V -> Pad '5V' | Strip Din -> Pad '33' | Strip GND -> 'GND'
 *    - Power     : Option A (Cordless Cosplay): 1S 3.7V LiPo (500mAh-2000mAh) on 5V/GND
 *                  Option B (24/7 Desk/Wall)  : Plug USB-C cable into bottom of ESP32
 *                  and route cord out the discreet rear-bottom USB-C cord notch!
 *                  *** SAFETY: NEVER connect USB-C and a 1S LiPo at the same time! ***
 *    - Controls  : Pop off the Magnetic Rear Cage Door and tap the '0' button on the
 *                  ESP32 to cycle all 21 effects (auto-saved in flash memory!).
 *                  Boots by default into Mode 0: Flinn's Blue Electro-Soulfire!
 *                  Hold '0' for 1 second for Stealth Blackout OFF.
 * ============================================================================ */

#include <Arduino.h>
#include <FastLED.h>
#include <Preferences.h>

#define STRIP_DATA_PIN        33      // Right-edge 5V level-shifted NeoPixel pad '33'
#define ONBOARD_NEOPIXEL_PIN  18      // Built-in RGB NeoPixel on Sparkle Motion Mini PCB
#define ONBOARD_RED_LED_PIN   12      // Built-in red indicator LED on PCB
#define ONBOARD_BTN_PIN       0       // Built-in '0' / Boot tactile button on PCB
#define EXTERNAL_BTN_PIN      27      // Optional external momentary switch pad '27' (to GND)

#define TOTAL_STRIP_LEDS      300     // Clears up to 300 pixels so any extra tail stays dark
#define LED_TYPE              WS2812B
#define COLOR_ORDER           GRB
#define BRIGHTNESS            180     // Vivid 19-inch lantern bloom through 1.64mm pure-wall diffuser
#define MAX_MILLIAMPS         480     // Cool, safe 480mA power cap for 1S LiPo & USB-C

// ======== 8-WRAP XL HELICAL LANTERN SETTINGS (60 LEDs / 1.00m TOTAL) ========
#define NUM_RINGS             8       // 8 helical wraps up the 41mm XL lantern drum
#define NUM_COLS              8       // ~7.9 LEDs per 360-deg wrap at 60 LEDs/m
#define TOTAL_LANTERN_LEDS    60      // 8+8+8+8+8+8+7+5 = 60 active LEDs (60..299 OFF)
#define COOLING               26      // Tuned for tall 8-wrap column so flames lick top wrap!
#define SPARKING              82      // Rich soulfire embers across all 8 base columns
#define NUM_THEMES            7
#define NUM_MODES             21      // 21 built-in Fire2012, Storm, Plasma & Breath modes!

CRGB leds[TOTAL_STRIP_LEDS];
CRGB onboardPixel[1];
uint8_t heat[NUM_COLS][NUM_RINGS];
CRGBPalette16 currentPalette;
CRGBPalette16 targetPalette;
Preferences prefs;

const uint8_t RING_COUNTS[NUM_RINGS] = {
  8,   // Wrap 1 (Bottom): 8 LEDs (indices  0..7)
  8,   // Wrap 2:          8 LEDs (indices  8..15)
  8,   // Wrap 3:          8 LEDs (indices 16..23)
  8,   // Wrap 4 (Belly):  8 LEDs (indices 24..31)
  8,   // Wrap 5 (Belly):  8 LEDs (indices 32..39)
  8,   // Wrap 6:          8 LEDs (indices 40..47)
  7,   // Wrap 7:          7 LEDs (indices 48..54)
  5    // Wrap 8 (Top):    5 LEDs (indices 55..59) -> 60..299 ALL OFF!
};

uint8_t  currentMode      = 0;        // Mode 0 = Flinn's Blue Electro-Soulfire (Fire2012)!
bool     stealthOff       = false;
uint8_t  chromaIndex      = 0;
uint32_t lastChromaSwitch = 0;
uint32_t redBlinkUntil    = 0;

uint8_t  boltEnergy       = 0;
uint8_t  boltRing         = 3;
uint32_t nextBoltTime     = 0;

bool     lastBtnReading   = HIGH;
bool     btnStableState   = HIGH;
uint32_t lastDebounceTime = 0;
uint32_t pressStartTime   = 0;
bool     longPressHandled = false;

CRGBPalette16 buildThemePalette(uint8_t themeId);
void applyModeSetup(uint8_t mode);
void handleLocalButton();
void renderFire2012Lantern();
void mapHeatToSpiral();
void renderNoiseClouds(uint8_t radiusScale, uint8_t yScale, uint8_t speedDiv, bool contrastBoost);
void renderThunderstorm();
void renderManaWaves();
void renderAuroraPlasma();
void renderSlowBreath();

void setup() {
  pinMode(ONBOARD_BTN_PIN, INPUT_PULLUP);
  pinMode(EXTERNAL_BTN_PIN, INPUT_PULLUP);
  pinMode(ONBOARD_RED_LED_PIN, OUTPUT);
  digitalWrite(ONBOARD_RED_LED_PIN, LOW);

  delay(400);

  FastLED.addLeds<LED_TYPE, STRIP_DATA_PIN, COLOR_ORDER>(leds, TOTAL_STRIP_LEDS)
         .setCorrection(TypicalLEDStrip);
  FastLED.addLeds<NEOPIXEL, ONBOARD_NEOPIXEL_PIN>(onboardPixel, 1);

  FastLED.setBrightness(BRIGHTNESS);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, MAX_MILLIAMPS);

  prefs.begin("flinns_xl", false);
  uint8_t savedMode = prefs.getUChar("mode", 0);
  if (savedMode < NUM_MODES) {
    currentMode = savedMode;
  }

  applyModeSetup(currentMode);
  FastLED.clear(true);
}

void loop() {
  random16_add_entropy(esp_random() & 0xFFFF);
  handleLocalButton();

  uint32_t now = millis();
  digitalWrite(ONBOARD_RED_LED_PIN, (now < redBlinkUntil) ? HIGH : LOW);

  if (stealthOff) {
    FastLED.clear();
    onboardPixel[0] = CRGB::Black;
    FastLED.show();
    delay(20);
    return;
  }

  if (currentMode == 7 || currentMode == 12 || currentMode == 20) {
    uint16_t interval = (currentMode == 20) ? 7500 : 4800;
    if (now - lastChromaSwitch >= interval) {
      lastChromaSwitch = now;
      chromaIndex = (chromaIndex + 1) % NUM_THEMES;
      targetPalette = buildThemePalette(chromaIndex);
    }
    nblendPaletteTowardPalette(currentPalette, targetPalette, 16);
  }

  if (currentMode <= 7) {
    renderFire2012Lantern();
    mapHeatToSpiral();
  } else if (currentMode == 8) {
    renderNoiseClouds(42, 34, 14, false);
  } else if (currentMode == 9) {
    renderNoiseClouds(52, 42, 22, true);
  } else if (currentMode == 10) {
    renderThunderstorm();
  } else if (currentMode == 11) {
    renderManaWaves();
  } else if (currentMode == 12) {
    renderAuroraPlasma();
  } else {
    renderSlowBreath();
  }

  onboardPixel[0] = leds[28];

  FastLED.show();
  delay(25);
}

CRGBPalette16 buildThemePalette(uint8_t themeId) {
  switch (themeId) {
    case 0: // Flinn's Nod-Krai Blue Electro-Soulfire (DEFAULT!)
      return CRGBPalette16(CRGB::Black, CRGB(45, 0, 135),  CRGB(15, 75, 255),  CRGB(120, 225, 255));
    case 1: // Pure Ice-Blue Frostfire
      return CRGBPalette16(CRGB::Black, CRGB(0, 18, 135),  CRGB(0, 105, 255),  CRGB(80, 245, 255));
    case 2: // Deep Arcane Violet-Indigo Soulfire
      return CRGBPalette16(CRGB::Black, CRGB(75, 0, 145),  CRGB(115, 0, 255),  CRGB(0, 110, 255));
    case 3: // EmberCore Classic Magma Orange
      return CRGBPalette16(CRGB::Black, CRGB(135, 0, 0),   CRGB(255, 20, 0),   CRGB(255, 95, 0));
    case 4: // Fel / Wraith Emerald Flame
      return CRGBPalette16(CRGB::Black, CRGB(0, 90, 12),   CRGB(15, 215, 30),  CRGB(110, 255, 80));
    case 5: // Bloodforge Crimson
      return CRGBPalette16(CRGB::Black, CRGB(110, 0, 10),  CRGB(235, 0, 25),   CRGB(255, 40, 90));
    default: // Golden Tavern Lantern Flame
      return CRGBPalette16(CRGB::Black, CRGB(120, 25, 0),  CRGB(255, 90, 0),   CRGB(255, 185, 30));
  }
}

void applyModeSetup(uint8_t mode) {
  if (mode <= 6) {
    currentPalette = buildThemePalette(mode);
    targetPalette  = currentPalette;
    memset(heat, 0, sizeof(heat));
  } else if (mode == 7) {
    chromaIndex = 0;
    currentPalette = buildThemePalette(0);
    targetPalette  = buildThemePalette(1);
    lastChromaSwitch = millis();
    memset(heat, 0, sizeof(heat));
  } else if (mode == 8) {
    currentPalette = CloudColors_p;
    targetPalette  = currentPalette;
  } else if (mode == 9) {
    currentPalette = LavaColors_p;
    targetPalette  = currentPalette;
  } else if (mode == 10) {
    currentPalette = CRGBPalette16(CRGB(4, 2, 22), CRGB(28, 12, 95), CRGB(15, 85, 220), CRGB(150, 225, 255));
    targetPalette  = currentPalette;
    boltEnergy     = 0;
    nextBoltTime   = millis() + 1000;
  } else if (mode == 11) {
    currentPalette = OceanColors_p;
    targetPalette  = currentPalette;
  } else if (mode == 12) {
    chromaIndex = 0;
    currentPalette = buildThemePalette(0);
    targetPalette  = buildThemePalette(2);
    lastChromaSwitch = millis();
  } else if (mode >= 13 && mode <= 19) {
    currentPalette = buildThemePalette(mode - 13);
    targetPalette  = currentPalette;
  } else {
    chromaIndex = 0;
    currentPalette = buildThemePalette(0);
    targetPalette  = buildThemePalette(1);
    lastChromaSwitch = millis();
  }
}

void handleLocalButton() {
  bool reading = (digitalRead(ONBOARD_BTN_PIN) == LOW || digitalRead(EXTERNAL_BTN_PIN) == LOW) ? LOW : HIGH;
  uint32_t now = millis();

  if (reading != lastBtnReading) {
    lastDebounceTime = now;
  }
  lastBtnReading = reading;

  if ((now - lastDebounceTime) > 35) {
    if (reading != btnStableState) {
      btnStableState = reading;

      if (btnStableState == LOW) {
        pressStartTime = now;
        longPressHandled = false;
      } else {
        if (!longPressHandled) {
          if (stealthOff) {
            stealthOff = false;
          } else {
            currentMode = (currentMode + 1) % NUM_MODES;
            applyModeSetup(currentMode);
            prefs.putUChar("mode", currentMode);
          }
          redBlinkUntil = now + 90;
        }
      }
    }

    if (btnStableState == LOW && !longPressHandled && (now - pressStartTime > 1000)) {
      longPressHandled = true;
      stealthOff = !stealthOff;
    }
  }
}

void renderFire2012Lantern() {
  for (uint8_t x = 0; x < NUM_COLS; x++) {
    for (uint8_t y = 0; y < NUM_RINGS; y++) {
      heat[x][y] = qsub8(heat[x][y], random8(0, ((COOLING * 10) / NUM_RINGS) + 2));
    }

    uint8_t leftCol  = (x == 0) ? (NUM_COLS - 1) : (x - 1);
    uint8_t rightCol = (x + 1) % NUM_COLS;

    for (int k = NUM_RINGS - 1; k >= 2; k--) {
      uint16_t sum = (uint16_t)heat[x][k - 1] * 2
                   + (uint16_t)heat[x][k - 2] * 2
                   + (uint16_t)heat[leftCol][k - 1]
                   + (uint16_t)heat[rightCol][k - 1];
      heat[x][k] = sum / 6;
    }
    heat[x][1] = ((uint16_t)heat[x][0] * 2 + heat[x][1]) / 3;

    if (random8() < SPARKING) {
      uint8_t y = (random8() < 195) ? 0 : 1;
      heat[x][y] = qadd8(heat[x][y], random8(165, 255));
    }
  }
}

void mapHeatToSpiral() {
  FastLED.clear();
  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];
    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t col = i % NUM_COLS;
      uint8_t colorIndex = scale8(heat[col][r], 240);
      leds[cursor + i] = ColorFromPalette(currentPalette, colorIndex);
    }
    cursor += cnt;
  }
}

void renderNoiseClouds(uint8_t radiusScale, uint8_t yScale, uint8_t speedDiv, bool contrastBoost) {
  FastLED.clear();
  uint32_t ms = millis();
  uint16_t driftY = ms / speedDiv;
  uint16_t spinAngle = ms / (speedDiv * 2);

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];
    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS) + (uint8_t)spinAngle;
      uint8_t nx    = scale8(cos8(theta), radiusScale);
      uint8_t nz    = scale8(sin8(theta), radiusScale);
      uint8_t n     = inoise8(nx, r * yScale - driftY, nz);
      if (contrastBoost) {
        n = (n < 110) ? scale8(n, 90) : qadd8(n, 35);
      }
      leds[cursor + i] = ColorFromPalette(currentPalette, n, 255, LINEARBLEND);
    }
    cursor += cnt;
  }
}

void renderThunderstorm() {
  FastLED.clear();
  uint32_t now = millis();

  if (now >= nextBoltTime) {
    boltEnergy   = 255;
    boltRing     = random8(0, NUM_RINGS);
    nextBoltTime = now + ((random8() < 85) ? random16(110, 260) : random16(1200, 3200));
  } else {
    boltEnergy = scale8(boltEnergy, 185);
  }

  uint16_t driftY = now / 15;
  uint8_t  spin   = now / 32;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt      = RING_COUNTS[r];
    uint8_t ringDist = (r > boltRing) ? (r - boltRing) : (boltRing - r);

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS) + spin;
      uint8_t n     = inoise8(scale8(cos8(theta), 45), r * 36 - driftY, scale8(sin8(theta), 45));
      CRGB c        = ColorFromPalette(currentPalette, scale8(n, 210), 215, LINEARBLEND);

      if (boltEnergy > 15 && ringDist <= 1) {
        uint8_t atten = (ringDist == 0) ? boltEnergy : (boltEnergy >> 1);
        if (inoise8(i * 65, now) > 95) {
          c += CRGB(scale8(165, atten), scale8(215, atten), atten);
        }
      }
      leds[cursor + i] = c;
    }
    cursor += cnt;
  }
}

void renderManaWaves() {
  FastLED.clear();
  uint32_t ms = millis();
  uint8_t phase1 = ms / 14;
  uint8_t phase2 = ms / 21;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];
    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS);
      uint8_t w1    = sin8((r * 32) - phase1 + (theta >> 1));
      uint8_t w2    = sin8(theta + phase2 - (r * 22));
      uint8_t idx   = (w1 >> 1) + (w2 >> 1);
      uint8_t bri   = 95 + scale8(w1, 160);
      leds[cursor + i] = ColorFromPalette(currentPalette, idx, bri, LINEARBLEND);
    }
    cursor += cnt;
  }
}

void renderAuroraPlasma() {
  FastLED.clear();
  uint32_t ms = millis();
  uint8_t t1 = ms / 18;
  uint8_t t2 = ms / 27;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];
    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS);
      uint8_t p1    = sin8(theta + t1);
      uint8_t p2    = sin8(r * 28 - t2);
      uint8_t p3    = sin8(theta + (r * 18) + (t1 >> 1));
      uint8_t wave  = ((uint16_t)p1 + p2 + p3) / 3;
      uint8_t palIdx = 45 + scale8(wave, 190);
      uint8_t bri    = 115 + scale8(p2, 140);
      leds[cursor + i] = ColorFromPalette(currentPalette, palIdx, bri, LINEARBLEND);
    }
    cursor += cnt;
  }
}

void renderSlowBreath() {
  FastLED.clear();
  uint32_t sms    = millis();
  uint16_t angle  = (uint16_t)(((sms % 7500UL) * 65536ULL) / 7500ULL);
  uint16_t s16    = (uint16_t)((int32_t)sin16(angle) + 32768L);
  uint8_t  breath = s16 >> 8;

  uint8_t  intensity  = 28 + scale8(breath, 227);
  uint8_t  basePalIdx = 72 + scale8(breath, 133);
  uint16_t drift      = sms / 26;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];
    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS);
      uint8_t n     = inoise8(scale8(cos8(theta), 40), r * 28 - drift, scale8(sin8(theta), 40));
      int16_t palIdx = (int16_t)basePalIdx + (((int16_t)n - 128) >> 3);
      if (palIdx < 52)  palIdx = 52;
      if (palIdx > 235) palIdx = 235;
      leds[cursor + i] = ColorFromPalette(currentPalette, (uint8_t)palIdx, intensity, LINEARBLEND);
    }
    cursor += cnt;
  }
}
