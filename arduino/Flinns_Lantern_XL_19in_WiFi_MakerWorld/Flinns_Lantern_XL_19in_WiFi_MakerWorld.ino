/* ============================================================================
 *  CosplayDad3D -- Flinn's Lantern XL 19-Inch (Built-In Wi-Fi Phone App!)
 *  MakerWorld Release v2.6 -- Zero App Store Needed + Zero-Glitch SPI2-DMA
 * ============================================================================
 *  HOW TO UPLOAD (COPY & PASTE IN 60 SECONDS):
 *    1. Press Ctrl+A (Cmd+A on Mac), then Ctrl+C to copy this entire file.
 *    2. Open Arduino IDE -> File -> New Sketch -> Ctrl+A -> Delete -> Ctrl+V.
 *    3. Install 'esp32 by Espressif Systems' (Boards Manager) and
 *       'FastLED by Daniel Garcia' (Library Manager).
 *    4. Select Board: 'Adafruit Sparkle Motion Mini' + your COM port
 *       (UNPLUG any 1S LiPo battery before plugging in USB-C!) -> Click Upload.
 *
 *  HOW TO OPEN THE BUILT-IN PHONE CONTROLLER APP (NO APP STORE!):
 *    - INSTANT / CONVENTION MODE (Works anywhere, zero setup):
 *      Power on the lantern -> on iPhone/Android join Wi-Fi 'EmberCore-FlinsXL'
 *      -> open Safari or Chrome -> go to http://192.168.4.1
 *      -> Tap Share -> 'Add to Home Screen' for a real full-screen app icon!
 *    - OPTIONAL HOME WI-FI MODE:
 *      Inside the phone app, expand 'Home Wi-Fi Setup (Optional)', enter your
 *      2.4 GHz home Wi-Fi name & password, and tap Connect. Your lantern will
 *      then open at http://flins-lantern.local on home Wi-Fi (and still auto-
 *      create the 'EmberCore-FlinsXL' hotspot whenever taken to a convention!).
 *
 *  HARDWARE SUMMARY:
 *    - Board     : Adafruit Sparkle Motion Mini ESP32 (#6160 / DigiKey 1528-6160-ND)
 *    - LED Strip : DC 5V WS2812B ECO, 60 LEDs/m, 10mm bare PCB (IP30)
 *                  Cut 60 LEDs (1.00m) for the standard 8-wrap STL core!
 *    - Wiring    : +5V -> Pad '5V' | Din -> Pad '33' (or '32') | GND -> 'GND'
 *    - Safety    : NEVER connect USB-C and a 1S LiPo battery at the same time!
 * ============================================================================ */

#include <Arduino.h>
#include <ArduinoOTA.h>
#include <ESPmDNS.h>
#include <FastLED.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp32-hal-rmt.h"
#include "esp_rom_gpio.h"
#include "soc/spi_periph.h"

#define FW_VERSION             "2.6-mw-wifi"
#define HOSTNAME_MDNS          "flins-lantern"
#define AP_FALLBACK_SSID       "EmberCore-FlinsXL"

#define STRIP_DATA_PIN         33     // Primary 5V level-shifted NeoPixel pad '33'
#define STRIP_MIRROR_PIN       32     // Secondary 5V-shifted pad mirrored via SPI2
#define ONBOARD_NEOPIXEL_PIN   18     // Built-in RGB NeoPixel on Sparkle Motion Mini PCB
#define ONBOARD_RED_LED_PIN    12     // Built-in red indicator LED on PCB
#define ONBOARD_BTN_PIN        0      // Built-in '0' / Boot tactile button on PCB
#define EXTERNAL_BTN_PIN       27     // Optional external momentary switch pad '27' (to GND)

// ======== LED CORE SELECTION (DEFAULT = 60 LEDs FOR STANDARD 8-WRAP STL!) ===
// Change 60 -> 116 ONLY if you added a second upper 8-wrap coil (16 wraps total).
#define LED_CORE_LEDS          60

#if LED_CORE_LEDS == 116
  #define NUM_RINGS            16     // 8 lower wraps (60 LEDs) + 8 upper wraps (56 LEDs)
  #define TOTAL_LANTERN_LEDS   116
  #define MAX_LED_MILLIAMPS    900    // USB-C wall power budget for 116 LEDs
  #define COOLING              20
  #define SPARKING             95
#else
  #define NUM_RINGS            8      // Standard 8-wrap 1.00m helical core (60 LEDs!)
  #define TOTAL_LANTERN_LEDS   60
  #define MAX_LED_MILLIAMPS    550    // Safe for BOTH 1S LiPo cosplay battery & USB-C!
  #define COOLING              26
  #define SPARKING             88
#endif
#define NUM_COLS               8      // Up to 8 LEDs per 360-deg wrap at 60 LEDs/m
#define CLEAR_TAIL_LEDS        300    // Actively zeroes unused LEDs so any tail stays dark
#define DEFAULT_BRIGHTNESS     165    // Rich jewel-toned glow through 1.64mm frosted diffuser
#define NUM_THEMES             7
#define NUM_MODES              21

// Hardware SPI2-DMA buffers for 3-channel WS2812B GRB (12 SPI bytes/pixel)
// 64 + 300*12 + 160 = 3,824 bytes (< 4,092 B single DMA descriptor!)
#define PRE_RESET_BYTES        64     // 160 us LOW pre-reset
#define PIXEL_SPI_BYTES        (CLEAR_TAIL_LEDS * 12)
#define POST_RESET_BYTES       160    // 400 us LOW post-latch (>280 us WS2812B-ECO latch!)
#define TOTAL_DMA_BYTES        (PRE_RESET_BYTES + PIXEL_SPI_BYTES + POST_RESET_BYTES)

#define UDP_LISTEN_PORT        21324
#define UDP_BEACON_PORT        21325
#define AP_FALLBACK_DELAY_MS   22000UL
#define WIFI_RETRY_INTERVAL_MS 20000UL

DMA_ATTR static uint8_t spiDmaBuf[TOTAL_DMA_BYTES];
static spi_device_handle_t spiStrip = nullptr;
static rmt_data_t onboardZero[25];

CRGB leds[TOTAL_LANTERN_LEDS];
uint8_t heat[NUM_COLS][NUM_RINGS];
CRGBPalette16 currentPalette;
CRGBPalette16 targetPalette;

Preferences wifiPrefs;
Preferences tunePrefs;
WebServer server(80);
WiFiUDP udpRx;
WiFiUDP udpBeacon;

const uint8_t RING_COUNTS[NUM_RINGS] = {
  8,   // Wrap 1  (Bottom):  8 LEDs (indices  0..7)
  8,   // Wrap 2:            8 LEDs (indices  8..15)
  8,   // Wrap 3:            8 LEDs (indices 16..23)
  8,   // Wrap 4:            8 LEDs (indices 24..31)
  8,   // Wrap 5:            8 LEDs (indices 32..39)
  8,   // Wrap 6:            8 LEDs (indices 40..47)
  7,   // Wrap 7:            7 LEDs (indices 48..54)
  5    // Wrap 8  (Top):     5 LEDs (indices 55..59) -> 60 LEDs total!
#if LED_CORE_LEDS == 116
  , 7, 7, 7, 7, 7, 7, 7, 7   // Optional upper 8x7 coil -> 116 LEDs total
#endif
};

const char *const MODE_NAMES[NUM_MODES] = {
  "Flins' Cobalt-to-Violet",
  "Ice-Blue Frostfire",
  "Arcane Violet Soulfire",
  "EmberCore Magma",
  "Fel Emerald Flame",
  "Bloodforge Crimson",
  "Golden Tavern Flame",
  "7-Color Morph Fire",
  "Mystic Mist Clouds",
  "Boiling Molten Lava",
  "Electro-Storm Lightning",
  "Mana Tide Waves",
  "Arcane Aurora Plasma",
  "Slow Breath: Flins' Soul",
  "Slow Breath: Frostfire",
  "Slow Breath: Arcane Violet",
  "Slow Breath: Magma",
  "Slow Breath: Fel Emerald",
  "Slow Breath: Crimson",
  "Slow Breath: Golden",
  "Slow Breath: 7-Color Drift"
};

// Always boots into Mode 0: Flins' Dark Cobalt Base -> Deep Nocturnal Violet!
uint8_t  currentMode       = 0;
bool     stealthOff        = false;
uint8_t  masterBrightness  = DEFAULT_BRIGHTNESS;
uint8_t  bootBrightness    = DEFAULT_BRIGHTNESS;
uint8_t  speedPct          = 100;     // 40..200% animation speed scaler
bool     customColorActive = false;
uint8_t  customR           = 15;
uint8_t  customG           = 45;
uint8_t  customB           = 230;
uint8_t  customFx          = 0;       // 0=Fire2012 Flame, 1=Slow Breath, 2=Solid Glow

// Live-tunable Mode 0 (Flins' Signature Flame) defaults -- persisted ONLY when explicitly saved!
uint8_t  tuneBlueHeight    = 20;      // 0..100% height of bottom blue zone (~bottom 2-3 wraps!)
uint8_t  tuneFlameHeight   = 85;      // 10..100% how far up the 16-ring lantern flames climb!
uint8_t  tuneBlueBri       = 185;     // 30..255 intensity of dark cobalt base
uint8_t  tuneBlueCyan      = 8;       // 0..100 cyan tint (low = deep dark royal sapphire)
uint8_t  tuneVioletBri     = 130;     // 30..255 intensity of upper violet (lower = darker/moodier!)
uint8_t  tuneVioletHue     = 26;      // 5..85 red/blue ratio (26 = true deep blue-violet, 0 pink!)

uint8_t  chromaIndex       = 0;
uint32_t lastChromaSwitch  = 0;
uint32_t redBlinkUntil     = 0;
uint32_t lastFrameMs       = 0;

uint8_t  boltEnergy        = 0;
uint8_t  boltRing          = 3;
uint32_t nextBoltTime      = 0;

// Button debounce state
bool     lastBtnReading    = HIGH;
bool     btnStableState    = HIGH;
uint32_t lastDebounceTime  = 0;
uint32_t pressStartTime    = 0;
bool     longPressHandled  = false;

// Network state
String   wifiSsid          = "";
String   wifiPass          = "";
bool     netServicesStarted = false;
bool     apFallbackActive  = false;
bool     otaInProgress     = false;
uint32_t bootMs            = 0;
uint32_t lastWifiRetryMs   = 0;
uint32_t lastBeaconMs      = 0;

// Forward declarations
CRGBPalette16 buildThemePalette(uint8_t themeId);
CRGBPalette16 buildCustomPalette(uint8_t r, uint8_t g, uint8_t b);
void applyModeSetup(uint8_t mode);
void resetToDefaultFlame();
void loadSavedTuning();
void saveCurrentTuning();
void resetTuningDefaults();
void buildFlinsPalettes(CRGBPalette16 &cobaltPal, CRGBPalette16 &violetPal);
void handleLocalButton();
void renderFire2012Lantern(uint8_t coolingVal = COOLING, uint8_t sparkingVal = SPARKING);
void mapHeatToSpiral();
void mapFlinsCobaltToViolet();
void renderNoiseClouds(uint8_t radiusScale, uint8_t yScale, uint8_t speedDiv, bool contrastBoost);
void renderThunderstorm();
void renderManaWaves();
void renderAuroraPlasma();
void renderSlowBreath();
void renderCustomSolid();

// ==================== HARDWARE SPI2-DMA WS2812B ENGINE ======================
static inline void encodeColorByteToSpi(uint8_t c, uint8_t *out4) {
  for (int pair = 0; pair < 4; ++pair) {
    uint8_t hiBit = (c & (0x80 >> (pair * 2)))     ? 0xC0 : 0x80;
    uint8_t loBit = (c & (0x80 >> (pair * 2 + 1))) ? 0x0C : 0x08;
    out4[pair] = hiBit | loBit;
  }
}

bool initSpiDmaStrip() {
  memset(spiDmaBuf, 0x00, TOTAL_DMA_BYTES);
  spi_bus_config_t buscfg = {};
  buscfg.mosi_io_num = STRIP_DATA_PIN;
  buscfg.miso_io_num = -1;
  buscfg.sclk_io_num = -1;
  buscfg.quadwp_io_num = -1;
  buscfg.quadhd_io_num = -1;
  buscfg.max_transfer_sz = TOTAL_DMA_BYTES + 64;

  if (spi_bus_initialize(SPI2_HOST, &buscfg, SPI_DMA_CH_AUTO) != ESP_OK) {
    return false;
  }

  // Mirror SPI2 MOSI onto Pad 32 so either Pad 33 or Pad 32 drives the lantern strip!
  pinMode(STRIP_MIRROR_PIN, OUTPUT);
  esp_rom_gpio_connect_out_signal(
    STRIP_MIRROR_PIN,
    spi_periph_signal[SPI2_HOST].spid_out,
    false,
    false
  );

  spi_device_interface_config_t devcfg = {};
  devcfg.clock_speed_hz = 3200000; // 3.2 MHz -> exact 800 kHz WS2812B timing
  devcfg.mode = 0;
  devcfg.spics_io_num = -1;
  devcfg.queue_size = 1;
  return (spi_bus_add_device(SPI2_HOST, &devcfg, &spiStrip) == ESP_OK);
}

void silenceOnboardNeoPixel() {
  if (rmtInit(ONBOARD_NEOPIXEL_PIN, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, 10000000)) {
    rmtSetEOT(ONBOARD_NEOPIXEL_PIN, LOW);
    for (int i = 0; i < 24; ++i) {
      onboardZero[i].level0 = 1; onboardZero[i].duration0 = 3;
      onboardZero[i].level1 = 0; onboardZero[i].duration1 = 10;
    }
    onboardZero[24].level0 = 0; onboardZero[24].duration0 = 2000;
    onboardZero[24].level1 = 0; onboardZero[24].duration1 = 2000;
    rmtWrite(ONBOARD_NEOPIXEL_PIN, onboardZero, 25, 20);
    delay(2);
    rmtDeinit(ONBOARD_NEOPIXEL_PIN);
  }
  pinMode(ONBOARD_NEOPIXEL_PIN, OUTPUT);
  digitalWrite(ONBOARD_NEOPIXEL_PIN, LOW);
}

void showLanternDma(bool forceBlack = false) {
  if (!spiStrip) return;

  memset(spiDmaBuf, 0x00, PRE_RESET_BYTES);
  memset(spiDmaBuf + PRE_RESET_BYTES + PIXEL_SPI_BYTES, 0x00, POST_RESET_BYTES);

  static const uint8_t zero4[4] = {0x88, 0x88, 0x88, 0x88};
  uint8_t *p = spiDmaBuf + PRE_RESET_BYTES;

  if (forceBlack || masterBrightness == 0) {
    for (int i = 0; i < CLEAR_TAIL_LEDS; ++i) {
      memcpy(p,     zero4, 4);
      memcpy(p + 4, zero4, 4);
      memcpy(p + 8, zero4, 4);
      p += 12;
    }
  } else {
    // 1) Compute TypicalLEDStrip-corrected + brightness-scaled frame & total mA estimate
    //    FastLED TypicalLEDStrip = (255, 176, 240)
    uint8_t outR[TOTAL_LANTERN_LEDS];
    uint8_t outG[TOTAL_LANTERN_LEDS];
    uint8_t outB[TOTAL_LANTERN_LEDS];
    uint32_t estMaTimes255 = 0;

    for (int i = 0; i < TOTAL_LANTERN_LEDS; ++i) {
      uint8_t r = scale8(leds[i].r, masterBrightness);
      uint8_t g = scale8(scale8(leds[i].g, 176), masterBrightness);
      uint8_t b = scale8(scale8(leds[i].b, 240), masterBrightness);
      outR[i] = r;
      outG[i] = g;
      outB[i] = b;
      // ~16 mA per full RGB channel at 255 (WS2812B ECO)
      estMaTimes255 += ((uint32_t)r + (uint32_t)g + (uint32_t)b) * 16UL;
    }

    uint32_t estMa = estMaTimes255 / 255UL;
    uint32_t powerScale256 = 256UL;
    if (estMa > MAX_LED_MILLIAMPS && estMa > 0) {
      powerScale256 = ((uint32_t)MAX_LED_MILLIAMPS * 256UL) / estMa;
      if (powerScale256 > 256UL) powerScale256 = 256UL;
    }

    for (int i = 0; i < CLEAR_TAIL_LEDS; ++i) {
      if (i < TOTAL_LANTERN_LEDS) {
        uint8_t r = (uint8_t)(((uint32_t)outR[i] * powerScale256) >> 8);
        uint8_t g = (uint8_t)(((uint32_t)outG[i] * powerScale256) >> 8);
        uint8_t b = (uint8_t)(((uint32_t)outB[i] * powerScale256) >> 8);
        // WS2812B native wire order is GRB
        encodeColorByteToSpi(g, p);
        encodeColorByteToSpi(r, p + 4);
        encodeColorByteToSpi(b, p + 8);
      } else {
        memcpy(p,     zero4, 4);
        memcpy(p + 4, zero4, 4);
        memcpy(p + 8, zero4, 4);
      }
      p += 12;
    }
  }

  spi_transaction_t tx = {};
  tx.length = TOTAL_DMA_BYTES * 8;
  tx.tx_buffer = spiDmaBuf;
  spi_device_transmit(spiStrip, &tx);
}

// ==================== EMBEDDED INSTALLABLE PHONE PWA ========================
static const char PWA_MANIFEST[] PROGMEM = R"JSON({
  "name": "Flins' Lantern XL -- EmberCore",
  "short_name": "Flins Lantern",
  "description": "Wireless Wi-Fi controller for CosplayDad3D Flins' Lantern XL",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#060812",
  "theme_color": "#060812",
  "icons": [
    {
      "src": "/icon.svg",
      "sizes": "any",
      "type": "image/svg+xml",
      "purpose": "any maskable"
    }
  ]
})JSON";

static const char PWA_ICON_SVG[] PROGMEM = R"SVG(<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
  <defs>
    <linearGradient id="g" x1="50%" y1="0%" x2="50%" y2="100%">
      <stop offset="0%" stop-color="#4e089e"/>
      <stop offset="48%" stop-color="#22128c"/>
      <stop offset="100%" stop-color="#0838d6"/>
    </linearGradient>
  </defs>
  <rect width="128" height="128" rx="28" fill="#060812"/>
  <circle cx="64" cy="66" r="46" fill="url(#g)"/>
  <path d="M64 26 C77 44 86 58 84 74 C82 88 73 98 64 98 C55 98 46 88 44 74 C42 58 51 44 64 26 Z" fill="#6f4bff" opacity="0.88"/>
  <path d="M64 48 C71 59 75 68 74 77 C73 86 68 92 64 92 C60 92 55 86 54 77 C53 68 57 59 64 48 Z" fill="#3b82ff"/>
</svg>)SVG";

static const char PWA_INDEX_HTML[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<meta name="theme-color" content="#060812">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Flins Lantern">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" type="image/svg+xml" href="/icon.svg">
<link rel="apple-touch-icon" href="/icon.svg">
<title>Flins' Lantern XL -- EmberCore</title>
<style>
:root{--bg:#060812;--card:#0e1324;--card2:#151d36;--border:rgba(120,145,255,.2);--blue:#2962ff;--violet:#7a2bff;--cyan:#8ab4ff;--text:#eef2ff;--muted:#8594b8;--danger:#ff4769;--ok:#2ce88a}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0;background:radial-gradient(circle at 50% -10%,#1b1046 0%,#060812 58%);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;min-height:100dvh}
.wrap{max-width:520px;margin:0 auto;padding:max(14px,env(safe-area-inset-top)) 14px max(28px,env(safe-area-inset-bottom))}
.hdr{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:14px}
.brand{display:flex;align-items:center;gap:10px}
.orb{width:38px;height:38px;border-radius:12px;background:linear-gradient(180deg,#590db3 0%,#28128a 48%,#0939d6 100%);box-shadow:0 0 18px rgba(86,52,225,.6);flex-shrink:0}
.title{font-size:18px;font-weight:800;letter-spacing:.2px;line-height:1.15}
.sub{font-size:12px;color:var(--muted)}
.pill{font-size:11px;font-weight:700;padding:5px 10px;border-radius:999px;background:rgba(44,232,138,.12);color:var(--ok);border:1px solid rgba(44,232,138,.3);white-space:nowrap}
.pill.off{background:rgba(255,71,105,.12);color:var(--danger);border-color:rgba(255,71,105,.35)}
.card{background:linear-gradient(180deg,rgba(20,27,50,.88),rgba(11,15,29,.94));border:1px solid var(--border);border-radius:18px;padding:14px;margin-bottom:12px;box-shadow:0 10px 26px rgba(0,0,0,.4)}
.hero-row{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:12px}
.btn{border:1px solid var(--border);background:var(--card2);color:var(--text);font-weight:700;font-size:14px;padding:13px 12px;border-radius:14px;cursor:pointer;transition:transform .08s,box-shadow .15s,border-color .15s}
.btn:active{transform:scale(.97)}
.btn-blue{background:linear-gradient(180deg,#520ca8 0%,#24168c 50%,#093ad1 100%);border-color:rgba(155,145,255,.55);box-shadow:0 0 18px rgba(72,46,215,.45)}
.btn-pwr.on{background:linear-gradient(135deg,#136b47,#21ba73);border-color:rgba(124,255,195,.45)}
.btn-pwr.off{background:linear-gradient(135deg,#66172c,#b82246);border-color:rgba(255,120,145,.45)}
.now{font-size:13px;color:var(--cyan);font-weight:700;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center}
.slider-row{margin-top:8px}
.s-hdr{display:flex;justify-content:space-between;font-size:12px;color:var(--muted);margin-bottom:4px;font-weight:600}
input[type=range]{width:100%;accent-color:var(--violet);height:26px;cursor:pointer}
.sec{font-size:11px;font-weight:800;letter-spacing:1.1px;text-transform:uppercase;color:var(--muted);margin:4px 0 10px}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}
.mbtn{display:flex;align-items:center;gap:9px;text-align:left;padding:11px 10px;border-radius:13px;border:1px solid rgba(255,255,255,.08);background:rgba(10,14,28,.88);color:var(--text);font-size:13px;font-weight:650;cursor:pointer;transition:.12s}
.mbtn:active{transform:scale(.98)}
.mbtn.active{border-color:#9b7bff;background:rgba(66,44,195,.32);box-shadow:0 0 14px rgba(105,65,255,.32)}
.dot{width:14px;height:14px;border-radius:50%;flex-shrink:0;box-shadow:0 0 8px currentColor}
.custom-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
input[type=color]{width:56px;height:44px;border:1px solid var(--border);border-radius:12px;background:transparent;padding:2px;cursor:pointer}
.seg{display:flex;gap:6px;flex:1}
.seg button{flex:1;padding:10px 6px;border-radius:11px;border:1px solid var(--border);background:#0a0f20;color:var(--muted);font-size:12px;font-weight:700;cursor:pointer}
.seg button.active{color:#fff;background:#3a1ec4;border-color:#9b7bff}
.swatches{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}
.sw{width:30px;height:30px;border-radius:50%;border:2px solid rgba(255,255,255,.25);cursor:pointer}
.foot{text-align:center;font-size:11px;color:var(--muted);margin-top:10px}
</style>
</head>
<body>
<div class="wrap">
  <div class="hdr">
    <div class="brand">
      <div class="orb" id="orb"></div>
      <div>
        <div class="title">Flins' Lantern XL</div>
        <div class="sub" id="netSub">EmberCore Wi-Fi - Connecting...</div>
      </div>
    </div>
    <div class="pill" id="statusPill">ONLINE</div>
  </div>

  <div class="card">
    <div class="now">
      <span id="nowMode">Flins' Cobalt-to-Violet</span>
      <span style="font-size:11px;color:var(--muted)">Default on Power-On</span>
    </div>
    <div class="hero-row">
      <button class="btn btn-blue" onclick="send({reset_blue:true})">Cobalt &rarr; Violet</button>
      <button class="btn btn-pwr on" id="pwrBtn" onclick="togglePower()">Power: ON</button>
    </div>
    <div class="slider-row">
      <div class="s-hdr"><span>Brightness</span><span id="briVal">55%</span></div>
      <input type="range" id="bri" min="15" max="255" value="140" oninput="onBriInput(this.value)" onchange="send({brightness:+this.value})">
    </div>
    <div class="slider-row">
      <div class="s-hdr"><span>Flame Speed</span><span id="spdVal">100%</span></div>
      <input type="range" id="spd" min="40" max="200" step="5" value="100" oninput="onSpdInput(this.value)" onchange="send({speed:+this.value})">
    </div>
  </div>

  <div class="card">
    <div class="sec">Live Flame Tuner (Flins' Default)</div>
    <div class="slider-row">
      <div class="s-hdr"><span>Flame Height (how far flames climb)</span><span id="tFhVal">85%</span></div>
      <input type="range" id="tFh" min="10" max="100" value="85" oninput="onTune('flame_height',+this.value)">
    </div>
    <div class="slider-row">
      <div class="s-hdr"><span>Blue Base Height (bottom only)</span><span id="tBhVal">20%</span></div>
      <input type="range" id="tBh" min="0" max="80" value="20" oninput="onTune('blue_height',+this.value)">
    </div>
    <div class="slider-row">
      <div class="s-hdr"><span>Violet Shade (Indigo &larr; Violet &rarr; Purple)</span><span id="tVhVal">26</span></div>
      <input type="range" id="tVh" min="8" max="75" value="26" oninput="onTune('violet_hue',+this.value)">
    </div>
    <div class="slider-row">
      <div class="s-hdr"><span>Violet Darkness / Depth</span><span id="tVbVal">51%</span></div>
      <input type="range" id="tVb" min="35" max="255" value="130" oninput="onTune('violet_bri',+this.value)">
    </div>
    <div class="slider-row">
      <div class="s-hdr"><span>Blue Darkness / Depth</span><span id="tBbVal">73%</span></div>
      <input type="range" id="tBb" min="35" max="255" value="185" oninput="onTune('blue_bri',+this.value)">
    </div>
    <div class="hero-row" style="margin-top:12px;margin-bottom:0">
      <button class="btn btn-blue" id="saveDefBtn" onclick="saveTune()">Save as Power-On Default</button>
      <button class="btn" onclick="resetTune()">Reset Tuner</button>
    </div>
  </div>

  <div class="card">
    <div class="sec">Fire2012 Flames</div>
    <div class="grid" id="gridFire"></div>
  </div>

  <div class="card">
    <div class="sec">Storm, Mist &amp; Arcane FX</div>
    <div class="grid" id="gridFx"></div>
  </div>

  <div class="card">
    <div class="sec">Slow Meditative Breath</div>
    <div class="grid" id="gridBreath"></div>
  </div>

  <div class="card">
    <div class="sec">Custom Color Forge</div>
    <div class="custom-row">
      <input type="color" id="colPick" value="#0f2de6" onchange="applyCustom()">
      <div class="seg">
        <button id="cfx0" class="active" onclick="setCfx(0)">Flame</button>
        <button id="cfx1" onclick="setCfx(1)">Breath</button>
        <button id="cfx2" onclick="setCfx(2)">Solid</button>
      </div>
    </div>
    <div class="swatches">
      <div class="sw" style="background:#0a2ee0" onclick="pickSwatch('#0a2ee0')"></div>
      <div class="sw" style="background:#4b0099" onclick="pickSwatch('#4b0099')"></div>
      <div class="sw" style="background:#0099ff" onclick="pickSwatch('#0099ff')"></div>
      <div class="sw" style="background:#8a1cff" onclick="pickSwatch('#8a1cff')"></div>
      <div class="sw" style="background:#ff3b00" onclick="pickSwatch('#ff3b00')"></div>
      <div class="sw" style="background:#ffae00" onclick="pickSwatch('#ffae00')"></div>
      <div class="sw" style="background:#18e63a" onclick="pickSwatch('#18e63a')"></div>
      <div class="sw" style="background:#d9f0ff" onclick="pickSwatch('#d9f0ff')"></div>
    </div>
  </div>

  <div class="card">
    <details>
      <summary style="cursor:pointer;font-size:12px;font-weight:800;letter-spacing:.8px;text-transform:uppercase;color:var(--cyan)">Home Wi-Fi Setup (Optional)</summary>
      <div style="font-size:12px;color:var(--muted);margin:8px 0">Works anywhere via direct 'EmberCore-FlinsXL' hotspot (http://192.168.4.1). Or connect to your 2.4 GHz home Wi-Fi below to open at http://flins-lantern.local!</div>
      <input id="wSsid" type="text" placeholder="Home 2.4GHz Wi-Fi Name (SSID)" style="width:100%;padding:10px;border-radius:10px;border:1px solid var(--border);background:#0a0f20;color:#fff;margin-bottom:8px;font-size:13px">
      <input id="wPass" type="password" placeholder="Wi-Fi Password" style="width:100%;padding:10px;border-radius:10px;border:1px solid var(--border);background:#0a0f20;color:#fff;margin-bottom:10px;font-size:13px">
      <div class="hero-row" style="margin-bottom:4px">
        <button class="btn btn-blue" onclick="saveWifi()">Save &amp; Connect</button>
        <button class="btn" onclick="clearWifi()">Hotspot Only</button>
      </div>
      <div id="wMsg" style="font-size:12px;color:var(--ok);margin-top:4px"></div>
    </details>
  </div>

  <div class="foot" id="footInfo">@CosplayDad3D EmberCore &bull; Tap Share &rarr; Add to Home Screen</div>
</div>

<script>
const FIRE=[
  [0,"Cobalt -> Violet","#5e22e6"],[1,"Ice Frostfire","#3de8ff"],
  [2,"Arcane Violet","#6a10d9"],[3,"EmberCore Magma","#ff4500"],
  [4,"Fel Emerald","#24e042"],[5,"Bloodforge Red","#f01238"],
  [6,"Golden Tavern","#ffb01f"],[7,"7-Color Morph","#9854ff"]
];
const FX=[
  [8,"Mystic Clouds","#70b8ff"],[9,"Boiling Lava","#ff5200"],
  [10,"Electro-Storm","#9be8ff"],[11,"Mana Waves","#00b7ff"],
  [12,"Aurora Plasma","#923dff"]
];
const BREATH=[
  [13,"Flins' Soul","#5e22e6"],[14,"Frostfire","#3de8ff"],
  [15,"Arcane Violet","#6a10d9"],[16,"Magma","#ff4500"],
  [17,"Fel Emerald","#24e042"],[18,"Crimson","#f01238"],
  [19,"Golden","#ffb01f"],[20,"7-Color Drift","#9854ff"]
];

let state={on:true,mode:0,brightness:140,speed:100,custom_active:false,custom_fx:0,custom_rgb:[15,45,230]};
let cfx=0, briTimer=null, tuneTimer=null;

function buildGrid(elId,list){
  const el=document.getElementById(elId);
  el.innerHTML=list.map(([id,name,col])=>
    `<button class="mbtn" id="m_${id}" onclick="send({mode:${id},on:true,custom_active:false})"><span class="dot" style="background:${col};color:${col}"></span><span>${name}</span></button>`
  ).join('');
}
buildGrid('gridFire',FIRE);
buildGrid('gridFx',FX);
buildGrid('gridBreath',BREATH);

function hexToRgb(h){
  const n=parseInt(h.slice(1),16);
  return [(n>>16)&255,(n>>8)&255,n&255];
}
function rgbToHex(a){
  return '#'+a.map(v=>Math.max(0,Math.min(255,v)).toString(16).padStart(2,'0')).join('');
}
function onBriInput(v){
  document.getElementById('briVal').textContent=Math.round((v/255)*100)+'%';
  clearTimeout(briTimer);
  briTimer=setTimeout(()=>send({brightness:+v}),60);
}
function onSpdInput(v){
  document.getElementById('spdVal').textContent=v+'%';
}
function togglePower(){
  send({on:!state.on});
}
function setCfx(n){
  cfx=n;
  for(let i=0;i<3;i++) document.getElementById('cfx'+i).classList.toggle('active',i===n);
  applyCustom();
}
function pickSwatch(hex){
  document.getElementById('colPick').value=hex;
  applyCustom();
}
function applyCustom(){
  const rgb=hexToRgb(document.getElementById('colPick').value);
  send({custom_active:true,rgb,custom_fx:cfx,on:true});
}
function onTune(key,val){
  if(key==='flame_height') document.getElementById('tFhVal').textContent=val+'%';
  if(key==='blue_height')  document.getElementById('tBhVal').textContent=val+'%';
  if(key==='violet_hue')   document.getElementById('tVhVal').textContent=val;
  if(key==='violet_bri')   document.getElementById('tVbVal').textContent=Math.round((val/255)*100)+'%';
  if(key==='blue_bri')     document.getElementById('tBbVal').textContent=Math.round((val/255)*100)+'%';
  clearTimeout(tuneTimer);
  tuneTimer=setTimeout(()=>sendTune({[key]:val}),55);
}
async function sendTune(payload){
  try{
    const r=await fetch('/api/tune',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    if(r.ok) render(await r.json());
  }catch(e){}
}
async function saveTune(){
  await sendTune({save:true});
  const b=document.getElementById('saveDefBtn');
  b.textContent='Saved as Boot Default!';
  setTimeout(()=>{b.textContent='Save as Power-On Default';},1800);
}
function resetTune(){
  sendTune({reset:true});
}

function render(s){
  state=s;
  const pill=document.getElementById('statusPill');
  pill.textContent=s.on?'ON':'STANDBY';
  pill.classList.toggle('off',!s.on);
  const pwr=document.getElementById('pwrBtn');
  pwr.textContent=s.on?'Power: ON':'Power: OFF';
  pwr.className='btn btn-pwr '+(s.on?'on':'off');
  document.getElementById('nowMode').textContent=s.custom_active?('Custom '+['Flame','Breath','Solid'][s.custom_fx||0]):(s.mode_name||('Mode '+s.mode));
  document.getElementById('bri').value=s.brightness;
  document.getElementById('briVal').textContent=Math.round((s.brightness/255)*100)+'%';
  document.getElementById('spd').value=s.speed||100;
  document.getElementById('spdVal').textContent=(s.speed||100)+'%';
  if(s.custom_rgb) document.getElementById('colPick').value=rgbToHex(s.custom_rgb);
  cfx=s.custom_fx||0;
  for(let i=0;i<3;i++) document.getElementById('cfx'+i).classList.toggle('active',i===cfx);
  for(let i=0;i<21;i++){
    const b=document.getElementById('m_'+i);
    if(b) b.classList.toggle('active',!s.custom_active && s.mode===i);
  }
  if(s.tune){
    if(s.tune.flame_height!==undefined){
      document.getElementById('tFh').value=s.tune.flame_height;
      document.getElementById('tFhVal').textContent=s.tune.flame_height+'%';
    }
    document.getElementById('tBh').value=s.tune.blue_height;
    document.getElementById('tBhVal').textContent=s.tune.blue_height+'%';
    document.getElementById('tVh').value=s.tune.violet_hue;
    document.getElementById('tVhVal').textContent=s.tune.violet_hue;
    document.getElementById('tVb').value=s.tune.violet_bri;
    document.getElementById('tVbVal').textContent=Math.round((s.tune.violet_bri/255)*100)+'%';
    document.getElementById('tBb').value=s.tune.blue_bri;
    document.getElementById('tBbVal').textContent=Math.round((s.tune.blue_bri/255)*100)+'%';
  }
  document.getElementById('netSub').textContent=`${s.ip||'AP Mode'} - ${s.rssi||0} dBm - fw ${s.fw||''}`;
  document.getElementById('footInfo').textContent=`http://${s.hostname||'flins-lantern'}.local - ${s.leds||116} LEDs - Boots Deep Cobalt -> Violet`;
}

async function saveWifi(){
  const ssid=document.getElementById('wSsid').value.trim();
  const pass=document.getElementById('wPass').value;
  if(!ssid){document.getElementById('wMsg').textContent='Enter a Wi-Fi name first.';return;}
  document.getElementById('wMsg').textContent='Connecting... rejoin your home Wi-Fi & open http://flins-lantern.local';
  try{await fetch('/api/wifi',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ssid,pass})});}catch(e){}
}
async function clearWifi(){
  document.getElementById('wMsg').textContent='Switched to direct Hotspot Mode (EmberCore-FlinsXL / 192.168.4.1)';
  try{await fetch('/api/wifi',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({clear:true})});}catch(e){}
}
async function fetchState(){
  try{
    const r=await fetch('/api/state');
    if(r.ok) render(await r.json());
  }catch(e){}
}
async function send(payload){
  try{
    const r=await fetch('/api/state',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload)
    });
    if(r.ok) render(await r.json());
  }catch(e){}
}
fetchState();
setInterval(fetchState,5000);
</script>
</body>
</html>)HTML";

// ==================== JSON HELPERS & HTTP API ===============================
void sendCorsHeaders() {
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.sendHeader("Access-Control-Allow-Methods", "GET,POST,OPTIONS");
  server.sendHeader("Access-Control-Allow-Headers", "Content-Type");
}

String buildStateJson() {
  IPAddress ip = (WiFi.status() == WL_CONNECTED) ? WiFi.localIP() : WiFi.softAPIP();
  String modeName = (currentMode < NUM_MODES) ? String(MODE_NAMES[currentMode]) : String("Unknown");
  String j = "{";
  j += "\"name\":\"Flins' Lantern XL\",";
  j += "\"role\":\"flins_lantern_xl\",";
  j += "\"fw\":\"" FW_VERSION "\",";
  j += "\"hostname\":\"" HOSTNAME_MDNS "\",";
  j += "\"ip\":\"" + ip.toString() + "\",";
  j += "\"wifi_connected\":" + String(WiFi.status() == WL_CONNECTED ? "true" : "false") + ",";
  j += "\"ap_active\":" + String(apFallbackActive ? "true" : "false") + ",";
  j += "\"rssi\":" + String(WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0) + ",";
  j += "\"on\":" + String(stealthOff ? "false" : "true") + ",";
  j += "\"mode\":" + String(currentMode) + ",";
  j += "\"mode_name\":\"" + modeName + "\",";
  j += "\"brightness\":" + String(masterBrightness) + ",";
  j += "\"speed\":" + String(speedPct) + ",";
  j += "\"custom_active\":" + String(customColorActive ? "true" : "false") + ",";
  j += "\"custom_fx\":" + String(customFx) + ",";
  j += "\"custom_rgb\":[" + String(customR) + "," + String(customG) + "," + String(customB) + "],";
  j += "\"leds\":" + String(TOTAL_LANTERN_LEDS) + ",";
  j += "\"boot_default\":\"cobalt_to_violet\",";
  j += "\"boot_brightness\":" + String(bootBrightness) + ",";
  j += "\"tune\":{\"flame_height\":" + String(tuneFlameHeight) + ",\"blue_height\":" + String(tuneBlueHeight) + ",\"blue_bri\":" + String(tuneBlueBri) + ",\"blue_cyan\":" + String(tuneBlueCyan) + ",\"violet_bri\":" + String(tuneVioletBri) + ",\"violet_hue\":" + String(tuneVioletHue) + "},";
  j += "\"uptime_s\":" + String(millis() / 1000UL);
  j += "}";
  return j;
}

bool extractJsonInt(const String &body, const char *key, int &outVal) {
  String pat = String("\"") + key + "\"";
  int idx = body.indexOf(pat);
  if (idx < 0) return false;
  int colon = body.indexOf(':', idx + pat.length());
  if (colon < 0) return false;
  int pos = colon + 1;
  while (pos < (int)body.length() && (body[pos] == ' ' || body[pos] == '\t')) pos++;
  if (pos >= (int)body.length()) return false;
  outVal = body.substring(pos).toInt();
  return true;
}

bool extractJsonBool(const String &body, const char *key, bool &outVal) {
  String pat = String("\"") + key + "\"";
  int idx = body.indexOf(pat);
  if (idx < 0) return false;
  int colon = body.indexOf(':', idx + pat.length());
  if (colon < 0) return false;
  int pos = colon + 1;
  while (pos < (int)body.length() && (body[pos] == ' ' || body[pos] == '\t')) pos++;
  if (body.startsWith("true", pos) || body.startsWith("1", pos)) {
    outVal = true;
    return true;
  }
  if (body.startsWith("false", pos) || body.startsWith("0", pos)) {
    outVal = false;
    return true;
  }
  return false;
}

bool extractJsonRgb(const String &body, uint8_t &r, uint8_t &g, uint8_t &b) {
  int idx = body.indexOf("\"rgb\"");
  if (idx < 0) return false;
  int br = body.indexOf('[', idx);
  if (br < 0) return false;
  int c1 = body.indexOf(',', br + 1);
  int c2 = body.indexOf(',', c1 + 1);
  int end = body.indexOf(']', c2 + 1);
  if (c1 < 0 || c2 < 0 || end < 0) return false;
  r = (uint8_t)constrain(body.substring(br + 1, c1).toInt(), 0, 255);
  g = (uint8_t)constrain(body.substring(c1 + 1, c2).toInt(), 0, 255);
  b = (uint8_t)constrain(body.substring(c2 + 1, end).toInt(), 0, 255);
  return true;
}

void applyJsonCommand(const String &body) {
  bool bVal = false;
  int iVal = 0;

  if (extractJsonBool(body, "reset_blue", bVal) && bVal) {
    resetToDefaultFlame();
    redBlinkUntil = millis() + 80;
    return;
  }
  if (extractJsonBool(body, "on", bVal)) {
    stealthOff = !bVal;
  }
  if (extractJsonInt(body, "brightness", iVal)) {
    masterBrightness = (uint8_t)constrain(iVal, 0, 255);
    if (masterBrightness > 0 && body.indexOf("\"on\"") < 0) {
      stealthOff = false;
    }
  }
  if (extractJsonInt(body, "speed", iVal)) {
    speedPct = (uint8_t)constrain(iVal, 40, 200);
  }
  if (extractJsonInt(body, "mode", iVal)) {
    currentMode = (uint8_t)constrain(iVal, 0, NUM_MODES - 1);
    customColorActive = false;
    applyModeSetup(currentMode);
  }
  if (extractJsonBool(body, "custom_active", bVal)) {
    customColorActive = bVal;
  }
  if (extractJsonInt(body, "custom_fx", iVal)) {
    customFx = (uint8_t)constrain(iVal, 0, 2);
  }
  uint8_t rr, gg, bb;
  if (extractJsonRgb(body, rr, gg, bb)) {
    customR = rr;
    customG = gg;
    customB = bb;
    customColorActive = true;
    currentPalette = buildCustomPalette(customR, customG, customB);
    targetPalette = currentPalette;
    memset(heat, 0, sizeof(heat));
  } else if (customColorActive) {
    currentPalette = buildCustomPalette(customR, customG, customB);
    targetPalette = currentPalette;
  }

  redBlinkUntil = millis() + 60;
}

void setupWebRoutes() {
  server.on("/", HTTP_GET, []() {
    server.send_P(200, "text/html; charset=utf-8", PWA_INDEX_HTML);
  });
  server.on("/manifest.webmanifest", HTTP_GET, []() {
    server.send_P(200, "application/manifest+json", PWA_MANIFEST);
  });
  server.on("/icon.svg", HTTP_GET, []() {
    server.send_P(200, "image/svg+xml", PWA_ICON_SVG);
  });
  server.on("/api/state", HTTP_OPTIONS, []() {
    sendCorsHeaders();
    server.send(204);
  });
  server.on("/api/state", HTTP_GET, []() {
    sendCorsHeaders();
    server.send(200, "application/json", buildStateJson());
  });
  server.on("/api/state", HTTP_POST, []() {
    sendCorsHeaders();
    if (server.hasArg("plain")) {
      applyJsonCommand(server.arg("plain"));
    }
    server.send(200, "application/json", buildStateJson());
  });
  server.on("/api/tune", HTTP_OPTIONS, []() {
    sendCorsHeaders();
    server.send(204);
  });
  server.on("/api/tune", HTTP_POST, []() {
    sendCorsHeaders();
    if (server.hasArg("plain")) {
      String body = server.arg("plain");
      bool bVal = false;
      int iVal = 0;
      if (extractJsonBool(body, "reset", bVal) && bVal) {
        resetTuningDefaults();
      } else {
        bool touchedMode0Color = false;
        if (extractJsonInt(body, "flame_height", iVal)) tuneFlameHeight = (uint8_t)constrain(iVal, 10, 100);
        if (extractJsonInt(body, "blue_height", iVal))  { tuneBlueHeight = (uint8_t)constrain(iVal, 0, 100); touchedMode0Color = true; }
        if (extractJsonInt(body, "blue_bri", iVal))     { tuneBlueBri    = (uint8_t)constrain(iVal, 20, 255); touchedMode0Color = true; }
        if (extractJsonInt(body, "blue_cyan", iVal))    { tuneBlueCyan   = (uint8_t)constrain(iVal, 0, 100); touchedMode0Color = true; }
        if (extractJsonInt(body, "violet_bri", iVal))   { tuneVioletBri  = (uint8_t)constrain(iVal, 20, 255); touchedMode0Color = true; }
        if (extractJsonInt(body, "violet_hue", iVal))   { tuneVioletHue  = (uint8_t)constrain(iVal, 5, 85); touchedMode0Color = true; }
        if (extractJsonInt(body, "brightness", iVal))   masterBrightness = (uint8_t)constrain(iVal, 15, 255);
        // Only snap back to Mode 0 if adjusting Flins-specific color params or if not currently in a flame mode
        if (touchedMode0Color || (!customColorActive && currentMode > 7)) {
          currentMode = 0;
          customColorActive = false;
        }
        stealthOff = false;
        if (extractJsonBool(body, "save", bVal) && bVal) {
          saveCurrentTuning();
        }
      }
      redBlinkUntil = millis() + 70;
    }
    server.send(200, "application/json", buildStateJson());
  });
  server.on("/api/blue", HTTP_ANY, []() {
    sendCorsHeaders();
    resetToDefaultFlame();
    redBlinkUntil = millis() + 80;
    server.send(200, "application/json", buildStateJson());
  });
  server.on("/api/set", HTTP_GET, []() {
    sendCorsHeaders();
    if (server.hasArg("blue")) {
      resetToDefaultFlame();
    } else {
      if (server.hasArg("on")) {
        String v = server.arg("on");
        stealthOff = (v == "0" || v == "false" || v == "off");
      }
      if (server.hasArg("mode")) {
        currentMode = (uint8_t)constrain(server.arg("mode").toInt(), 0, NUM_MODES - 1);
        customColorActive = false;
        applyModeSetup(currentMode);
      }
      if (server.hasArg("bri")) {
        masterBrightness = (uint8_t)constrain(server.arg("bri").toInt(), 0, 255);
      }
      if (server.hasArg("speed")) {
        speedPct = (uint8_t)constrain(server.arg("speed").toInt(), 40, 200);
      }
      if (server.hasArg("r") && server.hasArg("g") && server.hasArg("b")) {
        customR = (uint8_t)constrain(server.arg("r").toInt(), 0, 255);
        customG = (uint8_t)constrain(server.arg("g").toInt(), 0, 255);
        customB = (uint8_t)constrain(server.arg("b").toInt(), 0, 255);
        customColorActive = true;
        if (server.hasArg("fx")) customFx = (uint8_t)constrain(server.arg("fx").toInt(), 0, 2);
        currentPalette = buildCustomPalette(customR, customG, customB);
        targetPalette = currentPalette;
      }
    }
    redBlinkUntil = millis() + 60;
    server.send(200, "application/json", buildStateJson());
  });
  server.on("/api/wifi", HTTP_OPTIONS, []() {
    sendCorsHeaders();
    server.send(204);
  });
  server.on("/api/wifi", HTTP_POST, []() {
    sendCorsHeaders();
    if (server.hasArg("plain")) {
      String body = server.arg("plain");
      bool doClear = false;
      if (extractJsonBool(body, "clear", doClear) && doClear) {
        wifiSsid = "";
        wifiPass = "";
        wifiPrefs.putString("ssid", "");
        wifiPrefs.putString("pass", "");
        server.send(200, "application/json", "{\"ok\":true,\"mode\":\"hotspot\"}");
        delay(250);
        ESP.restart();
        return;
      }
      auto getJsonStr = [&](const char *key) -> String {
        String pat = String("\"") + key + "\"";
        int idx = body.indexOf(pat);
        if (idx < 0) return "";
        int colon = body.indexOf(':', idx + pat.length());
        int q1 = body.indexOf('"', colon + 1);
        if (q1 < 0) return "";
        String out = "";
        for (int i = q1 + 1; i < (int)body.length(); ++i) {
          if (body[i] == '\\' && i + 1 < (int)body.length()) { out += body[++i]; continue; }
          if (body[i] == '"') break;
          out += body[i];
        }
        return out;
      };
      String ns = getJsonStr("ssid");
      String np = getJsonStr("pass");
      if (ns.length() > 0) {
        wifiSsid = ns;
        wifiPass = np;
        wifiPrefs.putString("ssid", wifiSsid);
        wifiPrefs.putString("pass", wifiPass);
        server.send(200, "application/json", "{\"ok\":true,\"connecting\":true}");
        delay(300);
        netServicesStarted = false;
        WiFi.mode(WIFI_STA);
        WiFi.disconnect();
        delay(60);
        WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());
        WiFi.setTxPower(WIFI_POWER_13dBm);
        return;
      }
    }
    server.send(400, "application/json", "{\"ok\":false}");
  });
  server.onNotFound([]() {
    sendCorsHeaders();
    server.send(404, "application/json", "{\"error\":\"not_found\"}");
  });
}

// ==================== NETWORK, BEACON, OTA & SERIAL =========================
void sendDiscoveryBeaconNow() {
  if (WiFi.status() != WL_CONNECTED) return;
  lastBeaconMs = millis();
  IPAddress ip = WiFi.localIP();
  char msg[260];
  snprintf(
    msg, sizeof(msg),
    "{\"magic\":\"CSPD_HELLO\",\"role\":\"flins_lantern_xl\",\"name\":\"Flins' Lantern XL\",\"type\":\"embercore_prop\",\"driver\":\"embercore_http\",\"ip\":\"%u.%u.%u.%u\",\"leds\":%d,\"mode\":%u,\"on\":%d,\"fw\":\"%s\"}",
    ip[0], ip[1], ip[2], ip[3], TOTAL_LANTERN_LEDS, currentMode, stealthOff ? 0 : 1, FW_VERSION
  );
  udpBeacon.beginPacket(IPAddress(255, 255, 255, 255), UDP_BEACON_PORT);
  udpBeacon.write((const uint8_t *)msg, strlen(msg));
  udpBeacon.endPacket();
}

void ensureNetServices() {
  if (WiFi.status() == WL_CONNECTED) {
    if (apFallbackActive) {
      WiFi.softAPdisconnect(true);
      WiFi.mode(WIFI_STA);
      apFallbackActive = false;
    }
    if (!netServicesStarted) {
      WiFi.setTxPower(WIFI_POWER_13dBm);
      udpRx.stop();
      udpRx.begin(UDP_LISTEN_PORT);
      MDNS.end();
      MDNS.begin(HOSTNAME_MDNS);
      MDNS.addService("http", "tcp", 80);
      ArduinoOTA.setHostname(HOSTNAME_MDNS);
      ArduinoOTA.onStart([]() {
        otaInProgress = true;
      });
      ArduinoOTA.onEnd([]() {
        otaInProgress = false;
      });
      ArduinoOTA.onError([](ota_error_t) {
        otaInProgress = false;
      });
      ArduinoOTA.begin();
      server.begin();
      netServicesStarted = true;
      redBlinkUntil = millis() + 180;
      IPAddress ip = WiFi.localIP();
      Serial.printf("WIFI_OK IP=%u.%u.%u.%u HOST=%s.local\n", ip[0], ip[1], ip[2], ip[3], HOSTNAME_MDNS);
      sendDiscoveryBeaconNow();
    }
  } else {
    netServicesStarted = false;
  }
}

void startConModeApIfNeeded(uint32_t now) {
  if (WiFi.status() == WL_CONNECTED || apFallbackActive) return;
  if (wifiSsid.length() == 0 || (now - bootMs) >= AP_FALLBACK_DELAY_MS) {
    WiFi.mode(WIFI_AP_STA);
    WiFi.softAP(AP_FALLBACK_SSID);
    server.begin();
    udpRx.stop();
    udpRx.begin(UDP_LISTEN_PORT);
    apFallbackActive = true;
    Serial.printf("AP_FALLBACK SSID=%s IP=%s\n", AP_FALLBACK_SSID, WiFi.softAPIP().toString().c_str());
  }
}

void handleSerialCommands() {
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line.length() == 0) return;

  if (line.startsWith("WIFI:")) {
    String rest = line.substring(5);
    int sep = rest.indexOf('\t');
    if (sep < 0) sep = rest.indexOf(':');
    if (sep > 0) {
      wifiSsid = rest.substring(0, sep);
      wifiPass = rest.substring(sep + 1);
      wifiPrefs.putString("ssid", wifiSsid);
      wifiPrefs.putString("pass", wifiPass);
      netServicesStarted = false;
      WiFi.mode(WIFI_STA);
      WiFi.disconnect();
      delay(60);
      WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());
      WiFi.setTxPower(WIFI_POWER_13dBm);
      Serial.printf("WIFI_SAVED SSID=%s\n", wifiSsid.c_str());
      uint32_t t0 = millis();
      while (WiFi.status() != WL_CONNECTED && (millis() - t0) < 12000) {
        delay(100);
      }
      ensureNetServices();
      if (WiFi.status() != WL_CONNECTED) {
        Serial.println("WIFI_FAIL");
      }
    }
  } else if (line.equalsIgnoreCase("STATUS")) {
    Serial.println(buildStateJson());
  } else if (line.equalsIgnoreCase("BLUE")) {
    resetToDefaultFlame();
    Serial.println("BLUE_OK");
  } else if (line.equalsIgnoreCase("OFF")) {
    stealthOff = true;
    Serial.println("OFF_OK");
  } else if (line.equalsIgnoreCase("ON")) {
    stealthOff = false;
    Serial.println("ON_OK");
  } else if (line.startsWith("MODE:")) {
    currentMode = (uint8_t)constrain(line.substring(5).toInt(), 0, NUM_MODES - 1);
    customColorActive = false;
    stealthOff = false;
    applyModeSetup(currentMode);
    Serial.printf("MODE_OK mode=%u\n", currentMode);
  } else if (line.startsWith("BRI:")) {
    masterBrightness = (uint8_t)constrain(line.substring(4).toInt(), 0, 255);
    Serial.printf("BRI_OK bri=%u\n", masterBrightness);
  }
}

void handleUdpCommands() {
  if (!netServicesStarted && !apFallbackActive) return;
  int pktSize = udpRx.parsePacket();
  if (pktSize <= 0) return;

  char buf[256];
  int len = udpRx.read((uint8_t *)buf, sizeof(buf) - 1);
  if (len <= 0) return;
  buf[len] = 0;

  String msg = String(buf);
  msg.trim();
  if (msg.startsWith("{")) {
    applyJsonCommand(msg);
  } else if (msg.equalsIgnoreCase("BLUE")) {
    resetToDefaultFlame();
  } else if (msg.equalsIgnoreCase("OFF")) {
    stealthOff = true;
  } else if (msg.equalsIgnoreCase("ON")) {
    stealthOff = false;
  } else if (msg.startsWith("MODE:")) {
    currentMode = (uint8_t)constrain(msg.substring(5).toInt(), 0, NUM_MODES - 1);
    customColorActive = false;
    stealthOff = false;
    applyModeSetup(currentMode);
  } else if (msg.startsWith("BRI:")) {
    masterBrightness = (uint8_t)constrain(msg.substring(4).toInt(), 0, 255);
  } else if (msg.startsWith("RGB:")) {
    int r = 0, g = 0, b = 0;
    if (sscanf(msg.c_str() + 4, "%d,%d,%d", &r, &g, &b) == 3) {
      customR = (uint8_t)constrain(r, 0, 255);
      customG = (uint8_t)constrain(g, 0, 255);
      customB = (uint8_t)constrain(b, 0, 255);
      customColorActive = true;
      stealthOff = false;
      currentPalette = buildCustomPalette(customR, customG, customB);
      targetPalette = currentPalette;
    }
  }
}

// ==================== SETUP & MAIN LOOP =====================================
void loadSavedTuning() {
  tunePrefs.begin("flins_tune", false);
  if (tunePrefs.getUChar("ver", 0) == 1) {
    tuneFlameHeight = constrain(tunePrefs.getUChar("fh", 85), 10, 100);
    tuneBlueHeight  = constrain(tunePrefs.getUChar("bh", 20), 0, 100);
    tuneBlueBri     = constrain(tunePrefs.getUChar("bb", 185), 20, 255);
    tuneBlueCyan    = constrain(tunePrefs.getUChar("bc", 8), 0, 100);
    tuneVioletBri   = constrain(tunePrefs.getUChar("vb", 130), 20, 255);
    tuneVioletHue   = constrain(tunePrefs.getUChar("vh", 26), 5, 85);
    bootBrightness  = constrain(tunePrefs.getUChar("bri", DEFAULT_BRIGHTNESS), 15, 255);
  } else {
    tuneFlameHeight = 85;
    tuneBlueHeight  = 20;
    tuneBlueBri     = 185;
    tuneBlueCyan    = 8;
    tuneVioletBri   = 130;
    tuneVioletHue   = 26;
    bootBrightness  = DEFAULT_BRIGHTNESS;
  }
}

void saveCurrentTuning() {
  bootBrightness = masterBrightness;
  tunePrefs.putUChar("ver", 1);
  tunePrefs.putUChar("fh",  tuneFlameHeight);
  tunePrefs.putUChar("bh",  tuneBlueHeight);
  tunePrefs.putUChar("bb",  tuneBlueBri);
  tunePrefs.putUChar("bc",  tuneBlueCyan);
  tunePrefs.putUChar("vb",  tuneVioletBri);
  tunePrefs.putUChar("vh",  tuneVioletHue);
  tunePrefs.putUChar("bri", bootBrightness);
}

void resetTuningDefaults() {
  tuneFlameHeight = 85;
  tuneBlueHeight  = 20;
  tuneBlueBri     = 185;
  tuneBlueCyan    = 8;
  tuneVioletBri   = 130;
  tuneVioletHue   = 26;
  bootBrightness  = DEFAULT_BRIGHTNESS;
  masterBrightness = bootBrightness;
  currentMode = 0;
  customColorActive = false;
  stealthOff = false;
  tunePrefs.putUChar("ver", 0);
}

void resetToDefaultFlame() {
  currentMode       = 0;               // Flins' Dark Cobalt Base -> Deep Nocturnal Violet!
  stealthOff        = false;
  masterBrightness  = bootBrightness;  // Uses saved boot default (140 initially)
  speedPct          = 100;
  customColorActive = false;
  applyModeSetup(0);
}

void setup() {
  Serial.begin(115200);
  pinMode(ONBOARD_BTN_PIN, INPUT_PULLUP);
  pinMode(EXTERNAL_BTN_PIN, INPUT_PULLUP);
  pinMode(ONBOARD_RED_LED_PIN, OUTPUT);
  digitalWrite(ONBOARD_RED_LED_PIN, LOW);

  silenceOnboardNeoPixel();
  initSpiDmaStrip();

  // Load any saved Mode 0 color tuning, then ALWAYS boot directly into Mode 0!
  loadSavedTuning();
  resetToDefaultFlame();
  memset(leds, 0, sizeof(leds));
  showLanternDma(true);

  // Start non-blocking Wi-Fi in background so flame ignites immediately!
  bootMs = millis();
  wifiPrefs.begin("studiowifi", false);
  wifiSsid = wifiPrefs.getString("ssid", "");
  wifiPass = wifiPrefs.getString("pass", "");

  setupWebRoutes();

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.setHostname(HOSTNAME_MDNS);
  if (wifiSsid.length() > 0) {
    WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());
    WiFi.setTxPower(WIFI_POWER_13dBm);
  }
}

void loop() {
  uint32_t now = millis();
  random16_add_entropy(esp_random() & 0xFFFF);

  ensureNetServices();
  startConModeApIfNeeded(now);

  if (netServicesStarted) {
    ArduinoOTA.handle();
  }
  if (otaInProgress) {
    delay(2);
    return;
  }
  if (netServicesStarted || apFallbackActive) {
    server.handleClient();
  }

  handleLocalButton();
  handleSerialCommands();
  handleUdpCommands();

  if (wifiSsid.length() > 0 && WiFi.status() != WL_CONNECTED && (now - lastWifiRetryMs >= WIFI_RETRY_INTERVAL_MS)) {
    lastWifiRetryMs = now;
    WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());
    WiFi.setTxPower(WIFI_POWER_13dBm);
  }

  if (WiFi.status() == WL_CONNECTED && (now - lastBeaconMs >= 3000)) {
    sendDiscoveryBeaconNow();
  }

  digitalWrite(ONBOARD_RED_LED_PIN, (now < redBlinkUntil) ? HIGH : LOW);

  uint32_t frameInterval = (25UL * 100UL) / max<uint8_t>(40, speedPct);
  if (frameInterval < 12) frameInterval = 12;
  if (now - lastFrameMs < frameInterval) {
    delay(2);
    return;
  }
  lastFrameMs = now;

  if (stealthOff) {
    showLanternDma(true);
    return;
  }

  // Dynamic Fire2012 cooling & sparking driven by live Flame Height slider (10..100%)
  uint8_t dynCooling  = (uint8_t)map((long)tuneFlameHeight, 10, 100, 72, 6);
  uint8_t dynSparking = (uint8_t)map((long)tuneFlameHeight, 10, 100, 65, 135);

  if (customColorActive) {
    if (customFx == 0) {
      renderFire2012Lantern(dynCooling, dynSparking);
      mapHeatToSpiral();
    } else if (customFx == 1) {
      renderSlowBreath();
    } else {
      renderCustomSolid();
    }
  } else {
    if (currentMode == 7 || currentMode == 12 || currentMode == 20) {
      uint16_t interval = (currentMode == 20) ? 7500 : 4800;
      if (now - lastChromaSwitch >= interval) {
        lastChromaSwitch = now;
        chromaIndex = (chromaIndex + 1) % NUM_THEMES;
        targetPalette = buildThemePalette(chromaIndex);
      }
      nblendPaletteTowardPalette(currentPalette, targetPalette, 16);
    }

    if (currentMode == 0) {
      // Default Mode 0: Flins' Deep Royal Cobalt Blue (bottom) -> Dark Nocturnal Violet (top)
      renderFire2012Lantern(dynCooling, dynSparking);
      mapFlinsCobaltToViolet();
    } else if (currentMode <= 7) {
      renderFire2012Lantern(dynCooling, dynSparking);
      mapHeatToSpiral();
    } else if (currentMode == 8) {
      renderNoiseClouds(42, 20, 14, false);
    } else if (currentMode == 9) {
      renderNoiseClouds(52, 24, 22, true);
    } else if (currentMode == 10) {
      renderThunderstorm();
    } else if (currentMode == 11) {
      renderManaWaves();
    } else if (currentMode == 12) {
      renderAuroraPlasma();
    } else {
      renderSlowBreath();
    }
  }

  showLanternDma(false);
}

// ==================== PALETTES & EFFECTS ====================================
CRGBPalette16 buildThemePalette(uint8_t themeId) {
  switch (themeId) {
    case 0: // Flins' Nod-Krai Deep Cobalt-Violet Soulfire
      return CRGBPalette16(CRGB::Black, CRGB(42, 0, 120),  CRGB(8, 22, 205),  CRGB(28, 78, 255));
    case 1: // Pure Ice-Blue Frostfire
      return CRGBPalette16(CRGB::Black, CRGB(0, 18, 135),  CRGB(0, 105, 255), CRGB(80, 245, 255));
    case 2: // Deep Arcane Violet-Indigo Soulfire
      return CRGBPalette16(CRGB::Black, CRGB(42, 0, 110),  CRGB(78, 0, 205),  CRGB(20, 40, 245));
    case 3: // EmberCore Classic Magma Orange
      return CRGBPalette16(CRGB::Black, CRGB(135, 0, 0),   CRGB(255, 20, 0),  CRGB(255, 95, 0));
    case 4: // Fel / Wraith Emerald Flame
      return CRGBPalette16(CRGB::Black, CRGB(0, 90, 12),   CRGB(15, 215, 30), CRGB(110, 255, 80));
    case 5: // Bloodforge Crimson
      return CRGBPalette16(CRGB::Black, CRGB(110, 0, 10),  CRGB(235, 0, 25),  CRGB(255, 40, 90));
    default: // Golden Tavern Lantern Flame
      return CRGBPalette16(CRGB::Black, CRGB(120, 25, 0),  CRGB(255, 90, 0),  CRGB(255, 185, 30));
  }
}

CRGBPalette16 buildCustomPalette(uint8_t r, uint8_t g, uint8_t b) {
  CRGB deep = CRGB(scale8(r, 95), scale8(g, 95), scale8(b, 95));
  CRGB mid  = CRGB(r, g, b);
  CRGB hot  = CRGB(qadd8(r, 90), qadd8(g, 90), qadd8(b, 90));
  return CRGBPalette16(CRGB::Black, deep, mid, hot);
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
            customColorActive = false;
            currentMode = (currentMode + 1) % NUM_MODES;
            applyModeSetup(currentMode);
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

void renderFire2012Lantern(uint8_t coolingVal, uint8_t sparkingVal) {
  for (uint8_t x = 0; x < NUM_COLS; x++) {
    for (uint8_t y = 0; y < NUM_RINGS; y++) {
      heat[x][y] = qsub8(heat[x][y], random8(0, ((coolingVal * 10) / NUM_RINGS) + 2));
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

    if (random8() < sparkingVal) {
      uint8_t y = random8(0, 3);
      heat[x][y] = qadd8(heat[x][y], random8(170, 255));
    }
  }
}

// Build live-tuned Deep Dark Cobalt Blue & Deep Dark Nocturnal Violet palettes
void buildFlinsPalettes(CRGBPalette16 &cobaltPal, CRGBPalette16 &violetPal) {
  // Bottom Cobalt Blue: ultra-dark sapphire, tiny optional cyan spark at hottest core
  uint8_t cMidG = (uint8_t)((tuneBlueCyan * 45) / 100);
  uint8_t cHotG = (uint8_t)(8 + (tuneBlueCyan * 110) / 100);
  uint8_t cHotR = (uint8_t)((tuneBlueCyan * 20) / 100);
  cobaltPal = CRGBPalette16(
    CRGB::Black,
    CRGB(0, 0, 58),
    CRGB(0, cMidG, 150),
    CRGB(cHotR, cHotG, 215)
  );

  // Upper Dark Violet: ZERO green (never pastel/light!), low red-to-blue ratio for true VIOLET!
  // tuneVioletHue = 26 -> mid=(24, 0, 96), hot=(42, 0, 162) -> deep, dark blue-violet!
  uint8_t vLowB = 42;
  uint8_t vMidB = 104;
  uint8_t vHotB = 165;
  uint8_t vLowR = (uint8_t)(((uint16_t)vLowB * tuneVioletHue) / 100);
  uint8_t vMidR = (uint8_t)(((uint16_t)vMidB * tuneVioletHue) / 100);
  uint8_t vHotR = (uint8_t)(((uint16_t)vHotB * tuneVioletHue) / 100);
  violetPal = CRGBPalette16(
    CRGB::Black,
    CRGB(vLowR, 0, vLowB),
    CRGB(vMidR, 0, vMidB),
    CRGB(vHotR, 0, vHotB)
  );
}

// Smooth flame-height feathering factor (0..255) for normalized height zPct (0..100%)
static inline uint8_t flameCeilingScale(int16_t zPct) {
  if (tuneFlameHeight >= 95) return 255;
  int16_t featherStart = (int16_t)tuneFlameHeight - 8;
  int16_t featherEnd   = (int16_t)tuneFlameHeight + 22;
  if (zPct <= featherStart) return 255;
  if (zPct >= featherEnd)   return 0;
  return (uint8_t)(((featherEnd - zPct) * 255) / max<int16_t>(1, featherEnd - featherStart));
}

// Mode 0 Special: Just the bottom little bit glows deep dark cobalt blue,
// transitioning quickly into much darker, moody, true nocturnal violet across all 16 rings (116 LEDs)!
void mapFlinsCobaltToViolet() {
  CRGBPalette16 cobaltFlamePal;
  CRGBPalette16 darkVioletPal;
  buildFlinsPalettes(cobaltFlamePal, darkVioletPal);

  memset(leds, 0, sizeof(leds));
  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];

    // Normalized height 0..100 across all 16 wraps (r=0 -> 0%, r=15 -> 100%)
    int16_t zPct = (r * 100) / (NUM_RINGS - 1);
    uint8_t ceilScale = flameCeilingScale(zPct);
    // Gentle vertical luminance taper when flame height is moderate; fuller crown at 90-100%
    uint8_t maxDrop = (tuneFlameHeight >= 90) ? 30 : 65;
    uint8_t topTaper = (uint8_t)(255 - ((uint16_t)zPct * maxDrop) / 100);

    // Smooth transition centered at tuneBlueHeight (span = 22% height)
    int16_t startZ = (int16_t)tuneBlueHeight - 11;
    int16_t endZ   = (int16_t)tuneBlueHeight + 11;
    int16_t baseViolet;
    if (tuneBlueHeight == 0) {
      baseViolet = 255;
    } else if (zPct <= startZ) {
      baseViolet = 0;
    } else if (zPct >= endZ) {
      baseViolet = 255;
    } else {
      baseViolet = ((zPct - startZ) * 255) / max<int16_t>(1, endZ - startZ);
    }

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t col = i % NUM_COLS;
      uint8_t h = scale8(heat[col][r], ceilScale);

      // Gentle upper sustain ONLY when Flame Height >= 75% so full-height flames stay lively at the crown
      uint8_t flameIdx = scale8(h, 232);
      if (tuneFlameHeight >= 75 && zPct >= 45 && ceilScale > 0) {
        uint8_t reach = (uint8_t)((tuneFlameHeight - 75) * 4); // 0..100
        uint8_t boost = (uint8_t)(((uint32_t)(zPct - 45) * reach * 26UL) / 5500UL);
        flameIdx = qadd8(flameIdx, scale8(boost, ceilScale));
      }
      if (flameIdx > 240) flameIdx = 240;

      // Gentle flame-tongue ripple ONLY right around the transition band
      int16_t vMix = baseViolet;
      if (baseViolet > 10 && baseViolet < 245) {
        vMix += (140 - (int16_t)h) / 5;
      }
      if (vMix < 0) vMix = 0;
      if (vMix > 255) vMix = 255;

      uint8_t bScale = scale8(tuneBlueBri, topTaper);
      uint8_t vScale = scale8(tuneVioletBri, topTaper);
      CRGB cBlue   = ColorFromPalette(cobaltFlamePal, flameIdx, bScale, LINEARBLEND);
      CRGB cViolet = ColorFromPalette(darkVioletPal,  flameIdx, vScale, LINEARBLEND);
      leds[cursor + i] = blend(cBlue, cViolet, (uint8_t)vMix);
    }
    cursor += cnt;
  }
}

void mapHeatToSpiral() {
  memset(leds, 0, sizeof(leds));
  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];
    int16_t zPct = (r * 100) / (NUM_RINGS - 1);
    uint8_t ceilScale = flameCeilingScale(zPct);
    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t col = i % NUM_COLS;
      uint8_t h = scale8(heat[col][r], ceilScale);
      uint8_t colorIndex = scale8(h, 240);
      leds[cursor + i] = ColorFromPalette(currentPalette, colorIndex);
    }
    cursor += cnt;
  }
}

void renderNoiseClouds(uint8_t radiusScale, uint8_t yScale, uint8_t speedDiv, bool contrastBoost) {
  memset(leds, 0, sizeof(leds));
  uint32_t ms = (millis() * speedPct) / 100UL;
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
  memset(leds, 0, sizeof(leds));
  uint32_t now = millis();

  if (now >= nextBoltTime) {
    boltEnergy   = 255;
    boltRing     = random8(0, NUM_RINGS);
    nextBoltTime = now + ((random8() < 85) ? random16(110, 260) : random16(1200, 3200));
  } else {
    boltEnergy = scale8(boltEnergy, 185);
  }

  uint32_t ms = (now * speedPct) / 100UL;
  uint16_t driftY = ms / 15;
  uint8_t  spin   = ms / 32;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt      = RING_COUNTS[r];
    uint8_t ringDist = (r > boltRing) ? (r - boltRing) : (boltRing - r);

    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS) + spin;
      uint8_t n     = inoise8(scale8(cos8(theta), 45), r * 20 - driftY, scale8(sin8(theta), 45));
      CRGB c        = ColorFromPalette(currentPalette, scale8(n, 210), 215, LINEARBLEND);

      if (boltEnergy > 15 && ringDist <= 2) {
        uint8_t atten = (ringDist == 0) ? boltEnergy : (boltEnergy >> ringDist);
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
  memset(leds, 0, sizeof(leds));
  uint32_t ms = (millis() * speedPct) / 100UL;
  uint8_t phase1 = ms / 14;
  uint8_t phase2 = ms / 21;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];
    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS);
      uint8_t w1    = sin8((r * 18) - phase1 + (theta >> 1));
      uint8_t w2    = sin8(theta + phase2 - (r * 12));
      uint8_t idx   = (w1 >> 1) + (w2 >> 1);
      uint8_t bri   = 95 + scale8(w1, 160);
      leds[cursor + i] = ColorFromPalette(currentPalette, idx, bri, LINEARBLEND);
    }
    cursor += cnt;
  }
}

void renderAuroraPlasma() {
  memset(leds, 0, sizeof(leds));
  uint32_t ms = (millis() * speedPct) / 100UL;
  uint8_t t1 = ms / 18;
  uint8_t t2 = ms / 27;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];
    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS);
      uint8_t p1    = sin8(theta + t1);
      uint8_t p2    = sin8(r * 16 - t2);
      uint8_t p3    = sin8(theta + (r * 10) + (t1 >> 1));
      uint8_t wave  = ((uint16_t)p1 + p2 + p3) / 3;
      uint8_t palIdx = 45 + scale8(wave, 190);
      uint8_t bri    = 115 + scale8(p2, 140);
      leds[cursor + i] = ColorFromPalette(currentPalette, palIdx, bri, LINEARBLEND);
    }
    cursor += cnt;
  }
}

void renderSlowBreath() {
  CRGBPalette16 cobaltBreathPal;
  CRGBPalette16 darkVioletBreathPal;
  bool splitFlins = (!customColorActive && currentMode == 13);
  if (splitFlins) {
    buildFlinsPalettes(cobaltBreathPal, darkVioletBreathPal);
  }

  memset(leds, 0, sizeof(leds));
  uint32_t sms    = (millis() * speedPct) / 100UL;
  uint16_t angle  = (uint16_t)(((sms % 7500UL) * 65536ULL) / 7500ULL);
  uint16_t s16    = (uint16_t)((int32_t)sin16(angle) + 32768L);
  uint8_t  breath = s16 >> 8;

  uint8_t  intensity  = 28 + scale8(breath, 227);
  uint8_t  basePalIdx = 72 + scale8(breath, 133);
  uint16_t drift      = sms / 26;

  uint16_t cursor = 0;
  for (uint8_t r = 0; r < NUM_RINGS; r++) {
    uint8_t cnt = RING_COUNTS[r];
    int16_t zPct = (r * 100) / (NUM_RINGS - 1);
    uint8_t topTaper = (uint8_t)(255 - ((uint16_t)zPct * 77) / 100);
    int16_t startZ = (int16_t)tuneBlueHeight - 11;
    int16_t endZ   = (int16_t)tuneBlueHeight + 11;
    uint8_t vMix = (tuneBlueHeight == 0 || zPct >= endZ) ? 255 :
                   (zPct <= startZ ? 0 : (uint8_t)(((zPct - startZ) * 255) / max<int16_t>(1, endZ - startZ)));
    uint8_t bBri = scale8(scale8(intensity, tuneBlueBri), topTaper);
    uint8_t vBri = scale8(scale8(intensity, tuneVioletBri), topTaper);
    for (uint8_t i = 0; i < cnt; i++) {
      uint8_t theta = (uint8_t)(((uint16_t)i * 256) / NUM_COLS);
      uint8_t n     = inoise8(scale8(cos8(theta), 40), r * 16 - drift, scale8(sin8(theta), 40));
      int16_t palIdx = (int16_t)basePalIdx + (((int16_t)n - 128) >> 3);
      if (palIdx < 52)  palIdx = 52;
      if (palIdx > 235) palIdx = 235;
      if (splitFlins) {
        CRGB cBlue   = ColorFromPalette(cobaltBreathPal,     (uint8_t)palIdx, bBri, LINEARBLEND);
        CRGB cViolet = ColorFromPalette(darkVioletBreathPal, (uint8_t)palIdx, vBri, LINEARBLEND);
        leds[cursor + i] = blend(cBlue, cViolet, vMix);
      } else {
        leds[cursor + i] = ColorFromPalette(currentPalette, (uint8_t)palIdx, intensity, LINEARBLEND);
      }
    }
    cursor += cnt;
  }
}

void renderCustomSolid() {
  for (int i = 0; i < TOTAL_LANTERN_LEDS; ++i) {
    leds[i] = CRGB(customR, customG, customB);
  }
}
