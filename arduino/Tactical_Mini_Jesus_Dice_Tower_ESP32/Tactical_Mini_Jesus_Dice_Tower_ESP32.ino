/* ============================================================================
 *  @CosplayDad3D -- No-AMS ESP32 Glow-In-The-Dark Tactical Mini Jesus Dice Tower
 *  Ready-to-Flash Firmware (Adafruit Sparkle Motion Mini #6160 & 30-Pin ESP32)
 * ============================================================================
 *  QUICK FLASH (Arduino IDE):
 *    1. Open Arduino IDE -> File -> New Sketch -> Paste this entire file.
 *    2. Library Manager: Install "FastLED" (by Daniel Garcia).
 *    3. Board: "Adafruit Feather ESP32 V2" (for Sparkle Motion Mini #6160)
 *       OR uncomment `#define USE_GENERIC_DEVKIT` below for any 30-pin ESP32 DevKit.
 *    4. Click Upload!
 *
 *  SINGLE-STRIP WIRING (DC 5V WS2812B 60 LED/m, 10mm bare PCB, 38 LEDs = ~63cm):
 *    - Strip +5V -> Pad '5V'  |  Strip Din -> Pad '33' (or GPIO 13 on DevKit)
 *    - Strip GND -> Pad 'GND' |  USB-C -> Plug braided cable into side bay!
 *    - Routing inside tower:
 *        LEDs  0..11 (12 LEDs) : Under Glowing 5-Step Exit Stair Ramp (light-box)
 *        LEDs 12..25 (14 LEDs) : Up Rear Internal LED Spine (backlights both baffles!)
 *        LEDs 26..37 (12 LEDs) : Threaded through Rear Crown Slot into Halo Ring!
 *
 *  CONTROLS:
 *    - Single Tap '0' Button (on exposed side ESP32) : Cycle 7 Tactical Modes (saved!)
 *    - Double Tap '0' Button (or vibration sensor on Pad 27 -> GND) :
 *        Trigger "NAT 20 DIVINE BLESSING" cascade down the stairs + Halo flare!
 *    - Hold '0' Button (1.0 sec) : Toggle Stealth Blackout OFF / ON
 * ============================================================================ */

#include <Arduino.h>
#include <FastLED.h>
#include <Preferences.h>

// Uncomment ONLY if using a generic 30-pin ESP32-WROOM-32 DevKit instead of Sparkle Motion Mini #6160
// #define USE_GENERIC_DEVKIT

#ifdef USE_GENERIC_DEVKIT
  #define STRIP_DATA_PIN        13
  #define ONBOARD_BTN_PIN       0
  #define ROLL_SENSOR_PIN       27      // Optional SW-420 vibration / piezo / button to GND
  #define STATUS_LED_PIN        2       // Built-in blue LED on most 30-pin DevKits
  #define HAS_ONBOARD_NEOPIXEL  0
#else
  // Default: Adafruit Sparkle Motion Mini ESP32 (#6160) -- Studio Standard!
  #define STRIP_DATA_PIN        33      // 5V level-shifted NeoPixel pad '33'
  #define ONBOARD_NEOPIXEL_PIN  18      // Built-in RGB NeoPixel right on the PCB!
  #define ONBOARD_BTN_PIN       0       // Exposed '0' / Boot tactile button
  #define ROLL_SENSOR_PIN       27      // Optional SW-420 vibration / tilt / piezo sensor to GND
  #define STATUS_LED_PIN        12      // Built-in red indicator LED
  #define HAS_ONBOARD_NEOPIXEL  1
#endif

// ================= LED ZONE MAP (38 ACTIVE LEDs, 38..299 KEPT DARK) =================
#define ZONE_STAIRS_START     0
#define ZONE_STAIRS_COUNT     12      // Glowing stepped exit ramp & tray spill
#define ZONE_SPINE_START      12
#define ZONE_SPINE_COUNT      14      // Rear vertical spine backlighting Upper & Mid baffles
#define ZONE_HALO_START       26
#define ZONE_HALO_COUNT       12      // Top neon LED Halo behind Tactical Mini Jesus!
#define ACTIVE_LEDS           (ZONE_STAIRS_COUNT + ZONE_SPINE_COUNT + ZONE_HALO_COUNT)
#define TOTAL_STRIP_LEDS      300

#define LED_TYPE              WS2812B
#define COLOR_ORDER           GRB
#define BRIGHTNESS            185     // Bright, crisp glow through 1.80mm GITD/translucent PLA
#define MAX_MILLIAMPS         650     // Safe for ANY standard USB-C port or power bank

#define NUM_MODES             7

CRGB leds[TOTAL_STRIP_LEDS];
#if HAS_ONBOARD_NEOPIXEL
CRGB onboardPixel[1];
#endif

Preferences prefs;

uint8_t  currentMode       = 0;       // Boots into Mode 0: Bless This Roll (Emerald/Cyan + Cyan Halo!)
bool     stealthOff        = false;

// Nat 20 Divine Blessing Surge animation state
bool     blessingActive    = false;
uint32_t blessingStartMs   = 0;
const uint32_t BLESSING_DURATION_MS = 2200;

// Button + double-tap + roll-sensor state
bool     lastBtnRaw        = HIGH;
bool     btnStable         = HIGH;
uint32_t lastDebounceMs    = 0;
uint32_t pressStartMs      = 0;
uint32_t lastClickReleaseMs = 0;
uint8_t  pendingClicks     = 0;
bool     longPressHandled  = false;
uint32_t lastSensorTrigger = 0;

void triggerDivineBlessing() {
  blessingActive = true;
  blessingStartMs = millis();
  if (stealthOff) stealthOff = false;
}

void saveState() {
  prefs.putUChar("mode", currentMode);
  prefs.putBool("off", stealthOff);
}

void handleButtonsAndSensor() {
  uint32_t now = millis();

  // Optional external vibration / tilt / IR sensor on ROLL_SENSOR_PIN (active LOW)
  if (digitalRead(ROLL_SENSOR_PIN) == LOW && (now - lastSensorTrigger) > 1500) {
    lastSensorTrigger = now;
    triggerDivineBlessing();
  }

  // Onboard '0' button: single tap = next mode, double tap = Nat 20 Surge, hold 1s = stealth OFF
  bool raw = digitalRead(ONBOARD_BTN_PIN);
  if (raw != lastBtnRaw) {
    lastDebounceMs = now;
    lastBtnRaw = raw;
  }
  if ((now - lastDebounceMs) > 30) {
    if (raw != btnStable) {
      btnStable = raw;
      if (btnStable == LOW) {
        pressStartMs = now;
        longPressHandled = false;
      } else {
        if (!longPressHandled) {
          pendingClicks++;
          lastClickReleaseMs = now;
        }
      }
    }
  }

  if (btnStable == LOW && !longPressHandled && (now - pressStartMs) > 950) {
    longPressHandled = true;
    pendingClicks = 0;
    stealthOff = !stealthOff;
    saveState();
  }

  if (pendingClicks > 0 && (now - lastClickReleaseMs) > 300) {
    if (pendingClicks >= 2) {
      triggerDivineBlessing();
    } else {
      if (stealthOff) {
        stealthOff = false;
      } else {
        currentMode = (currentMode + 1) % NUM_MODES;
      }
      saveState();
    }
    pendingClicks = 0;
  }
}

void renderBaseMode(uint32_t now) {
  uint8_t breath = beatsin8(12, 145, 255);
  uint8_t wave   = now / 14;

  switch (currentMode) {
    case 0: {
      // MODE 0: "BLESS THIS ROLL" (Concept Render Signature: Emerald/Cyan Baffles + Electric Cyan Halo!)
      for (int i = 0; i < ZONE_STAIRS_COUNT; i++) {
        uint8_t blend = sin8(wave + i * 22);
        leds[ZONE_STAIRS_START + i] = blend > 128
          ? CRGB(0, 255, 165).nscale8(180 + (blend >> 2))
          : CRGB(0, 230, 220).nscale8(170 + (blend >> 2));
      }
      for (int i = 0; i < ZONE_SPINE_COUNT; i++) {
        uint8_t b = sin8(wave * 2 - i * 18);
        // Bottom spine emerald-green -> upper spine glowing cyan!
        uint8_t frac = map(i, 0, ZONE_SPINE_COUNT - 1, 0, 255);
        CRGB c = blend(CRGB(0, 255, 110), CRGB(0, 220, 255), frac);
        leds[ZONE_SPINE_START + i] = c.nscale8(165 + (b >> 2));
      }
      for (int i = 0; i < ZONE_HALO_COUNT; i++) {
        uint8_t shimmer = sin8(wave * 3 + i * (255 / ZONE_HALO_COUNT));
        CRGB haloCol = blend(CRGB(0, 235, 255), CRGB(180, 255, 255), shimmer >> 2);
        leds[ZONE_HALO_START + i] = haloCol.nscale8(breath);
      }
      break;
    }

    case 1: {
      // MODE 1: "TACTICAL NVG PHOSPHOR" (Night-Vision Radar Sweep!)
      uint8_t sweep = beatsin8(22, 0, ZONE_SPINE_COUNT - 1);
      for (int i = 0; i < ACTIVE_LEDS; i++) {
        leds[i] = CRGB(0, 95, 25);
      }
      for (int i = 0; i < ZONE_STAIRS_COUNT; i++) {
        uint8_t p = beatsin8(18, 120, 255, 0, i * 20);
        leds[ZONE_STAIRS_START + i] = CRGB(10, p, 45);
      }
      for (int i = 0; i < ZONE_SPINE_COUNT; i++) {
        int d = abs(i - (int)sweep);
        uint8_t v = (d <= 2) ? (255 - d * 65) : 70;
        leds[ZONE_SPINE_START + i] = CRGB(0, v, v / 5);
      }
      for (int i = 0; i < ZONE_HALO_COUNT; i++) {
        leds[ZONE_HALO_START + i] = CRGB(40, 255, 120).nscale8(breath);
      }
      break;
    }

    case 2: {
      // MODE 2: "NAT 20 DIVINE CASCADE" (Heavenly Gold-White Tumbling Sparks + Angelic Halo!)
      fadeToBlackBy(leds, ACTIVE_LEDS, 38);
      int pos = (now / 45) % (ZONE_SPINE_COUNT + ZONE_STAIRS_COUNT);
      // Cascade TOP -> BOTTOM down spine into stairs!
      int idx = (ZONE_SPINE_START + ZONE_SPINE_COUNT - 1) - pos;
      if (idx >= 0 && idx < ZONE_HALO_START) {
        leds[idx] = CRGB(255, 225, 110);
        if (idx > 0) leds[idx - 1] += CRGB(255, 160, 20);
      }
      for (int i = 0; i < ZONE_HALO_COUNT; i++) {
        uint8_t s = sin8(wave * 2 + i * 24);
        leds[ZONE_HALO_START + i] = blend(CRGB(255, 185, 30), CRGB(255, 250, 210), s);
      }
      break;
    }

    case 3: {
      // MODE 3: "EMBERCORE MAGMA FORGE" (Molten Crimson/Amber Bunker + Sunfire Halo!)
      for (int i = 0; i < ZONE_HALO_START; i++) {
        uint8_t n = inoise8(i * 42, now / 3);
        leds[i] = HeatColor(qadd8(90, n >> 1));
      }
      for (int i = 0; i < ZONE_HALO_COUNT; i++) {
        uint8_t s = sin8(wave * 2 + i * 22);
        leds[ZONE_HALO_START + i] = blend(CRGB(255, 70, 0), CRGB(255, 210, 40), s);
      }
      break;
    }

    case 4: {
      // MODE 4: "ARCANE SOULFIRE" (Electric Indigo/Violet + Ice Cyan Halo!)
      for (int i = 0; i < ZONE_HALO_START; i++) {
        uint8_t n = inoise8(i * 38, now / 4);
        leds[i] = blend(CRGB(95, 0, 255), CRGB(0, 190, 255), n);
      }
      for (int i = 0; i < ZONE_HALO_COUNT; i++) {
        leds[ZONE_HALO_START + i] = CRGB(60, 175, 255).nscale8(breath);
      }
      break;
    }

    case 5: {
      // MODE 5: "CYBER-BUNKER SYNTHWAVE" (Hot Magenta Stairs + Cyan Spine + Neon Halo!)
      for (int i = 0; i < ZONE_STAIRS_COUNT; i++) {
        leds[ZONE_STAIRS_START + i] = CRGB(255, 0, 145).nscale8(breath);
      }
      for (int i = 0; i < ZONE_SPINE_COUNT; i++) {
        uint8_t b = sin8(wave + i * 20);
        leds[ZONE_SPINE_START + i] = blend(CRGB(0, 240, 255), CRGB(255, 0, 160), b);
      }
      for (int i = 0; i < ZONE_HALO_COUNT; i++) {
        leds[ZONE_HALO_START + i] = CHSV(140 + (sin8(wave + i * 18) >> 2), 240, 255);
      }
      break;
    }

    case 6:
    default: {
      // MODE 6: "HOLY RAINBOW PRISM" (Smooth Flowing 7-Color Blessing Drift)
      uint8_t baseHue = now / 24;
      fill_rainbow(leds, ACTIVE_LEDS, baseHue, 7);
      break;
    }
  }
}

void overlayDivineBlessing(uint32_t now) {
  uint32_t dt = now - blessingStartMs;
  if (dt >= BLESSING_DURATION_MS) {
    blessingActive = false;
    return;
  }
  float t = (float)dt / (float)BLESSING_DURATION_MS;  // 0.0 -> 1.0
  // Phase 1 (0..0.45): Blazing gold-white cascade rushing DOWN spine -> stairs!
  if (t < 0.45f) {
    float p = t / 0.45f;
    int head = (int)((1.0f - p) * (ZONE_HALO_START - 1));
    for (int i = 0; i < ZONE_HALO_START; i++) {
      int d = abs(i - head);
      if (d <= 4) {
        uint8_t boost = 255 - d * 55;
        leds[i] = blend(leds[i], CRGB(255, 245, 175), boost);
      }
    }
  }
  // Phase 2 (0.25..1.0): Angelic white-gold Halo flash that softly fades back to base mode!
  if (t > 0.20f) {
    float hEnv = (t < 0.40f) ? ((t - 0.20f) / 0.20f) : (1.0f - (t - 0.40f) / 0.60f);
    uint8_t amt = (uint8_t)(constrain(hEnv, 0.0f, 1.0f) * 255.0f);
    for (int i = 0; i < ZONE_HALO_COUNT; i++) {
      leds[ZONE_HALO_START + i] = blend(leds[ZONE_HALO_START + i], CRGB(255, 252, 220), amt);
    }
  }
}

void setup() {
  pinMode(ONBOARD_BTN_PIN, INPUT_PULLUP);
  pinMode(ROLL_SENSOR_PIN, INPUT_PULLUP);
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, HIGH);  // Subtle exposed ESP32 status glow!

  prefs.begin("tact_jesus", false);
  currentMode = prefs.getUChar("mode", 0) % NUM_MODES;
  stealthOff  = prefs.getBool("off", false);

  FastLED.addLeds<LED_TYPE, STRIP_DATA_PIN, COLOR_ORDER>(leds, TOTAL_STRIP_LEDS);
#if HAS_ONBOARD_NEOPIXEL
  FastLED.addLeds<NEOPIXEL, ONBOARD_NEOPIXEL_PIN>(onboardPixel, 1);
#endif
  FastLED.setBrightness(BRIGHTNESS);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, MAX_MILLIAMPS);

  fill_solid(leds, TOTAL_STRIP_LEDS, CRGB::Black);
  FastLED.show();

  // Boot blessing flash!
  triggerDivineBlessing();
}

void loop() {
  handleButtonsAndSensor();
  uint32_t now = millis();

  if (stealthOff) {
    fill_solid(leds, ACTIVE_LEDS, CRGB::Black);
    digitalWrite(STATUS_LED_PIN, LOW);
#if HAS_ONBOARD_NEOPIXEL
    onboardPixel[0] = CRGB::Black;
#endif
  } else {
    digitalWrite(STATUS_LED_PIN, HIGH);
    renderBaseMode(now);
    if (blessingActive) {
      overlayDivineBlessing(now);
    }
    // Keep any unused tail LEDs (38..299) strictly OFF
    fill_solid(leds + ACTIVE_LEDS, TOTAL_STRIP_LEDS - ACTIVE_LEDS, CRGB::Black);
#if HAS_ONBOARD_NEOPIXEL
    // Mirror the glowing Halo color on the exposed Sparkle Motion Mini PCB!
    onboardPixel[0] = leds[ZONE_HALO_START];
#endif
  }

  FastLED.show();
  delay(16);  // Smooth ~60 FPS
}
