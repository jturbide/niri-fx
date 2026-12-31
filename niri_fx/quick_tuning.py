"""Studio's simple sliders and Surprise me pairings, described as data.

The sliders edit ordinary, validated effect fields: there is no separate intensity
or mood stored in a look. Browser code reads this metadata from the catalog, so a
new family only needs a rule here to work with the same three controls.
"""

from .model import PARAMETERS

SPEED_LIMITS = PARAMETERS["open_ms"]["limits"]

# The first matching rule names the field that reads as "how strong" for a style.
# Ranges stay inside the full limits so both slider ends remain usable every day.
# Iris reveals have no strength of their own and are deliberately absent.
INTENSITY_RULES = (
    {
        "family": "fragments",
        "when": {"gravity": "center"},
        "parameter": "gravity_strength",
        "range": (0.3, 2.4),
    },
    {"family": "fragments", "parameter": "scatter", "range": (0, 240)},
    {"family": "slices", "parameter": "slice_distance", "range": (0, 420)},
    {"family": "elastic", "parameter": "elastic_strength", "range": (0, 1)},
    {"family": "dissolve", "parameter": "edge_width", "range": (0, 0.2)},
    {"family": "pixels", "parameter": "pixel_size", "range": (4, 44)},
    {"family": "wisps", "parameter": "wisp_drift", "range": (20, 220)},
    # Twist is signed: the slider changes how far it turns, never which way.
    {
        "family": "distortion",
        "when": {"distortion_mode": "vortex"},
        "parameter": "distortion_twist",
        "range": (30, 540),
    },
    {"family": "distortion", "parameter": "distortion_strength", "range": (4, 80)},
    {"family": "hexagons", "parameter": "hex_spread", "range": (0.3, 2)},
    # Light only matters to the glowing motions; depth is what the others show.
    *(
        {
            "family": "retro",
            "when": {"retro_motion": motion},
            "parameter": "light_intensity",
            "range": (0.3, 1.5),
        }
        for motion in ("beam", "fire", "domino")
    ),
    {"family": "retro", "parameter": "retro_depth", "range": (0.15, 1)},
    *(
        {"family": family, "parameter": "light_intensity", "range": (0.2, 1.5)}
        for family in PARAMETERS["light_intensity"]["families"]
        if family != "retro"
    ),
)

# Each mood lists styles that already look right together, so any opening can be
# paired with any closing. Hue ranges apply only to styles that have a glow color.
MOODS = {
    "firelight": {
        "open": ("burn-away", "ember-erosion", "page-roll"),
        "close": ("burn-away", "ember-erosion"),
        "hues": ((14, 38),),
        "duration": (750, 1050),
    },
    "spirit-flame": {
        "open": ("burn-away", "ghost-wisps", "smoke-form"),
        "close": ("burn-away", "ghost-wisps", "smoke-form"),
        "hues": ((150, 175), (200, 225), (265, 290)),
        "duration": (850, 1150),
    },
    "crystal": {
        "open": ("deep-freeze", "shattered-glass", "triangle-shatter"),
        "close": ("deep-freeze", "shattered-glass", "triangle-shatter"),
        "hues": ((180, 215),),
        "duration": (800, 1100),
    },
    "liquid": {
        "open": ("molten-pour", "ink-spread", "jelly"),
        "close": ("molten-pour", "ink-bloom", "ripple-collapse"),
        "hues": ((190, 230), (260, 290), (32, 46)),
        "duration": (750, 1000),
    },
    "projection": {
        "open": ("hologram-scan", "signal-glitch", "pixel-wipe"),
        "close": ("hologram-scan", "chromatic-glitch", "pixel-dust"),
        "hues": ((130, 160), (180, 200), (290, 315)),
        "duration": (700, 1000),
    },
    "paper": {
        "open": ("page-roll", "paper-plane", "ribbon-fold", "venetian-shutter"),
        "close": ("page-roll", "paper-plane", "torn-fabric", "burn-away"),
        "hues": ((22, 42),),
        "duration": (700, 950),
    },
    "desert": {
        "open": ("sandfall", "golden-sand", "dust-drift"),
        "close": ("sandfall", "golden-sand", "dust-drift"),
        "hues": ((28, 46),),
        "duration": (850, 1150),
    },
    "deep-space": {
        "open": ("arcane-portal", "vortex-fold", "soft-swirl", "ghost-wisps"),
        "close": ("arcane-portal", "black-hole", "vortex-fold", "implosion"),
        "hues": ((225, 285),),
        "duration": (650, 900),
    },
    "storm": {
        "open": ("thunderstrike", "ghost-wisps", "smoke-form"),
        "close": ("thunderstrike", "smoke-form", "ember-erosion"),
        "hues": ((200, 230), (265, 290), (340, 355)),
        "duration": (850, 1100),
    },
    "garden": {
        "open": ("butterfly-flight", "iris-bloom", "ribbon-wave"),
        "close": ("butterfly-flight", "dust-drift", "iris-bloom"),
        "hues": ((20, 48), (200, 220), (300, 335)),
        "duration": (900, 1150),
    },
    "playful": {
        "open": ("spring-wobble", "corner-spring", "bubble-burst"),
        "close": ("twist-snap", "bubble-burst", "mixed-confetti"),
        "hues": (),
        "duration": (650, 900),
    },
    "geometry": {
        "open": ("hexagon-burst", "hex-swarm", "directional-wave"),
        "close": ("hive-collapse", "hex-swarm", "mosaic-burst"),
        "hues": (),
        "duration": (650, 900),
    },
    "quiet": {
        "open": ("momentum-glide", "soft-phase", "iris-bloom"),
        "close": ("soft-phase", "iris-bloom", "frost-vanish"),
        "hues": ((195, 225),),
        "duration": (320, 520),
    },
}


def quick_tuning_documents():
    """Fresh JSON-ready metadata for the browser; nothing here is a saved setting."""
    return {
        "speed_limits": list(SPEED_LIMITS),
        "intensity_rules": [
            {**rule, "when": dict(rule.get("when", {})), "range": list(rule["range"])}
            for rule in INTENSITY_RULES
        ],
        "color_families": list(PARAMETERS["edge_hue"]["families"]),
        "moods": {
            name: {
                "open": list(mood["open"]),
                "close": list(mood["close"]),
                "hues": [list(hue) for hue in mood["hues"]],
                "duration": list(mood["duration"]),
            }
            for name, mood in MOODS.items()
        },
    }
