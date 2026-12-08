"""Load and validate a client's config: brand.yaml, meta.yaml, catalog.csv, campaign.yaml.

Everything is read relative to the client directory (``clients/<name>/``). Loading never
touches the network. ``validate_client`` returns a list of issues instead of raising, so
one run shows everything that needs fixing.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

# A Meta access token starts with EAA followed by a long base64-ish tail.
TOKEN_RE = re.compile(r"EAA[A-Za-z0-9]{20,}")
HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
SIZES_RE = re.compile(r"^\s*(\d{2})\s*[-–]\s*(\d{2})\s*$")

Gender = Literal["male", "female", "both"]
AdGender = Literal["male", "female"]


class Strict(BaseModel):
    """Base model: unknown keys are errors, so typos in YAML don't pass silently."""

    model_config = ConfigDict(extra="forbid", frozen=True)


def _no_secret(value: str) -> str:
    if TOKEN_RE.search(value):
        raise ValueError("looks like a Meta access token; secrets never go in config files")
    return value


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def parse_sizes(text: str) -> tuple[int, int]:
    m = SIZES_RE.match(text)
    if not m:
        raise ValueError(f"sizes must look like '40-45', got {text!r}")
    lo, hi = int(m.group(1)), int(m.group(2))
    if lo > hi:
        raise ValueError(f"sizes range is reversed: {text!r}")
    return lo, hi


# --------------------------------------------------------------------------- brand.yaml


class Colors(Strict):
    background: str
    title: str
    sizes_text: str

    @field_validator("*")
    @classmethod
    def _hex(cls, v: str) -> str:
        if not HEX_COLOR_RE.match(v):
            raise ValueError(f"colour must be #RRGGBB, got {v!r}")
        return v.upper()


class Fonts(Strict):
    title: Path
    body: Path


class Canvas(Strict):
    feed: tuple[int, int]
    reels: tuple[int, int]


class SizesDefault(Strict):
    male: str
    female: str

    @field_validator("*")
    @classmethod
    def _range(cls, v: str) -> str:
        parse_sizes(v)
        return v


class Brand(Strict):
    name: str
    full_name: str
    instagram: str
    language: str
    logo: Path
    colors: Colors
    fonts: Fonts
    canvas: Canvas
    icons: dict[str, Path] = Field(default_factory=dict)
    footer_text: str
    sizes_default: SizesDefault
    banned_phrases: list[str] = Field(default_factory=list)
    rules: list[str] = Field(default_factory=list)

    def asset_paths(self) -> dict[str, Path]:
        """Every file brand.yaml points to, keyed by where it is set."""
        paths = {"logo": self.logo, "fonts.title": self.fonts.title, "fonts.body": self.fonts.body}
        paths.update({f"icons.{k}": v for k, v in self.icons.items()})
        return paths


# --------------------------------------------------------------------------- meta.yaml


class Targeting(Strict):
    interests: list[str] = Field(default_factory=list)
    behaviors: list[str] = Field(default_factory=list)
    advantage_audience: Literal[0, 1] = 0

    @field_validator("interests", "behaviors")
    @classmethod
    def _ids(cls, v: list[str]) -> list[str]:
        for item in v:
            if not str(item).isdigit():
                raise ValueError(f"targeting ids are numeric strings, got {item!r}")
        return [str(i) for i in v]


class WelcomeMessage(Strict):
    male: str
    female: str


NumericId = Annotated[str, Field(pattern=r"^\d+$")]


class Meta(Strict):
    ad_account_id: Annotated[str, Field(pattern=r"^act_\d+$")]
    page_id: NumericId
    instagram_user_id: NumericId
    instagram_direct_userid: NumericId
    ad_account_timezone: str
    client_timezone: str
    publisher: Literal["graph", "windsor"]
    rule_impressions: Annotated[int, Field(gt=0)]
    countries: list[Annotated[str, Field(pattern=r"^[A-Z]{2}$")]]
    targeting: Targeting
    welcome_message: WelcomeMessage
    ice_breakers: Annotated[list[str], Field(max_length=4)]
    auto_follow_up: bool = False

    @field_validator("ad_account_timezone", "client_timezone")
    @classmethod
    def _tz(cls, v: str) -> str:
        try:
            ZoneInfo(v)
        except (ZoneInfoNotFoundError, ValueError) as e:
            raise ValueError(f"unknown timezone {v!r}") from e
        return v

    @model_validator(mode="before")
    @classmethod
    def _no_secrets(cls, data: object) -> object:
        def walk(x: object) -> None:
            if isinstance(x, str):
                _no_secret(x)
            elif isinstance(x, dict):
                for k, v in x.items():
                    parts = set(re.split(r"[^a-z]+", str(k).lower()))
                    if parts & {"token", "secret", "password", "apikey"} or {"api", "key"} <= parts:
                        raise ValueError(f"key {k!r} looks like a secret; keep secrets out of YAML")
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)

        walk(data)
        return data

    def ad_texts(self) -> dict[str, str]:
        texts = {f"welcome_message.{g}": t for g, t in self.welcome_message.model_dump().items()}
        texts.update({f"ice_breakers[{i}]": t for i, t in enumerate(self.ice_breakers)})
        return texts


# --------------------------------------------------------------------------- catalog.csv


class CatalogItem(Strict):
    row: int
    file: Path | None
    brand: str
    model: str
    colorway: str = ""
    gender: Gender | None = None  # None = not confirmed yet; the model can't be used in ads
    sizes: str = ""
    price_lek: Annotated[int, Field(gt=0)] | None = None
    tags: tuple[str, ...] = ()

    @field_validator("sizes")
    @classmethod
    def _sizes(cls, v: str) -> str:
        if v:
            parse_sizes(v)
        return v

    @property
    def key(self) -> str:
        """Stable id used by campaign.yaml, e.g. ``nike-pegasus-41-gtx``."""
        return slugify(" ".join(p for p in (self.brand, self.model, self.colorway) if p))

    @property
    def display_name(self) -> str:
        return f"{self.brand} {self.model}".strip()

    def fits(self, gender: AdGender) -> bool:
        return self.gender is not None and self.gender in (gender, "both")


CATALOG_COLUMNS = ["file", "brand", "model", "colorway", "gender", "sizes", "price_lek", "tags"]


# --------------------------------------------------------------------------- campaign.yaml


class AdCopy(Strict):
    primary_text: str
    headline: str
    description: str = ""


class Card(Strict):
    """One carousel card or the single image. First model is the hero shot."""

    title: str
    subtitle: str = ""
    models: Annotated[list[str], Field(min_length=1)]
    sizes: str | None = None  # defaults to brand.sizes_default[gender]
    badge: str | None = None  # key in brand.icons
    headline: str = ""  # card headline in Meta (not shown on IG feed)


class Scene(Strict):
    models: Annotated[list[str], Field(min_length=1)]
    text: str = ""
    beats: Annotated[int, Field(gt=0)] = 1


class Ad(Strict):
    code: Annotated[str, Field(pattern=r"^[A-Z]\d+$")]
    gender: AdGender
    format: Literal["carousel", "single", "video"]
    copy_: AdCopy = Field(alias="copy")
    cards: list[Card] = Field(default_factory=list)
    scenes: list[Scene] = Field(default_factory=list)
    music: Path | None = None

    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)

    @model_validator(mode="after")
    def _shape(self) -> Ad:
        if self.format == "carousel" and not 2 <= len(self.cards) <= 10:
            raise ValueError("a carousel needs 2 to 10 cards")
        if self.format == "single" and len(self.cards) != 1:
            raise ValueError("a single-image ad needs exactly 1 card")
        if self.format == "video" and not self.scenes:
            raise ValueError("a video ad needs scenes")
        if self.format != "video" and self.scenes:
            raise ValueError("scenes are only for video ads")
        return self

    def model_keys(self) -> list[str]:
        keys = [k for c in self.cards for k in c.models]
        keys += [k for s in self.scenes for k in s.models]
        return list(dict.fromkeys(keys))


class Campaign(Strict):
    name: str
    start: datetime
    end: datetime
    daily_budget_eur: Annotated[float, Field(gt=0)]
    ads: Annotated[list[Ad], Field(min_length=1)]

    @model_validator(mode="after")
    def _check(self) -> Campaign:
        if self.end <= self.start:
            raise ValueError("end must be after start")
        codes = [a.code for a in self.ads]
        if len(codes) != len(set(codes)):
            raise ValueError("ad codes must be unique")
        return self

    def ad(self, code: str) -> Ad:
        for a in self.ads:
            if a.code == code:
                return a
        raise KeyError(code)

    def texts(self) -> dict[str, str]:
        """Every piece of ad text, keyed by where it lives, for banned-word checks."""
        out: dict[str, str] = {}
        for a in self.ads:
            for k, v in a.copy_.model_dump().items():
                out[f"{a.code}.copy.{k}"] = v
            for i, c in enumerate(a.cards):
                for k in ("title", "subtitle", "headline"):
                    out[f"{a.code}.cards[{i}].{k}"] = getattr(c, k)
            for i, s in enumerate(a.scenes):
                out[f"{a.code}.scenes[{i}].text"] = s.text
        return out


# --------------------------------------------------------------------------- loading


@dataclass(frozen=True)
class Issue:
    level: Literal["error", "warning"]
    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.level.upper():7} {self.where}: {self.message}"


@dataclass
class Client:
    name: str
    root: Path
    brand: Brand | None = None
    meta: Meta | None = None
    catalog: list[CatalogItem] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(i.level == "error" for i in self.issues)

    def item(self, key: str) -> CatalogItem | None:
        return next((c for c in self.catalog if c.key == key), None)


class ConfigError(Exception):
    def __init__(self, issues: list[Issue]):
        self.issues = issues
        super().__init__("\n".join(str(i) for i in issues))


def _fmt_validation(e: ValidationError) -> list[str]:
    out = []
    for err in e.errors():
        loc = ".".join(str(p) for p in err["loc"]) or "(root)"
        msg = err["msg"].removeprefix("Value error, ")
        out.append(f"{loc}: {msg}")
    return out


def _load_yaml(path: Path) -> object:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def _load_model[M: BaseModel](model: type[M], path: Path, issues: list[Issue]) -> M | None:
    if not path.is_file():
        issues.append(Issue("error", path.name, "file is missing"))
        return None
    try:
        return model.model_validate(_load_yaml(path))
    except yaml.YAMLError as e:
        issues.append(Issue("error", path.name, f"not valid YAML: {e}"))
    except ValidationError as e:
        issues.extend(
            Issue("error", f"{path.name} {m.split(':')[0]}", m.split(": ", 1)[-1])
            for m in _fmt_validation(e)
        )
    return None


def load_catalog(path: Path, issues: list[Issue]) -> list[CatalogItem]:
    if not path.is_file():
        issues.append(Issue("error", path.name, "file is missing"))
        return []
    items: list[CatalogItem] = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in CATALOG_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            issues.append(Issue("error", path.name, f"missing columns: {', '.join(missing)}"))
            return []
        for n, raw in enumerate(reader, start=2):  # row 1 is the header
            where = f"{path.name} row {n}"
            row = {k: (v or "").strip() for k, v in raw.items() if k in CATALOG_COLUMNS}
            if not row["model"]:
                issues.append(
                    Issue(
                        "warning",
                        where,
                        f"{row['brand'] or '?'}: model name is "
                        "empty; this row is skipped until it is filled in",
                    )
                )
                continue
            try:
                item = CatalogItem(
                    row=n,
                    file=Path(row["file"]) if row["file"] else None,
                    brand=row["brand"],
                    model=row["model"],
                    colorway=row["colorway"],
                    gender=row["gender"] or None,  # type: ignore[arg-type]
                    sizes=row["sizes"],
                    price_lek=int(row["price_lek"]) if row["price_lek"] else None,
                    tags=tuple(t.strip() for t in row["tags"].split(";") if t.strip()),
                )
            except (ValidationError, ValueError) as e:
                msgs = _fmt_validation(e) if isinstance(e, ValidationError) else [str(e)]
                issues.extend(Issue("error", where, m) for m in msgs)
                continue
            items.append(item)

    seen: dict[str, int] = {}
    for it in items:
        if it.key in seen:
            issues.append(
                Issue(
                    "error",
                    f"{path.name} row {it.row}",
                    f"same brand/model/colorway as row {seen[it.key]} ({it.key})",
                )
            )
        seen.setdefault(it.key, it.row)
    return items


def find_banned(text: str, banned: list[str]) -> list[str]:
    low = text.casefold()
    return [b for b in banned if b.casefold() in low]


def load_client(root: Path) -> Client:
    """Load and cross-check everything in ``clients/<name>/``. Never raises on bad config."""
    root = Path(root)
    client = Client(name=root.name, root=root)
    issues = client.issues
    if not root.is_dir():
        issues.append(Issue("error", str(root), "client directory does not exist"))
        return client

    client.brand = _load_model(Brand, root / "brand.yaml", issues)
    client.meta = _load_model(Meta, root / "meta.yaml", issues)
    client.catalog = load_catalog(root / "catalog.csv", issues)

    if client.brand:
        for where, rel in client.brand.asset_paths().items():
            if not (root / rel).is_file():
                issues.append(Issue("warning", f"brand.yaml {where}", f"{rel} not found"))
        if client.meta:
            for where, text in client.meta.ad_texts().items():
                for b in find_banned(text, client.brand.banned_phrases):
                    issues.append(Issue("error", f"meta.yaml {where}", f"banned phrase {b!r}"))
        for b in find_banned(client.brand.footer_text, client.brand.banned_phrases):
            issues.append(Issue("error", "brand.yaml footer_text", f"banned phrase {b!r}"))

    no_photo = [it for it in client.catalog if it.file is None]
    for it in client.catalog:
        if it.file is not None and not (root / "catalog" / it.file).is_file():
            issues.append(
                Issue("error", f"catalog.csv row {it.row}", f"photo catalog/{it.file} not found")
            )
    _warn_models(issues, [it for it in client.catalog if it.price_lek is None], "have no price_lek")
    _warn_models(
        issues,
        [it for it in client.catalog if it.gender is None],
        "have no gender yet and cannot be used in ads until it is filled in",
    )
    if no_photo:
        names = ", ".join(it.display_name for it in no_photo)
        issues.append(
            Issue(
                "warning",
                "catalog.csv",
                f"{len(no_photo)} models have no photo and cannot be used in "
                f"creatives yet: {names}",
            )
        )
    return client


def _warn_models(issues: list[Issue], items: list[CatalogItem], what: str) -> None:
    """One warning per problem, listing each model once (a model can have many colourways)."""
    if not items:
        return
    names = list(dict.fromkeys(it.display_name for it in items))
    issues.append(
        Issue(
            "warning",
            "catalog.csv",
            f"{len(items)} rows ({len(names)} models) {what}: " + ", ".join(names),
        )
    )


def load_campaign(client: Client, name: str) -> tuple[Campaign | None, list[Issue]]:
    """Load ``campaigns/<name>/campaign.yaml`` and check it against brand and catalogue."""
    issues: list[Issue] = []
    path = client.root / "campaigns" / name / "campaign.yaml"
    campaign = _load_model(Campaign, path, issues)
    if campaign is None:
        return None, issues

    brand = client.brand
    for ad in campaign.ads:
        for key in ad.model_keys():
            item = client.item(key)
            where = f"campaign.yaml {ad.code}"
            if item is None:
                issues.append(Issue("error", where, f"model {key!r} is not in catalog.csv"))
                continue
            if item.file is None:
                issues.append(
                    Issue(
                        "error",
                        where,
                        f"{item.display_name} has no photo in "
                        "catalog/; only models with a photo may be used",
                    )
                )
            if not item.fits(ad.gender):
                issues.append(
                    Issue(
                        "error",
                        where,
                        f"{item.display_name} is tagged {item.gender or 'no gender'}, "
                        f"ad is {ad.gender}",
                    )
                )
        for i, card in enumerate(ad.cards):
            if card.sizes:
                try:
                    parse_sizes(card.sizes)
                except ValueError as e:
                    issues.append(Issue("error", f"campaign.yaml {ad.code}.cards[{i}]", str(e)))
            if card.badge and brand and card.badge not in brand.icons:
                issues.append(
                    Issue(
                        "error",
                        f"campaign.yaml {ad.code}.cards[{i}]",
                        f"badge {card.badge!r} is not in brand.yaml icons",
                    )
                )
        if ad.music and not (client.root / ad.music).is_file():
            issues.append(Issue("error", f"campaign.yaml {ad.code}", f"{ad.music} not found"))

    if brand:
        for where, text in campaign.texts().items():
            for b in find_banned(text, brand.banned_phrases):
                issues.append(Issue("error", f"campaign.yaml {where}", f"banned phrase {b!r}"))
    return campaign, issues


def require(client: Client) -> Client:
    """Raise ConfigError if the client has errors; warnings are allowed."""
    if not client.ok:
        raise ConfigError([i for i in client.issues if i.level == "error"])
    return client
