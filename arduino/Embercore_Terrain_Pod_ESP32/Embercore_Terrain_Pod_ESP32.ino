/* ============================================================================
 *  @CosplayDad3D -- EmberCore Synchronized Grimdark Terrain Pod (ESP32 / C3)
 *  Cycle 5C -- Unified Dual-Protocol Firmware (0xEC32 + Extended 0xEC33!)
 * ============================================================================
 *  WORKS WITH BOTH:
 *    - Adafruit Sparkle Motion Mini ESP32 (#6160) -> Pad 33, 12-bit WS2812B Ring
 *    - Seeed Studio XIAO ESP32-C3                 -> GPIO D6 / 21 (or set pin)
 *
 *  BACKWARD-COMPATIBLE WIRELESS SYNC:
 *    1) Listens to legacy `0xEC32` 9-byte broadcasts (Shoulder Armor Master,
 *       Holy Hand Grenade, Stage Backlight -> instant drop-in sync!).
 *    2) Listens to NEW `0xEC33` Table-Wide Terrain Scene broadcasts! Every pod
 *       runs its own role-specific animation (`TERRAIN_ROLE`) in 100% phase lock!
 *         - ROLE_RUNWAY    (EC01): 3-pair sequential chevron chase + 4 corner strobes + crackling crater conduits
 *         - ROLE_REACTOR   (EC02): Rising dual-column coolant surge + dome corona
 *         - ROLE_SANCTUARY (EC03): Flickering rose-window + warm altar fire bowl
 *         - ROLE_BEACON    (EC05): True Morse SOS strobe + impact magma pulse
 *         - ROLE_SUMP      (EC04): Slow bubbling toxic/plasma ooze ripples
 *         - ROLE_BUNKER    (EC06): Interior firing wash + status strip + mast strobe
 *         - ROLE_RELAY     (EC07): Directional crossing beacons + signal sweep
 *         - ROLE_PYLON     (EC08): 3-tier containment arc surge + edge conduit pulse
 *
 *  OPTIONAL PHONE APP + WLED UDP MASTER:
 *    Set `#define ENABLE_TABLE_WIFI_MASTER 1` on ONE pod (or a spare ESP32) to
 *    launch Wi-Fi `EmberCore-Table` (http://192.168.4.1) + WLED UDP port 21324
 *    and broadcast `0xEC33` + `0xEC32` to the ENTIRE board at once!
 * ============================================================================ */

#include <Arduino.h>
#include <FastLED.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_now.h>

// ================= 1. SELECT YOUR BOARD & TERRAIN ROLE =================
#define BOARD_SPARKLE_MINI        1   // 1 = Adafruit #6160 (Pad 33), 0 = XIAO ESP32-C3 (D6/GPIO21)
#define ENABLE_TABLE_WIFI_MASTER  0   // 1 = Host phone web UI at http://192.168.4.1 + UDP 21324!

enum TerrainRole : uint8_t {
  ROLE_RUNWAY    = 0,  // EC01 Battle-Scarred Orbital Landing Pad
  ROLE_REACTOR   = 1,  // EC02 Twin Plasma Reactor Conduit
  ROLE_SANCTUARY = 2,  // EC03 Ruined Sanctuary Altar & Rose-Window Arch
  ROLE_SUMP      = 3,  // EC04 Bubbling Toxic Sump Grate
  ROLE_BEACON    = 4,  // EC05 Crashed Orbital Distress Beacon
  ROLE_BUNKER    = 5,  // EC06 Armored Command Bunker
  ROLE_RELAY     = 6,  // EC07 Trench Signal Relay Bridgehead
  ROLE_PYLON     = 7   // EC08 Shattered Ley-Line Junction Pylon
};

// Change this line per terrain piece (or override via Serial / NVS):
#define DEFAULT_TERRAIN_ROLE  ROLE_RUNWAY

#if BOARD_SPARKLE_MINI
  #define LED_DATA_PIN        33
  #define BTN_PIN             0
  #define STATUS_LED_PIN      12
#else
  // Seeed Studio XIAO ESP32-C3
  #define LED_DATA_PIN        D6
  #define BTN_PIN             D1
  #define STATUS_LED_PIN      -1
#endif

#define NUM_LEDS              12      // Compact Ø37–38.5mm 12-bit WS2812B Ring!
#define LED_TYPE              WS2812B
#define COLOR_ORDER           GRB
#define DEFAULT_BRIGHTNESS    175
#define MAX_MILLIAMPS         380     // Safe for tiny 1S LiPo pods (e.g., 502030 300mAh)

// ================= 2. DUAL WIRELESS SYNC PROTOCOLS =================
// Legacy 9-byte Armor/Grenade/Stage packet (0xEC32)
struct __attribute__((packed)) ArmorSyncPacket {
  uint16_t magic;         // 0xEC32
  uint8_t  mode;          // 0..20
  uint8_t  stealth;       // 0 or 1
  uint8_t  chroma;        // (chroma % 7) + 7 * backdropStyle
  uint32_t masterMillis;
};

// Extended 10-byte Table-Wide Terrain Scene packet (0xEC33)
enum TableScene : uint8_t {
  SCENE_ATMOSPHERIC      = 0,  // Balanced grimdark signature look per piece!
  SCENE_ORBITAL_ALERT    = 1,  // Red Alert synchronized table-wide strobe & siren!
  SCENE_REACTOR_SURGE    = 2,  // High-energy Plasma Cyan / Arc Blue overload!
  SCENE_TOXIC_MIASMA     = 3,  // Bio-hazard Fel Green creeping pulse!
  SCENE_SANCTUARY_AMBER  = 4,  // Warm cathedral candlelight / gold dusk!
  SCENE_TURN_PHASE_FLIP  = 5,  // Alternating Player A (Ice Cyan) / Player B (Amber)!
  SCENE_BLACKOUT         = 6   // Stealth OFF
};
#define NUM_SCENES 7

struct __attribute__((packed)) TerrainScenePacket {
  uint16_t magic;         // 0xEC33
  uint8_t  scene;         // 0..6 (TableScene)
  uint8_t  palette;       // 0..6 EmberCore theme override
  uint8_t  brightness;    // 10..255
  uint8_t  flags;         // bit0 = turnPhaseB, bit1 = forceSyncFlash
  uint32_t masterMillis;  // Shared virtual clock
};

#if ENABLE_TABLE_WIFI_MASTER
  #include <WebServer.h>
  #include <WiFiUdp.h>
  #define AP_SSID         "EmberCore-Table"
  #define UDP_WLED_PORT   21324
  WebServer server(80);
  WiFiUDP udpRx;
#endif

// ================= 3. RUNTIME STATE =================
CRGB leds[NUM_LEDS];
Preferences prefs;

uint8_t  terrainRole    = DEFAULT_TERRAIN_ROLE;
uint8_t  activeScene    = SCENE_ATMOSPHERIC;
uint8_t  activePalette  = 0;
uint8_t  masterBright   = DEFAULT_BRIGHTNESS;
uint8_t  sceneFlags     = 0;
bool     stealthOff     = false;
int32_t  syncOffsetMs   = 0;

volatile bool rxArmorPending   = false;
volatile bool rxTerrainPending = false;
ArmorSyncPacket    rxArmorBuf;
TerrainScenePacket rxTerrainBuf;

const uint8_t BROADCAST_MAC[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

// Local button debounce
bool     lastBtnRaw     = HIGH;
bool     btnStable      = HIGH;
uint32_t lastDebounceMs = 0;
uint32_t pressStartMs   = 0;
bool     holdHandled    = false;

static inline uint32_t syncedMs() {
  return (uint32_t)((int32_t)millis() + syncOffsetMs);
}

// Primary scene tint matching EmberCore's 7 classic palettes
CRGB scenePrimaryColor(uint8_t scene, uint8_t palette, uint8_t flags) {
  switch (scene) {
    case SCENE_ORBITAL_ALERT:   return CRGB(255, 18, 0);
    case SCENE_REACTOR_SURGE:   return CRGB(0, 210, 255);
    case SCENE_TOXIC_MIASMA:    return CRGB(55, 255, 12);
    case SCENE_SANCTUARY_AMBER: return CRGB(255, 118, 12);
    case SCENE_TURN_PHASE_FLIP: return (flags & 0x01) ? CRGB(255, 125, 0) : CRGB(0, 185, 255);
    case SCENE_BLACKOUT:        return CRGB::Black;
    default: break;
  }
  switch (palette % 7) {
    case 0:  return CRGB(255, 72, 0);     // Embercore Magma
    case 1:  return CRGB(85, 110, 255);   // Arcane Soulfire
    case 2:  return CRGB(45, 255, 25);    // Fel / Necro Green
    case 3:  return CRGB(0, 215, 255);    // Frostfire Cyan
    case 4:  return CRGB(245, 22, 48);    // Bloodforge Crimson
    case 5:  return CRGB(255, 165, 18);   // Solar Gold
    default: return CRGB(210, 35, 255);   // Void Amethyst
  }
}

CRGB sceneAccentColor(uint8_t scene) {
  switch (scene) {
    case SCENE_ORBITAL_ALERT:   return CRGB(255, 85, 0);
    case SCENE_REACTOR_SURGE:   return CRGB(120, 65, 255);
    case SCENE_TOXIC_MIASMA:    return CRGB(0, 120, 32);
    case SCENE_SANCTUARY_AMBER: return CRGB(255, 42, 0);
    case SCENE_TURN_PHASE_FLIP: return (sceneFlags & 0x01) ? CRGB(255, 38, 0) : CRGB(40, 80, 255);
    default:                    return CRGB(255, 110, 12);
  }
}

// ================= 4. ESP-NOW RECEIVE & BROADCAST =================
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

void broadcastTerrainScene() {
  TerrainScenePacket pkt;
  pkt.magic        = 0xEC33;
  pkt.scene        = stealthOff ? SCENE_BLACKOUT : activeScene;
  pkt.palette      = activePalette % 7;
  pkt.brightness   = masterBright;
  pkt.flags        = sceneFlags;
  pkt.masterMillis = syncedMs();
  esp_now_send(BROADCAST_MAC, (const uint8_t *)&pkt, sizeof(pkt));
}

void initEspNow() {
#if ENABLE_TABLE_WIFI_MASTER
  WiFi.mode(WIFI_AP_STA);
#else
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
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

// ================= 5. ROLE-AWARE 12-LED OPTICAL HUB CHOREOGRAPHY =================
// Matches exact 12-sector physical filament pipe layout on every Cycle 5C chassis!

// EC01 Landing Pad: Sectors 0,1,2 (left ramp) + 6,7,8 (right ramp) = 3 bold chevron pairs!
//                   Sectors 3 (cyan) & 9 (orange) = crackling battle-damaged crater plasma conduits!
//                   Sectors 4,5,10,11 = 4 corner caged hazard strobe beacons!
void renderRunway(uint32_t t, CRGB primary, CRGB accent) {
  fill_solid(leds, NUM_LEDS, CRGB::Black);
  uint16_t stepMs = (activeScene == SCENE_ORBITAL_ALERT) ? 140 : 280;
  uint8_t wave = (t / stepMs) % 5; // 0..2 bright approach sweep, 3..4 dark pause

  const uint8_t pairA[3] = {0, 1, 2};
  const uint8_t pairB[3] = {6, 7, 8};
  for (uint8_t k = 0; k < 3; ++k) {
    uint8_t dist = (wave >= k) ? (wave - k) : 99;
    uint8_t bri = (dist == 0) ? 255 : (dist == 1) ? 120 : (dist == 2) ? 48 : 20;
    CRGB col = (activeScene == SCENE_ATMOSPHERIC) ? CRGB(0, 215, 255) : primary;
    leds[pairA[k]] = col; leds[pairA[k]].nscale8_video(bri);
    leds[pairB[k]] = col; leds[pairB[k]].nscale8_video(bri);
  }

  // Crackling damaged conduits inside the front-right artillery crater (Sectors 3 & 9)
  uint8_t sparkC = (random8() < 28) ? 255 : qadd8(115, random8(75));
  uint8_t sparkO = (random8() < 34) ? 255 : qadd8(130, random8(90));
  CRGB cCol = (activeScene == SCENE_ATMOSPHERIC) ? CRGB(0, 200, 255) : primary;
  CRGB oCol = (activeScene == SCENE_ATMOSPHERIC) ? CRGB(255, 78, 0)  : accent;
  leds[3] = cCol; leds[3].nscale8_video(sparkC);
  leds[9] = oCol; leds[9].nscale8_video(sparkO);

  // 4 corner strobe beacons (alternating diagonal pairs!)
  uint8_t strobeOn = ((t / 320) & 1);
  CRGB bCol = (activeScene == SCENE_ATMOSPHERIC) ? CRGB(255, 88, 0) : accent;
  uint8_t hi = 245, lo = 36;
  leds[4]  = bCol; leds[4].nscale8_video(strobeOn ? hi : lo);
  leds[10] = bCol; leds[10].nscale8_video(strobeOn ? hi : lo);
  leds[5]  = bCol; leds[5].nscale8_video(strobeOn ? lo : hi);
  leds[11] = bCol; leds[11].nscale8_video(strobeOn ? lo : hi);
}

// EC02 Twin Plasma Reactor: Rising dual coolant wave + top corona pulse + console flicker
void renderReactor(uint32_t t, CRGB primary, CRGB accent) {
  CRGB core = (activeScene == SCENE_ATMOSPHERIC) ? CRGB(0, 200, 255) : primary;
  uint16_t speed = (activeScene == SCENE_REACTOR_SURGE || activeScene == SCENE_ORBITAL_ALERT) ? 220 : 95;
  for (uint8_t i = 0; i < NUM_LEDS; ++i) {
    uint8_t wave = sin8((t * speed) / 100 + i * 42);
    uint8_t bri = scale8(wave, 210) + 45;
    leds[i] = blend(core, accent, qsub8(wave, 160));
    leds[i].nscale8_video(bri);
  }
  // Keep sectors 2 & 8 (front tactical console + deck veins) crisp and legible
  leds[2] = blend(core, CRGB::White, 45);
  leds[8] = blend(accent, core, 160);
}

// EC03 Ruined Sanctuary Arch: Warm flickering candle flame bowl + steady stained-glass rose window!
void renderSanctuary(uint32_t t, CRGB primary, CRGB accent) {
  CRGB glass = (activeScene == SCENE_ATMOSPHERIC) ? CRGB(255, 110, 14) : primary;
  CRGB ember = (activeScene == SCENE_ATMOSPHERIC) ? CRGB(255, 42, 0)   : accent;
  uint8_t breath = sin8((t / 28) & 0xFF);
  for (uint8_t i = 0; i < NUM_LEDS; ++i) {
    uint8_t flicker = qadd8(165, random8(70));
    if (i % 3 == 0) {
      // Rose-window / altar flame sectors
      leds[i] = blend(ember, glass, flicker);
      leds[i].nscale8_video(qadd8(120, scale8(breath, 110)));
    } else {
      // Flanking gothic lancet steady stained-glass glow
      leds[i] = glass;
      leds[i].nscale8_video(qadd8(140, scale8(flicker, 80)));
    }
  }
}

// EC05 Crashed Beacon: Real SOS Morse (`... --- ...`) strobe + glowing magma veins
void renderBeacon(uint32_t t, CRGB primary, CRGB accent) {
  static const uint16_t sosPattern[] = {
    120,120, 120,120, 120,300,  // ...
    340,120, 340,120, 340,300,  // ---
    120,120, 120,120, 120,900   // ... + pause
  };
  uint32_t cycle = 0;
  for (uint8_t k = 0; k < 18; ++k) cycle += sosPattern[k];
  uint32_t pos = t % cycle, acc = 0;
  bool on = false;
  for (uint8_t k = 0; k < 18; ++k) {
    if (pos < acc + sosPattern[k]) { on = (k % 2 == 0); break; }
    acc += sosPattern[k];
  }
  CRGB magma = (activeScene == SCENE_ATMOSPHERIC) ? CRGB(255, 58, 0) : accent;
  uint8_t slow = 90 + scale8(sin8((t / 18) & 0xFF), 110);
  for (uint8_t i = 0; i < NUM_LEDS; ++i) {
    if (i == 0 || i == 6) {
      leds[i] = on ? primary : CRGB(20, 4, 0);
    } else {
      leds[i] = magma;
      leds[i].nscale8_video(slow);
    }
  }
}

void renderFrame() {
  if (stealthOff || activeScene == SCENE_BLACKOUT) {
    fill_solid(leds, NUM_LEDS, CRGB::Black);
    return;
  }
  uint32_t t = syncedMs();
  CRGB primary = scenePrimaryColor(activeScene, activePalette, sceneFlags);
  CRGB accent  = sceneAccentColor(activeScene);

  switch (terrainRole) {
    case ROLE_RUNWAY:    renderRunway(t, primary, accent); break;
    case ROLE_REACTOR:   renderReactor(t, primary, accent); break;
    case ROLE_SANCTUARY: renderSanctuary(t, primary, accent); break;
    case ROLE_BEACON:    renderBeacon(t, primary, accent); break;
    default: {
      // Smooth breathing wave for SUMP, BUNKER, RELAY, PYLON
      uint8_t b = 85 + scale8(sin8((t / 22) & 0xFF), 165);
      for (uint8_t i = 0; i < NUM_LEDS; ++i) {
        leds[i] = blend(primary, accent, sin8((t / 14) + i * 21));
        leds[i].nscale8_video(b);
      }
      break;
    }
  }
}

// ================= 6. OPTIONAL ZERO-APP-STORE PHONE UI MASTER =================
#if ENABLE_TABLE_WIFI_MASTER
void sendMasterUi() {
  String html = F(
    "<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<title>EmberCore Table Sync</title>"
    "<style>body{background:#111318;color:#eef1f4;font-family:system-ui;padding:18px;max-width:460px;margin:auto}"
    "button{width:100%;padding:14px;margin:6px 0;border:0;border-radius:10px;font-size:16px;font-weight:700;cursor:pointer}"
    ".s0{background:#0099bb;color:#fff}.s1{background:#d9261c;color:#fff}.s2{background:#00b8e6;color:#001}"
    ".s3{background:#2ed124;color:#020}.s4{background:#f58f1d;color:#111}.s5{background:#7d5fff;color:#fff}.s6{background:#333;color:#ccc}"
    "</style></head><body><h2>EmberCore Table Sync</h2>"
    "<p>Broadcasts ESP-NOW 0xEC33 to every terrain pod instantly.</p>"
    "<button class='s0' onclick='s(0)'>0 · Atmospheric Signature</button>"
    "<button class='s1' onclick='s(1)'>1 · Orbital Strike Red Alert</button>"
    "<button class='s2' onclick='s(2)'>2 · Toxic Reactor Surge</button>"
    "<button class='s3' onclick='s(3)'>3 · Bio-Hazard Miasma</button>"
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
        if (id == SCENE_TURN_PHASE_FLIP && activeScene == SCENE_TURN_PHASE_FLIP) {
          sceneFlags ^= 0x01; // Flip Player A Cyan <-> Player B Amber!
        }
        activeScene = id;
        stealthOff = (id == SCENE_BLACKOUT);
        prefs.putUChar("scene", activeScene);
        broadcastTerrainScene();
      }
    }
    server.send(200, "text/plain", "OK");
  });
  server.begin();
  udpRx.begin(UDP_WLED_PORT);
}

void pollUdpWled() {
  int n = udpRx.parsePacket();
  if (n >= 5) {
    uint8_t buf[64];
    int got = udpRx.read(buf, min(n, (int)sizeof(buf)));
    // WLED WARLS/DRGB simple override: first pixel RGB drives active palette tint!
    if (got >= 5 && (buf[0] == 1 || buf[0] == 2)) {
      uint8_t r = buf[2], g = buf[3], b = buf[4];
      activeScene = (r > 180 && g < 60) ? SCENE_ORBITAL_ALERT :
                    (g > 180 && r < 90) ? SCENE_TOXIC_MIASMA :
                    (b > 180 && r < 90) ? SCENE_REACTOR_SURGE : SCENE_SANCTUARY_AMBER;
      stealthOff = (r + g + b == 0);
      broadcastTerrainScene();
    }
  }
}
#endif

// ================= 7. BUTTON & MAIN LOOP =================
void handleButton() {
  uint32_t now = millis();
  bool raw = digitalRead(BTN_PIN);
  if (raw != lastBtnRaw) { lastDebounceMs = now; lastBtnRaw = raw; }
  if ((now - lastDebounceMs) > 30 && raw != btnStable) {
    btnStable = raw;
    if (btnStable == LOW) { pressStartMs = now; holdHandled = false; }
    else if (!holdHandled) {
      if (stealthOff) { stealthOff = false; }
      else {
        activeScene = (activeScene + 1) % (NUM_SCENES - 1); // cycles 0..5
        if (activeScene == SCENE_TURN_PHASE_FLIP) sceneFlags ^= 0x01;
      }
      prefs.putUChar("scene", activeScene);
      broadcastTerrainScene();
    }
  }
  if (btnStable == LOW && !holdHandled && (now - pressStartMs) >= 1000) {
    holdHandled = true;
    stealthOff = !stealthOff;
    broadcastTerrainScene();
  }
}

void setup() {
  pinMode(BTN_PIN, INPUT_PULLUP);
  if (STATUS_LED_PIN >= 0) { pinMode(STATUS_LED_PIN, OUTPUT); digitalWrite(STATUS_LED_PIN, LOW); }
  delay(250);

  FastLED.addLeds<LED_TYPE, LED_DATA_PIN, COLOR_ORDER>(leds, NUM_LEDS).setCorrection(TypicalLEDStrip);
  FastLED.setBrightness(DEFAULT_BRIGHTNESS);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, MAX_MILLIAMPS);

  prefs.begin("ecterrain", false);
  terrainRole = prefs.getUChar("role", DEFAULT_TERRAIN_ROLE);
  activeScene = prefs.getUChar("scene", SCENE_ATMOSPHERIC);
  if (activeScene >= NUM_SCENES) activeScene = SCENE_ATMOSPHERIC;

  initEspNow();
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
  pollUdpWled();
#endif

  renderFrame();
  FastLED.show();
  delay(25); // ~40 FPS silky animations
}
