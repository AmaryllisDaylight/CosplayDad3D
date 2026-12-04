#include <Arduino.h>
#include <FastLED.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_now.h>

// ============================================================================
//  CosplayDad3D — EmberCore 14-LED Studio Stage Contrast Backlight (#6160)
// ============================================================================
//  • Role         : Wireless ESP-NOW Studio Backlight Slave (controlled by
//                   your Shoulder Armor Master remote!)
//  • Strip Wiring : Pad '5V' (+5V) | Pad '33' (Data) | Pad 'GND' (Ground)
//  • Active LEDs  : First 14 LEDs (indices 0..13 ON; 14..299 forced OFF)
//  • Brightness   : 45% (115 / 255) — balanced studio halo so the prop
//                   remains the brightest hero in the frame!
//  • Wireless Remote Controls (from Shoulder Armor Master):
//      - Single-Click : Next Prop Mode (0..20) -> Backlight smoothly cross-fades
//                       to the matching Complementary Contrast color!
//      - Double-Click : Cycles ONLY the 4 Studio Backdrop Styles:
//                         0 = Complementary Cinema Contrast (Default — e.g. Teal vs Fire)
//                         1 = Matching Mood Halo (same color family)
//                         2 = Neutral Moonlight Rim (cool silver-slate edge light)
//                         3 = Backdrop OFF (pure black background while prop stays lit!)
//      - Hold 1 Sec   : Global Stealth Blackout OFF (single-click wakes)
//  • Local '0' Button Fallback (if Master remote is off):
//      - Single-Click = Next Mode | Double-Click = Next Backdrop Style | Hold = Blackout
// ============================================================================

#define STRIP_DATA_PIN        33      // Right-edge 5V level-shifted NeoPixel pad '33'
#define ONBOARD_NEOPIXEL_PIN  18      // Built-in RGB NeoPixel on Sparkle Motion Mini PCB
#define ONBOARD_RED_LED_PIN   12      // Built-in red indicator LED on PCB
#define ONBOARD_BTN_PIN       0       // Built-in '0' / Boot tactile button on PCB
#define EXTERNAL_BTN_PIN      27      // Optional external momentary switch pad '27'

#define STAGE_LED_COUNT       14      // 14 active backlight LEDs behind the stage (0..13)
#define TOTAL_STRIP_LEDS      300     // Clears 14..299 so any un-cut strip tail stays 100% dark!
#define LED_TYPE              WS2812B
#define COLOR_ORDER           GRB
#define BRIGHTNESS            115     // 45% studio backlight brightness (115 / 255)
#define MAX_MILLIAMPS         1800    // Safe USB-C cap

#define NUM_THEMES            7
#define NUM_MODES             21
#define NUM_BG_STYLES         4       // 0=Complementary, 1=Matching, 2=Moonlight Rim, 3=OFF
#define DOUBLE_CLICK_MS       280

CRGB leds[TOTAL_STRIP_LEDS];
CRGB onboardPixel[1];
Preferences prefs;

uint8_t  currentMode      = 0;
uint8_t  chromaIndex      = 0;
uint8_t  backdropStyle    = 0;        // 0 = Complementary Contrast (default)
bool     stealthOff       = false;
uint32_t lastChromaSwitch = 0;

CRGB     currentBgColor   = CRGB(0, 150, 215);
CRGB     targetBgColor    = CRGB(0, 150, 215);

// Red LED blink helper (1 blink = mode change, 2 blinks = backdrop style change)
uint8_t  blinksRemaining  = 0;
bool     blinkLedOn       = false;
uint32_t nextBlinkEdge    = 0;

// Local button single/double/long-press state
bool     lastBtnReading   = HIGH;
bool     btnStableState   = HIGH;
uint32_t lastDebounceTime = 0;
uint32_t pressStartTime   = 0;
bool     longPressHandled = false;
uint8_t  pendingClicks    = 0;
uint32_t lastClickRelease = 0;

// ================= ESP-NOW WIRELESS SYNC PACKET (9 Bytes — Matches Grenade & Master) =================
// Note: `chroma` packs `(activeChroma % 7) + (backdropStyle * 7)` so the closed Holy Hand Grenade
// computes `pkt.chroma % 7` seamlessly with ZERO reflash needed, while this Stage Backlight decodes
// `backdropStyle = (pkt.chroma / 7) % 4`!
struct __attribute__((packed)) ArmorSyncPacket {
  uint16_t magic;         // 0xEC32
  uint8_t  mode;          // 0..20
  uint8_t  stealth;       // 0 or 1
  uint8_t  chroma;        // (chroma % 7) + 7 * backdropStyle
  uint32_t masterMillis;  // Master clock
};

volatile bool rxPending = false;
ArmorSyncPacket rxBuf;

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

uint8_t getEffectiveThemeForMode(uint8_t mode, uint8_t chroma) {
  if (mode <= 6)  return mode;
  if (mode == 7)  return chroma % NUM_THEMES; // 7-Color Morphing Fire
  if (mode == 8)  return 3;                   // Sky & Mist Clouds (Cool Blue)
  if (mode == 9)  return 0;                   // Boiling Lava (Magma Red/Orange)
  if (mode == 10) return 3;                   // Thunderstorm + Lightning (Storm Blue)
  if (mode == 11) return 3;                   // Ocean / Mana Tide Waves (Aqua/Blue)
  if (mode == 12) return chroma % NUM_THEMES; // Arcane Aurora Plasma (Morphing)
  if (mode <= 19) return mode - 13;           // Slow Breath (Themes 0..6)
  return chroma % NUM_THEMES;                 // Mode 20: Slow Breath 7-Color Drift
}

// Cinema Complementary Contrast Color for each EmberCore Theme (0..6)
CRGB getComplementaryColor(uint8_t themeId) {
  switch (themeId % NUM_THEMES) {
    case 0:  // Prop = EmberCore Magma (Red/Orange)     -> Backlight = Deep Cinema Teal-Blue
      return CRGB(0, 155, 225);
    case 1:  // Prop = Arcane Soulfire (Violet/Blue)    -> Backlight = Warm Candlelight Forge Gold
      return CRGB(245, 130, 0);
    case 2:  // Prop = Fel / Necro Flame (Toxic Green)  -> Backlight = Deep Royal Amethyst-Violet
      return CRGB(175, 0, 235);
    case 3:  // Prop = Frostfire / Storm / Ocean (Cyan) -> Backlight = Warm Hearth Ember-Orange
      return CRGB(245, 78, 0);
    case 4:  // Prop = Bloodforge Crimson (Ruby Red)    -> Backlight = Deep Seafoam Cyan-Teal
      return CRGB(0, 200, 165);
    case 5:  // Prop = Dragon Solar Gold (Sunfire Gold) -> Backlight = Deep Abyssal Cobalt-Blue
      return CRGB(0, 88, 245);
    default: // Prop = Void Amethyst (Violet/Magenta)   -> Backlight = Deep Eldritch Emerald
      return CRGB(0, 205, 80);
  }
}

// Matching Mood Halo Color (Same Color Family) for each EmberCore Theme (0..6)
CRGB getMatchingHaloColor(uint8_t themeId) {
  switch (themeId % NUM_THEMES) {
    case 0:  return CRGB(230, 42, 0);     // Magma Ember
    case 1:  return CRGB(75, 20, 235);    // Arcane Indigo
    case 2:  return CRGB(0, 195, 28);     // Fel Emerald
    case 3:  return CRGB(0, 145, 245);    // Frostfire Cyan
    case 4:  return CRGB(220, 0, 28);     // Bloodforge Ruby
    case 5:  return CRGB(245, 135, 0);    // Solar Gold
    default: return CRGB(185, 0, 175);    // Void Amethyst
  }
}

CRGB computeTargetBackdropColor() {
  if (stealthOff || backdropStyle == 3) {
    return CRGB::Black;
  }
  if (backdropStyle == 2) {
    // Style 2: Crisp Neutral Cool Moonlight Rim (~6000K silver-slate separation)
    return CRGB(165, 195, 235);
  }
  uint8_t themeId = getEffectiveThemeForMode(currentMode, chromaIndex);
  if (backdropStyle == 1) {
    return getMatchingHaloColor(themeId);
  }
  return getComplementaryColor(themeId);
}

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

void handleLocalButton(uint32_t now) {
  bool reading = (digitalRead(ONBOARD_BTN_PIN) == LOW || digitalRead(EXTERNAL_BTN_PIN) == LOW) ? LOW : HIGH;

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

    if (btnStableState == LOW && !longPressHandled && (now - pressStartTime > 1000)) {
      longPressHandled = true;
      pendingClicks    = 0;
      stealthOff       = !stealthOff;
      triggerBlinks(1);
    }
  }

  if (pendingClicks > 0 && btnStableState == HIGH && (now - lastClickRelease >= DOUBLE_CLICK_MS)) {
    if (pendingClicks >= 2) {
      if (stealthOff) {
        stealthOff = false;
      } else {
        backdropStyle = (backdropStyle + 1) % NUM_BG_STYLES;
        prefs.putUChar("bgstyle", backdropStyle);
      }
      triggerBlinks(2);
    } else {
      if (stealthOff) {
        stealthOff = false;
      } else {
        currentMode = (currentMode + 1) % NUM_MODES;
        prefs.putUChar("mode", currentMode);
        lastChromaSwitch = now;
      }
      triggerBlinks(1);
    }
    pendingClicks = 0;
  }
}

void setup() {
  pinMode(ONBOARD_BTN_PIN, INPUT_PULLUP);
  pinMode(EXTERNAL_BTN_PIN, INPUT_PULLUP);
  pinMode(ONBOARD_RED_LED_PIN, OUTPUT);
  digitalWrite(ONBOARD_RED_LED_PIN, LOW);

  delay(350);

  FastLED.addLeds<LED_TYPE, STRIP_DATA_PIN, COLOR_ORDER>(leds, TOTAL_STRIP_LEDS)
         .setCorrection(TypicalLEDStrip);
  FastLED.addLeds<NEOPIXEL, ONBOARD_NEOPIXEL_PIN>(onboardPixel, 1);

  FastLED.setBrightness(BRIGHTNESS);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, MAX_MILLIAMPS);

  prefs.begin("stagebg", false);
  uint8_t savedMode  = prefs.getUChar("mode", 0);
  uint8_t savedStyle = prefs.getUChar("bgstyle", 0);
  if (savedMode < NUM_MODES)      currentMode   = savedMode;
  if (savedStyle < NUM_BG_STYLES) backdropStyle = savedStyle;

  targetBgColor  = computeTargetBackdropColor();
  currentBgColor = targetBgColor;
  FastLED.clear(true);

  initEspNowSlave();
}

void loop() {
  uint32_t now = millis();
  handleLocalButton(now);

  // Process incoming wireless commands from Shoulder Armor Master remote!
  if (rxPending) {
    noInterrupts();
    ArmorSyncPacket pkt;
    memcpy(&pkt, (const void *)&rxBuf, sizeof(ArmorSyncPacket));
    rxPending = false;
    interrupts();

    bool newStealth      = (pkt.stealth != 0);
    uint8_t newChroma    = pkt.chroma % NUM_THEMES;
    uint8_t newBgStyle   = (pkt.chroma / NUM_THEMES) % NUM_BG_STYLES;

    bool modeChanged     = (pkt.mode != currentMode);
    bool styleChanged    = (newBgStyle != backdropStyle);

    if (modeChanged) {
      currentMode = pkt.mode;
      prefs.putUChar("mode", currentMode);
      lastChromaSwitch = now;
      triggerBlinks(1);
    }
    if (styleChanged) {
      backdropStyle = newBgStyle;
      prefs.putUChar("bgstyle", backdropStyle);
      triggerBlinks(2);
    }

    chromaIndex = newChroma;
    stealthOff  = newStealth;
  }

  updateBlinkIndicator(now);

  // Keep morphing modes (7, 12, 20) advancing smoothly even between 2s wireless heartbeats
  if (currentMode == 7 || currentMode == 12 || currentMode == 20) {
    uint16_t interval = (currentMode == 20) ? 7500 : 4800;
    if (now - lastChromaSwitch >= interval) {
      lastChromaSwitch = now;
      chromaIndex = (chromaIndex + 1) % NUM_THEMES;
    }
  }

  targetBgColor  = computeTargetBackdropColor();
  currentBgColor = blend(currentBgColor, targetBgColor, 18); // Silky studio cross-fade!

  FastLED.clear();
  if (!stealthOff && backdropStyle != 3) {
    // Gentle studio vignette across the 14 stage LEDs (soft 82% taper on outer tips 0,1 & 12,13)
    for (uint8_t i = 0; i < STAGE_LED_COUNT; i++) {
      uint8_t vScale = 255;
      if (i == 0 || i == STAGE_LED_COUNT - 1) {
        vScale = 205;
      } else if (i == 1 || i == STAGE_LED_COUNT - 2) {
        vScale = 232;
      }
      leds[i] = CRGB(
        scale8(currentBgColor.r, vScale),
        scale8(currentBgColor.g, vScale),
        scale8(currentBgColor.b, vScale)
      );
    }
  }

  // Mirror stage backdrop color onto the built-in PCB RGB NeoPixel
  onboardPixel[0] = currentBgColor;

  FastLED.show();
  delay(25); // ~40 FPS
}
