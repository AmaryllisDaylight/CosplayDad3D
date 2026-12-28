#!/usr/bin/env python3
"""Blind Duel Composer & Fail-Closed Dual-Tier Decision Recorder for MW_315 Sunna Megaphone."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cosplaydad  # noqa: F401
from cosplaydad.config import find_drive_root
from cosplaydad.labs.autolab import AutoLabSession

DRIVE_ROOT = find_drive_root()
PROJECT_DIR = DRIVE_ROOT / "05_Concept_Vault_And_Lookbooks" / "AutoLab_Sunna_ZZZ_Weapon"
BLUEPRINT_IMG = PROJECT_DIR / "concepts" / "02_Sunna_Megaphone_AI_Ortho_Side_v6_blueprint.jpg"
SESSION_DIR = PROJECT_DIR / "autolab_megaphone_session"
ASSET_ID = "MW_315_Sunna_Megaphone"


def _load_metrics(sess: AutoLabSession, rid: str) -> dict:
    return json.loads((sess.round_dir(rid) / "metrics.json").read_text(encoding="utf-8"))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c_comp = sub.add_parser("compose")
    c_comp.add_argument("--tag", required=True)
    c_comp.add_argument("--champ", required=True)
    c_comp.add_argument("--challenger", required=True)
    c_comp.add_argument("--seed", type=int, default=77)

    c_rec = sub.add_parser("record")
    c_rec.add_argument("--tag", required=True)
    c_rec.add_argument("--round-id", required=True)
    c_rec.add_argument("--champ", required=True)
    c_rec.add_argument("--challenger", required=True)
    c_rec.add_argument("--flash-json", required=True)
    c_rec.add_argument("--pro-json", required=True)
    c_rec.add_argument("--hypothesis", required=True)
    c_rec.add_argument("--technique", required=True)

    args = ap.parse_args()
    sess = AutoLabSession(
        session_dir=SESSION_DIR,
        asset_id=ASSET_ID,
        concept_img=BLUEPRINT_IMG,
        domain="weapon",
        target_height_mm=216.0,
    )
    if args.cmd == "compose":
        res = sess.compose_blind_ab(
            tag=args.tag,
            cand_a_id=args.champ,
            cand_a_metrics=_load_metrics(sess, args.champ),
            cand_b_id=args.challenger,
            cand_b_metrics=_load_metrics(sess, args.challenger),
            seed=args.seed,
            include_diff=True,
        )
        print("BLIND_SHEET:", res["sheet_path"])
        print("BLIND_KEY:", res["key_path"])
        print("--- JUDGE PROMPT ---")
        print(res["prompt"])
    else:
        key = json.loads((sess.blind_dir / f"{args.tag}_blind_key.json").read_text(encoding="utf-8"))
        out = sess.record_duel_decision(
            round_id=args.round_id,
            challenger_metrics=_load_metrics(sess, args.challenger),
            champion_metrics=_load_metrics(sess, args.champ),
            blind_key=key,
            flash_verdict=json.loads(args.flash_json),
            pro_verdict=json.loads(args.pro_json),
            hypothesis=args.hypothesis,
            technique=args.technique,
            challenger_id=args.challenger,
            champion_id=args.champ,
        )
        print(json.dumps(out["gate"], indent=2))
        print("CHAMPION_NOW:", sess.get_champion())


if __name__ == "__main__":
    main()
