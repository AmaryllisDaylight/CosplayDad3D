"""Unit tests for the standing 75-85% hero-height cover framing standard."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

from cosplaydad.media import cover_style_engine as cse


def _make_studio_hero_photo(size: tuple[int, int] = (2400, 1800), box: tuple[int, int, int, int] = (900, 350, 1500, 1350)) -> Image.Image:
    """Create a synthetic dark-studio photo with a warm bronze hero product and neutral grey turntable."""
    im = Image.new("RGB", size, (10, 12, 16))
    d = ImageDraw.Draw(im)
    # Neutral grey felt turntable beneath product
    d.ellipse([550, 950, 1850, 1650], fill=(72, 72, 72))
    # Warm painted bronze hero product
    d.rounded_rectangle(box, radius=40, fill=(195, 145, 78))
    return im


def test_detect_studio_subject_bbox_ignores_neutral_turntable() -> None:
    box = (900, 320, 1500, 1320)
    im = _make_studio_hero_photo(box=box)
    det = cse.detect_studio_subject_bbox(im, exclude_neutral_felt=True, pad_px=4)
    # Should closely track the warm bronze hero, not the wider/lower neutral grey turntable
    assert abs(det[0] - box[0]) <= 25
    assert abs(det[1] - box[1]) <= 25
    assert abs(det[2] - box[2]) <= 25
    assert abs(det[3] - box[3]) <= 25


def test_frame_hero_to_height_frac_enforces_75_85_range_web_and_app() -> None:
    box = (900, 350, 1500, 1350)
    im = _make_studio_hero_photo(box=box)

    for size, target in [((2400, 1800), 0.80), ((1800, 2400), 0.78)]:
        framed, dst_bbox = cse.frame_hero_to_height_frac(
            im,
            size[0],
            size[1],
            hero_bbox=box,
            target_height_frac=target,
            hero_x_center=0.50,
            hero_y_center=0.55,
            suppress_neutral_felt=True,
        )
        assert framed.size == size
        ok, frac, msg = cse.verify_cover_hero_framing(dst_bbox, size)
        assert ok, msg
        assert cse.HERO_HEIGHT_MIN_FRAC <= frac <= cse.HERO_HEIGHT_MAX_FRAC


def test_render_cover_auto_fit_hero_height_web_and_app(tmp_path: Path) -> None:
    src = tmp_path / "hero.jpg"
    _make_studio_hero_photo(box=(900, 350, 1500, 1350)).save(src, quality=95)

    spec = cse.CoverSpec(
        model_id="MW_TEST",
        model_name="Test Bracer",
        category="cosplay_props",
        layout="right_split",
        src_path=str(src),
        badge_text="COSPLAY ARMOR • TEST",
        title_text="TEST FORGE\nCOSPLAY BRACER",
        sub_text="ANVIL & HAMMER • 1\" STRAP SLOTS",
        bottom_pills=["215mm ADULT FIT", "2-PLATE .3MF"],
        auto_fit_hero_height=True,
        target_hero_height_frac=0.82,
        app_target_hero_height_frac=0.78,
        compact_header=True,
        split_col_frac=0.54,
        suppress_turntable=True,
        suppress_neutral_turntable_felt=True,
    )
    web = cse.render_cover(spec, size=(2400, 1800))
    app = cse.render_cover(spec, size=(1800, 2400))
    assert web.size == (2400, 1800)
    assert app.size == (1800, 2400)

    spec_ml = cse.CoverSpec(
        model_id="MW_TEST_ML",
        model_name="Test Multiline Portrait",
        category="cosplay_props",
        layout="left_split",
        src_path=str(src),
        badge_text="COSPLAY MASK • 1-PIECE PRINT",
        title_text="JESTER MASK\nTHE FREAK CIRCUS",
        sub_text="CARVED PAINT GROOVES • ADULT M-XL FIT",
        bottom_pills=["256mm 1-PIECE FIT", "ADULT M-XL FIT"],
        auto_fit_hero_height=True,
        target_hero_height_frac=0.80,
        app_target_hero_height_frac=0.76,
        compact_header=True,
        allow_multiline_top_title=True,
    )
    app_ml = cse.render_cover(spec_ml, size=(1800, 2400))
    assert app_ml.size == (1800, 2400)
