#include <Arduino.h>
#include <FastLED.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_now.h>

// ============================================================================
//  @cosplaydad3d EMBERCORE HOLY HAND GRENADE — WIRELESS SLAVE ESP32 (#6160)
// ============================================================================
//  • Syncs wirelessly via ESP-NOW as SLAVE to the Shoulder Armor Master!
//    (Tap the button on the Shoulder Armor -> Grenade instantly switches color,
//     mode, and 7.5s breath phase in <2ms from 50+ feet away!)
//  • Also lets you click the Grenade's own '0' button for standalone bench tests
//    when the Shoulder Master is powered off (never overrides the Master!).
//  • 6-Wrap Continuous Spiral Map (7 LEDs/wrap × 5 + 5 partial = 40 LEDs; 40..299 OFF)
// ============================================================================

#define STRIP_DATA_PIN        33      // Right-edge 5V level-shifted NeoPixel pad '33'
#define ONBOARD_NEOPIXEL_PIN  18      // Built-in RGB NeoPixel right on the Sparkle Motion Mini PCB
#define ONBOARD_RED_LED_PIN   12      // Built-in little red indicator LED on PCB
#define ONBOARD_BTN_PIN       0       // Built-in '0' / Boot tactile button on PCB (local test)
#define EXTERNAL_BTN_PIN      27      // Optional external switch pad '27' (to GND)

#define TOTAL_STRIP_LEDS      300     // Clears up to 300 pixels so any un-cut tail stays 100% dark
#define LED_TYPE              WS2812B
#define COLOR_ORDER           GRB
#define BRIGHTNESS            165     // 0-255 master brightness
#define MAX_MILLIAMPS         380     // 1S-safe 380mA cap (prevents voltage sag on 150mAh 1S!)

// ================= 6-WRAP SPIRAL SETTINGS (40 LEDs TOTAL) =================
#define NUM_RINGS             6       // 6 spiral wraps (5 full wraps of 7 + 1 partial wrap of 5)
#define NUM_COLS              7       // 7 LEDs per full 360° spiral wrap
#define TOTAL_GRENADE_LEDS    40      // 7 + 7 + 7 + 7 + 7 + 5 = 40 active LEDs (40..299 OFF)
#define COOLING               30      // Tuned for 6-wrap vertical height so flames lick the top wrap
#define SPARKING              68
#define NUM_THEMES            7
#define NUM_MODES             21      // Identical 21-mode table to Shoulder Master!

CRGB leds[TOTAL_STRIP_LEDS];
CRGB onboardPixel[1];
uint8_t heat[NUM_COLS][NUM_RINGS];
CRGBPalette16 currentPalette;
CRGBPalette16 targetPalette;
Preferences prefs;

// 6 Spiral Wraps: 7 LEDs per wrap × 5 full wraps + 5 LEDs on partial 6th wrap = 40 LEDs
const uint8_t RING_COUNTS[NUM_RINGS] = {
  7,   // Wrap 1 (Bottom):  7 LEDs (indices  0..6)
  7,   // Wrap 2:           7 LEDs (indices  7..13)
  7,   // Wrap 3:           7 LEDs (indices 14..20)
  7,   // Wrap 4:           7 LEDs (indices 21..27)
  7,   // Wrap 5:           7 LEDs (indices 28..34)
  5    // Wrap 6 (Partial): 5 LEDs (indices 35..39) -> 40..299 ALL OFF!
};

uint8_t  currentMode      = 0;
bool     stealthOff       = false;
uint8_t  chromaIndex      = 0;
uint32_t lastChromaSwitch = 0;
int32_t  syncTimeOffset   = 0;
uint32_t redBlinkUntil    = 0;

// Thunderstorm state (Mode 10)
uint8_t  boltEnergy       = 0;
uint8_t  boltRing         = 2;
uint32_t nextBoltTime     = 0;

// Local standalone button state
bool     lastBtnReading   = HIGH;
bool     btnStableState   = HIGH;
uint32_t lastDebounceTime = 0;
uint32_t pressStartTime   = 0;
bool     longPressHandled = false;

// ================= ESP-NOW WIRELESS SYNC PACKET (Matches Shoulder Master) =================
struct __attribute__((packed)) ArmorSyncPacket {
  uint16_t magic;         // 0xEC32
  uint8_t  mode;          // 0..20
  uint8_t  stealth;       // 0 or 1
  uint8_t  chroma;        // 0..6
  uint32_t masterMillis;  // Master clock for synchronized breathing & waves
};

volatile bool rxPending = false;
ArmorSyncPacket rxBuf;

uint32_t syncedMillis() {
  return (uint32_t)((int32_t)millis() + syncTimeOffset);
}

CRGBPalette16 buildThemePalette(uint8_t themeId);
void applyModeSetup(uint8_t mode);
void handleLocalButton();
void renderFire2012Sphere();
void mapSphereHeatToSpiral();
void renderSphereNoiseClouds(uint8_t radiusScale, uint8_t yScale, uint8_t speedDiv, bool contrastBoost);
void renderSphereThunderstorm();
void renderSphereManaWaves();
void renderSphereAuroraPlasma();
void renderSphereSlowBreath();

#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
void onEspNowRecv(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
#else
void onEspNowRecv(const uint8_t *mac, const uint8_t *data, int len) {
#endif
  if (len == sizeof(ArmorSyncPacket)) {
    ArmorSyncPacket pkt;
    memcpy(&pkt, data, sizeof(ArmorSyncPacket));
    if (pkt.magic == 0xEC32 && pkt.mode < NUM_MODES) {
      memcpy((void *)&rxBuf, &pkt, sizeof(ArmorSyncPacket));
      rxPending = true;
    }
  }
}

void initEspNowSlave() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  if (esp_now_init() == ESP_OK) {
    esp_now_register_recv_cb(onEspNowRecv);
  }
}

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

  prefs.begin("grenade", false);
  uint8_t savedMode = prefs.getUChar("mode", 0);
  if (savedMode < NUM_MODES) {
    currentMode = savedMode;
  }

  applyModeSetup(currentMode);
  FastLED.clear(true);

  initEspNowSlave();
}

void loop() {
  random16_add_entropy(esp_random() & 0xFFFF);
  handleLocalButton();

  // Apply wireless Master commands from Shoulder Armor!
  if (rxPending) {
    noInterrupts();
    ArmorSyncPacket pkt;
    memcpy(&pkt, (const void *)&rxBuf, sizeof(ArmorSyncPacket));
    rxPending = false;
    interrupts();

    syncTimeOffset = (int32_t)pkt.masterMillis - (int32_t)millis();
    bool newStealth = (pkt.stealth != 0);
    if (pkt.mode != currentMode) {
      currentMode = pkt.mode;
      applyModeSetup(currentMode);
      prefs.putUChar("mode", currentMode);
      redBlinkUntil = millis() + 70; // Quick red wink confirming wireless packet received!
    }
    if (currentMode == 7 || currentMode == 12 || currentMode == 20) {
      chromaIndex = pkt.chroma % NUM_THEMES;
      targetPalette = buildThemePalette(chromaIndex);
    }
    stealthOff = newStealth;
  }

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
    renderFire2012Sphere();
    mapSphereHeatToSpiral();
  } else if (currentMode == 8) {
    renderSphereNoiseClouds(42, 40, 14, false);
  } else if (currentMode == 9) {
    renderSphereNoiseClouds(52, 48, 22, true);
  } else if (currentMode == 10) {
    renderSphereThunderstorm();
  } else if (currentMode == 11) {
    renderSphereManaWaves();
  } else if (currentMode == 12) {
    renderSphereAuroraPlasma();
  } else {
    renderSphereSlowBreath();
  }

  // Mirror equator LED (#18) onto the built-in PCB NeoPixel (GPIO 18) for instant wireless bench testing!
  onboardPixel[0] = leds[18];

  FastLED.show();
  delay(25); // ~40 FPS
}

CRGBPalette16 buildThemePalette(uint8_t themeId) {
  switch (themeId) {
    case 0: // Embercore Magma
      return CRGBPalette16(CRGB::Black, CRGB(135, 0, 0),   CRGB(255, 20, 0),  CRGB(255, 85, 0));
    case 1: // Arcane Soulfire
      return CRGBPalette16(CRGB::Black, CRGB(75, 0, 140),  CRGB(105, 0, 255), CRGB(0, 85, 255));
    case 2: // Fel / Necro Flame
      return CRGBPalette16(CRGB::Black, CRGB(0, 90, 8),    CRGB(15, 215, 0),  CRGB(95, 255, 0));
    case 3: // Frostfire
      return CRGBPalette16(CRGB::Black, CRGB(0, 18, 130),  CRGB(0, 95, 255),  CRGB(0, 235, 255));
    case 4: // Bloodforge Crimson
      return CRGBPalette16(CRGB::Black, CRGB(110, 0, 10),  CRGB(235, 0, 25),  CRGB(255, 30, 80));
    case 5: // Dragon Solar Gold
      return CRGBPalette16(CRGB::Black, CRGB(120, 25, 0),  CRGB(255, 90, 0),  CRGB(255, 175, 0));
    default: // Void Amethyst
      return CRGBPalette16(CRGB::Black, CRGB(55, 0, 120),  CRGB(170, 0, 255), CRGB(255, 0, 140));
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
    currentPalette = CRGBPalette16(CRGB(2, 4, 18), CRGB(12, 28, 85), CRGB(0, 80, 140), CRGB(90, 200, 255));
    targetPalette  = currentPalette;
    boltEnergy     = 0;
    nextBoltTime   = millis() + 1200;
  } else if (mode == 11) {
    currentPalette = OceanColors_p;
    targetPalette  = currentPalette;
  } else if (mode == 12) {
    chromaIndex = 1;
    currentPalette = buildThemePalette(1);
    targetPalette  = buildThemePalette(6);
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

// ================= SEAMLESS 360° SPHERICAL SPIRAL RENDERERS =================

// 1. Fire2012 with 360° seamless wrap-around columns from Bottom Ring 0 -> Top Ring 4
void renderFire2012Sphere() {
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
      uint8_t y = (random8() < 200) ? 0 : 1;
      heat[x][y] = qadd8(heat[x][y], random8(155, 255));
    }
  }
}

void mapSphereHeatToSpiral() {
  FastLED.clear();

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];

    for (uint8_t i = 0; i < cnt; i++) {
      // Direct 1:1 vertical column alignment across all 7-LED spiral wraps (including partial Wrap 6!)
      uint8_t col = i % NUM_COLS;
      uint8_t colorIndex = scale8(heat[col][r], 240);
      leds[cursor + i] = ColorFromPalette(currentPalette, colorIndex);
    }

    cursor += cnt;
  }
}

// 2. Seamless 3D Cylindrical/Spherical Perlin Clouds & Boiling Lava
void renderSphereNoiseClouds(uint8_t radiusScale, uint8_t yScale, uint8_t speedDiv, bool contrastBoost) {
  FastLED.clear();
  uint32_t ms = syncedMillis();
  uint16_t driftY = ms / speedDiv;
  uint16_t spinAngle = ms / (speedDiv * 2);

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS) + (uint8_t)spinAngle;
      uint8_t nx    = scale8(cos8(theta), radiusScale);
      uint8_t nz    = scale8(sin8(theta), radiusScale);

      uint8_t n = inoise8(nx, r * yScale - driftY, nz);
      if (contrastBoost) {
        n = (n < 110) ? scale8(n, 90) : qadd8(n, 35);
      }
      leds[cursor + i] = ColorFromPalette(currentPalette, n, 255, LINEARBLEND);
    }

    cursor += cnt;
  }
}

// 3. Spherical Storm Clouds + Crackling Arc Lightning
void renderSphereThunderstorm() {
  FastLED.clear();
  uint32_t now = millis();

  if (now >= nextBoltTime) {
    boltEnergy   = 255;
    boltRing     = random8(0, NUM_RINGS);
    nextBoltTime = now + ((random8() < 75) ? random16(120, 280) : random16(1400, 3800));
  } else {
    boltEnergy = scale8(boltEnergy, 185);
  }

  uint32_t sms = syncedMillis();
  uint16_t driftY = sms / 15;
  uint8_t  spin   = sms / 32;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt      = RING_COUNTS[r];
    uint8_t ringDist = (r > boltRing) ? (r - boltRing) : (boltRing - r);

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS) + spin;
      uint8_t n     = inoise8(scale8(cos8(theta), 45), r * 42 - driftY, scale8(sin8(theta), 45));
      CRGB c        = ColorFromPalette(currentPalette, scale8(n, 210), 215, LINEARBLEND);

      if (boltEnergy > 15 && ringDist <= 1) {
        uint8_t atten = (ringDist == 0) ? boltEnergy : (boltEnergy >> 1);
        if (inoise8(i * 65, now) > 95) {
          c += CRGB(scale8(170, atten), scale8(220, atten), atten);
        }
      }
      leds[cursor + i] = c;
    }

    cursor += cnt;
  }
}

// 4. Spherical Mana Tide Waves
void renderSphereManaWaves() {
  FastLED.clear();
  uint32_t ms = syncedMillis();
  uint8_t phase1 = ms / 14;
  uint8_t phase2 = ms / 21;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS);
      uint8_t w1    = sin8((r * 40) - phase1 + (theta >> 1));
      uint8_t w2    = sin8(theta + phase2 - (r * 26));
      uint8_t idx   = (w1 >> 1) + (w2 >> 1);
      uint8_t bri   = 95 + scale8(w1, 160);

      leds[cursor + i] = ColorFromPalette(currentPalette, idx, bri, LINEARBLEND);
    }

    cursor += cnt;
  }
}

// 5. Spherical Arcane Aurora Plasma
void renderSphereAuroraPlasma() {
  FastLED.clear();
  uint32_t ms = syncedMillis();
  uint8_t t1 = ms / 18;
  uint8_t t2 = ms / 27;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS);
      uint8_t p1    = sin8(theta + t1);
      uint8_t p2    = sin8(r * 36 - t2);
      uint8_t p3    = sin8(theta + (r * 22) + (t1 >> 1));
      uint8_t wave  = ((uint16_t)p1 + p2 + p3) / 3;

      uint8_t palIdx = 45 + scale8(wave, 190);
      uint8_t bri    = 115 + scale8(p2, 140);
      leds[cursor + i] = ColorFromPalette(currentPalette, palIdx, bri, LINEARBLEND);
    }

    cursor += cnt;
  }
}

// 6. Synchronized Slow Inhale / Exhale Breath (100% locked to Shoulder Master's syncedMillis!)
void renderSphereSlowBreath() {
  FastLED.clear();

  uint32_t sms    = syncedMillis();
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
      uint8_t n     = inoise8(scale8(cos8(theta), 40), r * 34 - drift, scale8(sin8(theta), 40));
      int16_t palIdx = (int16_t)basePalIdx + (((int16_t)n - 128) >> 3);
      if (palIdx < 52)  palIdx = 52;
      if (palIdx > 235) palIdx = 235;

      leds[cursor + i] = ColorFromPalette(currentPalette, (uint8_t)palIdx, intensity, LINEARBLEND);
    }

    cursor += cnt;
  }
}
