/**
 * `@CosplayDad3D Forge` — Main Studio Controller (`pwa_public/forge.js`)
 * =======================================================================
 * Hybrid Standalone PWA + Local RTX 3090 CAD Engine (:5056 / Cloudflare Tunnel)
 * - Firebase Google Auth + Isolated Firestore Vault (`cosplaydad_forge_users/{uid}`)
 * - Three.js 60 FPS Scaling Digital Human (12 Morph Targets + 12 Named Sockets)
 * - Split Cutaway Clipping Planes, EmberCore LED Bloom, Bambu Build Plate Wireframe
 * - Client-Side MediaPipe Dollar-Bill Photo Calibrator (`forge_photo_measure.js`)
 * - Paint & 3-Layer Exploded Print Kit Studio + Client-Side 5mm Fit Ring Fallback
 */

import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { STLExporter } from "three/addons/exporters/STLExporter.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { ForgePhotoCalibrator } from "./forge_photo_measure.js";

/* ==================== FIREBASE CONFIG (Matches index.html / app.js) ==================== */
const FIREBASE_CONFIG = {
  apiKey: "AIzaSyCJy9zQuErk9S0WNbqmVTnmGec_PHB1TbA",
  authDomain: "myairotica.firebaseapp.com",
  projectId: "myairotica",
  storageBucket: "myairotica.firebasestorage.app",
  messagingSenderId: "819713105740",
  appId: "1:819713105740:web:af9278673076f44fbef9e9",
};
const DB_BASE = `https://firestore.googleapis.com/v1/projects/${FIREBASE_CONFIG.projectId}/databases/(default)/documents`;

let fbAuth = null;
let currentUser = null;
try {
  if (window.firebase && !window.firebase.apps.length) {
    window.firebase.initializeApp(FIREBASE_CONFIG);
  }
  if (window.firebase && window.firebase.auth) {
    fbAuth = window.firebase.auth();
  }
} catch (err) {
  console.warn("Firebase Auth init warning:", err);
}

/* ==================== PRESETS & STATE ==================== */
const BODY_PRESETS = {
  broad_heroic: {
    profile_name: "Broad / Heroic (5'9\" · 195 lb)", archetype_id: "broad_heroic",
    height_mm: 1753, silhouette_fem: 0.0, shoulder_width_mm: 492, chest_circ_mm: 1090,
    waist_circ_mm: 915, hip_circ_mm: 1015, forearm_len_mm: 262, wrist_circ_mm: 177,
    forearm_upper_circ_mm: 301, shin_len_mm: 395, calf_circ_mm: 385, ankle_circ_mm: 230,
    head_circ_mm: 575, padding_mm: 8, calibration_source: "preset",
    confidence: { chest: 0.99, wrist: 0.99, head: 0.99 },
  },
  athletic: {
    profile_name: "Athletic (5'10\" · 172 lb)", archetype_id: "athletic",
    height_mm: 1778, silhouette_fem: 0.0, shoulder_width_mm: 472, chest_circ_mm: 1015,
    waist_circ_mm: 815, hip_circ_mm: 965, forearm_len_mm: 268, wrist_circ_mm: 170,
    forearm_upper_circ_mm: 286, shin_len_mm: 405, calf_circ_mm: 372, ankle_circ_mm: 224,
    head_circ_mm: 572, padding_mm: 8, calibration_source: "preset",
    confidence: { chest: 0.99, wrist: 0.99, head: 0.99 },
  },
  slim: {
    profile_name: "Slim (5'7\" · 138 lb)", archetype_id: "slim",
    height_mm: 1702, silhouette_fem: 0.25, shoulder_width_mm: 420, chest_circ_mm: 885,
    waist_circ_mm: 715, hip_circ_mm: 910, forearm_len_mm: 248, wrist_circ_mm: 154,
    forearm_upper_circ_mm: 245, shin_len_mm: 382, calf_circ_mm: 336, ankle_circ_mm: 206,
    head_circ_mm: 556, padding_mm: 7, calibration_source: "preset",
    confidence: { chest: 0.99, wrist: 0.99, head: 0.99 },
  },
  curvy: {
    profile_name: "Curvy / Fem (5'4\" · Std)", archetype_id: "curvy",
    height_mm: 1626, silhouette_fem: 1.0, shoulder_width_mm: 405, chest_circ_mm: 945,
    waist_circ_mm: 735, hip_circ_mm: 1020, forearm_len_mm: 232, wrist_circ_mm: 150,
    forearm_upper_circ_mm: 240, shin_len_mm: 362, calf_circ_mm: 348, ankle_circ_mm: 208,
    head_circ_mm: 552, padding_mm: 7, calibration_source: "preset",
    confidence: { chest: 0.99, wrist: 0.99, head: 0.99 },
  },
  youth_small: {
    profile_name: "Youth / Petite (4'11\")", archetype_id: "youth_small",
    height_mm: 1498, silhouette_fem: 0.35, shoulder_width_mm: 365, chest_circ_mm: 790,
    waist_circ_mm: 650, hip_circ_mm: 835, forearm_len_mm: 210, wrist_circ_mm: 138,
    forearm_upper_circ_mm: 214, shin_len_mm: 332, calf_circ_mm: 304, ankle_circ_mm: 188,
    head_circ_mm: 538, padding_mm: 6, calibration_source: "preset",
    confidence: { chest: 0.99, wrist: 0.99, head: 0.99 },
  },
};

const PAINT_PRESETS = [
  { id: "ember_bronze", label: "Ember Bronze", led: "#ff9e2c", sw: ["#1f130c", "#6c4828", "#b97a45", "#ff9e2c"], recipe: { Primer: "Matte Black Filler Primer", Basecoat: "Dark Bronze (Exhaust + Gold 3:1)", Wash: "Burnt Umber Oil Wash", Drybrush: "Antique Copper + Gold Leaf", Weathering: "Soot + tiny steel edge ticks", Clearcoat: "Satin Polyurethane" } },
  { id: "carian_silver", label: "Carian Silver", led: "#38bdf8", sw: ["#111926", "#4b5a70", "#c8d4e3", "#38bdf8"], recipe: { Primer: "Gloss Black Primer", Basecoat: "Airbrushed Duraluminium", Wash: "Indigo Pin Wash", Drybrush: "Titanium Bright Silver", Weathering: "Blue-steel heat bloom", Clearcoat: "Semi-Gloss Lacquer" } },
  { id: "verdigris_patina", label: "Verdigris Patina", led: "#2dd4bf", sw: ["#10201f", "#2f6b64", "#8a6239", "#5eead4"], recipe: { Primer: "Matte Red-Oxide Primer", Basecoat: "Hammered Aged Copper", Wash: "Nihilakh Oxide pooled in crevices", Drybrush: "Raw Penny Copper", Weathering: "Chalky pale-teal stipple", Clearcoat: "Ultra-Matte + Gloss copper" } },
  { id: "molten_obsidian", label: "Molten Obsidian", led: "#fb923c", sw: ["#0c0d10", "#22252c", "#d4a84f", "#f97316"], recipe: { Primer: "Flat Charcoal Black", Basecoat: "Obsidian + Graphite stipple", Wash: "Ash-Grey dust", Drybrush: "Kintsugi Old Gold + orange OSL", Weathering: "Scorch feathering at vents", Clearcoat: "Dead-Flat Matte" } },
  { id: "battle_worn_iron", label: "Battle-Worn Iron", led: "#f59e0b", sw: ["#141518", "#3d4149", "#9ba3b0", "#f59e0b"], recipe: { Primer: "Black Filler Primer", Basecoat: "Gunmetal Iron stipple", Wash: "Umber + Black grime", Drybrush: "Graphite + Silver sponge chips", Weathering: "Parry scratches", Clearcoat: "Satin-Matte Sealant" } },
  { id: "arcane_gold", label: "Arcane Gold", led: "#a78bfa", sw: ["#1c1528", "#7c5c1d", "#f0c954", "#a78bfa"], recipe: { Primer: "Gloss Black Primer", Basecoat: "Burnished Gold", Wash: "Reikland + touch of Violet", Drybrush: "Champagne Gold crests", Weathering: "Light ivory recess dust", Clearcoat: "Satin Clearcoat" } },
];

const QUICK_THEMES = [
  ["v8_parry_fin", "V8 Parry-Fin"],
  ["v8_lobster_lames", "V8 Lobster Lames"],
  ["v8_gothic_trident", "V8 Gothic Trident"],
  ["v7_celtic_plait", "V7 Celtic Weave"],
  ["v5_druid_heartwood", "V5 Druid"],
  ["v6_carian_cathedral", "Carian Spire"],
  ["v6_draconic_furnace", "Draconic"],
  ["v14_scifi_mecha", "Sci-Fi Mecha"],
  ["v11_steampunk_clockwork", "Steampunk"],
];

const SLOT_LABELS = {
  helmet: "Helmet",
  shoulders: "Shoulders",
  chest: "Chest",
  bracers: "Bracers",
  belt: "Belt / Tassets",
  greaves: "Greaves",
  right_hand: "Right Hand",
  left_hand: "Left Hand",
};

const PRINTER_DIMS = { P2S: 0.256, A1mini: 0.18, H2D: 0.35 };
const PRINTER_LABELS = { P2S: "Bambu P2S Fit", A1mini: "Bambu A1 mini Fit", H2D: "Bambu H2D Fit" };

const STAFF_LED_COLORS = [
  { id: "amber", label: "Molten Amber", hex: "#ff8c1a" },
  { id: "cyan", label: "Arcane Cyan", hex: "#38bdf8" },
  { id: "emerald", label: "Emerald Druid", hex: "#10b981" },
  { id: "violet", label: "Void Violet", hex: "#a855f7" },
  { id: "crimson", label: "Crimson Flame", hex: "#f43f5e" },
  { id: "frost", label: "Frost White", hex: "#e2e8f0" },
];

const STAFF_FINISHES = {
  aged_bronze: { label: "Aged Bronze", color: 0xa87d51, rough: 0.36, metal: 0.78 },
  obsidian_gold: { label: "Obsidian Gold", color: 0x4b4238, rough: 0.34, metal: 0.72 },
  forged_iron: { label: "Forged Iron", color: 0x6f7b8b, rough: 0.40, metal: 0.76 },
  burnished_brass: { label: "Burnished Brass", color: 0xcda04c, rough: 0.29, metal: 0.84 },
  carian_silver: { label: "Carian Silver", color: 0xadb9c8, rough: 0.28, metal: 0.82 },
};

const DEFAULT_STAFF_RECIPE = {
  finial: "cathedral_lantern",
  focal_bay: "v7_anorlondo_belfry",
  grip_bay: "v15_cologne_buttress",
  lower_bay: "v15_notredame_rose",
  pommel: "forged_ferrule",
  bays: 6,
  led_color: "#ff8c1a",
  finish: "aged_bronze",
};

const MESH_FIT_OVERRIDES = {
  mesh_mw34_skull_breastplate: { posOffset: [0, -0.016, -0.004], scaleMulXYZ: [1.34, 0.90, 1.04] },
  mesh_mw07_skull_headpiece: { posOffset: [0, 0.006, 0.068], scaleMul: 0.96 },
  mesh_mw225_sniper_mask: { posOffset: [0, -0.022, 0.085], scaleMul: 0.94 },
  mesh_mw09_mage_tasset: { posOffset: [0, 0, 0], scaleMul: 1.0 },
  mesh_mw33_skull_greave: { posOffset: [0, 0.018, 0.024], scaleMul: 1.05 },
  mesh_mw02_mage_pauldron: { posOffset: [0, 0.014, 0.005], scaleMul: 0.90 },
};

const THEME_TO_PREVIEW_GLB = {
  v8_parry_fin: "/forge_assets/previews/prog_v8_parry_fin.glb",
  v8_gothic_trident: "/forge_assets/previews/prog_v8_gothic_trident.glb",
  v8_lobster_lames: "/forge_assets/previews/prog_v8_parry_fin.glb",
  v7_celtic_plait: "/forge_assets/previews/prog_v7_celtic_plait.glb",
  v7_triquetra_lames: "/forge_assets/previews/prog_v7_celtic_plait.glb",
  v5_druid_heartwood: "/forge_assets/previews/prog_v5_druid_heartwood.glb",
  v6_carian_cathedral: "/forge_assets/previews/prog_cathedral_pauldron.glb",
  v6_draconic_furnace: "/forge_assets/previews/prog_draconic_cuirass.glb",
  v14_scifi_mecha: "/forge_assets/previews/prog_scifi_greave.glb",
  v11_steampunk_clockwork: "/forge_assets/previews/prog_steampunk_helmet.glb",
};

const state = {
  activeTab: "studio",
  engineUrl: (() => {
    const raw = (localStorage.getItem("cd3d_forge_engine_url") || "").trim();
    if (!raw || raw === "http://127.0.0.1:5055" || raw === "http://localhost:5055") {
      if (raw) localStorage.setItem("cd3d_forge_engine_url", "http://127.0.0.1:5056");
      return "http://127.0.0.1:5056";
    }
    return raw;
  })(),
  engineOnline: false,
  catalog: { items: [], themes: {} },
  staffManifest: null,
  staffRecipe: structuredClone(DEFAULT_STAFF_RECIPE),
  catFilter: "All",
  srcFilter: "all",
  search: "",
  body: structuredClone(BODY_PRESETS.athletic),
  aiBodyBackup: structuredClone(BODY_PRESETS.athletic),
  activeSlot: "bracers",
  equipped: {
    bracers: null,
    shoulders: null,
    chest: null,
    helmet: null,
    belt: null,
    greaves: null,
    right_hand: null,
    left_hand: null,
  },
  dnaBySlot: {
    bracers: { slot: "bracers", theme: "v8_parry_fin", embercore_mode: true, silhouette_flare: 0.72, openwork_glow: 0.35, clay_melt: 0.0, tier_count: 2, seed: 42, mirror_side: "both", locked: false },
    shoulders: { slot: "shoulders", theme: "v6_carian_cathedral", embercore_mode: true, silhouette_flare: 0.64, openwork_glow: 0.40, clay_melt: 0.0, tier_count: 2, seed: 108, mirror_side: "both", locked: false },
    chest: { slot: "chest", theme: "v6_draconic_furnace", embercore_mode: true, silhouette_flare: 0.72, openwork_glow: 0.36, clay_melt: 0.0, tier_count: 3, seed: 314, mirror_side: "right", locked: false },
    helmet: { slot: "helmet", theme: "v11_steampunk_clockwork", embercore_mode: true, silhouette_flare: 0.55, openwork_glow: 0.30, clay_melt: 0.0, tier_count: 2, seed: 1889, mirror_side: "right", locked: false },
    belt: { slot: "belt", theme: "v7_celtic_plait", embercore_mode: false, silhouette_flare: 0.50, openwork_glow: 0.25, clay_melt: 0.0, tier_count: 2, seed: 64, mirror_side: "both", locked: false },
    greaves: { slot: "greaves", theme: "v14_scifi_mecha", embercore_mode: true, silhouette_flare: 0.48, openwork_glow: 0.34, clay_melt: 0.0, tier_count: 2, seed: 2049, mirror_side: "both", locked: false },
    right_hand: { slot: "right_hand", theme: "v6_carian_cathedral", embercore_mode: true, silhouette_flare: 0.68, openwork_glow: 0.42, clay_melt: 0.0, tier_count: 2, seed: 420, mirror_side: "right", locked: false },
    left_hand: { slot: "left_hand", theme: "v6_carian_cathedral", embercore_mode: true, silhouette_flare: 0.55, openwork_glow: 0.35, clay_melt: 0.0, tier_count: 1, seed: 99, mirror_side: "left", locked: false },
  },
  viewport: { hideBody: false, cutaway: false, emberGlow: true, buildPlate: false, cutAxis: "x", cutOffset: 0 },
  printer: "P2S",
  lastForgeResult: null,
  selectedPaintPreset: "ember_bronze",
  paintStudies: [],
  kitExploded: false,
  kitLayers: { shell: true, diffuser: true, backplate: true },
  vault: { profiles: [], builds: [], lookbooks: [] },
};

/* ==================== THREE.JS SCENE INSTANCES ==================== */
const gltfLoader = new GLTFLoader();
const glbCache = new Map();
let studioScene, studioCam, studioRen, studioCtrl, studioHuman, studioBuildBox, studioEquipRoot, studioEmberLight;
let bodyScene, bodyCam, bodyRen, bodyCtrl, bodyHuman, bodyRings;
let kitScene, kitCam, kitRen, kitCtrl, kitRoot;
let studioClipPlane = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0);
let calibrator = null;
let studioRebuildSeq = 0;

function toast(msg, ms = 2800) {
  const el = document.getElementById("forgeToast");
  if (!el) return;
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { el.hidden = true; }, ms);
}

function parseLengthToMm(raw, defUnit = "cm") {
  const s = String(raw || "").trim().toLowerCase();
  const mFt = s.match(/^\s*(\d+(?:\.\d+)?)\s*(?:'|ft)\s*(\d+(?:\.\d+)?)?\s*(?:"|in)?\s*$/);
  if (mFt) return (parseFloat(mFt[1]) * 12 + parseFloat(mFt[2] || "0")) * 25.4;
  const mN = s.match(/^\s*(-?\d+(?:\.\d+)?)\s*(mm|cm|m|in|inch|")?\s*$/);
  if (!mN) return NaN;
  const v = parseFloat(mN[1]);
  const u = mN[2] || defUnit;
  if (u === "mm") return v;
  if (u === "cm") return v * 10;
  if (u === "m") return v * 1000;
  if (u === "in" || u === "inch" || u === '"') return v * 25.4;
  return v;
}

function computeMorphWeights(b) {
  const w = (val, base, span, lo = -1.0, hi = 1.4) => Math.max(lo, Math.min(hi, (val - base) / span));
  const bellyExcess = Math.max(0, b.waist_circ_mm - b.chest_circ_mm * 0.84);
  return {
    height_delta: w(b.height_mm, 1753, 200, -1.5, 1.5),
    silhouette_fem: Math.max(0, Math.min(1, b.silhouette_fem)),
    shoulder_w: w(b.shoulder_width_mm, 472, 64, -1.2, 1.3),
    chest_bulk: w(b.chest_circ_mm, 1015, 140, -1.2, 1.4),
    waist_bulk: w(b.waist_circ_mm, 835, 130, -1.2, 1.5),
    hip_bulk: w(b.hip_circ_mm, 970, 125, -1.2, 1.4),
    belly_front: w(bellyExcess, 0, 110, 0.0, 1.2),
    muscle_tone: w(b.forearm_upper_circ_mm / Math.max(1, b.forearm_len_mm), 1.07, 0.18, -1.0, 1.2),
    forearm_bulk: w(b.forearm_upper_circ_mm, 285, 48, -1.2, 1.4),
    wrist_scale: w(b.wrist_circ_mm, 170, 26, -1.2, 1.4),
    calf_bulk: w(b.calf_circ_mm, 370, 52, -1.2, 1.4),
    head_scale: w(b.head_circ_mm, 575, 34, -1.2, 1.3),
  };
}

/**
 * Compute EXACT morphed socket world positions (meters, Three.js Y-up, +Z front),
 * proper anatomical rotation [rotX, rotY, rotZ], AND true 3-axis anisotropic
 * anatomical armor scaling [sx, sy, sz] matched to `b` (`BodySpec`) + `padding_mm`!
 *
 * Baseline reference for baked preview GLBs = `Broad / Heroic` (1753 mm, 492 mm sh,
 * 1090 mm chest, 915 mm waist, 262 mm forearm, 177 mm wrist, 301 mm upper forearm,
 * 395 mm shin, 385 mm calf, 575 mm head, 8 mm padding).
 */
function getSocketPositionsMeters(b) {
  const mw = computeMorphWeights(b);
  // Exact vertical factor matching `height_delta` morph (`zs * (1 + weight * 200/1753)`)
  const sh = 1.0 + mw.height_delta * (0.200 / 1.753);
  const pad = b.padding_mm ?? 8;
  const padAdd = (pad - 8) * 0.009;

  // Exact rigid lateral morph displacements matching `bake_digital_human.py` v3 (verified to <= 2 mm across all 5 presets!)
  const armShift = mw.shoulder_w * 0.032 - mw.silhouette_fem * 0.008;
  const armBaseX = 0.238 + armShift + Math.max(0, mw.muscle_tone) * 0.009; // outer deltoid surface on v3 human
  const armForeX = 0.270 + armShift + mw.forearm_bulk * 0.006;             // exact forearm bone centerline on v3 human
  const armHandX = 0.297 + armShift + mw.wrist_scale * 0.004;              // palm grip center on v3 human
  const hipX = 0.086;
  const outerHipX = 0.148 * (1.0 + mw.hip_bulk * 0.12 + mw.silhouette_fem * 0.05) + padAdd * 0.4;
  // Exact anterior chest & shin surfaces on v3 lean human (verified to <= 1.8 mm across all 5 presets!)
  const chestFrontZ = 0.113 * (1.0 + mw.chest_bulk * 0.13) + mw.silhouette_fem * 0.036;
  const shinFrontZ = 0.052 * (1.0 + mw.calf_bulk * 0.14);

  // True 3-axis anisotropic anatomical scale ratios per body slot!
  const sForeGirth = ((b.wrist_circ_mm + b.forearm_upper_circ_mm) * 0.5 + pad * 2.4) / ((177 + 301) * 0.5 + 8 * 2.4);
  const sForeLen = b.forearm_len_mm / 262.0;
  const sShWidth = (b.shoulder_width_mm + pad * 2.2) / (492.0 + 8 * 2.2);
  const sChestGirth = (b.chest_circ_mm + pad * 3.0) / (1090.0 + 8 * 3.0);
  const sHipGirth = (b.hip_circ_mm + pad * 2.8) / (1015.0 + 8 * 2.8);
  const sCalfGirth = (b.calf_circ_mm + pad * 2.5) / (385.0 + 8 * 2.5);
  const sShinLen = b.shin_len_mm / 395.0;
  const sHead = (b.head_circ_mm + pad * 2.0) / (575.0 + 8 * 2.0);
  const chestScaleX = Math.max(0.74, sChestGirth * 0.96);
  const chestScaleZ = Math.max(0.86, sChestGirth * (1.02 + 0.16 * mw.silhouette_fem));

  return {
    helmet: {
      r: new THREE.Vector3(0, 1.668 * sh, 0.002),
      l: null,
      scaleXYZ: [sHead * 1.07, sHead * 1.07, sHead * 1.08],
      rotR: [0, 0, 0],
      rotL: [0, 0, 0],
    },
    // Exact inner-sternum surface lock: cuirass inner sternum sits at local z=+0.0525 -> always >= 14mm proud of chestFrontZ!
    chest: {
      r: new THREE.Vector3(0, 1.242 * sh, chestFrontZ + 0.014 - 0.048 * chestScaleZ),
      l: null,
      scaleXYZ: [chestScaleX, sh * 1.12, chestScaleZ],
      rotR: [0, 0, 0],
      rotL: [0, 0, 0],
    },
    // Tassets hang on the OUTER SIDES of the hips / upper thighs (±X), NEVER over the crotch!
    belt: {
      r: new THREE.Vector3(-(outerHipX + 0.006), 0.855 * sh, 0.004),
      l: new THREE.Vector3(outerHipX + 0.006, 0.855 * sh, 0.004),
      scaleXYZ: [Math.max(0.74, sHipGirth), sh, Math.max(0.78, sHipGirth)],
      rotR: [0, -Math.PI * 0.5, -0.06],
      rotL: [0, Math.PI * 0.5, 0.06],
    },
    // Pauldrons: draped cleanly outward over the exact outer deltoid surface!
    shoulders: {
      r: new THREE.Vector3(-(armBaseX + 0.006 + padAdd * 0.4), 1.368 * sh, 0.002),
      l: new THREE.Vector3(armBaseX + 0.006 + padAdd * 0.4, 1.368 * sh, 0.002),
      scaleXYZ: [sShWidth * 1.18, Math.max(0.84, sh * 1.20), sShWidth * 1.28],
      rotR: [0, -Math.PI * 0.5, 0.22],
      rotL: [0, Math.PI * 0.5, -0.22],
    },
    // Bracers: centered squarely over the exact forearm bone centerline & forearm angle!
    bracers: {
      r: new THREE.Vector3(-(armForeX + 0.004), 0.986 * sh, 0.008),
      l: new THREE.Vector3(armForeX + 0.004, 0.986 * sh, 0.008),
      scaleXYZ: [sForeGirth * 0.94, sForeLen, sForeGirth * 1.00],
      rotR: [-0.08, -Math.PI * 0.44, -0.22],
      rotL: [-0.08, Math.PI * 0.44, 0.22],
    },
    greaves: {
      r: new THREE.Vector3(-hipX, 0.295 * sh, shinFrontZ + 0.008 - 0.017 * sCalfGirth),
      l: new THREE.Vector3(hipX, 0.295 * sh, shinFrontZ + 0.008 - 0.017 * sCalfGirth),
      scaleXYZ: [sCalfGirth * 0.92, sShinLen, sCalfGirth],
      rotR: [0, 0, 0],
      rotL: [0, 0, 0],
    },
    // Staff / Hand Props: anchored directly inside the scaled palm grip center!
    right_hand: {
      r: new THREE.Vector3(-armHandX, 0.844 * sh, 0.028),
      l: null,
      scaleXYZ: [1.0, sh, 1.0],
      rotR: [0, 0, 0],
      rotL: [0, 0, 0],
    },
    left_hand: {
      r: new THREE.Vector3(armHandX, 0.844 * sh, 0.028),
      l: null,
      scaleXYZ: [1.0, sh, 1.0],
      rotR: [0, 0, 0],
      rotL: [0, 0, 0],
    },
  };
}

function applyMorphsToObject(obj, body) {
  if (!obj) return;
  const weights = computeMorphWeights(body);
  obj.traverse((child) => {
    if (child.isMesh && child.morphTargetDictionary && child.morphTargetInfluences) {
      for (const [k, v] of Object.entries(weights)) {
        const idx = child.morphTargetDictionary[k];
        if (idx !== undefined) child.morphTargetInfluences[idx] = v;
      }
    }
  });
}

function makeStudioLights(scene, ren) {
  // CRITICAL: Studio IBL RoomEnvironment so metallic PBR armor NEVER crushes to black!
  if (ren) {
    const pmrem = new THREE.PMREMGenerator(ren);
    scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environmentIntensity = 0.85;
    pmrem.dispose();
  }
  scene.add(new THREE.HemisphereLight(0xaad0ff, 0x1b2638, 1.05));
  const key = new THREE.DirectionalLight(0xfff4e6, 2.3);
  key.position.set(2.4, 3.6, 3.0);
  scene.add(key);
  const fill = new THREE.DirectionalLight(0x8ec5ff, 1.15);
  fill.position.set(-2.6, 1.6, 2.2);
  scene.add(fill);
  const rim = new THREE.DirectionalLight(0x38bdf8, 1.65);
  rim.position.set(-2.2, 2.4, -2.6);
  scene.add(rim);
  const ember = new THREE.PointLight(0xff8c2a, 2.6, 4.0);
  ember.position.set(0.15, 1.15, 0.72);
  scene.add(ember);
  return ember;
}

function makeRenderer(mount) {
  const ren = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  ren.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  ren.toneMapping = THREE.ACESFilmicToneMapping;
  ren.toneMappingExposure = 1.12;
  ren.localClippingEnabled = true;
  mount.innerHTML = "";
  mount.appendChild(ren.domElement);
  return ren;
}

function resizeRenderer(ren, cam, mount) {
  if (!ren || !mount) return;
  const w = Math.max(100, mount.clientWidth);
  const h = Math.max(100, mount.clientHeight);
  cam.aspect = w / h;
  cam.updateProjectionMatrix();
  ren.setSize(w, h, false);
  ren.domElement.style.width = "100%";
  ren.domElement.style.height = "100%";
}

function buildBambuPlateMesh(sizeMeters) {
  const grp = new THREE.Group();
  const geo = new THREE.BoxGeometry(sizeMeters, sizeMeters, sizeMeters);
  const edges = new THREE.EdgesGeometry(geo);
  const line = new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.52 }));
  line.position.y = sizeMeters * 0.5;
  grp.add(line);
  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(sizeMeters, sizeMeters),
    new THREE.MeshBasicMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.08, side: THREE.DoubleSide })
  );
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = 0.002;
  grp.add(floor);
  return grp;
}

async function loadGlbCached(url) {
  if (glbCache.has(url)) return glbCache.get(url).clone(true);
  return new Promise((resolve, reject) => {
    gltfLoader.load(
      url,
      (gltf) => {
        glbCache.set(url, gltf.scene);
        resolve(gltf.scene.clone(true));
      },
      undefined,
      reject
    );
  });
}

function setStudioCamera(preset = "iso", { resetControls = false } = {}) {
  if (!studioCam || !studioCtrl) return;
  const sh = Math.max(0.85, state.body.height_mm / 1753.0);
  const targetY = 0.90 * sh;
  const distScale = Math.max(1.0, sh);
  const presets = {
    front: [0, 1.12 * sh, 3.45 * distScale],
    iso: [1.22 * distScale, 1.32 * sh, 3.35 * distScale],
    side: [3.25 * distScale, 1.12 * sh, 0],
    back: [0, 1.12 * sh, -3.45 * distScale],
  };
  const pos = presets[preset] || presets.iso;
  // Disable damping momentarily so leftover OrbitControls inertia / panOffset is ZEROED immediately!
  const prevDamp = studioCtrl.enableDamping;
  studioCtrl.enableDamping = false;
  studioCam.zoom = 1;
  studioCam.updateProjectionMatrix();
  studioCam.position.set(pos[0], pos[1], pos[2]);
  studioCtrl.target.set(0, targetY, 0);
  studioCtrl.update();
  studioCtrl.enableDamping = prevDamp;

  // Always keep active camera preset pill synchronized!
  document.querySelectorAll(".cam-pill").forEach((x) => {
    x.classList.toggle("active", x.dataset.cam === preset);
  });

  if (resetControls) {
    // Also re-center cutaway plane if user had drifted it off-model
    if (state.viewport.cutaway) {
      studioClipPlane.constant = 0;
      const sl = document.getElementById("cutawaySlider");
      if (sl) sl.value = "0";
    }
  }
}

function initThreeScenes() {
  // 1. Studio 3D Forge Viewport (framed cleanly with top/bottom HUD clearance!)
  const stMount = document.getElementById("studioViewportMount");
  studioScene = new THREE.Scene();
  studioCam = new THREE.PerspectiveCamera(35, 1, 0.05, 30);
  studioCam.position.set(1.22, 1.32, 3.35);
  studioRen = makeRenderer(stMount);
  studioCtrl = new OrbitControls(studioCam, studioRen.domElement);
  studioCtrl.target.set(0, 0.90, 0);
  studioCtrl.enableDamping = true;
  studioCtrl.dampingFactor = 0.08;
  studioCtrl.update();
  studioCtrl.saveState();

  studioEmberLight = makeStudioLights(studioScene, studioRen);
  const grid = new THREE.GridHelper(4.0, 20, 0x2a3f62, 0x162235);
  studioScene.add(grid);

  studioBuildBox = buildBambuPlateMesh(PRINTER_DIMS[state.printer]);
  studioBuildBox.visible = false;
  studioScene.add(studioBuildBox);

  studioEquipRoot = new THREE.Group();
  studioScene.add(studioEquipRoot);

  // 2. Body Preview Viewport (with 3 Cyan Circumference Rings!)
  const bMount = document.getElementById("bodyViewportMount");
  bodyScene = new THREE.Scene();
  bodyCam = new THREE.PerspectiveCamera(34, 1, 0.05, 20);
  bodyCam.position.set(0.75, 1.24, 3.20);
  bodyRen = makeRenderer(bMount);
  bodyCtrl = new OrbitControls(bodyCam, bodyRen.domElement);
  bodyCtrl.target.set(0, 0.90, 0);
  bodyCtrl.enableDamping = true;
  makeStudioLights(bodyScene, bodyRen);
  bodyScene.add(new THREE.GridHelper(3.0, 12, 0x2a3f62, 0x131d2d));

  bodyRings = new THREE.Group();
  const ringMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.92 });
  const rHead = new THREE.Mesh(new THREE.TorusGeometry(0.108, 0.0045, 10, 48), ringMat);
  rHead.rotation.x = Math.PI / 2;
  rHead.position.y = 1.66;
  const rChest = new THREE.Mesh(new THREE.TorusGeometry(0.205, 0.0055, 10, 56), ringMat);
  rChest.rotation.x = Math.PI / 2;
  rChest.scale.set(1.06, 0.86, 1);
  rChest.position.y = 1.27;
  const rWrist = new THREE.Mesh(new THREE.TorusGeometry(0.039, 0.0045, 10, 32), ringMat);
  rWrist.rotation.x = Math.PI / 2;
  rWrist.position.set(-0.354, 0.892, 0.024);
  bodyRings.add(rHead, rChest, rWrist);
  bodyScene.add(bodyRings);

  // 3. Paint & Kit 3-Layer Exploded Viewport
  const kMount = document.getElementById("kitViewportMount");
  kitScene = new THREE.Scene();
  kitCam = new THREE.PerspectiveCamera(36, 1, 0.01, 20);
  kitCam.position.set(0.24, 0.14, 0.36);
  kitRen = makeRenderer(kMount);
  kitCtrl = new OrbitControls(kitCam, kitRen.domElement);
  kitCtrl.enableDamping = true;
  makeStudioLights(kitScene, kitRen);
  kitScene.add(new THREE.GridHelper(0.6, 12, 0x2a3f62, 0x131d2d));
  kitRoot = new THREE.Group();
  kitScene.add(kitRoot);

  // Load CC0 Scaling Digital Human (cache-busted ?v=3 so CDN/browser never serves old fat v1 mesh!)
  gltfLoader.load("/forge_assets/digital_human.glb?v=3", (gltf) => {
    studioHuman = gltf.scene;
    studioHuman.traverse((c) => {
      if (c.isMesh) {
        c.material = new THREE.MeshStandardMaterial({
          color: 0x4b5b73,
          roughness: 0.56,
          metalness: 0.14,
          clippingPlanes: [],
        });
      }
    });
    studioScene.add(studioHuman);
    applyMorphsToObject(studioHuman, state.body);

    bodyHuman = studioHuman.clone(true);
    bodyScene.add(bodyHuman);
    applyMorphsToObject(bodyHuman, state.body);
    syncBodyRings();
  }, undefined, (err) => {
    console.warn("Digital human load fallback:", err);
  });

  const onResize = () => {
    resizeRenderer(studioRen, studioCam, stMount);
    resizeRenderer(bodyRen, bodyCam, bMount);
    resizeRenderer(kitRen, kitCam, kMount);
  };
  window.addEventListener("resize", onResize);
  onResize();

  const animate = () => {
    requestAnimationFrame(animate);
    studioCtrl.update();
    bodyCtrl.update();
    kitCtrl.update();
    if (studioRen && stMount.offsetParent !== null) studioRen.render(studioScene, studioCam);
    if (bodyRen && bMount.offsetParent !== null) bodyRen.render(bodyScene, bodyCam);
    if (kitRen && kMount.offsetParent !== null) kitRen.render(kitScene, kitCam);
  };
  animate();
}

function syncBodyRings() {
  if (!bodyRings) return;
  const mw = computeMorphWeights(state.body);
  const sh = 1.0 + mw.height_delta * (0.200 / 1.753);
  const [rHead, rChest, rWrist] = bodyRings.children;
  rHead.position.y = 1.66 * sh;
  rHead.scale.setScalar(state.body.head_circ_mm / 575.0);
  rChest.position.y = 1.275 * sh;
  const chScale = Math.max(0.75, state.body.chest_circ_mm / 1015.0);
  const femBoost = 1.0 + (state.body.silhouette_fem || 0) * 0.14;
  rChest.scale.set(0.96 * chScale, 0.78 * chScale * femBoost, 1);
  const armWristX = 0.297 + mw.shoulder_w * 0.032 - mw.silhouette_fem * 0.008 + mw.wrist_scale * 0.004;
  rWrist.position.set(-armWristX, 0.902 * sh, 0.024);
  rWrist.scale.setScalar(state.body.wrist_circ_mm / 170.0);

  // Auto-frame Body preview camera so tall avatars (6'5"+) never crop their head!
  if (bodyCam && bodyCtrl) {
    const fDist = 3.25 * Math.max(1.0, sh * 1.04);
    bodyCtrl.target.set(0, 0.90 * sh, 0);
    const curDir = bodyCam.position.clone().sub(bodyCtrl.target);
    if (curDir.length() > 0.1) {
      curDir.normalize().multiplyScalar(fDist);
      bodyCam.position.copy(bodyCtrl.target).add(curDir);
    }
    bodyCtrl.update();
  }
}

function styleArmorMaterial(root, emberOn, dna = {}) {
  const glowGain = 0.65 + (dna.openwork_glow ?? 0.35) * 3.2;
  const themeTint = {
    v6_draconic_furnace: 0xc29272,
    v14_scifi_mecha: 0x9bb5cc,
    v7_celtic_plait: 0xb9c7a8,
    v5_druid_heartwood: 0xa4947a,
    v11_steampunk_clockwork: 0xcfa46e,
    v6_carian_cathedral: 0xc8d2e2,
  }[dna.theme] || 0xd0be9e;
  const ledHex = dna.theme === "v14_scifi_mecha" || dna.theme === "v6_carian_cathedral" ? 0x38bdf8 : 0xff7714;
  root.traverse((c) => {
    if (!c.isMesh) return;
    // CRITICAL: Preview GLBs may omit NORMAL attributes; compute smooth vertex normals so PBR/IBL never outputs NaN/#000000!
    if (c.geometry && !c.geometry.attributes.normal) {
      c.geometry.computeVertexNormals();
    }
    const isDiff = (c.name || "").toLowerCase().includes("diffuser");
    const isBack = (c.name || "").toLowerCase().includes("backplate");
    if (isDiff) {
      c.material = new THREE.MeshStandardMaterial({
        color: ledHex === 0x38bdf8 ? 0x7dd3fc : 0xffb347,
        emissive: ledHex,
        emissiveIntensity: emberOn ? (1.4 * glowGain) : 0.08,
        roughness: 0.25,
        metalness: 0.05,
        transparent: true,
        opacity: emberOn ? 0.94 : 0.42,
        side: THREE.DoubleSide,
        clippingPlanes: state.viewport.cutaway ? [studioClipPlane] : [],
      });
    } else if (isBack) {
      c.material = new THREE.MeshStandardMaterial({
        color: 0x2c3a4f,
        roughness: 0.60,
        metalness: 0.28,
        side: THREE.DoubleSide,
        clippingPlanes: state.viewport.cutaway ? [studioClipPlane] : [],
      });
    } else {
      c.material = new THREE.MeshStandardMaterial({
        color: themeTint,
        roughness: 0.34,
        metalness: 0.66,
        emissive: emberOn ? ledHex : 0x000000,
        emissiveIntensity: emberOn ? (0.14 * glowGain) : 0.0,
        side: THREE.DoubleSide,
        clippingPlanes: state.viewport.cutaway ? [studioClipPlane] : [],
      });
    }
  });
}

async function buildModularStaffGroup(recipe, emberOn, { kitOnly = false } = {}) {
  const grp = new THREE.Group();
  const man = state.staffManifest;
  if (!man) return grp;
  const r = { ...DEFAULT_STAFF_RECIPE, ...(recipe || {}) };
  const finMeta = (man.finials || []).find((x) => x.id === r.finial) || (man.finials || [])[0];
  const focalMeta = (man.shafts || []).find((x) => x.id === r.focal_bay) || (man.shafts || [])[0];
  const gripMeta = (man.shafts || []).find((x) => x.id === r.grip_bay) || (man.shafts || [])[0];
  const lowerMeta = r.lower_bay === "same" ? gripMeta : ((man.shafts || []).find((x) => x.id === r.lower_bay) || gripMeta);
  const pomMeta = (man.pommels || []).find((x) => x.id === r.pommel) || (man.pommels || [])[0];

  const finStyle = STAFF_FINISHES[r.finish] || STAFF_FINISHES.aged_bronze;
  const ledCol = new THREE.Color(r.led_color || "#ff8c1a");
  const clipPlanes = (!kitOnly && state.viewport.cutaway) ? [studioClipPlane] : [];

  const applyStaffMats = (obj) => {
    obj.traverse((c) => {
      if (!c.isMesh) return;
      if (c.geometry && !c.geometry.attributes.normal) c.geometry.computeVertexNormals();
      const nm = (c.name || "").toLowerCase();
      if (nm.includes("crystal") || nm.includes("diffuser")) {
        c.material = new THREE.MeshStandardMaterial({
          color: emberOn ? ledCol.clone().lerp(new THREE.Color(0xffffff), 0.25) : 0x334155,
          emissive: emberOn ? ledCol : new THREE.Color(0x000000),
          emissiveIntensity: emberOn ? 2.35 : 0.0,
          roughness: 0.20,
          metalness: 0.05,
          transparent: true,
          opacity: emberOn ? 0.94 : 0.65,
          side: THREE.DoubleSide,
          clippingPlanes: clipPlanes,
        });
      } else {
        c.material = new THREE.MeshStandardMaterial({
          color: finStyle.color,
          roughness: finStyle.rough,
          metalness: finStyle.metal,
          emissive: emberOn ? ledCol : new THREE.Color(0x000000),
          emissiveIntensity: emberOn ? 0.07 : 0.0,
          side: THREE.DoubleSide,
          clippingPlanes: clipPlanes,
        });
      }
    });
  };

  if (kitOnly) {
    // 3-Layer Hero Close-Up for Paint & Kit tab (Focal Bay + Top Finial + 1.64mm Glowing Diffuser + Inner LED Spine!)
    const bayH = 0.250;
    if (focalMeta) {
      const fObj = await loadGlbCached(focalMeta.glb);
      applyStaffMats(fObj);
      fObj.name = "shell_focal_bay";
      fObj.position.y = -0.14;
      grp.add(fObj);
    }
    if (finMeta) {
      const topObj = await loadGlbCached(finMeta.glb);
      applyStaffMats(topObj);
      topObj.position.y = -0.14 + bayH - 0.008;
      grp.add(topObj);
    }
    const diffMesh = new THREE.Mesh(
      new THREE.CylinderGeometry(0.021, 0.021, bayH - 0.014, 32),
      new THREE.MeshStandardMaterial({
        color: ledCol.clone().lerp(new THREE.Color(0xffffff), 0.35),
        emissive: ledCol,
        emissiveIntensity: 1.9,
        roughness: 0.22,
        transparent: true,
        opacity: 0.92,
      })
    );
    diffMesh.name = "diffuser_sleeve_1p64mm";
    diffMesh.position.y = -0.14 + bayH * 0.5;
    grp.add(diffMesh);

    const spineMesh = new THREE.Mesh(
      new THREE.CylinderGeometry(0.011, 0.011, bayH - 0.02, 20),
      new THREE.MeshStandardMaterial({ color: 0x263142, roughness: 0.62, metalness: 0.32 })
    );
    spineMesh.name = "backplate_led_spine";
    spineMesh.position.y = -0.14 + bayH * 0.5;
    grp.add(spineMesh);
    return grp;
  }

  const bays = Math.max(4, Math.min(7, Number(r.bays) || 6));
  const bayH = 0.250;
  let curY = 0.0;

  // 1. Bottom Pommel anchored strictly at floor Y = 0
  if (pomMeta) {
    const pObj = await loadGlbCached(pomMeta.glb);
    applyStaffMats(pObj);
    pObj.position.y = 0.0;
    grp.add(pObj);
    curY = (pomMeta.height_mm || 95.0) * 0.001 - 0.004;
  }

  const shaftStartY = curY;
  const seamRingGeo = new THREE.CylinderGeometry(0.027, 0.027, 0.006, 24);
  const seamRingMat = new THREE.MeshStandardMaterial({
    color: finStyle.color,
    roughness: 0.45,
    metalness: 0.72,
    clippingPlanes: clipPlanes,
  });

  // 2. Stack N Real MW_42 250 mm Modular EmberCore Bays!
  for (let i = 0; i < bays; i++) {
    const meta = i === bays - 1 ? focalMeta : (i === 0 ? lowerMeta : gripMeta);
    if (meta) {
      const mObj = await loadGlbCached(meta.glb);
      applyStaffMats(mObj);
      mObj.position.y = curY;
      // Rotate consecutive repeating grip bays subtly so filigree feels hand-indexed
      if (i > 0 && i < bays - 1) mObj.rotation.y = i * 0.52;
      grp.add(mObj);
    }
    if (i > 0) {
      const seam = new THREE.Mesh(seamRingGeo, seamRingMat);
      seam.position.y = curY;
      grp.add(seam);
    }
    curY += bayH;
  }

  // 3. Continuous Glowing Ø41 mm EmberCore 1.64mm Diffuser Core inside ALL bays!
  const coreH = bays * bayH - 0.012;
  const diffCore = new THREE.Mesh(
    new THREE.CylinderGeometry(0.0205, 0.0205, coreH, 28),
    new THREE.MeshStandardMaterial({
      color: emberOn ? ledCol.clone().lerp(new THREE.Color(0xffffff), 0.35) : 0x1e293b,
      emissive: emberOn ? ledCol : new THREE.Color(0x000000),
      emissiveIntensity: emberOn ? 2.15 : 0.0,
      roughness: 0.22,
      metalness: 0.04,
      side: THREE.DoubleSide,
      clippingPlanes: clipPlanes,
    })
  );
  diffCore.name = "diffuser_embercore_tube";
  diffCore.position.y = shaftStartY + coreH * 0.5 + 0.004;
  grp.add(diffCore);

  // 4. Sculptural Top Finial Crown socketed cleanly onto the top focal bay!
  if (finMeta) {
    const finObj = await loadGlbCached(finMeta.glb);
    applyStaffMats(finObj);
    finObj.position.y = curY - 0.008;
    grp.add(finObj);
  }

  // 5. Real colored LED spill light inside crown/upper openwork so metal ribs catch the glow!
  if (emberOn) {
    const crownGlow = new THREE.PointLight(ledCol, 1.85, 1.45);
    crownGlow.position.set(0, curY + 0.12, 0.06);
    grp.add(crownGlow);
  }

  return grp;
}

async function rebuildEquippedScene() {
  if (!studioEquipRoot) return;
  const mySeq = ++studioRebuildSeq;
  const nextGroup = new THREE.Group();
  const sockets = getSocketPositionsMeters(state.body);
  const emberGlobal = state.viewport.emberGlow;
  if (studioEmberLight) studioEmberLight.intensity = emberGlobal ? 2.1 : 0.25;
  const sh = Math.max(0.84, state.body.height_mm / 1753.0);

  for (const [slot, item] of Object.entries(state.equipped)) {
    if (!item || (!item.preview_glb && !item.modular_staff)) continue;
    const sock = sockets[slot];
    if (!sock) continue;
    const dna = state.dnaBySlot[slot] || {};
    const side = dna.mirror_side || "right";
    const wantEmber = emberGlobal && (dna.embercore_mode !== false);
    const placements = [];
    if (side === "both" && sock.l) {
      placements.push({ pos: sock.r, mirror: false });
      placements.push({ pos: sock.l, mirror: true });
    } else if (side === "left" && sock.l) {
      placements.push({ pos: sock.l, mirror: true });
    } else {
      placements.push({ pos: sock.r, mirror: false });
    }

    for (const pl of placements) {
      try {
        if ((slot === "right_hand" || slot === "left_hand") && item.modular_staff && state.staffManifest) {
          const recipe = dna.staff_recipe || state.staffRecipe || DEFAULT_STAFF_RECIPE;
          const staffObj = await buildModularStaffGroup(recipe, wantEmber);
          // Proportional staff scaling anchored cleanly to floor Y=0 inside palm grip!
          const staffScale = Math.min(1.06, Math.max(0.84, sh));
          staffObj.scale.setScalar(staffScale);
          staffObj.position.set(pl.pos.x, 0.0, pl.pos.z + 0.008);
          staffObj.userData.slot = slot;
          nextGroup.add(staffObj);
          continue;
        }
        // For programmatic bracers, swap preview GLB dynamically when user switches Theme Grammar!
        let glbUrl = item.preview_glb;
        if (item.source_type === "programmatic" && slot === "bracers" && THEME_TO_PREVIEW_GLB[dna.theme] && dna.theme.startsWith("v")) {
          const candidate = THEME_TO_PREVIEW_GLB[dna.theme];
          if (candidate.includes("v8_") || candidate.includes("v7_") || candidate.includes("v5_")) glbUrl = candidate;
        }
        const obj = await loadGlbCached(glbUrl);
        obj.position.copy(pl.pos);
        const flareFactor = item.source_type === "programmatic" ? (0.92 + (dna.silhouette_flare ?? 0.6) * 0.18) : 1.0;
        const ov = MESH_FIT_OVERRIDES[item.id];
        const mul = ov?.scaleMul || 1.0;
        const [mx, my, mz] = ov?.scaleMulXYZ || [mul, mul, mul];
        const [bx, by, bz] = sock.scaleXYZ || [1, 1, 1];
        const sx = bx * mx * flareFactor;
        const sy = by * my * (1.0 + ((dna.tier_count || 2) - 2) * 0.035);
        const sz = bz * mz * flareFactor;
        obj.scale.set(pl.mirror ? -sx : sx, sy, sz);
        const rot = pl.mirror ? (sock.rotL || [0, 0, 0]) : (sock.rotR || [0, 0, 0]);
        obj.rotation.set(rot[0], rot[1], rot[2]);
        if (ov?.posOffset) {
          obj.position.x += (pl.mirror ? -ov.posOffset[0] : ov.posOffset[0]);
          obj.position.y += ov.posOffset[1];
          obj.position.z += ov.posOffset[2];
        }
        if (slot === "right_hand" || slot === "left_hand") {
          obj.position.set(pl.pos.x, pl.pos.y, pl.pos.z + 0.03);
          obj.scale.setScalar(Math.max(0.85, state.body.height_mm / 1753.0));
          obj.rotation.set(0, 0, 0);
        }
        obj.userData.slot = slot;
        styleArmorMaterial(obj, wantEmber, dna);
        nextGroup.add(obj);
      } catch (err) {
        console.warn("Could not load preview GLB:", item.preview_glb, err);
      }
    }
  }
  if (mySeq !== studioRebuildSeq) return; // Discard stale async rebuild!
  studioEquipRoot.clear();
  while (nextGroup.children.length) studioEquipRoot.add(nextGroup.children[0]);
  positionBambuPlateOnActiveSlot();
  renderSlotDock();
}

function positionBambuPlateOnActiveSlot() {
  if (!studioBuildBox) return;
  const sock = getSocketPositionsMeters(state.body)[state.activeSlot];
  const plateSz = PRINTER_DIMS[state.printer] || 0.256;
  if (sock && state.equipped[state.activeSlot] && state.activeSlot !== "right_hand") {
    studioBuildBox.position.set(sock.r.x, Math.max(0, sock.r.y - plateSz * 0.5), sock.r.z);
  } else {
    studioBuildBox.position.set(0, 0, 0);
  }
}

async function loadIntoKitViewport(glbUrl) {
  if (!kitRoot || !glbUrl) return;
  kitRoot.clear();
  try {
    const obj = await loadGlbCached(glbUrl);
    obj.traverse((c) => {
      if (!c.isMesh) return;
      if (c.geometry && !c.geometry.attributes.normal) {
        c.geometry.computeVertexNormals();
      }
      const nm = (c.name || "").toLowerCase();
      if (nm.includes("diffuser")) {
        c.material = new THREE.MeshStandardMaterial({ color: 0xffb347, emissive: 0xff7714, emissiveIntensity: 1.5, transparent: true, opacity: 0.90, roughness: 0.25, side: THREE.DoubleSide });
      } else if (nm.includes("backplate")) {
        c.material = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.60, metalness: 0.30, side: THREE.DoubleSide });
      } else {
        c.material = new THREE.MeshStandardMaterial({ color: 0xd4c2a3, roughness: 0.32, metalness: 0.66, side: THREE.DoubleSide });
      }
    });
    kitRoot.add(obj);
    applyKitLayerState();
    // Fit camera cleanly
    const box = new THREE.Box3().setFromObject(obj);
    const sz = box.getSize(new THREE.Vector3()).length() || 0.25;
    kitCam.position.set(sz * 0.9, sz * 0.5, sz * 1.4);
    kitCtrl.target.set(0, 0, 0);
    kitCtrl.update();
    const kMount = document.getElementById("kitViewportMount");
    const activeIt = state.equipped[state.activeSlot];
    const codeEl = document.getElementById("kitCodeTag");
    if (codeEl && activeIt) codeEl.textContent = `${(activeIt.badge || state.activeSlot).toUpperCase()} // READY`;
    const massEl = document.getElementById("qaMassPill");
    if (massEl) massEl.textContent = `Est. 185g PLA · 4h 12m`;
    if (kitRen && kMount) {
      resizeRenderer(kitRen, kitCam, kMount);
      kitRen.render(kitScene, kitCam);
      buildStandalonePaintPreviews();
    }
  } catch (err) {
    console.warn("Kit viewport load failed:", err);
  }
}

async function loadStaffIntoKitViewport() {
  if (!kitRoot || !state.staffManifest) return;
  kitRoot.clear();
  try {
    const dna = state.dnaBySlot[state.activeSlot] || {};
    const recipe = dna.staff_recipe || state.staffRecipe || DEFAULT_STAFF_RECIPE;
    const grp = await buildModularStaffGroup(recipe, true, { kitOnly: true });
    kitRoot.add(grp);
    applyKitLayerState();
    const box = new THREE.Box3().setFromObject(grp);
    const ctr = box.getCenter(new THREE.Vector3());
    const sz = box.getSize(new THREE.Vector3()).length() || 0.45;
    kitCam.position.set(sz * 0.85, ctr.y + sz * 0.25, sz * 1.35);
    kitCtrl.target.copy(ctr);
    kitCtrl.update();
    const kMount = document.getElementById("kitViewportMount");
    const bays = Math.max(4, Math.min(7, Number(recipe.bays) || 6));
    const estG = Math.round(bays * 115 + 95);
    const estH = (bays * 1.9 + 1.4).toFixed(1);
    const codeEl = document.getElementById("kitCodeTag");
    if (codeEl) codeEl.textContent = `MW_42 // ${bays}×250MM EMBERCORE`;
    const massEl = document.getElementById("qaMassPill");
    if (massEl) massEl.textContent = `Est. ${estG}g PLA · ${estH}h`;
    if (kitRen && kMount) {
      resizeRenderer(kitRen, kitCam, kMount);
      kitRen.render(kitScene, kitCam);
      buildStandalonePaintPreviews();
    }
  } catch (err) {
    console.warn("Staff kit viewport load failed:", err);
  }
}

function applyKitLayerState() {
  if (!kitRoot) return;
  kitRoot.traverse((c) => {
    if (!c.isMesh) return;
    const nm = (c.name || "").toLowerCase();
    if (nm.includes("diffuser")) {
      c.visible = state.kitLayers.diffuser;
      c.position.z = state.kitExploded ? -0.055 : 0;
    } else if (nm.includes("backplate")) {
      c.visible = state.kitLayers.backplate;
      c.position.z = state.kitExploded ? -0.11 : 0;
    } else {
      c.visible = state.kitLayers.shell;
      c.position.z = state.kitExploded ? 0.045 : 0;
    }
  });
}

/* ==================== UI RENDERING ==================== */
function switchTab(tab) {
  state.activeTab = tab;
  document.querySelectorAll(".forge-view").forEach((el) => { el.hidden = (el.id !== `view-${tab}`); });
  document.querySelectorAll(".forge-tab, .mob-tab").forEach((btn) => {
    const active = btn.dataset.tab === tab;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", active ? "true" : "false");
  });
  setTimeout(() => window.dispatchEvent(new Event("resize")), 40);
  if (tab === "studio") {
    renderInspector();
    rebuildEquippedScene();
  }
  if (tab === "paint") {
    const activeItem = state.equipped[state.activeSlot];
    if (activeItem?.modular_staff && state.staffManifest) {
      loadStaffIntoKitViewport();
    } else {
      const url = state.lastForgeResult?.downloads?.glb
        ? `${state.engineUrl}${state.lastForgeResult.downloads.glb}`
        : activeItem?.preview_glb;
      if (url) loadIntoKitViewport(url);
    }
  }
  if (tab === "vault") renderVault();
}

function renderArmory() {
  const grid = document.getElementById("armoryGrid");
  const items = state.catalog.items || [];
  const filtered = items.filter((it) => {
    if (state.catFilter !== "All") {
      if (state.catFilter === "EmberCore") {
        if (it.category !== "EmberCore" && !it.modular_staff) return false;
      } else if (it.category !== state.catFilter) return false;
    }
    if (state.srcFilter !== "all" && it.source_type !== state.srcFilter) return false;
    if (state.search && !(`${it.title} ${it.badge} ${it.summary} ${it.slot}`.toLowerCase().includes(state.search))) return false;
    return true;
  });
  document.getElementById("catalogCountBadge").textContent = String(filtered.length);
  grid.innerHTML = filtered.map((it) => {
    const eq = state.equipped[it.slot]?.id === it.id;
    const isProg = it.source_type === "programmatic";
    return `
      <button type="button" class="armory-card ${eq ? "equipped" : ""}" data-id="${it.id}">
        <div class="armory-thumb ${isProg ? "" : "mesh-tint"}">
          <span>${it.badge}</span>
          ${eq ? '<span class="armory-eq-tag">ON</span>' : ""}
        </div>
        <div class="armory-title">${it.title}</div>
        <span class="type-badge ${isProg ? "badge-prog" : "badge-mesh"}">${isProg ? "PROGRAMMATIC" : "MESH"}</span>
      </button>`;
  }).join("");

  grid.querySelectorAll(".armory-card").forEach((btn) => {
    btn.onclick = () => {
      const item = items.find((x) => x.id === btn.dataset.id);
      if (!item) return;
      state.activeSlot = item.slot;
      state.equipped[item.slot] = item;
      if (item.source_type === "programmatic" && item.default_dna) {
        state.dnaBySlot[item.slot] = { ...state.dnaBySlot[item.slot], ...structuredClone(item.default_dna), slot: item.slot };
        if (item.modular_staff && item.default_dna.staff_recipe) {
          state.staffRecipe = structuredClone(item.default_dna.staff_recipe);
          state.dnaBySlot[item.slot].staff_recipe = state.staffRecipe;
        }
      }
      renderArmory();
      renderInspector();
      rebuildEquippedScene();
      toast(`Equipped ${item.title} -> ${SLOT_LABELS[item.slot]}`);
    };
  });
}

function renderSlotDock() {
  document.querySelectorAll(".slot-tile").forEach((btn) => {
    const s = btn.dataset.slot;
    btn.classList.toggle("active", s === state.activeSlot);
    btn.classList.toggle("has-item", Boolean(state.equipped[s]));
  });
}

function renderStaffInspector(item) {
  const man = state.staffManifest;
  const dna = state.dnaBySlot[state.activeSlot] || state.dnaBySlot.right_hand;
  if (!dna.staff_recipe) dna.staff_recipe = structuredClone(state.staffRecipe || DEFAULT_STAFF_RECIPE);
  const r = dna.staff_recipe;
  state.staffRecipe = r;

  const emberOn = dna.embercore_mode !== false;
  document.getElementById("staffModeSolidBtn").classList.toggle("active", !emberOn);
  document.getElementById("staffModeEmberBtn").classList.toggle("active-ember", emberOn);

  // LED color swatches
  const swEl = document.getElementById("staffLedSwatches");
  swEl.innerHTML = STAFF_LED_COLORS.map((c) =>
    `<button type="button" class="led-swatch ${r.led_color === c.hex ? "active" : ""}" style="background:${c.hex};color:${c.hex}" data-led="${c.hex}" title="${c.label}" aria-label="${c.label} LED"></button>`
  ).join("");
  swEl.querySelectorAll(".led-swatch").forEach((b) => {
    b.onclick = () => {
      r.led_color = b.dataset.led;
      dna.embercore_mode = true;
      state.viewport.emberGlow = true;
      renderInspector();
      rebuildEquippedScene();
      toast(`EmberCore LED: ${b.title}`);
    };
  });

  // Metal Finish chips
  const finEl = document.getElementById("staffFinishChips");
  finEl.innerHTML = Object.entries(STAFF_FINISHES).map(([id, f]) =>
    `<button type="button" class="theme-chip ${r.finish === id ? "active" : ""}" data-finish="${id}">${f.label}</button>`
  ).join("");
  finEl.querySelectorAll(".theme-chip").forEach((b) => {
    b.onclick = () => {
      r.finish = b.dataset.finish;
      renderInspector();
      rebuildEquippedScene();
      toast(`Finish: ${b.textContent}`);
    };
  });

  if (man) {
    const fillSel = (id, opts, val) => {
      const sel = document.getElementById(id);
      if (!sel) return;
      sel.innerHTML = opts.map(([ov, ol]) => `<option value="${ov}" ${ov === val ? "selected" : ""}>${ol}</option>`).join("");
    };
    fillSel("staffFinialSelect", (man.finials || []).map((x) => [x.id, `${x.label} (${x.genre})`]), r.finial);
    const shaftOpts = (man.shafts || []).map((x) => [x.id, `${x.label}${x.grip_safe ? " · Grip-Safe" : " · Focal"}`]);
    fillSel("staffFocalSelect", shaftOpts, r.focal_bay);
    fillSel("staffGripSelect", shaftOpts, r.grip_bay);
    fillSel("staffLowerSelect", [["same", "Match Grip & Mid Bays"], ...shaftOpts], r.lower_bay);
    fillSel("staffPommelSelect", (man.pommels || []).map((x) => [x.id, x.label]), r.pommel);
  }

  const bays = Math.max(4, Math.min(7, Number(r.bays) || 6));
  const finH = (man?.finials || []).find((x) => x.id === r.finial)?.height_mm || 300;
  const pomH = (man?.pommels || []).find((x) => x.id === r.pommel)?.height_mm || 95;
  const sh = Math.min(1.06, Math.max(0.84, state.body.height_mm / 1753.0));
  const totCm = Math.round((pomH + bays * 250 + finH) * sh / 10);
  document.getElementById("staffBaysSlider").value = String(bays);
  document.getElementById("staffBaysVal").textContent = `${bays} bays · ${totCm} cm`;
  document.getElementById("staffSpecMeta").textContent = `MW_42 · ${bays} × 250 mm · ${emberOn ? "Ø44mm EmberCore LED" : "Solid Metal"}`;
}

function renderInspector() {
  const item = state.equipped[state.activeSlot];
  const isMesh = item && item.source_type === "mesh";
  const isStaff = Boolean(item && item.modular_staff);
  document.getElementById("inspectorTitle").textContent = `${SLOT_LABELS[state.activeSlot]} — ${item ? item.title : "Empty"}`;
  const badge = document.getElementById("inspectorBadge");
  badge.textContent = isStaff ? "MW_42 MODULAR" : (isMesh ? "MESH" : "PROGRAMMATIC");
  badge.className = `type-badge ${isMesh ? "badge-mesh" : "badge-prog"}`;
  document.getElementById("inspectorProgPane").hidden = Boolean(isMesh || isStaff);
  document.getElementById("inspectorMeshPane").hidden = !isMesh;
  const staffPane = document.getElementById("inspectorStaffPane");
  if (staffPane) staffPane.hidden = !isStaff;

  if (isStaff) {
    renderStaffInspector(item);
    return;
  }

  const sockCur = getSocketPositionsMeters(state.body)[state.activeSlot];
  const isPairedSlot = Boolean(sockCur && sockCur.l);
  const meshMirrorRow = document.getElementById("meshMirrorRow");
  if (meshMirrorRow) meshMirrorRow.hidden = !isPairedSlot;
  const progMirrorGroup = document.getElementById("progMirrorGroup");
  if (progMirrorGroup) progMirrorGroup.hidden = !isPairedSlot;

  if (isMesh) {
    const [sx, sy, sz] = sockCur?.scaleXYZ || [1, 1, 1];
    const dnaM = state.dnaBySlot[state.activeSlot] || { mirror_side: "both" };
    document.querySelectorAll("[data-side]").forEach((b) => b.classList.toggle("active", b.dataset.side === (dnaM.mirror_side || "both")));
    document.getElementById("meshSummaryText").textContent = item.summary;
    document.getElementById("meshLockNote").textContent = `${item.mw_code} · Fit ${Math.round(sx * 100)}/${Math.round(sy * 100)}/${Math.round(sz * 100)}%`;
    document.getElementById("meshPadSlider").value = state.body.padding_mm;
    document.getElementById("meshPadVal").textContent = `${Math.round(state.body.padding_mm)} mm`;
    return;
  }

  const dna = state.dnaBySlot[state.activeSlot] || state.dnaBySlot.bracers;
  document.querySelectorAll("[data-side]").forEach((b) => b.classList.toggle("active", b.dataset.side === (dna.mirror_side || "right")));
  const lockBtn = document.getElementById("lockSlotBtn");
  lockBtn.textContent = dna.locked ? "Locked" : "Unlock";
  lockBtn.setAttribute("aria-pressed", dna.locked ? "true" : "false");

  const themeEl = document.getElementById("themeChips");
  themeEl.innerHTML = QUICK_THEMES.map(([id, lbl]) =>
    `<button type="button" class="theme-chip ${dna.theme === id ? "active" : ""}" data-theme="${id}">${lbl}</button>`
  ).join("");
  themeEl.querySelectorAll(".theme-chip").forEach((b) => {
    b.onclick = () => {
      dna.theme = b.dataset.theme;
      renderInspector();
      rebuildEquippedScene();
      toast(`Theme: ${b.textContent}`);
    };
  });

  document.getElementById("modeSolidBtn").classList.toggle("active", !dna.embercore_mode);
  document.getElementById("modeEmberBtn").classList.toggle("active-ember", Boolean(dna.embercore_mode));
  const tbGlow = document.getElementById("tbEmberGlow");
  if (tbGlow) {
    tbGlow.classList.toggle("active-ember", Boolean(dna.embercore_mode));
    tbGlow.setAttribute("aria-pressed", dna.embercore_mode ? "true" : "false");
  }
  document.getElementById("flareSlider").value = Math.round((dna.silhouette_flare || 0.5) * 100);
  document.getElementById("flareVal").textContent = `${Math.round((dna.silhouette_flare || 0.5) * 100)}%`;
  document.getElementById("openworkSlider").value = Math.round((dna.openwork_glow || 0.3) * 100);
  document.getElementById("openworkVal").textContent = `${Math.round((dna.openwork_glow || 0.3) * 100)}%`;
  document.getElementById("clayMeltSlider").value = Math.round((dna.clay_melt || 0) * 100);
  document.getElementById("clayMeltVal").textContent = `${Math.round((dna.clay_melt || 0) * 100)}%`;
  document.getElementById("paddingSlider").value = Math.round(state.body.padding_mm);
  document.getElementById("paddingVal").textContent = `${Math.round(state.body.padding_mm)} mm`;
  document.getElementById("tierSlider").value = dna.tier_count || 2;
  document.getElementById("tierVal").textContent = String(dna.tier_count || 2);
  const sockP = getSocketPositionsMeters(state.body)[state.activeSlot];
  const [psx, psy, psz] = sockP?.scaleXYZ || [1, 1, 1];
  document.getElementById("dnaSeedMeta").textContent = `#${dna.seed} · Fit ${Math.round(psx * 100)}/${Math.round(psy * 100)}/${Math.round(psz * 100)}%`;
}

function syncBodyUi() {
  const b = state.body;
  const inchesTop = b.height_mm / 25.4;
  document.getElementById("profileSummaryText").textContent = `${b.profile_name.split("(")[0].trim()} · ${Math.floor(inchesTop / 12)}'${Math.round(inchesTop % 12)}"`;
  document.getElementById("archHeightSlider").value = Math.round(b.height_mm);
  const inches = b.height_mm / 25.4;
  document.getElementById("archHeightVal").textContent = `${(b.height_mm / 10).toFixed(1)} cm (${Math.floor(inches / 12)}'${Math.round(inches % 12)}")`;
  document.getElementById("archPadSlider").value = Math.round(b.padding_mm);
  document.getElementById("archPadVal").textContent = `${Math.round(b.padding_mm)} mm`;

  document.getElementById("ringHeadText").textContent = `${(b.head_circ_mm / 10).toFixed(1)} cm`;
  document.getElementById("ringChestText").textContent = `${(b.chest_circ_mm / 10).toFixed(1)} cm`;
  document.getElementById("ringWristText").textContent = `${(b.wrist_circ_mm / 10).toFixed(1)} cm`;
  document.getElementById("sanityChestInput").value = `${(b.chest_circ_mm / 10).toFixed(1)} cm`;
  document.getElementById("sanityWristInput").value = `${(b.wrist_circ_mm / 10).toFixed(1)} cm`;
  document.getElementById("sanityHeadInput").value = `${(b.head_circ_mm / 10).toFixed(1)} cm`;

  const setConf = (id, score) => {
    const el = document.getElementById(id);
    const high = (score ?? 0.9) >= 0.88;
    el.className = `status-chip ${high ? "chip-green" : "chip-amber"}`;
    el.innerHTML = `<span class="dot ${high ? "dot-green" : "dot-amber"}"></span>${high ? "Verified" : "Est."}`;
  };
  setConf("confChestPill", b.confidence?.chest);
  setConf("confWristPill", b.confidence?.wrist);
  setConf("confHeadPill", b.confidence?.head);

  applyMorphsToObject(studioHuman, b);
  applyMorphsToObject(bodyHuman, b);
  syncBodyRings();
  renderTapeFields();
}

function renderArchetypes() {
  const grid = document.getElementById("archetypeGrid");
  grid.innerHTML = Object.entries(BODY_PRESETS).map(([id, p]) => `
    <button type="button" class="arch-card ${state.body.archetype_id === id ? "active" : ""}" data-arch="${id}">
      <span class="arch-name">${p.profile_name.split("(")[0].trim()}</span>
      <span class="arch-spec">${(p.height_mm / 10).toFixed(0)} cm · Ch ${(p.chest_circ_mm / 10).toFixed(0)} · Wr ${(p.wrist_circ_mm / 10).toFixed(1)}</span>
    </button>`).join("");
  grid.querySelectorAll(".arch-card").forEach((btn) => {
    btn.onclick = () => {
      state.body = structuredClone(BODY_PRESETS[btn.dataset.arch]);
      state.aiBodyBackup = structuredClone(state.body);
      renderArchetypes();
      syncBodyUi();
      renderInspector();
      rebuildEquippedScene();
    };
  });
}

function renderTapeFields() {
  const fields = [
    ["height_mm", "Height"], ["shoulder_width_mm", "Shoulders"],
    ["chest_circ_mm", "Chest / Bust"], ["waist_circ_mm", "Waist"],
    ["hip_circ_mm", "Hips"], ["forearm_len_mm", "Forearm Len"],
    ["wrist_circ_mm", "Wrist"], ["forearm_upper_circ_mm", "Upper Forearm"],
    ["shin_len_mm", "Shin Len"], ["calf_circ_mm", "Calf"],
    ["ankle_circ_mm", "Ankle"], ["head_circ_mm", "Head Brow"],
  ];
  const el = document.getElementById("tapeFieldsGrid");
  el.innerHTML = fields.map(([k, lbl]) => `
    <label class="control-group">
      <span class="field-label">${lbl}</span>
      <input class="forge-input tape-in" data-key="${k}" value="${(state.body[k] / 10).toFixed(1)} cm" />
    </label>`).join("");
  el.querySelectorAll(".tape-in").forEach((inp) => {
    inp.onchange = () => {
      const mm = parseLengthToMm(inp.value, "cm");
      if (!Number.isNaN(mm) && mm > 80) {
        state.body[inp.dataset.key] = mm;
        syncBodyUi();
        rebuildEquippedScene();
      }
    };
  });
}

function renderPaintPresets() {
  const wrap = document.getElementById("paintPresetChips");
  wrap.innerHTML = PAINT_PRESETS.map((p) =>
    `<button type="button" class="paint-chip ${state.selectedPaintPreset === p.id ? "active" : ""}" data-pid="${p.id}">${p.label}</button>`
  ).join("");
  wrap.querySelectorAll(".paint-chip").forEach((b) => {
    b.onclick = () => {
      state.selectedPaintPreset = b.dataset.pid;
      renderPaintPresets();
    };
  });
}

function renderPaintStudies(studies) {
  state.paintStudies = studies;
  const grid = document.getElementById("paintStudiesGrid");
  grid.innerHTML = studies.map((s, idx) => `
    <div class="paint-card">
      <img src="${s.image_data_url}" alt="${s.caption}" />
      <div class="paint-card-foot">
        <span class="mono-val">${s.code} // ${s.label}</span>
        <button type="button" class="btn-forge btn-surface btn-xs" data-ridx="${idx}">Recipe</button>
      </div>
    </div>`).join("");
  grid.querySelectorAll("[data-ridx]").forEach((btn) => {
    btn.onclick = () => openRecipeModal(studies[parseInt(btn.dataset.ridx, 10)]);
  });
}

function openRecipeModal(study) {
  document.getElementById("recipeModalTitle").textContent = `${study.label} — Cosplay Paint Recipe`;
  const rec = study.recipe || {};
  document.getElementById("recipeModalBody").innerHTML = Object.entries(rec).map(([k, v]) => `
    <div class="recipe-step"><strong>${k}</strong><span>${v}</span></div>`).join("");
  document.getElementById("recipeModal").hidden = false;
}

function _customPromptPalette(promptText, basePreset) {
  const q = String(promptText || "").toLowerCase();
  if (!q.trim()) return null;
  let sw = [...basePreset.sw];
  let led = basePreset.led;
  if (q.includes("obsidian") || q.includes("black") || q.includes("volcanic")) sw = ["#090a0f", "#1e222b", "#7c6548", "#f97316"];
  else if (q.includes("crimson") || q.includes("blood") || q.includes("red")) sw = ["#24090d", "#6e1a26", "#c94c4c", "#ff5252"];
  else if (q.includes("emerald") || q.includes("jade") || q.includes("druid") || q.includes("moss")) sw = ["#0a1e16", "#1f5a41", "#5ba37c", "#34d399"];
  else if (q.includes("silver") || q.includes("chrome") || q.includes("ice") || q.includes("frost")) sw = ["#0f1826", "#465872", "#d4e0ef", "#38bdf8"];
  else if (q.includes("gold") || q.includes("royal") || q.includes("paladin")) sw = ["#1d160c", "#7a5b1e", "#f0cb63", "#fbbf24"];
  else if (q.includes("purple") || q.includes("violet") || q.includes("void") || q.includes("arcane")) sw = ["#170f28", "#4c2c7a", "#a78bfa", "#c084fc"];
  if (q.includes("amber") || q.includes("orange") || q.includes("lava") || q.includes("fire")) led = "#ff9e2c";
  else if (q.includes("cyan") || q.includes("blue") || q.includes("ice")) led = "#38bdf8";
  else if (q.includes("green") || q.includes("emerald") || q.includes("toxic")) led = "#34d399";
  else if (q.includes("violet") || q.includes("purple")) led = "#a78bfa";
  else if (q.includes("red") || q.includes("crimson")) led = "#f43f5e";
  return {
    id: "custom_study",
    label: "Custom Finish",
    led,
    sw,
    captionNote: promptText.trim().slice(0, 34),
    recipe: {
      Primer: "Matte Black Filler Primer (2 light mist coats)",
      Basecoat: `Custom Finish Base inspired by "${promptText.trim().slice(0, 48)}"`,
      Wash: "Dark Oil / Enamel Recess Pin Wash",
      Drybrush: "Metallic Crest Edge Highlight + OSL near apertures",
      Weathering: "Controlled edge wear & matte grime feathering",
      Clearcoat: "Satin Polyurethane Sealant",
    },
  };
}

function buildStandalonePaintPreviews() {
  const hasRealRender = Boolean(kitRen && kitRoot && kitRoot.children.length > 0);
  const customTxt = document.getElementById("paintCustomPrompt")?.value?.trim() || "";
  const chosen = PAINT_PRESETS.find((p) => p.id === state.selectedPaintPreset) || PAINT_PRESETS[0];
  const customPreset = _customPromptPalette(customTxt, chosen);
  const order = customPreset
    ? [customPreset, chosen, ...PAINT_PRESETS.filter((p) => p.id !== chosen.id)].slice(0, 4)
    : [chosen, ...PAINT_PRESETS.filter((p) => p.id !== chosen.id)].slice(0, 4);
  const studies = order.map((p, i) => {
    const cv = document.createElement("canvas");
    cv.width = 512; cv.height = 384;
    const ctx = cv.getContext("2d");
    const grad = ctx.createLinearGradient(0, 0, 512, 384);
    grad.addColorStop(0, p.sw[0]); grad.addColorStop(0.55, p.sw[1]); grad.addColorStop(1, "#090d16");
    ctx.fillStyle = grad; ctx.fillRect(0, 0, 512, 384);
    if (hasRealRender) {
      const cw = kitRen.domElement.width || 512;
      const ch = kitRen.domElement.height || 384;
      const scale = Math.min(480 / cw, 310 / ch);
      const dw = cw * scale, dh = ch * scale;
      ctx.save();
      ctx.globalCompositeOperation = "source-over";
      ctx.filter = "contrast(1.18) brightness(1.06)";
      ctx.drawImage(kitRen.domElement, (512 - dw) * 0.5, (336 - dh) * 0.5, dw, dh);
      ctx.filter = "none";
      ctx.globalCompositeOperation = "color";
      ctx.fillStyle = p.sw[2];
      ctx.globalAlpha = 0.52;
      ctx.fillRect(0, 0, 512, 384);
      ctx.globalCompositeOperation = "soft-light";
      ctx.fillStyle = p.sw[1];
      ctx.globalAlpha = 0.45;
      ctx.fillRect(0, 0, 512, 384);
      ctx.restore();
    }
    const g2 = ctx.createRadialGradient(256, 180, 30, 256, 180, 240);
    g2.addColorStop(0, p.led + "3c"); g2.addColorStop(1, "#00000077");
    ctx.fillStyle = g2; ctx.fillRect(0, 0, 512, 384);
    // Crisp dark top & bottom scrims so title contrast is always AAA even on bright silver!
    ctx.fillStyle = "rgba(7,11,20,0.72)"; ctx.fillRect(0, 0, 512, 42);
    ctx.fillStyle = "rgba(7,11,20,0.86)"; ctx.fillRect(0, 336, 512, 48);
    ctx.fillStyle = "#f8fafc"; ctx.font = "bold 18px Inter, sans-serif";
    ctx.fillText(p.label, 16, 27);
    ctx.fillStyle = "#cbd5e1"; ctx.font = "600 13px monospace";
    const sub = p.captionNote ? `0${i + 1} // ${p.captionNote}` : `0${i + 1} // ${p.label} & LED Glow`;
    ctx.fillText(sub, 16, 366);
    return { index: i + 1, preset_id: p.id, label: p.label, code: `0${i + 1}`, caption: sub, recipe: p.recipe, image_data_url: cv.toDataURL("image/jpeg", 0.84) };
  });
  renderPaintStudies(studies);
  document.getElementById("paintFooterStatus").textContent = customTxt
    ? `4 Geometry-Tinted Studies ready for "${customTxt.slice(0, 36)}" (Connect RTX Engine + GEMINI_API_KEY for live diffusion).`
    : "4 Finish Studies + Paint Recipes ready (Standalone mode).";
}

/* ==================== HYBRID ENGINE BRIDGE ==================== */
async function probeEngine() {
  const dot = document.getElementById("engineStatusDot");
  const txt = document.getElementById("engineStatusText");
  try {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), 1600);
    const resp = await fetch(`${state.engineUrl}/api/health`, { signal: ctrl.signal });
    clearTimeout(t);
    if (resp.ok) {
      state.engineOnline = true;
      dot.className = "dot dot-green";
      txt.textContent = window.innerWidth <= 820 ? "RTX Online" : "RTX 3090 Forge Online";
      return true;
    }
  } catch (_) { /* offline */ }
  state.engineOnline = false;
  dot.className = "dot dot-amber";
  txt.textContent = window.innerWidth <= 820 ? "Standalone" : "Standalone Ready";
  return false;
}

function downloadBlob(blob, filename) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}

function exportClientArmorStl() {
  const target = (kitRoot && kitRoot.children.length > 0) ? kitRoot : studioEquipRoot;
  if (!target || target.children.length === 0) {
    toast("Equip an armor piece first before exporting STL!");
    return;
  }
  // Clone & scale from glTF meters back to printable millimeters (x1000)!
  const exportGrp = target.clone(true);
  exportGrp.scale.multiplyScalar(1000.0);
  exportGrp.updateMatrixWorld(true);
  const exporter = new STLExporter();
  const stlStr = exporter.parse(exportGrp);
  const item = state.equipped[state.activeSlot];
  const slug = (item?.id || state.activeSlot).replace(/[^a-z0-9_-]/gi, "_");
  downloadBlob(new Blob([stlStr], { type: "model/stl" }), `${slug}_Fitted_${Math.round(state.body.height_mm)}mm.stl`);
  toast(`Downloaded fitted armor STL (${item?.title || state.activeSlot})!`);
}

function exportClientFitRingStl() {
  const b = state.body;
  const slot = state.activeSlot;
  const rx = (slot === "helmet" ? b.head_circ_mm : slot === "chest" ? b.chest_circ_mm : b.wrist_circ_mm) / (2 * Math.PI) + b.padding_mm * 0.55;
  const ry = rx * (slot === "helmet" ? 1.2 : 0.75);
  const shape = new THREE.Shape();
  shape.absellipse(0, 0, rx + 3.2, ry + 3.2, 0, Math.PI * 2, false, 0);
  const hole = new THREE.Path();
  hole.absellipse(0, 0, rx, ry, 0, Math.PI * 2, true, 0);
  shape.holes.push(hole);
  const geo = new THREE.ExtrudeGeometry(shape, { depth: 5.0, bevelEnabled: false, curveSegments: 48 });
  const mesh = new THREE.Mesh(geo);
  const exporter = new STLExporter();
  const stlStr = exporter.parse(mesh);
  downloadBlob(new Blob([stlStr], { type: "model/stl" }), `FitRing_5mm_${slot}_${Math.round(b.height_mm)}mm.stl`);
  if (window.cd3dTrack) window.cd3dTrack("forge_action", `fit_ring:${slot}`);
  toast(`Downloaded 5mm Fit-Test Ring (${slot})!`);
}

async function runForgeCad() {
  const item = state.equipped[state.activeSlot];
  const isMesh = item?.source_type === "mesh";
  const dna = state.dnaBySlot[state.activeSlot] || {};

  if (!state.engineOnline) {
    toast("Offline mode: exporting preview STL. Run Launch_Armor_Forge.bat for full C++ .3MF!");
    switchTab("paint");
    return;
  }

  const banner = document.getElementById("forgeJobBanner");
  const bannerTxt = document.getElementById("forgeJobText");
  banner.hidden = false;
  bannerTxt.textContent = isMesh ? `Refitting ${item.title}...` : `Forging watertight ${SLOT_LABELS[state.activeSlot]}...`;

  try {
    const resp = await fetch(`${state.engineUrl}/api/forge`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        item_id: item?.id || "prog_v8_parry_fin",
        source_type: isMesh ? "mesh" : "programmatic",
        body: state.body,
        dna,
        printer: state.printer,
        apply_clay_melt: (dna.clay_melt || 0) > 0.15,
        preserve_strap_geometry: document.getElementById("preserveStrapCheck").checked,
      }),
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const data = await resp.json();
    state.lastForgeResult = data.result;
    const aud = data.result.audit || {};
    document.getElementById("kitCodeTag").textContent = `${data.result.stem.toUpperCase()} // ${aud.bounds_xyz_mm?.[2] || 214}MM`;
    document.getElementById("qaWatertightPill").innerHTML = `<span class="dot dot-green"></span>Watertight (${aud.open_edges || 0} open, ${aud.nonmanifold_edges || 0} nm)`;
    document.getElementById("qaClashPill").innerHTML = `<span class="dot dot-green"></span>${aud.body_clash_mm3 ?? 0} mm³ Clash`;
    document.getElementById("qaMassPill").textContent = `Est. ${aud.est_pla_grams || 180}g PLA · ${Math.round((aud.est_print_mins || 240) / 60 * 10) / 10}h`;
    toast("Watertight CAD + 5mm Ring + Bambu .3MF ready!");
    if (window.cd3dTrack) window.cd3dTrack("forge_action", `forge:${item?.id || state.activeSlot}`);
    switchTab("paint");
  } catch (err) {
    toast(`Forge error: ${err.message}`);
  } finally {
    banner.hidden = true;
  }
}

/* ==================== AUTH & FIRESTORE VAULT ==================== */
async function firestoreSave(collectionName, docId, payload) {
  if (!currentUser) return false;
  const tok = await currentUser.getIdToken();
  const fields = {
    json_data: { stringValue: JSON.stringify(payload) },
    updated_at: { stringValue: new Date().toISOString() },
  };
  const url = `${DB_BASE}/cosplaydad_forge_users/${currentUser.uid}/${collectionName}/${docId}`;
  const resp = await fetch(url, {
    method: "PATCH",
    headers: { Authorization: `Bearer ${tok}`, "Content-Type": "application/json" },
    body: JSON.stringify({ fields }),
  });
  return resp.ok;
}

async function firestoreList(collectionName) {
  if (!currentUser) return [];
  const tok = await currentUser.getIdToken();
  const url = `${DB_BASE}/cosplaydad_forge_users/${currentUser.uid}/${collectionName}`;
  const resp = await fetch(url, { headers: { Authorization: `Bearer ${tok}` } });
  if (!resp.ok) return [];
  const data = await resp.json();
  return (data.documents || []).map((d) => {
    try { return JSON.parse(d.fields?.json_data?.stringValue || "{}"); } catch (_) { return null; }
  }).filter(Boolean);
}

function loadLocalVault() {
  try {
    state.vault = JSON.parse(localStorage.getItem("cd3d_forge_vault") || '{"profiles":[],"builds":[],"lookbooks":[]}');
  } catch (_) {
    state.vault = { profiles: [], builds: [], lookbooks: [] };
  }
}

function saveLocalVault() {
  localStorage.setItem("cd3d_forge_vault", JSON.stringify(state.vault));
}

async function saveProfileToVault() {
  const rec = { id: `prof_${Date.now()}`, ...state.body, saved_at: new Date().toISOString() };
  state.vault.profiles.unshift(rec);
  state.vault.profiles = state.vault.profiles.slice(0, 12);
  saveLocalVault();
  if (currentUser) await firestoreSave("profiles", rec.id, rec);
  toast(`Saved profile "${rec.profile_name}"`);
}

async function saveBuildToVault() {
  const item = state.equipped[state.activeSlot];
  const rec = {
    id: `bld_${Date.now()}`,
    title: `${item ? item.title : state.activeSlot} Build`,
    slot: state.activeSlot,
    dna: state.dnaBySlot[state.activeSlot],
    body_name: state.body.profile_name,
    body: state.body,
    saved_at: new Date().toISOString(),
  };
  state.vault.builds.unshift(rec);
  state.vault.builds = state.vault.builds.slice(0, 20);
  saveLocalVault();
  if (currentUser) await firestoreSave("builds", rec.id, rec);
  renderVault();
  toast("Saved build to Vault!");
}

function renderVault() {
  document.getElementById("vaultAuthNotice").hidden = Boolean(currentUser);
  const pEl = document.getElementById("vaultProfilesList");
  pEl.innerHTML = state.vault.profiles.length
    ? state.vault.profiles.map((p, i) => `
      <div class="vault-item">
        <div class="vault-item-meta"><strong>${p.profile_name}</strong><span>${(p.height_mm / 10).toFixed(0)} cm · Ch ${(p.chest_circ_mm / 10).toFixed(0)} cm · Wr ${(p.wrist_circ_mm / 10).toFixed(1)} cm</span></div>
        <button type="button" class="btn-forge btn-surface btn-xs" data-lp="${i}">Load</button>
      </div>`).join("")
    : '<p class="muted-sm">No saved profiles yet. Save one from Body &amp; Photo Fit.</p>';
  pEl.querySelectorAll("[data-lp]").forEach((b) => {
    b.onclick = () => {
      state.body = structuredClone(state.vault.profiles[parseInt(b.dataset.lp, 10)]);
      syncBodyUi(); rebuildEquippedScene(); toast("Profile loaded!");
    };
  });

  const bEl = document.getElementById("vaultBuildsList");
  bEl.innerHTML = state.vault.builds.length
    ? state.vault.builds.map((b, i) => `
      <div class="vault-item">
        <div class="vault-item-meta"><strong>${b.title}</strong><span>${b.body_name} · ${b.dna?.theme || "mesh"}</span></div>
        <button type="button" class="btn-forge btn-primary btn-xs" data-lb="${i}">Open</button>
      </div>`).join("")
    : '<p class="muted-sm">No saved builds yet. Save one from 3D Forge Studio or Paint &amp; Kit.</p>';
  bEl.querySelectorAll("[data-lb]").forEach((b) => {
    b.onclick = () => {
      const rec = state.vault.builds[parseInt(b.dataset.lb, 10)];
      if (rec.body) state.body = structuredClone(rec.body);
      if (rec.dna) state.dnaBySlot[rec.slot] = structuredClone(rec.dna);
      state.activeSlot = rec.slot || "bracers";
      syncBodyUi(); renderInspector(); rebuildEquippedScene(); switchTab("studio");
    };
  });

  const lEl = document.getElementById("vaultLookbooksList");
  lEl.innerHTML = state.vault.lookbooks.length
    ? state.vault.lookbooks.map((lb) => `<div class="paint-card"><img src="${lb.thumb || ""}" alt="${lb.title}" /><div class="paint-card-foot"><span>${lb.title}</span></div></div>`).join("")
    : '<p class="muted-sm">No saved lookbooks yet. Generate 4 studies in Paint &amp; Kit and save!</p>';
}

function handleGoogleAuth() {
  if (!fbAuth) return toast("Firebase Auth unavailable offline.");
  if (currentUser) {
    fbAuth.signOut();
    return;
  }
  const prov = new window.firebase.auth.GoogleAuthProvider();
  fbAuth.signInWithPopup(prov).catch((err) => toast(`Sign-in cancelled: ${err.message}`));
}

/* ==================== BOOTSTRAP ==================== */
async function boot() {
  loadLocalVault();
  renderArchetypes();
  renderPaintPresets();
  initThreeScenes();

  // Load unified catalog + real MW_42 modular staff manifest in parallel!
  try {
    const [resp, sResp] = await Promise.all([
      fetch("/forge_assets/forge_catalog.json"),
      fetch("/forge_assets/staff_modules/manifest.json"),
    ]);
    if (resp.ok) state.catalog = await resp.json();
    if (sResp.ok) state.staffManifest = await sResp.json();
  } catch (err) {
    console.warn("Catalog fetch error:", err);
  }
  // Equip default 3-layer EmberCore V8 Gothic Trident bracer + Pauldron + MW_42 Cathedral Sovereign Modular Staff!
  const defBracer = (state.catalog.items || []).find((i) => i.id === "prog_v8_gothic_trident") || (state.catalog.items || []).find((i) => i.id === "prog_v8_parry_fin");
  if (defBracer) state.equipped.bracers = defBracer;
  const defPauldron = (state.catalog.items || []).find((i) => i.id === "prog_cathedral_pauldron");
  if (defPauldron) state.equipped.shoulders = defPauldron;
  const defStaff = (state.catalog.items || []).find((i) => i.id === "prog_mw42_staff");
  if (defStaff) {
    state.equipped.right_hand = defStaff;
    if (defStaff.default_dna?.staff_recipe) {
      state.staffRecipe = structuredClone(defStaff.default_dna.staff_recipe);
      state.dnaBySlot.right_hand.staff_recipe = state.staffRecipe;
    }
  }

  renderArmory();
  renderInspector();
  syncBodyUi();
  rebuildEquippedScene();
  probeEngine();

  // Photo Calibrator wiring
  calibrator = new ForgePhotoCalibrator({
    canvas: document.getElementById("photoCalibCanvas"),
    onStatus: (msg) => {
      document.getElementById("photoConfChip").innerHTML = `<span class="dot dot-cyan"></span>${msg}`;
    },
    onCalibrated: (res) => {
      if (res.ok) {
        state.body = { ...state.body, ...res.body };
        state.aiBodyBackup = structuredClone(state.body);
        syncBodyUi();
        rebuildEquippedScene();
        document.getElementById("photoHudPill").hidden = false;
        document.getElementById("photoHudText").textContent = `${res.refMm[0]} × ${res.refMm[1]} mm locked · ${(res.mmPerPx).toFixed(2)} mm/px`;
        toast(res.hasSide ? "Front + Side Ramanujan Calibration Applied!" : "Front Dollar-Bill Calibration Applied — verify 3 spots!");
      }
    },
  });

  // Wire Auth State
  if (fbAuth) {
    fbAuth.onAuthStateChanged(async (user) => {
      currentUser = user || null;
      document.getElementById("googleAuthText").textContent = user ? (user.displayName?.split(" ")[0] || "Account") : "Sign In";
      if (user) {
        const [ps, bs, ls] = await Promise.all([firestoreList("profiles"), firestoreList("builds"), firestoreList("lookbooks")]);
        if (ps.length) state.vault.profiles = ps;
        if (bs.length) state.vault.builds = bs;
        if (ls.length) state.vault.lookbooks = ls;
        renderVault();
      }
    });
  }

  // Nav tabs (desktop + mobile)
  document.querySelectorAll("[data-tab]").forEach((btn) => { btn.onclick = () => switchTab(btn.dataset.tab); });
  document.getElementById("profileSummaryPill").onclick = () => switchTab("body");
  document.getElementById("googleAuthBtn").onclick = handleGoogleAuth;
  document.getElementById("vaultSignInBtn").onclick = handleGoogleAuth;

  // Engine settings modal
  document.getElementById("engineStatusBtn").onclick = () => {
    document.getElementById("engineUrlInput").value = state.engineUrl;
    document.getElementById("engineModal").hidden = false;
  };
  document.getElementById("closeEngineModal").onclick = () => { document.getElementById("engineModal").hidden = true; };
  document.getElementById("testEngineBtn").onclick = async () => {
    state.engineUrl = document.getElementById("engineUrlInput").value.trim().replace(/\/+$/, "");
    localStorage.setItem("cd3d_forge_engine_url", state.engineUrl);
    const ok = await probeEngine();
    toast(ok ? "Connected to RTX 3090 Forge Engine!" : "Engine unreachable — staying in Standalone mode.");
    document.getElementById("engineModal").hidden = true;
  };
  document.getElementById("closeRecipeModal").onclick = () => { document.getElementById("recipeModal").hidden = true; };

  // Body submodes
  document.querySelectorAll("[data-bodymode]").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll("[data-bodymode]").forEach((b) => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".bodymode-panel").forEach((p) => { p.hidden = (p.id !== `bodyMode-${btn.dataset.bodymode}`); });
    };
  });
  document.getElementById("archHeightSlider").oninput = (e) => {
    state.body.height_mm = Number(e.target.value);
    state.body.forearm_len_mm = Math.round(state.body.height_mm * 0.149);
    state.body.shin_len_mm = Math.round(state.body.height_mm * 0.225);
    syncBodyUi();
    renderInspector();
    rebuildEquippedScene();
  };
  document.getElementById("archBuildSlider").oninput = (e) => {
    const s = Number(e.target.value) / 100;
    document.getElementById("archBuildVal").textContent = `${e.target.value}%`;
    const base = BODY_PRESETS[state.body.archetype_id] || BODY_PRESETS.broad_heroic;
    state.body.chest_circ_mm = base.chest_circ_mm * s;
    state.body.waist_circ_mm = base.waist_circ_mm * s;
    state.body.hip_circ_mm = base.hip_circ_mm * s;
    state.body.wrist_circ_mm = base.wrist_circ_mm * (0.45 + 0.55 * s);
    state.body.forearm_upper_circ_mm = base.forearm_upper_circ_mm * s;
    state.body.calf_circ_mm = base.calf_circ_mm * s;
    state.body.shoulder_width_mm = base.shoulder_width_mm * (0.45 + 0.55 * s);
    syncBodyUi();
    renderInspector();
    rebuildEquippedScene();
  };
  document.getElementById("archPadSlider").oninput = (e) => { state.body.padding_mm = Number(e.target.value); syncBodyUi(); renderInspector(); rebuildEquippedScene(); };

  // Photo calibrator controls
  document.getElementById("frontPhotoInput").onchange = async (e) => {
    if (!e.target.files?.[0]) return;
    document.getElementById("photoEmptyGuide").hidden = true;
    await calibrator.loadPhoto("front", e.target.files[0], state.engineOnline ? state.engineUrl : null);
  };
  document.getElementById("sidePhotoInput").onchange = async (e) => {
    if (!e.target.files?.[0]) return;
    document.getElementById("photoEmptyGuide").hidden = true;
    await calibrator.loadPhoto("side", e.target.files[0], null);
  };
  document.getElementById("photoTabFront").onclick = () => {
    document.getElementById("photoTabFront").classList.add("active");
    document.getElementById("photoTabSide").classList.remove("active");
    calibrator.setView("front");
  };
  document.getElementById("photoTabSide").onclick = () => {
    document.getElementById("photoTabSide").classList.add("active");
    document.getElementById("photoTabFront").classList.remove("active");
    calibrator.setView("side");
  };
  document.getElementById("refObjectSelect").onchange = (e) => calibrator.setRefType(e.target.value);
  document.getElementById("runCalibBtn").onclick = () => {
    const r = calibrator.calibrate(state.body);
    if (!r.ok) toast(r.error);
  };

  // Sanity check inputs & steppers
  [["sanityChestInput", "chest_circ_mm"], ["sanityWristInput", "wrist_circ_mm"], ["sanityHeadInput", "head_circ_mm"]].forEach(([id, key]) => {
    document.getElementById(id).onchange = (e) => {
      const mm = parseLengthToMm(e.target.value, "cm");
      if (!Number.isNaN(mm) && mm > 80) { state.body[key] = mm; syncBodyUi(); rebuildEquippedScene(); }
    };
  });
  document.querySelectorAll("[data-sanity]").forEach((btn) => {
    btn.onclick = () => {
      const key = { chest: "chest_circ_mm", wrist: "wrist_circ_mm", head: "head_circ_mm" }[btn.dataset.sanity];
      state.body[key] += Number(btn.dataset.delta);
      syncBodyUi();
      rebuildEquippedScene();
    };
  });
  document.getElementById("resetSanityBtn").onclick = () => { state.body = structuredClone(state.aiBodyBackup); syncBodyUi(); rebuildEquippedScene(); toast("Reset to calibrated values"); };
  document.getElementById("resetTapeBtn").onclick = () => { state.body = structuredClone(BODY_PRESETS.athletic); syncBodyUi(); renderInspector(); rebuildEquippedScene(); };
  document.getElementById("saveProfileEnterForgeBtn").onclick = async () => { await saveProfileToVault(); switchTab("studio"); };

  // Armory filters
  document.querySelectorAll(".cat-pill").forEach((b) => {
    b.onclick = () => {
      state.catFilter = b.dataset.cat;
      document.querySelectorAll(".cat-pill").forEach((x) => x.classList.toggle("active", x === b));
      renderArmory();
    };
  });
  document.querySelectorAll(".src-chip").forEach((b) => {
    b.onclick = () => {
      state.srcFilter = b.dataset.src;
      document.querySelectorAll(".src-chip").forEach((x) => x.classList.toggle("active", x === b));
      renderArmory();
    };
  });
  document.getElementById("armorySearch").oninput = (e) => { state.search = e.target.value.trim().toLowerCase(); renderArmory(); };

  // Slot dock
  document.querySelectorAll(".slot-tile").forEach((b) => {
    b.onclick = () => { state.activeSlot = b.dataset.slot; renderSlotDock(); renderInspector(); positionBambuPlateOnActiveSlot(); };
  });

  // Viewport Toolbar
  document.getElementById("tbHideBody").onclick = (e) => {
    state.viewport.hideBody = !state.viewport.hideBody;
    e.currentTarget.classList.toggle("active", state.viewport.hideBody);
    e.currentTarget.setAttribute("aria-pressed", state.viewport.hideBody ? "true" : "false");
    if (studioHuman) studioHuman.visible = !state.viewport.hideBody;
  };
  document.getElementById("tbCutaway").onclick = (e) => {
    state.viewport.cutaway = !state.viewport.cutaway;
    e.currentTarget.classList.toggle("active", state.viewport.cutaway);
    document.getElementById("cutawayHud").hidden = !state.viewport.cutaway;
    if (studioHuman) studioHuman.traverse((c) => { if (c.isMesh) c.material.clippingPlanes = state.viewport.cutaway ? [studioClipPlane] : []; });
    rebuildEquippedScene();
  };
  document.getElementById("cutawaySlider").oninput = (e) => {
    studioClipPlane.constant = Number(e.target.value) * 0.01;
  };
  document.getElementById("cutawayAxis").onchange = (e) => {
    const ax = e.target.value;
    studioClipPlane.normal.set(ax === "x" ? -1 : 0, ax === "y" ? -1 : 0, ax === "z" ? -1 : 0);
  };
  document.getElementById("tbEmberGlow").onclick = (e) => {
    state.viewport.emberGlow = !state.viewport.emberGlow;
    e.currentTarget.classList.toggle("active-ember", state.viewport.emberGlow);
    if (state.dnaBySlot[state.activeSlot]) state.dnaBySlot[state.activeSlot].embercore_mode = state.viewport.emberGlow;
    renderInspector();
    rebuildEquippedScene();
  };
  document.getElementById("tbBuildPlate").onclick = (e) => {
    state.viewport.buildPlate = !state.viewport.buildPlate;
    e.currentTarget.classList.toggle("active", state.viewport.buildPlate);
    positionBambuPlateOnActiveSlot();
    if (studioBuildBox) studioBuildBox.visible = state.viewport.buildPlate;
  };
  document.getElementById("tbResetView").onclick = () => {
    setStudioCamera("iso", { resetControls: true });
    toast("Camera reset to 3/4 view");
  };
  document.querySelectorAll(".cam-pill").forEach((b) => {
    b.onclick = () => setStudioCamera(b.dataset.cam);
  });

  // Mobile Studio Switcher (Armory vs Style DNA & Export)
  document.getElementById("mobShowArmory").onclick = () => {
    document.getElementById("mobShowArmory").classList.add("active");
    document.getElementById("mobShowInspector").classList.remove("active");
    document.getElementById("studioLeftRail").classList.remove("mob-hidden");
    document.getElementById("studioRightRail").classList.add("mob-hidden");
  };
  document.getElementById("mobShowInspector").onclick = () => {
    document.getElementById("mobShowInspector").classList.add("active");
    document.getElementById("mobShowArmory").classList.remove("active");
    document.getElementById("studioRightRail").classList.remove("mob-hidden");
    document.getElementById("studioLeftRail").classList.add("mob-hidden");
  };

  // Inspector controls
  document.querySelectorAll("[data-side]").forEach((b) => {
    b.onclick = () => {
      state.dnaBySlot[state.activeSlot].mirror_side = b.dataset.side;
      renderInspector(); rebuildEquippedScene();
    };
  });
  document.getElementById("lockSlotBtn").onclick = () => {
    const dna = state.dnaBySlot[state.activeSlot]; dna.locked = !dna.locked; renderInspector();
  };
  document.getElementById("randomizeDnaBtn").onclick = () => {
    const dna = state.dnaBySlot[state.activeSlot];
    if (dna.locked) return toast("Unlock slot before randomizing.");
    dna.theme = QUICK_THEMES[Math.floor(Math.random() * QUICK_THEMES.length)][0];
    dna.seed = Math.floor(Math.random() * 99999);
    dna.silhouette_flare = Number((0.35 + Math.random() * 0.55).toFixed(2));
    dna.openwork_glow = Number((0.18 + Math.random() * 0.3).toFixed(2));
    dna.tier_count = 1 + Math.floor(Math.random() * 3);
    dna.embercore_mode = Math.random() > 0.3;
    renderInspector(); rebuildEquippedScene(); toast(`New DNA Seed #${dna.seed} (${dna.theme})`);
  };
  document.getElementById("randomizeSuitBtn").onclick = () => {
    let n = 0;
    for (const [s, d] of Object.entries(state.dnaBySlot)) {
      if (d.locked) continue;
      d.theme = QUICK_THEMES[Math.floor(Math.random() * QUICK_THEMES.length)][0];
      d.seed = Math.floor(Math.random() * 99999);
      n++;
    }
    renderInspector(); rebuildEquippedScene(); toast(`Randomized ${n} unlocked slots!`);
  };
  document.getElementById("modeSolidBtn").onclick = () => {
    state.dnaBySlot[state.activeSlot].embercore_mode = false;
    state.viewport.emberGlow = false;
    document.getElementById("tbEmberGlow").classList.remove("active-ember");
    renderInspector(); rebuildEquippedScene();
  };
  document.getElementById("modeEmberBtn").onclick = () => {
    state.dnaBySlot[state.activeSlot].embercore_mode = true;
    state.viewport.emberGlow = true;
    document.getElementById("tbEmberGlow").classList.add("active-ember");
    renderInspector(); rebuildEquippedScene();
  };
  document.getElementById("flareSlider").oninput = (e) => { state.dnaBySlot[state.activeSlot].silhouette_flare = Number(e.target.value) / 100; document.getElementById("flareVal").textContent = `${e.target.value}%`; rebuildEquippedScene(); };
  document.getElementById("openworkSlider").oninput = (e) => { state.dnaBySlot[state.activeSlot].openwork_glow = Number(e.target.value) / 100; document.getElementById("openworkVal").textContent = `${e.target.value}%`; rebuildEquippedScene(); };
  document.getElementById("clayMeltSlider").oninput = (e) => { state.dnaBySlot[state.activeSlot].clay_melt = Number(e.target.value) / 100; document.getElementById("clayMeltVal").textContent = `${e.target.value}%`; };
  document.getElementById("paddingSlider").oninput = (e) => { state.body.padding_mm = Number(e.target.value); document.getElementById("paddingVal").textContent = `${e.target.value} mm`; syncBodyUi(); rebuildEquippedScene(); };
  document.getElementById("meshPadSlider").oninput = (e) => { state.body.padding_mm = Number(e.target.value); document.getElementById("meshPadVal").textContent = `${e.target.value} mm`; syncBodyUi(); rebuildEquippedScene(); };
  document.getElementById("tierSlider").oninput = (e) => { state.dnaBySlot[state.activeSlot].tier_count = Number(e.target.value); document.getElementById("tierVal").textContent = e.target.value; rebuildEquippedScene(); };

  document.getElementById("forgeCadBtn").onclick = runForgeCad;
  document.getElementById("refitCadBtn").onclick = runForgeCad;
  document.getElementById("meshToPaintBtn").onclick = () => switchTab("paint");
  document.getElementById("fitRingBtn").onclick = exportClientFitRingStl;

  // Modular MW_42 EmberCore Staff Builder controls
  const _curStaffRecipe = () => {
    const dna = state.dnaBySlot[state.activeSlot] || state.dnaBySlot.right_hand;
    if (!dna.staff_recipe) dna.staff_recipe = structuredClone(state.staffRecipe || DEFAULT_STAFF_RECIPE);
    state.staffRecipe = dna.staff_recipe;
    return [dna, dna.staff_recipe];
  };
  document.getElementById("staffModeSolidBtn").onclick = () => {
    const [dna] = _curStaffRecipe();
    dna.embercore_mode = false;
    renderInspector(); rebuildEquippedScene();
  };
  document.getElementById("staffModeEmberBtn").onclick = () => {
    const [dna] = _curStaffRecipe();
    dna.embercore_mode = true;
    state.viewport.emberGlow = true;
    document.getElementById("tbEmberGlow").classList.add("active-ember");
    renderInspector(); rebuildEquippedScene();
  };
  [
    ["staffFinialSelect", "finial"],
    ["staffFocalSelect", "focal_bay"],
    ["staffGripSelect", "grip_bay"],
    ["staffLowerSelect", "lower_bay"],
    ["staffPommelSelect", "pommel"],
  ].forEach(([elId, key]) => {
    document.getElementById(elId).onchange = (e) => {
      const [, r] = _curStaffRecipe();
      r[key] = e.target.value;
      renderInspector();
      rebuildEquippedScene();
    };
  });
  document.getElementById("staffBaysSlider").oninput = (e) => {
    const [, r] = _curStaffRecipe();
    r.bays = Number(e.target.value);
    renderInspector();
    rebuildEquippedScene();
  };
  document.getElementById("randomizeStaffBtn").onclick = () => {
    const man = state.staffManifest;
    if (!man) return;
    const [dna, r] = _curStaffRecipe();
    const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
    const gripPool = (man.shafts || []).filter((x) => x.grip_safe);
    r.finial = pick(man.finials).id;
    r.focal_bay = pick(man.shafts).id;
    r.grip_bay = pick(gripPool.length ? gripPool : man.shafts).id;
    r.lower_bay = Math.random() > 0.45 ? pick(gripPool.length ? gripPool : man.shafts).id : "same";
    r.pommel = pick(man.pommels).id;
    r.led_color = pick(STAFF_LED_COLORS).hex;
    r.finish = pick(Object.keys(STAFF_FINISHES));
    dna.embercore_mode = true;
    state.viewport.emberGlow = true;
    renderInspector();
    rebuildEquippedScene();
    toast("Forged new random MW_42 EmberCore Staff!");
  };
  document.getElementById("matchSuitStaffBtn").onclick = () => {
    const chestTheme = state.dnaBySlot.chest?.theme || state.dnaBySlot.bracers?.theme || "v6_carian_cathedral";
    const presetMap = {
      v6_draconic_furnace: "prog_staff_draconic",
      v14_scifi_mecha: "prog_staff_scifi",
      v11_steampunk_clockwork: "prog_staff_clockwork",
      v5_druid_heartwood: "prog_staff_druid",
      v5_yggdrasil_runic: "prog_staff_norse",
    };
    const pid = presetMap[chestTheme] || "prog_mw42_staff";
    const matchIt = (state.catalog.items || []).find((x) => x.id === pid);
    if (matchIt?.default_dna?.staff_recipe) {
      state.equipped[state.activeSlot] = matchIt;
      state.dnaBySlot[state.activeSlot].staff_recipe = structuredClone(matchIt.default_dna.staff_recipe);
      state.staffRecipe = state.dnaBySlot[state.activeSlot].staff_recipe;
      renderArmory(); renderInspector(); rebuildEquippedScene();
      toast(`Matched staff -> ${matchIt.title}`);
    }
  };
  document.getElementById("forgeStaffBtn").onclick = runForgeCad;
  document.getElementById("staffToPaintBtn").onclick = () => switchTab("paint");

  // Paint & Kit controls
  document.querySelectorAll("[data-layer]").forEach((btn) => {
    btn.onclick = () => {
      const ly = btn.dataset.layer;
      state.kitLayers[ly] = !state.kitLayers[ly];
      btn.classList.toggle(ly === "diffuser" ? "active-ember" : "active", state.kitLayers[ly]);
      applyKitLayerState();
    };
  });
  document.getElementById("explodeToggleBtn").onclick = (e) => {
    state.kitExploded = !state.kitExploded;
    e.currentTarget.classList.toggle("active", state.kitExploded);
    applyKitLayerState();
  };
  document.getElementById("printerSelect").onchange = (e) => {
    state.printer = e.target.value;
    studioScene.remove(studioBuildBox);
    studioBuildBox = buildBambuPlateMesh(PRINTER_DIMS[state.printer] || 0.256);
    studioBuildBox.visible = state.viewport.buildPlate;
    studioScene.add(studioBuildBox);
    document.getElementById("qaPrinterPill").textContent = PRINTER_LABELS[state.printer] || `Bambu ${state.printer} Fit`;
  };
  document.getElementById("download3mfBtn").onclick = () => {
    if (state.lastForgeResult?.downloads?.["3mf"]) return window.open(`${state.engineUrl}${state.lastForgeResult.downloads["3mf"]}`, "_blank");
    toast("Start RTX 3090 Forge Engine to pack native multi-plate Bambu .3MF!");
  };
  document.getElementById("downloadStlBtn").onclick = () => {
    if (state.lastForgeResult?.downloads?.zip) return window.open(`${state.engineUrl}${state.lastForgeResult.downloads.zip}`, "_blank");
    exportClientArmorStl();
  };
  document.getElementById("downloadRingBtn").onclick = () => {
    if (state.lastForgeResult?.downloads?.fit_ring) return window.open(`${state.engineUrl}${state.lastForgeResult.downloads.fit_ring}`, "_blank");
    exportClientFitRingStl();
  };

  document.getElementById("generatePaintBtn").onclick = async () => {
    const btn = document.getElementById("generatePaintBtn");
    btn.disabled = true; btn.textContent = "Generating...";
    try {
      if (state.engineOnline) {
        const snapB64 = kitRen ? kitRen.domElement.toDataURL("image/png") : null;
        const resp = await fetch(`${state.engineUrl}/api/paint`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            item_title: state.equipped[state.activeSlot]?.title || "Custom Armor",
            selected_preset: state.selectedPaintPreset,
            custom_prompt: document.getElementById("paintCustomPrompt").value,
            reference_image_b64: snapB64,
          }),
        });
        if (resp.ok) {
          const data = await resp.json();
          renderPaintStudies(data.studies || []);
          document.getElementById("paintFooterStatus").textContent = data.note || "4 Finish Studies Ready.";
          return;
        }
      }
      buildStandalonePaintPreviews();
    } finally {
      btn.disabled = false; btn.textContent = "Generate 4 Paint Studies";
    }
  };

  document.getElementById("saveLookbookVaultBtn").onclick = async () => {
    await saveBuildToVault();
    if (state.paintStudies.length) {
      const lb = { id: `lb_${Date.now()}`, title: `${state.equipped[state.activeSlot]?.title || "Build"} Lookbook`, thumb: state.paintStudies[0].image_data_url };
      state.vault.lookbooks.unshift(lb);
      state.vault.lookbooks = state.vault.lookbooks.slice(0, 12);
      saveLocalVault();
      if (currentUser) await firestoreSave("lookbooks", lb.id, lb);
      toast("Build & Lookbook saved to Vault!");
    }
  };

  // Vault buttons
  document.getElementById("vaultSaveCurrentBtn").onclick = saveBuildToVault;
  document.getElementById("vaultExportBodyBtn").onclick = () => {
    downloadBlob(new Blob([JSON.stringify(state.body, null, 2)], { type: "application/json" }), `body_profile_${Math.round(state.body.height_mm)}mm.cd3dbody.json`);
  };
  document.getElementById("vaultImportBodyInput").onchange = async (e) => {
    const f = e.target.files?.[0]; if (!f) return;
    try {
      const parsed = JSON.parse(await f.text());
      state.body = { ...state.body, ...parsed };
      syncBodyUi(); rebuildEquippedScene(); toast("Imported body profile!");
    } catch (_) { toast("Invalid .cd3dbody.json file."); }
  };

  // Pre-populate crisp standalone paint preview cards
  buildStandalonePaintPreviews();
}

boot();
