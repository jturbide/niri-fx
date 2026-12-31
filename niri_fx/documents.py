"""Portable preset documents: validation and serialization without shell dependencies.

The file/HTTP/browser paths accept named parameter data, never arbitrary GLSL.
Schemas describe the outer document shape; each Effect validates its own fields.
"""

import json
import re
from dataclasses import asdict
from pathlib import Path

from .model import PRESET_SCHEMA, Effect
from .profiles import Profile, parse_profile

# Five independent styles plus explicit response controls fit when pretty-printed.
MAX_DOCUMENT_BYTES = 32 * 1024

# Effect settings added after documents were already retained by native sessions.
# Append every new Effect field here so an update keeps accepting older recipes.
LATER_SETTINGS = {
    # 0.25
    "landing",
    "depth",
    "light_intensity",
    "material_scale",
    "material_angle",
    "material_x",
    "material_y",
    # 0.26
    "drawing",
    # 0.28
    "retro_depth",
    "retro_mix",
    "retro_motion",
}


def parse_document(data):
    """Validate a style/profile and derive its stable registry slug. No I/O."""
    profile = isinstance(data, dict) and data.get("kind") == "profile"
    if not profile and (
        not isinstance(data, dict)
        or type(data.get("schema")) is not int
        or data["schema"] != PRESET_SCHEMA
        or not isinstance(data.get("effect"), dict)
    ):
        raise ValueError(
            f"Custom preset must contain schema: {PRESET_SCHEMA}, name, and an effect object"
        )
    if not profile and set(data) != {"schema", "name", "effect"}:
        raise ValueError("Preset requires schema, name and effect only")
    name = data.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,47}", name):
        raise ValueError(
            "Preset name must be 1–48 letters, numbers, spaces, hyphens or underscores"
        )
    slug = re.sub(r"[ _-]+", "-", name.lower()).rstrip("-")
    try:
        effect = parse_profile(data) if profile else Effect(**data["effect"])
    except TypeError as error:
        raise ValueError(f"Unsupported effect parameters: {error}") from error
    return name, slug, effect


def load_document(path):
    """Read at most the same byte limit used by Studio, then validate atomically."""
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_DOCUMENT_BYTES + 1)
    if len(raw) > MAX_DOCUMENT_BYTES:
        raise ValueError("Custom preset must be at most 32 KiB")
    data = json.loads(raw)
    parse_document(data)
    return data


def effect_document(name, effect):
    """Serialize the current preset format; older formats are not supported."""
    if isinstance(effect, Profile):
        return effect.document(name)
    return {"schema": PRESET_SCHEMA, "name": name, "effect": asdict(effect)}


def retained_document_matches(saved, current):
    """Whether a retained document is canonical, allowing settings newer than it.

    A missing setting is accepted only when it was added later and still has the
    default that keeps the older appearance. Everything else must match exactly.
    """
    if not isinstance(saved, dict) or not isinstance(current, dict):
        return saved == current
    defaults = asdict(Effect())
    return not set(saved) - set(current) and all(
        retained_document_matches(saved[key], value)
        if key in saved
        else key in LATER_SETTINGS and value == defaults[key]
        for key, value in current.items()
    )
