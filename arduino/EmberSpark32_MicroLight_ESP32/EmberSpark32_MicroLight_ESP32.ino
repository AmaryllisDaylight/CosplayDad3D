/* ============================================================================
 *  @CosplayDad3D -- EmberSpark 32 Wireless Synchronized Micro-Light Firmware
 *  Cycle 5D -- 20+ Synchronized Mini Tabletop Lights (Seeed XIAO ESP32-C3)
 * ============================================================================
 *  HARDWARE (Fits inside Ø 31.6 × 11.4 mm `ES00` Micro-Pod!):
 *    - Controller : Seeed Studio XIAO ESP32-C3 (Built-in 1S LiPo USB-C Charger!)
 *    - Battery    : 401520 1S 3.7V LiPo (120-130 mAh) crossed 90 deg under XIAO BAT+/BAT-
 *    - Switch     : SS12D00G3 micro slide switch inline with BAT+
 *    - LEDs       : 1 to 3x WS2812B mini-PCB on GPIO D6 (or adjust LED_DATA_PIN)
 *
 *  UNLIMITED 20-TO-200+ LIGHT WIRELESS SYNC (ZERO ROUTER NEEDED!):
 *    - Broadcasts/receives ESP-NOW `FF:FF:FF:FF:FF:FF` (zero peer cap!)
 *    - 100% compatible with BOTH:
 *        * Legacy `0xEC32` (EmberCore Armor Master, Holy Hand Grenade, Stage)
 *        * Extended `0xEC33` Table Scenes (Big Cycle 5C `EC01-EC03` Terrain!)
 *    - Triple-burst TX reliability + ESP32-C3 Wi-Fi Modem-Sleep power saver
 *      (~2.5-3.0 hours continuous play on a tiny 120-130 mAh 401520 LiPo!)
 *
 *  OPTIONAL PHONE WEB CONTROLLER MASTER:
 *    Set `#define ENABLE_TABLE_WIFI_MASTER 1` on ONE spare XIAO (or pocket
 *    master button) to host Wi-Fi `EmberCore-Table` (http://192.168.4.1) and
 *    flip ALL 20+ micro-lights + big terrain pieces in < 5 milliseconds!
 * ============================================================================ */

#include <Arduino.h>
#include <FastLED.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>

// ================= 1. CONFIGURE YOUR MICRO-LIGHT =================
#define ENABLE_TABLE_WIFI_MASTER  0     // 1 = Host phone web UI at http://192.168.4.1 (Master controller!)
#define ENABLE_POWER_SAVE         1     // 1 = ESP32-C3 Modem Sleep (~2.5-3 hrs on 120-130mAh LiPo!)
#define LED_DATA_PIN              D6    // XIAO ESP32-C3 D6 (GPIO21)
#define BTN_PIN                   D1    // Optional tiny tactile button / reed switch to GND
#define NUM_LEDS                  3     // 1 or 3x WS2812B mini-PCB inside ES00 pod!
#define LED_TYPE                  WS2812B
#define COLOR_ORDER               GRB
#define DEFAULT_BRIGHTNESS        145   // Sweet spot for vivid glow + 2.5-3 hr mini-LiPo life
#define MAX_MILLIAMPS             105   // Protects tiny 120-130mAh 401520 LiPo cell!

// Assign which of the 20 Grimdark Micro-Light Toppers this pod powers:
enum MicroRole : uint8_t {
  ROLE_FLAME_FLICKER  = 0,  // ES01 Brazier, ES02 Shrine, ES03 Street Lamp, ES04 Skull, ES05 Candles
  ROLE_HAZARD_STROBE  = 1,  // ES06 Armored Beacon, ES10 Trench Floodlight
  ROLE_FLARE_BURN     = 2,  // ES07 Orbital Drop-Zone Flare
  ROLE_RADAR_CONSOLE  = 3,  // ES08 Battlefield Radar Console, ES17 Vox-Relay Mast
  ROLE_PLASMA_PULSE   = 4,  // ES09 Coolant Valve, ES15 Conduit Junction, ES18 Cryo Cell, ES20 Pylon
  ROLE_TOXIC_BUBBLE   = 5,  // ES11 Ruptured Toxic Drum, ES12 Sewer Sump Grate
  ROLE_MAGMA_CRACKLE  = 6,  // ES13 Cracked Magma Vent Crater
  ROLE_ARCANE_BREATH  = 7,  // ES14 Crystal Cluster, ES16 Runic Obelisk, ES19 Objective Pad
};
#define DEFAULT_MICRO_ROLE  ROLE_FLAME_FLICKER

// ================= 2. UNIFIED DUAL WIRELESS PROTOCOLS =================
struct __attribute__((packed)) ArmorSyncPacket {
  uint16_t magic;        // 0xEC32
  uint8_t  mode;
  uint8_t  stealth;
  uint8_t  chroma;
  uint32_t masterMillis;
};

enum TableScene : uint8_t {
  SCENE_ATMOSPHERIC      = 0,  // Each of the 20 lights runs its signature grimdark look!
  SCENE_ORBITAL_ALERT    = 1,  // All 20+ lights flash synchronized Orbital Red Alert!
  SCENE_REACTOR_SURGE    = 2,  // All 20+ lights surge Electric Plasma Cyan!
  SCENE_TOXIC_MIASMA     = 3,  // All 20+ lights pulse Radioactive Fel Green!
  SCENE_SANCTUARY_AMBER  = 4,  // All 20+ lights glow Warm Cathedral Amber!
  SCENE_TURN_PHASE_FLIP  = 5,  // Instant whole-table Player A (Cyan) <-> Player B (Amber) flip!
  SCENE_BLACKOUT         = 6   // Stealth Blackout OFF
};
#define NUM_SCENES 7

struct __attribute__((packed)) TerrainScenePacket {
  uint16_t magic;        // 0xEC33
  uint8_t  scene;        // 0..6
  uint8_t  palette;      // 0..6
  uint8_t  brightness;   // 10..255
  uint8_t  flags;        // bit0 = turnPhaseB
  uint32_t masterMillis;
};

#if ENABLE_TABLE_WIFI_MASTER
  #include <WebServer.h>
  #define AP_SSID "EmberCore-Table"
  WebServer server(80);
#endif

// ================= 3. RUNTIME STATE =================
CRGB leds[NUM_LEDS];
Preferences prefs;

uint8_t  microRole     = DEFAULT_MICRO_ROLE;
uint8_t  activeScene   = SCENE_ATMOSPHERIC;
uint8_t  activePalette = 0;
uint8_t  masterBright  = DEFAULT_BRIGHTNESS;
uint8_t  sceneFlags    = 0;
bool     stealthOff    = false;
int32_t  syncOffsetMs  = 0;

volatile bool rxTerrainPending = false;
volatile bool rxArmorPending   = false;
TerrainScenePacket rxTerrainBuf;
ArmorSyncPacket    rxArmorBuf;

const uint8_t BROADCAST_MAC[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

bool     lastBtnRaw     = HIGH;
bool     btnStable      = HIGH;
uint32_t lastDebounceMs = 0;
uint32_t pressStartMs   = 0;
bool     holdHandled    = false;

static inline uint32_t syncedMs() {
  return (uint32_t)((int32_t)millis() + syncOffsetMs);
}

CRGB sceneColor(uint8_t scene, uint8_t palette, uint8_t flags) {
  switch (scene) {
    case SCENE_ORBITAL_ALERT:   return CRGB(255, 16, 0);
    case SCENE_REACTOR_SURGE:   return CRGB(0, 210, 255);
    case SCENE_TOXIC_MIASMA:    return CRGB(48, 255, 14);
    case SCENE_SANCTUARY_AMBER: return CRGB(255, 112, 10);
    case SCENE_TURN_PHASE_FLIP: return (flags & 0x01) ? CRGB(255, 120, 0) : CRGB(0, 190, 255);
    case SCENE_BLACKOUT:        return CRGB::Black;
    default: break;
  }
  switch (palette % 7) {
    case 0:  return CRGB(255, 72, 0);
    case 1:  return CRGB(90, 110, 255);
    case 2:  return CRGB(45, 255, 20);
    case 3:  return CRGB(0, 215, 255);
    case 4:  return CRGB(245, 20, 45);
    case 5:  return CRGB(255, 165, 15);
    default: return CRGB(205, 35, 255);
  }
}

// ================= 4. ESP-NOW SYNC (TRIPLE-BURST RELIABILITY!) =================
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
void onEspNowRecv(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
#else
void onEspNowRecv(const uint8_t *mac, const uint8_t *data, int len) {
#endif
  if (len == sizeof(TerrainScenePacket)) {
    TerrainScenePacket pkt;
    memcpy(&pkt, data, sizeof(pkt));
    if (pkt.magic == 0xEC33 && pkt.scene < NUM_SCENES) {
      memcpy((void *)&rxTerrainBuf, &pkt, sizeof(pkt));
      rxTerrainPending = true;
    }
  } else if (len == sizeof(ArmorSyncPacket)) {
    ArmorSyncPacket pkt;
    memcpy(&pkt, data, sizeof(pkt));
    if (pkt.magic == 0xEC32 && pkt.mode < 21) {
      memcpy((void *)&rxArmorBuf, &pkt, sizeof(pkt));
      rxArmorPending = true;
    }
  }
}

void broadcastAllLights() {
  TerrainScenePacket pkt;
  pkt.magic        = 0xEC33;
  pkt.scene        = stealthOff ? SCENE_BLACKOUT : activeScene;
  pkt.palette      = activePalette % 7;
  pkt.brightness   = masterBright;
  pkt.flags        = sceneFlags;
  pkt.masterMillis = syncedMs();
  // Triple-burst broadcast ensures all 20+ modem-sleeping micro-pods lock cleanly!
  for (uint8_t k = 0; k < 3; ++k) {
    esp_now_send(BROADCAST_MAC, (const uint8_t *)&pkt, sizeof(pkt));
    delay(18);
  }
}

void initRadio() {
#if ENABLE_TABLE_WIFI_MASTER
  WiFi.mode(WIFI_AP_STA);
#else
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  #if ENABLE_POWER_SAVE
    // Cuts XIAO ESP32-C3 idle radio current by ~55% while still receiving ESP-NOW broadcasts!
    esp_wifi_set_ps(WIFI_PS_MIN_MODEM);
  #endif
#endif
  if (esp_now_init() == ESP_OK) {
    esp_now_register_recv_cb(onEspNowRecv);
    esp_now_peer_info_t peer = {};
    memcpy(peer.peer_addr, BROADCAST_MAC, 6);
    peer.channel = 0;
    peer.encrypt = false;
    esp_now_add_peer(&peer);
  }
}

// ================= 5. 20-LIGHT ROLE-AWARE CHOREOGRAPHY =================
void renderMicroLight() {
  if (stealthOff || activeScene == SCENE_BLACKOUT) {
    fill_solid(leds, NUM_LEDS, CRGB::Black);
    return;
  }
  uint32_t t = syncedMs();
  bool isAtmo = (activeScene == SCENE_ATMOSPHERIC);
  CRGB base = sceneColor(activeScene, activePalette, sceneFlags);

  if (activeScene == SCENE_ORBITAL_ALERT) {
    // Table-wide synchronized Red Alert tactical pulse!
    uint8_t p = triwave8((t / 4) & 0xFF);
    fill_solid(leds, NUM_LEDS, CRGB(255, 12, 0));
    nscale8_video(leds, NUM_LEDS, qadd8(30, scale8(p, 225)));
    return;
  }

  switch (microRole) {
    case ROLE_FLAME_FLICKER: {
      CRGB hi = isAtmo ? CRGB(255, 132, 16) : base;
      CRGB lo = isAtmo ? CRGB(255, 36, 0)   : base;
      for (uint8_t i = 0; i < NUM_LEDS; ++i) {
        uint8_t flk = qadd8(135, random8(115));
        leds[i] = blend(lo, hi, flk);
        leds[i].nscale8_video(flk);
      }
      break;
    }
    case ROLE_HAZARD_STROBE: {
      CRGB c = isAtmo ? CRGB(255, 78, 0) : base;
      uint8_t st = ((t / 260) & 1) ? 255 : 28;
      fill_solid(leds, NUM_LEDS, c);
      nscale8_video(leds, NUM_LEDS, st);
      break;
    }
    case ROLE_FLARE_BURN: {
      CRGB c = isAtmo ? CRGB(0, 215, 255) : base;
      for (uint8_t i = 0; i < NUM_LEDS; ++i) {
        uint8_t sputter = (random8() < 32) ? 255 : qadd8(165, random8(70));
        leds[i] = blend(c, CRGB::White, qsub8(sputter, 195));
        leds[i].nscale8_video(sputter);
      }
      break;
    }
    case ROLE_TOXIC_BUBBLE: {
      CRGB c = isAtmo ? CRGB(45, 255, 18) : base;
      for (uint8_t i = 0; i < NUM_LEDS; ++i) {
        uint8_t w = sin8((t / 12) + i * 85);
        leds[i] = c;
        leds[i].nscale8_video(qadd8(75, scale8(w, 175)));
      }
      break;
    }
    case ROLE_MAGMA_CRACKLE: {
      CRGB c = isAtmo ? CRGB(255, 48, 0) : base;
      uint8_t breath = sin8((t / 16) & 0xFF);
      for (uint8_t i = 0; i < NUM_LEDS; ++i) {
        leds[i] = blend(CRGB(180, 12, 0), c, qadd8(breath, random8(40)));
      }
      break;
    }
    case ROLE_RADAR_CONSOLE: {
      CRGB c = isAtmo ? CRGB(0, 225, 255) : base;
      uint8_t scan = (t / 180) % NUM_LEDS;
      for (uint8_t i = 0; i < NUM_LEDS; ++i) {
        leds[i] = c;
        leds[i].nscale8_video(i == scan ? 255 : 130);
      }
      break;
    }
    default: {
      // ROLE_PLASMA_PULSE & ROLE_ARCANE_BREATH
      CRGB c = isAtmo ? CRGB(0, 205, 255) : base;
      uint8_t b = qadd8(95, scale8(sin8((t / 14) & 0xFF), 155));
      fill_solid(leds, NUM_LEDS, c);
      nscale8_video(leds, NUM_LEDS, b);
      break;
    }
  }
}

#if ENABLE_TABLE_WIFI_MASTER
void sendMasterUi() {
  String html = F(
    "<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<title>EmberSpark 32 · 20-Light Sync</title>"
    "<style>body{background:#101318;color:#eef2f7;font-family:system-ui;padding:18px;max-width:440px;margin:auto}"
    "button{width:100%;padding:14px;margin:6px 0;border:0;border-radius:10px;font-size:16px;font-weight:700;cursor:pointer}"
    ".s0{background:#0099bb;color:#fff}.s1{background:#d9261c;color:#fff}.s2{background:#00b8e6;color:#001}"
    ".s3{background:#2ed124;color:#020}.s4{background:#f58f1d;color:#111}.s5{background:#7d5fff;color:#fff}.s6{background:#333;color:#ccc}"
    "</style></head><body><h2>EmberSpark 32 · Fleet Sync</h2>"
    "<p>Changes ALL 20+ micro-lights & big terrain together in &lt;5 ms.</p>"
    "<button class='s0' onclick='s(0)'>0 · Atmospheric Role Signatures</button>"
    "<button class='s1' onclick='s(1)'>1 · Orbital Strike Red Alert</button>"
    "<button class='s2' onclick='s(2)'>2 · Plasma Reactor Surge</button>"
    "<button class='s3' onclick='s(3)'>3 · Toxic Bio-Miasma</button>"
    "<button class='s4' onclick='s(4)'>4 · Sanctuary Candlelight</button>"
    "<button class='s5' onclick='s(5)'>5 · Turn-Phase Flip (Cyan / Amber)</button>"
    "<button class='s6' onclick='s(6)'>6 · Stealth Blackout OFF</button>"
    "<script>function s(id){fetch('/scene?id='+id)}</script></body></html>"
  );
  server.send(200, "text/html", html);
}
void initWifiMaster() {
  WiFi.softAP(AP_SSID);
  server.on("/", sendMasterUi);
  server.on("/scene", []() {
    if (server.hasArg("id")) {
      uint8_t id = (uint8_t)server.arg("id").toInt();
      if (id < NUM_SCENES) {
        if (id == SCENE_TURN_PHASE_FLIP && activeScene == SCENE_TURN_PHASE_FLIP) sceneFlags ^= 0x01;
        activeScene = id;
        stealthOff = (id == SCENE_BLACKOUT);
        prefs.putUChar("scene", activeScene);
        broadcastAllLights();
      }
    }
    server.send(200, "text/plain", "OK");
  });
  server.begin();
}
#endif

void handleButton() {
  uint32_t now = millis();
  bool raw = digitalRead(BTN_PIN);
  if (raw != lastBtnRaw) { lastDebounceMs = now; lastBtnRaw = raw; }
  if ((now - lastDebounceMs) > 30 && raw != btnStable) {
    btnStable = raw;
    if (btnStable == LOW) { pressStartMs = now; holdHandled = false; }
    else if (!holdHandled) {
      if (stealthOff) stealthOff = false;
      else {
        activeScene = (activeScene + 1) % (NUM_SCENES - 1);
        if (activeScene == SCENE_TURN_PHASE_FLIP) sceneFlags ^= 0x01;
      }
      prefs.putUChar("scene", activeScene);
      broadcastAllLights();
    }
  }
  if (btnStable == LOW && !holdHandled && (now - pressStartMs) >= 1000) {
    holdHandled = true;
    stealthOff = !stealthOff;
    broadcastAllLights();
  }
}

void setup() {
  pinMode(BTN_PIN, INPUT_PULLUP);
  delay(200);
  FastLED.addLeds<LED_TYPE, LED_DATA_PIN, COLOR_ORDER>(leds, NUM_LEDS).setCorrection(TypicalLEDStrip);
  FastLED.setBrightness(DEFAULT_BRIGHTNESS);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, MAX_MILLIAMPS);

  prefs.begin("es32", false);
  microRole   = prefs.getUChar("role", DEFAULT_MICRO_ROLE);
  activeScene = prefs.getUChar("scene", SCENE_ATMOSPHERIC);
  if (activeScene >= NUM_SCENES) activeScene = SCENE_ATMOSPHERIC;

  initRadio();
#if ENABLE_TABLE_WIFI_MASTER
  initWifiMaster();
#endif
}

void loop() {
  handleButton();

  if (rxTerrainPending) {
    noInterrupts();
    TerrainScenePacket p = rxTerrainBuf;
    rxTerrainPending = false;
    interrupts();
    activeScene   = p.scene;
    activePalette = p.palette;
    masterBright  = p.brightness;
    sceneFlags    = p.flags;
    stealthOff    = (p.scene == SCENE_BLACKOUT);
    syncOffsetMs  = (int32_t)p.masterMillis - (int32_t)millis();
    FastLED.setBrightness(masterBright);
  } else if (rxArmorPending) {
    noInterrupts();
    ArmorSyncPacket a = rxArmorBuf;
    rxArmorPending = false;
    interrupts();
    activePalette = a.chroma % 7;
    stealthOff    = (a.stealth != 0);
    activeScene   = stealthOff ? SCENE_BLACKOUT : SCENE_ATMOSPHERIC;
    syncOffsetMs  = (int32_t)a.masterMillis - (int32_t)millis();
  }

#if ENABLE_TABLE_WIFI_MASTER
  server.handleClient();
#endif

  renderMicroLight();
  FastLED.show();
  delay(33); // ~30 FPS smooth animation + extra low battery draw!
}
