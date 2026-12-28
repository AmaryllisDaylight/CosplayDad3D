"""
AMS 4-Slot Filament Normalization, Matching & Swap-Minimization Engine
======================================================================
Maps raw `.3mf` hex codes, Bambu filament settings strings, and free-text
`MODEL_LISTING.md` / CLI spool descriptions into canonical Workshop Spool
Tokens (e.g. `"PLA Matte Black"`, `"PLA Basic Grey"`, `"PLA Silk Gold"`,
`"PLA Basic White"`, `"PETG Basic Black"`), then evaluates:

  - Exact & compatible AMS slot matching (zero-swap detection)
  - Material-family compatibility (PLA vs PETG vs ABS/ASA)
  - Online Backlog-Frequency Eviction (`backlog_freq`) for single-slot picking
  - Offline **Belady's Optimal Clairvoyant Eviction** (`belady` — MIN algorithm)
    proven optimal for fixed-size k-slot AMS caches!
  - **Multi-Start Palette-Clustered 2-Opt + Or-Opt Sequencing** directly
    minimizing exact Belady 4-slot AMS physical spool swaps!
"""

from __future__ import annotations

import colorsys
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from cosplaydad.ops.scheduler.schemas import SpoolSwapPlan


@dataclass(frozen=True)
class CanonicalFilament:
    material: str   # PLA, PETG, TPU, ABS, ASA
    finish: str     # Basic, Matte, Silk, Tough, Translucent
    color: str      # Black, Grey, White, Gold, Silver, Red, Blue, Cyan, Green, Orange, Purple, Brown, Bone, Clear
    label: str      # e.g. "PLA Matte Black"

    @property
    def color_key(self) -> Tuple[str, str]:
        return (self.material, self.color)


_MATERIAL_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bpetg\b", re.I), "PETG"),
    (re.compile(r"\basa\b", re.I), "ASA"),
    (re.compile(r"\babs\b", re.I), "ABS"),
    (re.compile(r"\btpu\b", re.I), "TPU"),
    (re.compile(r"\bpla\b", re.I), "PLA"),
)

_FINISH_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bsilk\b|\bmetallic\b|\bchrome\b", re.I), "Silk"),
    (re.compile(r"\bmatte\b|\bcharcoal\b", re.I), "Matte"),
    (re.compile(r"\btough\b|\bpro\b|\b\+\b", re.I), "Tough"),
    (re.compile(r"\btranslucent\b|\btransparent\b|\bclear\b|\bdiffuser\b", re.I), "Translucent"),
    (re.compile(r"\bbasic\b", re.I), "Basic"),
)

_COLOR_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(?:black|charcoal|obsidian|gunmetal|onyx|dark\s+iron)\b", re.I), "Black"),
    (re.compile(r"\b(?:grey|gray|slate|ash|graphite|stone|concrete)\b", re.I), "Grey"),
    (re.compile(r"\b(?:silver|chrome|steel|titanium|aluminum|pewter)\b", re.I), "Silver"),
    (re.compile(r"\b(?:white|ivory|porcelain|pearl|snow)\b", re.I), "White"),
    (re.compile(r"\b(?:bone|beige|sand|tan|cream|parchment)\b", re.I), "Bone"),
    (re.compile(r"\b(?:gold|brass|bronze|amber|yellow|ochre)\b", re.I), "Gold"),
    (re.compile(r"\b(?:red|crimson|ruby|maroon|scarlet|burgundy|pink|rose)\b", re.I), "Red"),
    (re.compile(r"\b(?:orange|copper|terracotta|rust)\b", re.I), "Orange"),
    (re.compile(r"\b(?:cyan|teal|turquoise|aqua|ice|sky|azure)\b", re.I), "Cyan"),
    (re.compile(r"\b(?:blue|navy|cobalt|sapphire|indigo)\b", re.I), "Blue"),
    (re.compile(r"\b(?:green|emerald|jade|olive|forest|sage|mint|lime)\b", re.I), "Green"),
    (re.compile(r"\b(?:purple|violet|magenta|plum|lavender|lilac)\b", re.I), "Purple"),
    (re.compile(r"\b(?:brown|wood|walnut|chocolate|mahogany|leather)\b", re.I), "Brown"),
    (re.compile(r"\b(?:clear|translucent|transparent)\b", re.I), "Clear"),
)

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})(?:[0-9a-fA-F]{2})?$")


def _hex_to_rgb(hex_str: str) -> Optional[Tuple[int, int, int]]:
    m = _HEX_RE.match(str(hex_str or "").strip())
    if not m:
        return None
    h = m.group(1)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hex_to_canonical_filament(
    hex_color: str,
    filament_setting: str = "",
    filament_type: str = "PLA",
    hint_text: str = "",
) -> CanonicalFilament:
    """Convert a .3mf hex color + Bambu filament setting into a canonical workshop spool."""
    blob = f"{filament_type} {filament_setting} {hint_text}".strip()
    material = "PLA"
    for pat, mat in _MATERIAL_PATTERNS:
        if pat.search(blob):
            material = mat
            break

    finish_hint = ""
    for pat, fin in _FINISH_PATTERNS:
        if pat.search(blob):
            finish_hint = fin
            break

    rgb = _hex_to_rgb(hex_color)
    if rgb is None:
        return normalize_filament(blob or "PLA Matte Black")

    r, g, b = rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    deg = h * 360.0

    if v < 0.30:
        default_fin, color = "Matte", "Black"
    elif s <= 0.14:
        if v >= 0.88:
            default_fin, color = "Basic", "White"
        elif v >= 0.34:
            # Neutral mid/light greys like Bambu's default #C8C8C8 are PLA Basic/Tough Grey;
            # only classify as metallic Silver when filament setting/hint indicates Silk/Silver/Chrome!
            if finish_hint == "Silk" or re.search(r"\b(silver|chrome|steel|titanium|metallic)\b", blob, re.I):
                default_fin, color = "Silk", "Silver"
            else:
                default_fin, color = "Basic", "Grey"
        else:
            default_fin, color = "Matte", "Black"
    elif 32.0 <= deg <= 68.0 and s >= 0.22 and v >= 0.45:
        default_fin, color = "Silk", "Gold"
    elif 15.0 <= deg < 32.0:
        if v < 0.52:
            default_fin, color = "Matte", "Brown"
        else:
            default_fin, color = "Basic", "Orange"
    elif deg < 15.0 or deg >= 320.0:
        default_fin, color = "Basic", "Red"
    elif 68.0 < deg <= 155.0:
        default_fin, color = "Basic", "Green"
    elif 155.0 < deg <= 205.0:
        default_fin, color = "Basic", "Cyan"
    elif 205.0 < deg <= 255.0:
        default_fin, color = "Basic", "Blue"
    else:
        default_fin, color = "Basic", "Purple"

    finish = finish_hint if finish_hint in ("Silk", "Matte", "Tough", "Translucent") else default_fin
    if color == "Black" and finish == "Basic":
        finish = "Matte"
    if color == "Gold" and finish == "Basic":
        finish = "Silk"
    if color == "Silver" and finish == "Basic":
        finish = "Silk"

    label = f"{material} {finish} {color}"
    return CanonicalFilament(material=material, finish=finish, color=color, label=label)


def normalize_filament(raw: str) -> CanonicalFilament:
    """Normalize any human or machine spool string into a CanonicalFilament."""
    text = str(raw or "").strip()
    if not text:
        return CanonicalFilament("PLA", "Matte", "Black", "PLA Matte Black")

    if _HEX_RE.match(text):
        return hex_to_canonical_filament(text)

    material = "PLA"
    for pat, mat in _MATERIAL_PATTERNS:
        if pat.search(text):
            material = mat
            break

    finish = ""
    for pat, fin in _FINISH_PATTERNS:
        if pat.search(text):
            finish = fin
            break

    color = ""
    for pat, col in _COLOR_PATTERNS:
        if pat.search(text):
            color = col
            break

    if not color:
        color = "Clear" if finish == "Translucent" else "Black"

    if not finish:
        if color == "Black":
            finish = "Matte"
        elif color in ("Gold", "Silver"):
            finish = "Silk"
        elif color == "Clear":
            finish = "Translucent"
        elif color in ("Brown", "Bone"):
            finish = "Matte"
        else:
            finish = "Basic"

    label = f"{material} {finish} {color}"
    return CanonicalFilament(material=material, finish=finish, color=color, label=label)


def normalize_spool_list(spools: Sequence[str], max_slots: Optional[int] = None) -> List[str]:
    out = [normalize_filament(s).label for s in spools if str(s or "").strip()]
    if max_slots is not None:
        out = out[:max_slots]
    return out


def unique_canonical_filaments(spools: Sequence[str]) -> List[str]:
    seen = set()
    out: List[str] = []
    for s in spools:
        lbl = normalize_filament(s).label
        if lbl not in seen:
            seen.add(lbl)
            out.append(lbl)
    return out


def filament_match_quality(required: CanonicalFilament, loaded: CanonicalFilament) -> float:
    """
    Score compatibility between a required filament and an already-loaded AMS spool:
      1.00 = exact (material, finish, color) match
      0.85 = same material + same color family (e.g. PLA Basic Black vs PLA Matte Black)
      0.00 = incompatible (different color or different polymer material)
    """
    if required.material != loaded.material:
        return 0.0
    if required.color == loaded.color:
        return 1.0 if required.finish == loaded.finish else 0.85
    return 0.0


def palette_jaccard(fils_a: Sequence[str], fils_b: Sequence[str]) -> float:
    sa = {normalize_filament(x).color_key for x in fils_a}
    sb = {normalize_filament(x).color_key for x in fils_b}
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / float(len(sa | sb))


def plan_ams_swaps(
    required_spools: Sequence[str],
    loaded_spools: Sequence[str],
    ams_slots: int = 4,
    future_jobs_spools: Optional[Sequence[Sequence[str]]] = None,
    backlog_demand: Optional[Dict[Tuple[str, str], float]] = None,
    eviction_policy: str = "fifo",
) -> SpoolSwapPlan:
    """
    Determine exact AMS slot assignments & minimum spool swaps for a single job.

    Eviction policies when a slot must be replaced:
      - `fifo`         : deterministic last-slot baseline
      - `backlog_freq` : online frequency-weighted eviction — protects high-demand
                         workshop staples in the remaining unprinted backlog!
      - `belady`       : Belady's Optimal Offline Eviction (evicts the unused slot
                         whose next appearance in `future_jobs_spools` is farthest
                         in the future, breaking ties via `backlog_demand`).
    """
    req_labels = unique_canonical_filaments(required_spools)
    if not req_labels:
        req_labels = ["PLA Matte Black"]
    req_parsed = [normalize_filament(x) for x in req_labels]

    slots_state = [normalize_filament(x).label for x in loaded_spools[:ams_slots]]
    while len(slots_state) < ams_slots:
        slots_state.append("")

    loaded_parsed = [normalize_filament(x) if x else None for x in slots_state]
    locked_slot_indices: set[int] = set()
    matched_slots: List[Dict[str, Any]] = []
    unmatched_reqs: List[CanonicalFilament] = []

    for req in req_parsed:
        best_idx = -1
        best_q = 0.0
        for idx, ld in enumerate(loaded_parsed):
            if ld is None or idx in locked_slot_indices:
                continue
            q = filament_match_quality(req, ld)
            if q > best_q:
                best_q = q
                best_idx = idx
        if best_idx >= 0 and best_q >= 0.85:
            locked_slot_indices.add(best_idx)
            matched_slots.append(
                {
                    "slot": best_idx + 1,
                    "required": req.label,
                    "loaded": slots_state[best_idx],
                    "match_type": "exact" if best_q >= 0.99 else "compatible",
                }
            )
        else:
            unmatched_reqs.append(req)

    def _next_use_distance(spool_label: str) -> int:
        if not spool_label:
            return 10**9
        if not future_jobs_spools:
            return 10**6
        sp = normalize_filament(spool_label)
        for step_idx, job_fils in enumerate(future_jobs_spools, start=1):
            for jf in job_fils:
                if filament_match_quality(normalize_filament(jf), sp) >= 0.85:
                    return step_idx
        return 10**7

    def _demand_score(spool_label: str) -> float:
        if not spool_label or not backlog_demand:
            return 0.0
        ck = normalize_filament(spool_label).color_key
        return float(backlog_demand.get(ck, 0.0))

    swap_actions: List[Dict[str, Any]] = []
    material_change = False
    new_slots_state = list(slots_state)

    for req in unmatched_reqs:
        victim_candidates = [i for i in range(ams_slots) if i not in locked_slot_indices]
        if not victim_candidates:
            break

        empty_slots = [i for i in victim_candidates if not new_slots_state[i]]
        if empty_slots:
            victim = empty_slots[0]
        elif eviction_policy == "belady":
            # Farthest-in-future first; ties broken by lowest remaining backlog demand
            victim = max(
                victim_candidates,
                key=lambda i: (_next_use_distance(new_slots_state[i]), -_demand_score(new_slots_state[i]), i),
            )
        elif eviction_policy == "backlog_freq" and backlog_demand:
            # Online: evict the unused slot with the LOWEST remaining backlog demand!
            victim = min(
                victim_candidates,
                key=lambda i: (_demand_score(new_slots_state[i]), -i),
            )
        else:
            victim = victim_candidates[-1]

        old_label = new_slots_state[victim]
        if old_label:
            old_parsed = normalize_filament(old_label)
            if old_parsed.material != req.material:
                material_change = True

        new_slots_state[victim] = req.label
        locked_slot_indices.add(victim)
        swap_actions.append(
            {
                "slot": victim + 1,
                "remove": old_label or "(empty)",
                "load": req.label,
                "policy": eviction_policy,
            }
        )
        matched_slots.append(
            {
                "slot": victim + 1,
                "required": req.label,
                "loaded": req.label,
                "match_type": "swapped",
            }
        )

    swaps_needed = len(swap_actions)
    zero_swap = swaps_needed == 0
    if zero_swap:
        slot_bits = ", ".join(f"Slot {m['slot']}: {m['loaded']}" for m in matched_slots)
        summary = f"0 swaps! Ready on AMS ({slot_bits})"
    else:
        swap_bits = "; ".join(
            f"Slot {a['slot']}: {a['remove']} -> {a['load']}" for a in swap_actions
        )
        summary = f"{swaps_needed} swap{'s' if swaps_needed != 1 else ''}: {swap_bits}"

    return SpoolSwapPlan(
        swaps_needed=swaps_needed,
        matched_slots=matched_slots,
        swap_actions=swap_actions,
        resulting_spools=[s for s in new_slots_state if s],
        zero_swap=zero_swap,
        material_change=material_change,
        match_summary=summary,
    )


# ---------------------------------------------------------------------------
# Fast Exact Belady 4-Slot Cache Evaluator + 2-Opt / Or-Opt Palette Sequencer
# ---------------------------------------------------------------------------

def _eval_belady_cost_fast(
    order: Sequence[int],
    job_key_sets: Sequence[Tuple[Tuple[str, str], ...]],
    init_keys: Tuple[Tuple[str, str], ...],
    ams_slots: int = 4,
) -> Tuple[int, int]:
    """
    Fast integer/tuple simulation of Belady's Optimal Offline Eviction over `order`.
    Returns `(total_swaps, neg_zero_swap_jobs)` for lexicographic minimization.
    """
    n = len(order)
    slots: List[Optional[Tuple[str, str]]] = list(init_keys[:ams_slots])
    while len(slots) < ams_slots:
        slots.append(None)

    total_swaps = 0
    zero_swaps = 0
    for pos in range(n):
        req_keys = job_key_sets[order[pos]]
        locked: set[int] = set()
        missing: List[Tuple[str, str]] = []
        for rk in req_keys:
            hit = -1
            for s_i, sk in enumerate(slots):
                if s_i not in locked and sk == rk:
                    hit = s_i
                    break
            if hit >= 0:
                locked.add(hit)
            else:
                missing.append(rk)
        if not missing:
            zero_swaps += 1
            continue

        total_swaps += len(missing)
        for rk in missing:
            cands = [i for i in range(ams_slots) if i not in locked]
            if not cands:
                break
            # Empty slot first
            empty = [i for i in cands if slots[i] is None]
            if empty:
                victim = empty[0]
            else:
                # Farthest next use in order[pos+1:]
                best_v = cands[-1]
                best_dist = -1
                for i in cands:
                    sk = slots[i]
                    dist = n + 10
                    for fut in range(pos + 1, n):
                        if sk in job_key_sets[order[fut]]:
                            dist = fut - pos
                            break
                    if dist > best_dist:
                        best_dist = dist
                        best_v = i
                victim = best_v
            slots[victim] = rk
            locked.add(victim)
    return total_swaps, -zero_swaps


def optimize_job_sequence_2opt_belady(
    jobs_filaments: Sequence[Sequence[str]],
    initial_spools: Sequence[str],
    *,
    ams_slots: int = 4,
    backlog_demand: Optional[Dict[Tuple[str, str], float]] = None,
) -> Tuple[List[int], List[SpoolSwapPlan], int, int]:
    """
    Find a minimum-spool-swap printing sequence for a batch of jobs using:
      1. Multi-start construction (zero-swap greedy chaining + palette-cluster ordering)
      2. 2-Opt segment reversal + Or-Opt single-job relocation minimizing exact
         Belady Optimal 4-Slot AMS Cache swaps!
      3. Final exact Belady `SpoolSwapPlan` generation with slot-by-slot instructions.

    Returns `(best_order, swap_plans, total_swaps, zero_swap_jobs)`.
    """
    n = len(jobs_filaments)
    if n == 0:
        return [], [], 0, 0

    job_key_sets: List[Tuple[Tuple[str, str], ...]] = [
        tuple(dict.fromkeys(normalize_filament(x).color_key for x in (jf or ["PLA Matte Black"])))
        for jf in jobs_filaments
    ]
    init_keys: Tuple[Tuple[str, str], ...] = tuple(
        normalize_filament(x).color_key for x in initial_spools[:ams_slots] if str(x).strip()
    )

    # Start 1: Zero-swap greedy chaining from initial AMS state
    remaining = list(range(n))
    cur_set = set(init_keys)
    start_greedy: List[int] = []
    while remaining:
        # Pick job with minimum missing spools from cur_set, breaking ties by highest overlap & cluster freq
        best_i = min(
            remaining,
            key=lambda idx: (
                sum(1 for k in job_key_sets[idx] if k not in cur_set),
                -sum(1 for k in job_key_sets[idx] if k in cur_set),
                len(job_key_sets[idx]),
                idx,
            ),
        )
        start_greedy.append(best_i)
        remaining.remove(best_i)
        for k in job_key_sets[best_i]:
            if k not in cur_set:
                if len(cur_set) >= ams_slots:
                    # Drop a key not needed by remaining jobs if possible
                    rem_counts = {
                        ck: sum(1 for r in remaining if ck in job_key_sets[r])
                        for ck in cur_set
                    }
                    drop_k = min(rem_counts, key=lambda ck: rem_counts[ck])
                    cur_set.discard(drop_k)
                cur_set.add(k)

    # Start 2: Pure palette-cluster grouping (jobs sharing identical color-key sets adjacent!)
    cluster_map: Dict[Tuple[Tuple[str, str], ...], List[int]] = {}
    for idx, ks in enumerate(job_key_sets):
        sig = tuple(sorted(ks))
        cluster_map.setdefault(sig, []).append(idx)
    init_set = set(init_keys)
    ordered_sigs = sorted(
        cluster_map.keys(),
        key=lambda sig: (
            sum(1 for k in sig if k not in init_set),
            -len(cluster_map[sig]),
            sig,
        ),
    )
    start_clustered: List[int] = [idx for sig in ordered_sigs for idx in cluster_map[sig]]

    best_order = start_greedy
    best_cost = _eval_belady_cost_fast(best_order, job_key_sets, init_keys, ams_slots)
    for cand_start in (start_clustered, list(range(n))):
        c = _eval_belady_cost_fast(cand_start, job_key_sets, init_keys, ams_slots)
        if c < best_cost:
            best_order = list(cand_start)
            best_cost = c

    # Local search (2-opt + Or-opt relocation) when n <= 45 and swaps > 0
    if 2 <= n <= 45 and best_cost[0] > 0:
        improved = True
        iters = 0
        while improved and iters < 25 and best_cost[0] > 0:
            improved = False
            iters += 1
            # Or-opt: relocate single job i -> j
            for i in range(n):
                job = best_order[i]
                base = best_order[:i] + best_order[i + 1 :]
                for j in range(n):
                    if j == i:
                        continue
                    trial = base[:j] + [job] + base[j:]
                    tc = _eval_belady_cost_fast(trial, job_key_sets, init_keys, ams_slots)
                    if tc < best_cost:
                        best_order = trial
                        best_cost = tc
                        improved = True
                        break
                if improved:
                    break
            if improved:
                continue
            # 2-opt segment reversal
            for i in range(n - 1):
                for j in range(i + 2, n + 1):
                    trial = best_order[:i] + list(reversed(best_order[i:j])) + best_order[j:]
                    tc = _eval_belady_cost_fast(trial, job_key_sets, init_keys, ams_slots)
                    if tc < best_cost:
                        best_order = trial
                        best_cost = tc
                        improved = True
                        break
                if improved:
                    break

    # Generate final exact Belady SpoolSwapPlans with human-readable slot instructions
    cur_spools = [normalize_filament(s).label for s in initial_spools[:ams_slots]]
    plans: List[SpoolSwapPlan] = []
    tot_swaps = 0
    zero_swaps = 0
    for pos, idx in enumerate(best_order):
        future = [jobs_filaments[best_order[k]] for k in range(pos + 1, n)]
        sp = plan_ams_swaps(
            jobs_filaments[idx],
            cur_spools,
            ams_slots=ams_slots,
            future_jobs_spools=future,
            backlog_demand=backlog_demand,
            eviction_policy="belady",
        )
        plans.append(sp)
        cur_spools = list(sp.resulting_spools)
        tot_swaps += sp.swaps_needed
        if sp.zero_swap:
            zero_swaps += 1

    return best_order, plans, tot_swaps, zero_swaps
