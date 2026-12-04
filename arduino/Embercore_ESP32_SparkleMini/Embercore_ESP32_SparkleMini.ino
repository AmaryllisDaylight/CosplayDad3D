#include <Arduino.h>
#include <FastLED.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_now.h>

// ============================================================================
//  @cosplaydad3d EMBERCORE ARMOR — ADAFRUIT SPARKLE MOTION MINI ESP32 (#6160)
// ============================================================================
//  • Primary 5V-Shifted LED Strip Output : Pad 33 (GPIO 33) -> JST-SM Green
//  • Strip +5V Power (4A USB-C Fused)    : Pad 5V           -> JST-SM Red
//  • Strip Ground                        : Pad GND          -> JST-SM White/Black
//  • Onboard Bench-Test Mode Button      : Built-in '0' (Boot) Button (GPIO 0)
//  • External Wearable Mode Button       : Pad 27 <-> GND (PS1024ABLK Switch)
//  • Onboard Live Mirror RGB NeoPixel    : GPIO 18 (mirrors armor color on PCB!)
//  • Built-in ESP-NOW Wireless Armor Sync: Any button press syncs all nearby pieces!
// ============================================================================

#define STRIP_DATA_PIN        33      // Right-edge 5V level-shifted NeoPixel pad '33'
#define ONBOARD_NEOPIXEL_PIN  18      // Built-in RGB NeoPixel right on the Sparkle Motion Mini PCB
#define ONBOARD_RED_LED_PIN   12      // Built-in little red indicator LED on PCB
#define ONBOARD_BTN_PIN       0       // Built-in '0' / Boot tactile button on PCB
#define EXTERNAL_BTN_PIN      27      // Breakout pad '27' for PS1024ABLK armor switch (to GND)

#define TOTAL_STRIP_LEDS      300     // Clears up to 300 pixels so any un-cut tail stays 100% dark
#define LED_TYPE              WS2812B
#define COLOR_ORDER           GRB
#define BRIGHTNESS            165     // 0-255 master brightness
#define MAX_MILLIAMPS         2400    // Safe 2.4A cap for standard USB-C battery banks (board rated 4A)

// ================= FIRE2012 & GRID SETTINGS =================
#define COOLING               46
#define SPARKING              55
#define NUM_COLS              20      // Widest row on shoulder armor (20 LEDs)
#define NUM_ROWS              10      // 10 horizontal rows on shoulder armor
#define NUM_THEMES            7       // 7 fantasy armor color worlds
#define NUM_MODES             21      // 0..6 Sparks/Ignite | 7..12 Cool 2D Effects | 13..20 Slow Breath!

CRGB leds[TOTAL_STRIP_LEDS];
CRGB onboardPixel[1];
uint8_t heat[NUM_COLS][NUM_ROWS];
CRGBPalette16 currentPalette;
CRGBPalette16 targetPalette;
Preferences prefs;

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

uint8_t  currentMode      = 0;
bool     stealthOff       = false;
uint8_t  chromaIndex      = 0;
uint8_t  backdropStyle    = 0;        // 0=Complementary, 1=Matching Halo, 2=Moonlight Rim, 3=Backlight OFF
uint32_t lastChromaSwitch = 0;

// Shared virtual clock offset so multiple ESP-NOW armor pieces breathe in 100% sync!
int32_t  syncTimeOffset   = 0;
bool     isMasterSender   = true;
uint32_t lastHeartbeatTx  = 0;

// Red indicator blink helper (1 blink = mode change, 2 blinks = stage backlight style change)
uint8_t  blinksRemaining  = 0;
bool     blinkLedOn       = false;
uint32_t nextBlinkEdge    = 0;

// Lightning state for Mode 10 (Thunderstorm)
uint8_t  boltEnergy       = 0;
uint8_t  boltRow          = 0;
uint32_t nextBoltTime     = 0;

// Button debounce + single/double-click state (onboard '0' button + external pad '27' button)
#define NUM_BG_STYLES     4
#define DOUBLE_CLICK_MS   280
bool     lastBtnReading   = HIGH;
bool     btnStableState   = HIGH;
uint32_t lastDebounceTime = 0;
uint32_t pressStartTime   = 0;
bool     longPressHandled = false;
uint8_t  pendingClicks    = 0;
uint32_t lastClickRelease = 0;

// ================= ESP-NOW WIRELESS SYNC PACKET =================
struct __attribute__((packed)) ArmorSyncPacket {
  uint16_t magic;         // 0xEC32
  uint8_t  mode;          // 0..20
  uint8_t  stealth;       // 0 or 1
  uint8_t  chroma;        // 0..6
  uint32_t masterMillis;  // Master clock for synchronized breathing & waves
};

const uint8_t BROADCAST_MAC[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
volatile bool rxPending = false;
ArmorSyncPacket rxBuf;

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

uint32_t syncedMillis() {
  return (uint32_t)((int32_t)millis() + syncTimeOffset);
}

CRGBPalette16 buildThemePalette(uint8_t themeId);
void applyModeSetup(uint8_t mode);
void broadcastSyncState();
void handleButtons();
void renderFire2012();
void mapHeatToStrip();
void renderNoiseClouds(uint8_t xScale, uint8_t yScale, uint8_t speedDiv, bool contrastBoost);
void renderThunderstorm();
void renderManaTideWaves();
void renderAuroraPlasma();
void renderSlowBreath();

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

void initEspNowMesh() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  if (esp_now_init() == ESP_OK) {
    esp_now_register_recv_cb(onEspNowRecv);
    esp_now_peer_info_t peerInfo = {};
    memcpy(peerInfo.peer_addr, BROADCAST_MAC, 6);
    peerInfo.channel = 0;
    peerInfo.encrypt = false;
    esp_now_add_peer(&peerInfo);
  }
}

void triggerBlinks(uint8_t count) {
  blinksRemaining = count;
  blinkLedOn      = true;
  digitalWrite(ONBOARD_RED_LED_PIN, HIGH);
  nextBlinkEdge   = millis() + 75;
}

void updateBlinkIndicator(uint32_t now) {
  if (blinksRemaining == 0 && !blinkLedOn) {
    digitalWrite(ONBOARD_RED_LED_PIN, LOW);
    return;
  }
  if (now >= nextBlinkEdge) {
    if (blinkLedOn) {
      blinkLedOn = false;
      digitalWrite(ONBOARD_RED_LED_PIN, LOW);
      if (blinksRemaining > 0) {
        blinksRemaining--;
      }
      if (blinksRemaining > 0) {
        nextBlinkEdge = now + 75;
      }
    } else {
      blinkLedOn = true;
      digitalWrite(ONBOARD_RED_LED_PIN, HIGH);
      nextBlinkEdge = now + 75;
    }
  }
}

void broadcastSyncState() {
  ArmorSyncPacket pkt;
  pkt.magic        = 0xEC32;
  pkt.mode         = currentMode;
  pkt.stealth      = stealthOff ? 1 : 0;
  // Pack `(chromaIndex % 7) + 7 * backdropStyle` so Grenade reads `pkt.chroma % 7` unchanged
  // while the 14-LED Stage Backlight decodes `backdropStyle = (pkt.chroma / 7) % 4`!
  pkt.chroma       = (chromaIndex % NUM_THEMES) + (backdropStyle * NUM_THEMES);
  pkt.masterMillis = syncedMillis();
  esp_now_send(BROADCAST_MAC, (const uint8_t *)&pkt, sizeof(pkt));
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

  prefs.begin("embercore", false);
  uint8_t savedMode  = prefs.getUChar("mode", 0);
  uint8_t savedStyle = prefs.getUChar("bgstyle", 0);
  if (savedMode < NUM_MODES)      currentMode   = savedMode;
  if (savedStyle < NUM_BG_STYLES) backdropStyle = savedStyle;

  applyModeSetup(currentMode);
  FastLED.clear(true);

  initEspNowMesh();
  broadcastSyncState();
}

void loop() {
  random16_add_entropy(esp_random() & 0xFFFF);
  handleButtons();

  // Apply incoming wireless sync from another EmberCore armor piece
  if (rxPending) {
    noInterrupts();
    ArmorSyncPacket pkt;
    memcpy(&pkt, (const void *)&rxBuf, sizeof(ArmorSyncPacket));
    rxPending = false;
    interrupts();

    isMasterSender = false;
    syncTimeOffset = (int32_t)pkt.masterMillis - (int32_t)millis();
    bool newStealth = (pkt.stealth != 0);
    if (pkt.mode != currentMode) {
      currentMode = pkt.mode;
      applyModeSetup(currentMode);
      prefs.putUChar("mode", currentMode);
    }
    backdropStyle = (pkt.chroma / NUM_THEMES) % NUM_BG_STYLES;
    if (currentMode == 7 || currentMode == 12 || currentMode == 20) {
      chromaIndex = pkt.chroma % NUM_THEMES;
      targetPalette = buildThemePalette(chromaIndex);
    }
    stealthOff = newStealth;
  }

  // If this piece was the last button clicked, send a gentle 2s wireless sync heartbeat
  uint32_t now = millis();
  if (isMasterSender && (now - lastHeartbeatTx >= 2000)) {
    lastHeartbeatTx = now;
    broadcastSyncState();
  }

  updateBlinkIndicator(now);

  if (stealthOff) {
    FastLED.clear();
    onboardPixel[0] = CRGB::Black;
    FastLED.show();
    delay(20);
    return;
  }

  // Smoothly cross-fade palettes in auto-morphing modes (7, 12, 20)
  if (currentMode == 7 || currentMode == 12 || currentMode == 20) {
    uint16_t interval = (currentMode == 20) ? 7500 : 4800;
    if (now - lastChromaSwitch >= interval) {
      lastChromaSwitch = now;
      chromaIndex = (chromaIndex + 1) % NUM_THEMES;
      targetPalette = buildThemePalette(chromaIndex);
      if (isMasterSender) {
        lastHeartbeatTx = now;
        broadcastSyncState();
      }
    }
    nblendPaletteTowardPalette(currentPalette, targetPalette, 16);
  }

  if (currentMode <= 7) {
    renderFire2012();
    mapHeatToStrip();
  } else if (currentMode == 8) {
    renderNoiseClouds(26, 32, 14, false);
  } else if (currentMode == 9) {
    renderNoiseClouds(36, 40, 22, true);
  } else if (currentMode == 10) {
    renderThunderstorm();
  } else if (currentMode == 11) {
    renderManaTideWaves();
  } else if (currentMode == 12) {
    renderAuroraPlasma();
  } else {
    renderSlowBreath();
  }

  // Mirror center-dome armor color onto the built-in PCB RGB NeoPixel (GPIO 18) for instant bench-test feedback!
  onboardPixel[0] = leds[90];

  FastLED.show();
  delay(25); // ~40 FPS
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

void handleButtons() {
  // Active LOW if EITHER the onboard '0' (Boot) button OR external Pad 27 switch is pressed!
  bool reading = (digitalRead(ONBOARD_BTN_PIN) == LOW || digitalRead(EXTERNAL_BTN_PIN) == LOW) ? LOW : HIGH;
  uint32_t now = millis();

  if (reading != lastBtnReading) {
    lastDebounceTime = now;
  }
  lastBtnReading = reading;

  if ((now - lastDebounceTime) > 30) {
    if (reading != btnStableState) {
      btnStableState = reading;

      if (btnStableState == LOW) {
        pressStartTime   = now;
        longPressHandled = false;
      } else {
        if (!longPressHandled) {
          pendingClicks++;
          lastClickRelease = now;
        }
      }
    }

    // Hold either button for 1 second -> toggle Stealth Blackout OFF across all synced pieces!
    if (btnStableState == LOW && !longPressHandled && (now - pressStartTime > 1000)) {
      longPressHandled = true;
      pendingClicks    = 0;
      stealthOff       = !stealthOff;
      isMasterSender   = true;
      lastHeartbeatTx  = now;
      triggerBlinks(1);
      broadcastSyncState();
    }
  }

  // Resolve Single-Click vs. Double-Click once `DOUBLE_CLICK_MS` (280ms) elapses after release!
  if (pendingClicks > 0 && btnStableState == HIGH && (now - lastClickRelease >= DOUBLE_CLICK_MS)) {
    if (pendingClicks >= 2) {
      // DOUBLE-CLICK: Cycle ONLY the 14-LED Stage Backlight style (0..3) — Grenade & Armor stay unchanged!
      if (stealthOff) {
        stealthOff = false;
      } else {
        backdropStyle = (backdropStyle + 1) % NUM_BG_STYLES;
        prefs.putUChar("bgstyle", backdropStyle);
      }
      isMasterSender  = true;
      lastHeartbeatTx = now;
      triggerBlinks(2); // 2 quick red blinks = Backdrop Style changed!
      broadcastSyncState();
    } else {
      // SINGLE-CLICK: Advance Prop/Armor Mode (0..20) + sync Stage Backlight color!
      if (stealthOff) {
        stealthOff = false;
      } else {
        currentMode = (currentMode + 1) % NUM_MODES;
        applyModeSetup(currentMode);
        prefs.putUChar("mode", currentMode);
      }
      isMasterSender  = true;
      lastHeartbeatTx = now;
      triggerBlinks(1); // 1 quick red blink = Prop Mode changed!
      broadcastSyncState();
    }
    pendingClicks = 0;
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
void renderNoiseClouds(uint8_t xScale, uint8_t yScale, uint8_t speedDiv, bool contrastBoost) {
  FastLED.clear();
  uint32_t ms = syncedMillis();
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
        n = (n < 110) ? scale8(n, 90) : qadd8(n, 35);
      }
      leds[cursor + i] = ColorFromPalette(currentPalette, n, 255, LINEARBLEND);
    }

    cursor += cnt + rows[r].turnLeds;
  }
}

void renderThunderstorm() {
  FastLED.clear();
  uint32_t now = millis();

  if (now >= nextBoltTime) {
    boltEnergy = 255;
    boltRow    = random8(0, NUM_ROWS);
    nextBoltTime = now + ((random8() < 75) ? random16(120, 280) : random16(1400, 3800));
  } else {
    boltEnergy = scale8(boltEnergy, 185);
  }

  uint32_t sms = syncedMillis();
  uint16_t driftY = sms / 15;
  uint16_t driftZ = sms / 28;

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

void renderManaTideWaves() {
  FastLED.clear();
  uint32_t ms = syncedMillis();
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

void renderAuroraPlasma() {
  FastLED.clear();
  uint32_t ms = syncedMillis();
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

      uint8_t palIdx = 45 + scale8(wave, 190);
      uint8_t bri    = 115 + scale8(p2, 140);
      leds[cursor + i] = ColorFromPalette(currentPalette, palIdx, bri, LINEARBLEND);
    }

    cursor += cnt + rows[r].turnLeds;
  }
}

// ================= GROUP 3: SLOW INHALE / EXHALE BREATH =================
// Uses `syncedMillis()` so multiple ESP-NOW armor pieces inhale & exhale in 100% unison!
void renderSlowBreath() {
  FastLED.clear();

  // Exact 7,500 ms period (~3.75s slow inhale + ~3.75s slow exhale) computed from syncedMillis()
  uint32_t sms   = syncedMillis();
  uint16_t angle = (uint16_t)(((sms % 7500UL) * 65536ULL) / 7500ULL);
  uint16_t s16   = (uint16_t)((int32_t)sin16(angle) + 32768L); // Smooth 0..65535 sine wave
  uint8_t  breath = s16 >> 8;                                   // 0..255

  // Intensity glides smoothly from a warm 28 (~11% smoldering glow) up to 255 (100% full glow)
  uint8_t intensity  = 28 + scale8(breath, 227);
  uint8_t basePalIdx = 72 + scale8(breath, 133);
  uint16_t drift     = sms / 26;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_ROWS; r++) {
    uint8_t cnt = rows[r].flatCount;
    bool    rtl = rows[r].rightToLeft;
    uint8_t startCol = (NUM_COLS - cnt) / 2;
    uint8_t heatY    = (NUM_ROWS - 1) - r;

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t posFromLeft = rtl ? (cnt - 1 - i) : i;
      uint8_t col = startCol + posFromLeft;

      uint8_t n = inoise8(col * 32, heatY * 32 - drift);
      int16_t palIdx = (int16_t)basePalIdx + (((int16_t)n - 128) >> 3);
      if (palIdx < 52)  palIdx = 52;
      if (palIdx > 235) palIdx = 235;

      leds[cursor + i] = ColorFromPalette(currentPalette, (uint8_t)palIdx, intensity, LINEARBLEND);
    }

    cursor += cnt + rows[r].turnLeds;
  }
}
