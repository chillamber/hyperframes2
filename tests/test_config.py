from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from adgen.config import (
    ConfigError,
    load_campaign,
    load_client,
    parse_sizes,
    require,
    slugify,
)

REPO = Path(__file__).resolve().parents[1]
UBS = REPO / "clients" / "ubs"


# A small catalogue for tests that edit it, so they don't depend on the real one.
SMALL_CATALOG = """file,brand,model,colorway,gender,sizes,price_lek,tags
,Nike,Pegasus 41 GTX,,male,40-45,,waterproof
,Nike,Air Max 270 GTX,,male,40-45,,waterproof
,Adidas,Samba,,female,36-40,,
,New Balance,9060,,both,36-45,,
,Hoka,,,male,40-45,,
,Asics,GEL-NYC,,,,,
"""


@pytest.fixture
def ubs(tmp_path: Path) -> Path:
    """A writable copy of the UBS config with SMALL_CATALOG and no photos or media."""
    dst = tmp_path / "ubs"
    shutil.copytree(UBS, dst, ignore=shutil.ignore_patterns("reference", "catalog"))
    (dst / "catalog").mkdir()
    (dst / "catalog.csv").write_text(SMALL_CATALOG)
    return dst


def errors(issues):
    return [i for i in issues if i.level == "error"]


def test_ubs_config_loads_without_errors():
    c = load_client(UBS)
    assert errors(c.issues) == [], "\n".join(map(str, c.issues))
    assert c.brand.name == "UBS"
    assert c.meta.ad_account_id == "act_2202158529921537"
    assert c.meta.client_timezone == "Europe/Tirane"
    assert len(c.catalog) > 200
    assert all(it.file is not None for it in c.catalog)  # every row is a cut-out
    require(c)


def test_real_catalog_keys_and_gender():
    c = load_client(UBS)
    nb = c.item("new-balance-9060-15-1")
    assert nb is not None and nb.fits("male") and nb.fits("female")
    samba = c.item("adidas-samba-16-1")
    assert samba is not None and samba.fits("female") and not samba.fits("male")
    assert "waterproof" in c.item("the-north-face-vectiv-enduris-42-1").tags


def test_warns_about_what_is_missing(ubs: Path):
    (ubs / "logo" / "ubs_logo.png").unlink()
    c = load_client(ubs)
    text = "\n".join(map(str, c.issues))
    assert errors(c.issues) == []
    assert "Hoka: model name is empty" in text
    assert "logo/ubs_logo.png not found" in text
    assert "5 models have no photo" in text
    assert "1 rows (1 models) have no gender yet" in text


def test_model_without_gender_fits_no_ad(ubs: Path):
    c = load_client(ubs)
    asics = c.item("asics-gel-nyc")
    assert asics.gender is None and not asics.fits("male") and not asics.fits("female")
    nb = c.item("new-balance-9060")
    assert nb.fits("male") and nb.fits("female")
    assert not c.item("adidas-samba").fits("male")


def test_parse_sizes_and_slugify():
    assert parse_sizes("40-45") == (40, 45)
    assert parse_sizes("36–40") == (36, 40)
    with pytest.raises(ValueError):
        parse_sizes("45-40")
    assert slugify("UGG Goldenstar Evelina Clog") == "ugg-goldenstar-evelina-clog"
    assert slugify("Për shi") == "per-shi"


def test_secret_in_meta_yaml_is_rejected(ubs: Path):
    meta = yaml.safe_load((ubs / "meta.yaml").read_text())
    meta["access_token"] = "x"
    (ubs / "meta.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True))
    c = load_client(ubs)
    assert any("secret" in i.message for i in errors(c.issues))
    with pytest.raises(ConfigError):
        require(c)


def test_token_value_is_rejected_anywhere_in_meta(ubs: Path):
    meta = yaml.safe_load((ubs / "meta.yaml").read_text())
    meta["ice_breakers"] = ["EAA" + "B" * 40]
    (ubs / "meta.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True))
    assert any("access token" in i.message for i in errors(load_client(ubs).issues))


def test_bad_values_are_reported(ubs: Path):
    meta = yaml.safe_load((ubs / "meta.yaml").read_text())
    meta["ad_account_id"] = "2202158529921537"
    meta["client_timezone"] = "Europe/Nowhere"
    meta["unknown_key"] = 1  # a typo, not a secret: must say "extra", not "secret"
    (ubs / "meta.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True))
    msgs = "\n".join(map(str, errors(load_client(ubs).issues)))
    assert "ad_account_id" in msgs
    assert "unknown timezone" in msgs
    assert "unknown_key" in msgs


def test_banned_phrase_in_welcome_message(ubs: Path):
    meta = yaml.safe_load((ubs / "meta.yaml").read_text())
    meta["welcome_message"]["male"] = "Atlete origjinale, dërgesë falas"
    (ubs / "meta.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True))
    msgs = [i.message for i in errors(load_client(ubs).issues)]
    assert "banned phrase 'origjinale'" in msgs
    assert "banned phrase 'dërgesë falas'" in msgs


def test_catalog_photo_must_exist(ubs: Path):
    csv_path = ubs / "catalog.csv"
    lines = csv_path.read_text().splitlines()
    lines[1] = "nite.png" + lines[1]
    csv_path.write_text("\n".join(lines) + "\n")
    msgs = [i.message for i in errors(load_client(ubs).issues)]
    assert "photo catalog/nite.png not found" in msgs
    (ubs / "catalog" / "nite.png").write_bytes(b"png")
    assert errors(load_client(ubs).issues) == []


def _write_campaign(root: Path, data: dict) -> None:
    d = root / "campaigns" / "test"
    d.mkdir(parents=True, exist_ok=True)
    (d / "campaign.yaml").write_text(yaml.safe_dump(data, allow_unicode=True))


def _campaign(**ad_overrides) -> dict:
    ad = {
        "code": "M1",
        "gender": "male",
        "format": "carousel",
        "copy": {"primary_text": "Atlete GORE-TEX", "headline": "Gati për shi"},
        "cards": [
            {"title": "GATI PËR SHI", "models": ["nike-pegasus-41-gtx"], "badge": "waterproof"},
            {"title": "NIKE AIR MAX 270", "models": ["nike-air-max-270-gtx"]},
        ],
    }
    ad.update(ad_overrides)
    return {
        "name": "test",
        "start": "2026-12-10T00:00:00+01:00",
        "end": "2026-12-24T23:59:00+01:00",
        "daily_budget_eur": 5,
        "ads": [ad],
    }


def _give_photos(root: Path, *rows: int) -> None:
    csv_path = root / "catalog.csv"
    lines = csv_path.read_text().splitlines()
    for r in rows:
        lines[r - 1] = f"p{r}.png" + lines[r - 1]
        (root / "catalog" / f"p{r}.png").write_bytes(b"png")
    csv_path.write_text("\n".join(lines) + "\n")


def test_campaign_requires_photos_and_matching_gender(ubs: Path):
    _write_campaign(ubs, _campaign())
    c = load_client(ubs)
    _, issues = load_campaign(c, "test")
    assert sum("has no photo" in i.message for i in issues) == 2

    _give_photos(ubs, 2, 3)  # Pegasus 41 GTX, Air Max 270 GTX
    c = load_client(ubs)
    camp, issues = load_campaign(c, "test")
    assert errors(issues) == [], issues
    assert camp.ad("M1").model_keys() == ["nike-pegasus-41-gtx", "nike-air-max-270-gtx"]

    data = _campaign()
    data["ads"][0]["cards"][1]["models"] = ["adidas-samba"]
    _write_campaign(ubs, data)
    _, issues = load_campaign(load_client(ubs), "test")
    assert any("tagged female, ad is male" in i.message for i in issues)


def test_campaign_shape_and_banned_words(ubs: Path):
    _give_photos(ubs, 2, 3)
    _write_campaign(ubs, _campaign(format="single"))
    _, issues = load_campaign(load_client(ubs), "test")
    assert any("exactly 1 card" in i.message for i in issues)

    _write_campaign(ubs, _campaign(copy={"primary_text": "Atlete — origjinale", "headline": "x"}))
    msgs = [i.message for i in load_campaign(load_client(ubs), "test")[1]]
    assert "banned phrase '—'" in msgs
    assert "banned phrase 'origjinale'" in msgs


def test_missing_campaign_is_an_error(ubs: Path):
    camp, issues = load_campaign(load_client(ubs), "nope")
    assert camp is None and issues[0].message == "file is missing"
