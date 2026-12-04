#include <FastLED.h>
#include <EEPROM.h>

// ================= HARDWARE SETTINGS =================
#define DATA_PIN          6       // LED strip GREEN wire -> D6 on Nano
#define BUTTON_PIN        2       // Pushbutton between D2 and GND (no resistor needed!)
#define TOTAL_STRIP_LEDS  300     // Full 5m roll count (keeps all unused tail LEDs dark)
#define LED_TYPE          WS2812B
#define COLOR_ORDER       GRB     // BTF-Lighting WS2812B ECO color order
#define BRIGHTNESS        165     // 0-255 master brightness

// ================= FIRE2012 SETTINGS =================
#define COOLING           46
#define SPARKING          55

#define NUM_COLS          20      // Widest row on shoulder armor (20 LEDs)
#define NUM_ROWS          10      // 10 horizontal rows on shoulder armor
#define NUM_THEMES        7       // 7 fantasy armor color worlds
#define NUM_MODES         21      // 0..6 Sparks/Ignite | 7..12 Cool 2D Effects | 13..20 Slow Breath!

#define EEPROM_SIG_ADDR   0
#define EEPROM_MODE_ADDR  1
#define EEPROM_MAGIC      0xEF    // Bumped so first boot starts cleanly at Mode 0 (Magma Sparks/Ignite)

CRGB leds[TOTAL_STRIP_LEDS];
uint8_t heat[NUM_COLS][NUM_ROWS];
CRGBPalette16 currentPalette;
CRGBPalette16 targetPalette;

// ================= COMPLETE 21-MODE ROSTER =================
// --- GROUP 1: SPARKS & IGNITE (Fire2012) [Modes 0..6] ---
//   0:  Sparks/Ignite - Embercore Magma (Red -> Forge Orange)
//   1:  Sparks/Ignite - Arcane Soulfire (Violet -> Electric Blue)
//   2:  Sparks/Ignite - Fel / Necro Flame (Jade -> Toxic Green)
//   3:  Sparks/Ignite - Frostfire (Abyssal Navy -> Ice Cyan)
//   4:  Sparks/Ignite - Bloodforge Crimson (Dark Ruby -> Scarlet)
//   5:  Sparks/Ignite - Dragon Solar Gold (Bronze -> Sunfire Gold)
//   6:  Sparks/Ignite - Void Amethyst (Indigo -> Hot Neon Magenta)
//
// --- GROUP 2: COOL 2D ARMOR EFFECTS [Modes 7..12] ---
//   7:  7-Color Morphing Fire (Sparks/Ignite smoothly gliding through all 7 colors)
//   8:  Rolling Sky & Mist Clouds (FastLED CloudColors_p 2D drifting clouds!)
//   9:  Boiling Lava Crust (FastLED LavaColors_p slow tectonic magma veins!)
//  10:  Thunderstorm Clouds + Crackling Lightning Arcs!
//  11:  Ocean / Mana Tide Waves (FastLED OceanColors_p Pacifica-style rolling surf!)
//  12:  Arcane Aurora Plasma Swirl (Silky 2D color-shifting plasma interference!)
//
// --- GROUP 3: SLOW INHALE / EXHALE BREATH (~7.5s Cycle) [Modes 13..20] ---
//  13:  Slow Breath - Embercore Magma
//  14:  Slow Breath - Arcane Soulfire
//  15:  Slow Breath - Fel / Necro Green
//  16:  Slow Breath - Frostfire Ice
//  17:  Slow Breath - Bloodforge Crimson
//  18:  Slow Breath - Dragon Solar Gold
//  19:  Slow Breath - Void Amethyst
//  20:  Slow Breath - 7-Color Smooth Drift
//
//  (Hold button 1 second = Stealth Blackout OFF; tap once to wake!)

uint8_t  currentMode      = 0;
bool     stealthOff       = false;
uint8_t  chromaIndex      = 0;
uint32_t lastChromaSwitch = 0;

// Lightning state for Mode 10 (Thunderstorm)
uint8_t   boltEnergy      = 0;
uint8_t   boltRow         = 0;
uint32_t nextBoltTime    = 0;

// Button state tracking
bool     lastBtnReading   = HIGH;
bool     btnStableState   = HIGH;
uint32_t lastDebounceTime = 0;
uint32_t pressStartTime   = 0;
bool     longPressHandled = false;

// Custom serpentine row map deployed on actual Shoulder Armor (Row 1 TOP -> Row 10 BOTTOM)
// Total lit = 142 LEDs + 8 dark U-turn LEDs = indices 0..149; indices 150..299 stay OFF!
struct RowSpec {
  uint8_t flatCount;
  uint8_t turnLeds;
  bool    rightToLeft;
};

const RowSpec rows[NUM_ROWS] = {
  { 20, 0, true  }, // Row 1  (TOP Crest):    20 ON, skip 0
  { 20, 2, false }, // Row 2:                 20 ON, skip 2 for the turn
  { 20, 0, true  }, // Row 3:                 20 ON, skip 0
  { 19, 1, false }, // Row 4:                 19 ON, skip 1 for the turn
  { 16, 1, true  }, // Row 5:                 16 ON, skip 1 for the turn
  { 15, 1, false }, // Row 6:                 15 ON, skip 1 for the turn
  { 10, 1, true  }, // Row 7:                 10 ON, skip 1 for the turn
  {  9, 1, false }, // Row 8:                  9 ON, skip 1 for the turn
  {  6, 1, true  }, // Row 9:                  6 ON, skip 1 for the turn
  {  7, 0, false }  // Row 10 (BOTTOM Point):  7 ON, rest of strip OFF
};

CRGBPalette16 buildThemePalette(uint8_t themeId);
void applyModeSetup(uint8_t mode);
void handleButton();
void renderFire2012();
void mapHeatToStrip();
void renderNoiseClouds(uint8_t xScale, uint8_t yScale, uint8_t speedDiv, bool contrastBoost);
void renderThunderstorm();
void renderManaTideWaves();
void renderAuroraPlasma();
void renderSlowBreath();

void setup() {
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  delay(800);

  FastLED.addLeds<LED_TYPE, DATA_PIN, COLOR_ORDER>(leds, TOTAL_STRIP_LEDS)
         .setCorrection(TypicalLEDStrip);

  FastLED.setBrightness(BRIGHTNESS);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, 3000);

  if (EEPROM.read(EEPROM_SIG_ADDR) == EEPROM_MAGIC) {
    uint8_t saved = EEPROM.read(EEPROM_MODE_ADDR);
    if (saved < NUM_MODES) {
      currentMode = saved;
    }
  } else {
    EEPROM.write(EEPROM_SIG_ADDR, EEPROM_MAGIC);
    EEPROM.write(EEPROM_MODE_ADDR, currentMode);
  }

  applyModeSetup(currentMode);
  FastLED.clear(true);
}

void loop() {
  random16_add_entropy(random());
  handleButton();

  if (stealthOff) {
    FastLED.clear();
    FastLED.show();
    delay(20);
    return;
  }

  // Smoothly cross-fade palettes in auto-morphing modes (7, 12, 20)
  if (currentMode == 7 || currentMode == 12 || currentMode == 20) {
    uint32_t now = millis();
    uint16_t interval = (currentMode == 20) ? 7500 : 4800;
    if (now - lastChromaSwitch >= interval) {
      lastChromaSwitch = now;
      chromaIndex = (chromaIndex + 1) % NUM_THEMES;
      targetPalette = buildThemePalette(chromaIndex);
    }
    nblendPaletteTowardPalette(currentPalette, targetPalette, 16);
  }

  if (currentMode <= 7) {
    // Modes 0..6 (7 single-color Sparks/Ignite) + Mode 7 (7-Color Morph Fire)
    renderFire2012();
    mapHeatToStrip();
  } else if (currentMode == 8) {
    // Mode 8: Rolling Sky & Mist Clouds (CloudColors_p)
    renderNoiseClouds(26, 32, 14, false);
  } else if (currentMode == 9) {
    // Mode 9: Boiling Molten Lava Crust (LavaColors_p)
    renderNoiseClouds(36, 40, 22, true);
  } else if (currentMode == 10) {
    // Mode 10: Thunderstorm Clouds + Crackling Lightning
    renderThunderstorm();
  } else if (currentMode == 11) {
    // Mode 11: Ocean / Mana Tide Waves (OceanColors_p)
    renderManaTideWaves();
  } else if (currentMode == 12) {
    // Mode 12: Arcane Aurora Plasma Swirl
    renderAuroraPlasma();
  } else {
    // Modes 13..20: Slow Meditative Inhale / Exhale Breath (~7.5s cycle)
    renderSlowBreath();
  }

  FastLED.show();
  delay(25); // ~40 FPS for silky-smooth fades and clouds
}

CRGBPalette16 buildThemePalette(uint8_t themeId) {
  switch (themeId) {
    case 0: // Embercore Magma (Deep Blood Coal -> Volcanic Red -> Forge Amber-Orange)
      return CRGBPalette16(CRGB::Black, CRGB(135, 0, 0),   CRGB(255, 20, 0),  CRGB(255, 85, 0));

    case 1: // Arcane Soulfire (Shadow Violet -> Royal Purple -> Electric Sapphire Blue)
      return CRGBPalette16(CRGB::Black, CRGB(75, 0, 140),  CRGB(105, 0, 255), CRGB(0, 85, 255));

    case 2: // Fel / Necro Flame (Swamp Jade -> Toxic Emerald -> Eldritch Chartreuse)
      return CRGBPalette16(CRGB::Black, CRGB(0, 90, 8),    CRGB(15, 215, 0),  CRGB(95, 255, 0));

    case 3: // Frostfire (Abyssal Navy -> Glacier Cobalt -> Frozen Ice Cyan)
      return CRGBPalette16(CRGB::Black, CRGB(0, 18, 130),  CRGB(0, 95, 255),  CRGB(0, 235, 255));

    case 4: // Bloodforge Crimson (Dark Maroon -> Blood Ruby -> Intense Scarlet)
      return CRGBPalette16(CRGB::Black, CRGB(110, 0, 10),  CRGB(235, 0, 25),  CRGB(255, 30, 80));

    case 5: // Dragon Solar Gold (Smoldering Bronze -> Amber -> Blazing Sunfire Gold)
      return CRGBPalette16(CRGB::Black, CRGB(120, 25, 0),  CRGB(255, 90, 0),  CRGB(255, 175, 0));

    default: // Void Amethyst (Dark Indigo -> Deep Violet -> Hot Neon Magenta)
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
    // Deep storm-cloud palette (Midnight -> Slate Blue -> Storm Teal -> Electric Cyan)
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
    // Mode 20: 7-Color Drift Slow Breath
    chromaIndex = 0;
    currentPalette = buildThemePalette(0);
    targetPalette  = buildThemePalette(1);
    lastChromaSwitch = millis();
  }
}

void handleButton() {
  bool reading = digitalRead(BUTTON_PIN);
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
            EEPROM.update(EEPROM_MODE_ADDR, currentMode);
          }
        }
      }
    }

    // Hold button for 1 second -> toggle Stealth Blackout OFF
    if (btnStableState == LOW && !longPressHandled && (now - pressStartTime > 1000)) {
      longPressHandled = true;
      stealthOff = !stealthOff;
    }
  }
}

// ================= GROUP 1: SPARKS & IGNITE (FIRE2012) =================
void renderFire2012() {
  for (uint8_t x = 0; x < NUM_COLS; x++) {
    for (uint8_t y = 0; y < NUM_ROWS; y++) {
      heat[x][y] = qsub8(heat[x][y], random8(0, ((COOLING * 10) / NUM_ROWS) + 2));
    }

    for (int k = NUM_ROWS - 1; k >= 2; k--) {
      uint8_t leftCol  = (x > 0) ? (x - 1) : x;
      uint8_t rightCol = (x < NUM_COLS - 1) ? (x + 1) : x;
      uint16_t sum = (uint16_t)heat[x][k - 1] * 2
                   + (uint16_t)heat[x][k - 2] * 2
                   + (uint16_t)heat[leftCol][k - 1]
                   + (uint16_t)heat[rightCol][k - 1];
      heat[x][k] = sum / 6;
    }
    heat[x][1] = ((uint16_t)heat[x][0] * 2 + heat[x][1]) / 3;

    if (random8() < SPARKING) {
      uint8_t y = (random8() < 190) ? 0 : 1;
      heat[x][y] = qadd8(heat[x][y], random8(150, 255));
    }
  }
}

void mapHeatToStrip() {
  FastLED.clear();

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_ROWS; r++) {
    uint8_t cnt = rows[r].flatCount;
    bool    rtl = rows[r].rightToLeft;
    uint8_t startCol = (NUM_COLS - cnt) / 2;
    uint8_t heatY    = (NUM_ROWS - 1) - r; // Row 10 (r=9) is bottom y=0 -> rises UP to Row 1 (r=0, y=9)

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t posFromLeft = rtl ? (cnt - 1 - i) : i;
      uint8_t col = startCol + posFromLeft;

      uint8_t colorIndex = scale8(heat[col][heatY], 240);
      leds[cursor + i] = ColorFromPalette(currentPalette, colorIndex);
    }

    cursor += cnt + rows[r].turnLeds;
  }
}

// ================= GROUP 2: COOL 2D ARMOR EFFECTS =================

// Modes 8 & 9: 2D Perlin Drifting Clouds (CloudColors_p) & Boiling Lava Crust (LavaColors_p)
void renderNoiseClouds(uint8_t xScale, uint8_t yScale, uint8_t speedDiv, bool contrastBoost) {
  FastLED.clear();
  uint32_t ms = millis();
  uint16_t driftY = ms / speedDiv;
  uint16_t driftX = ms / (speedDiv * 3);
  uint16_t driftZ = ms / (speedDiv * 2);

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_ROWS; r++) {
    uint8_t cnt = rows[r].flatCount;
    bool    rtl = rows[r].rightToLeft;
    uint8_t startCol = (NUM_COLS - cnt) / 2;
    uint8_t heatY    = (NUM_ROWS - 1) - r;

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t posFromLeft = rtl ? (cnt - 1 - i) : i;
      uint8_t col = startCol + posFromLeft;

      uint8_t n = inoise8(col * xScale + driftX, heatY * yScale - driftY, driftZ);
      if (contrastBoost) {
        // Sharpen dark basalt crust vs glowing magma fissures for Lava mode
        n = (n < 110) ? scale8(n, 90) : qadd8(n, 35);
      }
      leds[cursor + i] = ColorFromPalette(currentPalette, n, 255, LINEARBLEND);
    }

    cursor += cnt + rows[r].turnLeds;
  }
}

// Mode 10: Rolling Storm Clouds + Crackling Sheet Lightning
void renderThunderstorm() {
  FastLED.clear();
  uint32_t now = millis();

  if (now >= nextBoltTime) {
    boltEnergy = 255;
    boltRow    = random8(0, NUM_ROWS);
    // Occasional double-strike, otherwise 1.4s - 3.8s between strikes
    nextBoltTime = now + ((random8() < 75) ? random16(120, 280) : random16(1400, 3800));
  } else {
    boltEnergy = scale8(boltEnergy, 185); // Crisp lightning decay
  }

  uint16_t driftY = now / 15;
  uint16_t driftZ = now / 28;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_ROWS; r++) {
    uint8_t cnt = rows[r].flatCount;
    bool    rtl = rows[r].rightToLeft;
    uint8_t startCol = (NUM_COLS - cnt) / 2;
    uint8_t heatY    = (NUM_ROWS - 1) - r;
    uint8_t rowDist  = (r > boltRow) ? (r - boltRow) : (boltRow - r);

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t posFromLeft = rtl ? (cnt - 1 - i) : i;
      uint8_t col = startCol + posFromLeft;

      uint8_t n = inoise8(col * 30, heatY * 34 - driftY, driftZ);
      CRGB c = ColorFromPalette(currentPalette, scale8(n, 210), 215, LINEARBLEND);

      if (boltEnergy > 15 && rowDist <= 2) {
        uint8_t atten = (rowDist == 0) ? boltEnergy : (boltEnergy >> rowDist);
        uint8_t jag   = inoise8(col * 75, now);
        if (jag > 95) {
          c += CRGB(scale8(170, atten), scale8(220, atten), atten);
        }
      }
      leds[cursor + i] = c;
    }

    cursor += cnt + rows[r].turnLeds;
  }
}

// Mode 11: Pacifica-Inspired Rolling Ocean / Mana Tide Waves
void renderManaTideWaves() {
  FastLED.clear();
  uint32_t ms = millis();
  uint8_t phase1 = ms / 14;
  uint8_t phase2 = ms / 21;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_ROWS; r++) {
    uint8_t cnt = rows[r].flatCount;
    bool    rtl = rows[r].rightToLeft;
    uint8_t startCol = (NUM_COLS - cnt) / 2;
    uint8_t heatY    = (NUM_ROWS - 1) - r;

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t posFromLeft = rtl ? (cnt - 1 - i) : i;
      uint8_t col = startCol + posFromLeft;

      uint8_t w1 = sin8((heatY * 26) - phase1 + (col * 9));
      uint8_t w2 = sin8((col * 19) + phase2 - (heatY * 14));
      uint8_t idx = (w1 >> 1) + (w2 >> 1);
      uint8_t bri = 95 + scale8(w1, 160);

      leds[cursor + i] = ColorFromPalette(currentPalette, idx, bri, LINEARBLEND);
    }

    cursor += cnt + rows[r].turnLeds;
  }
}

// Mode 12: Arcane Aurora 2D Plasma Swirl
void renderAuroraPlasma() {
  FastLED.clear();
  uint32_t ms = millis();
  uint8_t t1 = ms / 18;
  uint8_t t2 = ms / 27;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_ROWS; r++) {
    uint8_t cnt = rows[r].flatCount;
    bool    rtl = rows[r].rightToLeft;
    uint8_t startCol = (NUM_COLS - cnt) / 2;
    uint8_t heatY    = (NUM_ROWS - 1) - r;

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t posFromLeft = rtl ? (cnt - 1 - i) : i;
      uint8_t col = startCol + posFromLeft;

      uint8_t p1 = sin8(col * 16 + t1);
      uint8_t p2 = sin8(heatY * 22 - t2);
      uint8_t p3 = sin8((col + heatY) * 12 + (t1 >> 1));
      uint8_t wave = ((uint16_t)p1 + p2 + p3) / 3;

      // Map 45..235 so plasma stays deeply saturated without harsh black holes
      uint8_t palIdx = 45 + scale8(wave, 190);
      uint8_t bri    = 115 + scale8(p2, 140);
      leds[cursor + i] = ColorFromPalette(currentPalette, palIdx, bri, LINEARBLEND);
    }

    cursor += cnt + rows[r].turnLeds;
  }
}

// ================= GROUP 3: SLOW INHALE / EXHALE BREATH =================
// Pure, calm ~7.5-second breath (8 BPM: ~3.75s slow inhale, ~3.75s slow exhale).
// Smoothly raises and lowers overall intensity (no flashing, no pitch-black cutout!)
// while gently warming/cooling the hue along the palette as it breathes in and out.
void renderSlowBreath() {
  FastLED.clear();

  // 16-bit sine wave for silky-smooth sub-step brightness & hue interpolation
  uint16_t wave16 = beatsin16(8, 0, 65535);
  uint8_t  breath = wave16 >> 8; // 0..255 smooth sine

  // Intensity glides smoothly from a warm 28 (~11% smoldering glow) up to 255 (100% full glow)
  uint8_t intensity  = 28 + scale8(breath, 227);

  // Subtle color shift as intensity rises & falls:
  // Exhale = deep base tone (palette ~72) <-> Inhale = brighter highlight tone (palette ~205)
  uint8_t basePalIdx = 72 + scale8(breath, 133);

  uint16_t drift = millis() / 26;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_ROWS; r++) {
    uint8_t cnt = rows[r].flatCount;
    bool    rtl = rows[r].rightToLeft;
    uint8_t startCol = (NUM_COLS - cnt) / 2;
    uint8_t heatY    = (NUM_ROWS - 1) - r;

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t posFromLeft = rtl ? (cnt - 1 - i) : i;
      uint8_t col = startCol + posFromLeft;

      // Gentle ±14 organic texture so the glowing armor feels alive rather than static
      uint8_t n = inoise8(col * 32, heatY * 32 - drift);
      int16_t palIdx = (int16_t)basePalIdx + (((int16_t)n - 128) >> 3);
      if (palIdx < 52)  palIdx = 52;
      if (palIdx > 235) palIdx = 235;

      leds[cursor + i] = ColorFromPalette(currentPalette, (uint8_t)palIdx, intensity, LINEARBLEND);
    }

    cursor += cnt + rows[r].turnLeds;
  }
}
