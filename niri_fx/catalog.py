"""Finished action pairings built from the same presets used by every interface.

Keep recipes as preset references so a renderer or preset fix reaches all uses.
Finished combos can apply a small set of action-specific refinements to those
references without changing the single styles or their other uses.
Single styles and profiles remain distinct documents; interfaces must not flatten
a profile into its opening effect when reviewing or applying a selection.
"""

from dataclasses import replace

from .action_sets import ACTION_SETS
from .documents import effect_document
from .model import FAMILIES, Effect
from .motion import MOTION_PACKS
from .presets import PRESETS
from .profiles import Profile

# Editorial starting points, not another preset registry or parameter source.
# All IDs refer to the same immutable styles used by Studio and shell pickers.
# Every family has at least one entry, so this list shows each kind of effect.
RECOMMENDED = {
    "balanced": "Everyday textured fragments",
    "explosion": "A dense outward burst",
    "implosion": "Pieces collapse toward the center",
    "alternating-blinds": "Strips slide in alternating directions",
    "spring-wobble": "A springy whole-window wobble",
    "frost-vanish": "A frosted dissolve",
    "pixel-wipe": "A progressive pixel reveal",
    "ghost-wisps": "Soft drifting wisps",
    "shockwave": "An expanding distortion wave",
    "burn-away": "Fire eats the window like paper",
    "shattered-glass": "Cracks spread, then shards fall",
    "spark-portal": "A ring of sparks swallows the window",
    "thunderstrike": "Lightning strikes and burns it away",
    "butterfly-flight": "The window becomes a flock of butterflies",
    "paper-plane": "A sheet folds up and flies off",
    "hologram-scan": "A projector beams the window out",
    "molten-pour": "The window melts and pours away",
    "page-roll": "The window rolls up like a page",
    "golden-sand": "Sand pours into a dune",
    "deep-freeze": "Frost grows over the window",
    "torn-fabric": "Cloth rips down the middle",
    "smoke-form": "The window drifts off as smoke",
    "hexagon-burst": "Honeycomb cells fly apart",
    "iris-bloom": "A round shutter closes",
}


# Opening style, closing style, and the visible intent of the pairing.
PROFILE_RECIPES = {
    "fragment-flow": ("balanced", "implosion", "Textured assembly, then an inward collapse"),
    "burst-and-drift": ("explosion", "dust-drift", "A strong arrival followed by drifting dust"),
    "frost-and-fragments": (
        "frost-vanish",
        "pixel-dust",
        "A frosted reveal that breaks into pixels",
    ),
    "spring-and-ember": (
        "spring-wobble",
        "ember-erosion",
        "A playful spring with a monochrome fade",
    ),
    "ghost-and-shockwave": ("ghost-wisps", "shockwave", "Soft wisps arrive; a ripple clears them"),
    "pixel-shuffle": ("pixel-wipe", "pixelate", "A pixel reveal and a chunky pixel exit"),
    "ribbon-exit": ("alternating-blinds", "ribbon-fold", "Alternating strips arrive and fold away"),
    "geometric-flow": ("triangle-shatter", "hex-swarm", "Triangles assemble; hexagons drift away"),
    "ribbon-current": (
        "ribbon-wave",
        "ribbon-transfer",
        "Waving ribbons arrive; alternating strips leave",
    ),
    "soft-landing": (
        "momentum-glide",
        "frost-vanish",
        "A gentle elastic arrival and a frosted exit",
    ),
    "gentle-motion": (
        "momentum-glide",
        "frost-vanish",
        "Gentle arrivals and smooth desktop settling",
    ),
    "balanced-motion": (
        "balanced",
        "implosion",
        "Everyday fragments with restrained desktop motion",
    ),
    "playful-motion": (
        "spring-wobble",
        "bubble-burst",
        "Springy arrivals and lightly bouncing desktop motion",
    ),
    "snappy": (
        "momentum-glide",
        "momentum-glide",
        "Fast and quiet; windows simply settle in and out",
    ),
    "spotlight": (
        "iris-bloom",
        "iris-bloom",
        "A circle opens onto the window, then closes to a point",
    ),
    "event-horizon": (
        "vortex-fold",
        "black-hole",
        "Windows unwind from a swirl and are pulled back into it",
    ),
    "sliding-halves": (
        "split-curtain",
        "split-curtain",
        "Two halves slide together, then slide apart",
    ),
    "window-blinds": (
        "venetian-shutter",
        "venetian-shutter",
        "Slats turn open in place, then shut",
    ),
    "lost-signal": (
        "signal-glitch",
        "chromatic-glitch",
        "A brief glitch tunes in; colors split on exit",
    ),
    "ink-wash": (
        "ink-spread",
        "ink-spread",
        "The window fills in around an ink blot, then soaks away",
    ),
    "slow-burn": ("ember-erosion", "ember-erosion", "Glowing edges burn the window in and out"),
    "honeycomb": (
        "hexagon-burst",
        "hive-collapse",
        "Hexagon cells lock together, then fold inward",
    ),
    "gravity-drop": ("earth", "earth", "Pieces rise into place, then fall away"),
    "tile-sweep": (
        "directional-wave",
        "directional-wave",
        "Small tiles build the window from one side to the other",
    ),
    "starfall": ("mixed-confetti", "mixed-confetti", "Stars gather into a window, then rain down"),
    "jelly-twist": ("jelly", "twist-snap", "A wobbly arrival and a twisting exit"),
    "inferno": ("burn-away", "burn-away", "Fire uncovers the window, then burns it away"),
    "spirit-fire": ("blue-flame", "blue-flame", "The same slow burn in cold blue flame"),
    "breaking-glass": (
        "shattered-glass",
        "shattered-glass",
        "Shards fly together, then the window cracks and falls",
    ),
    "molten-gold": (
        "liquid-gold",
        "liquid-gold",
        "The window turns to gold as it pours in and melts away",
    ),
    "holodeck": (
        "hologram-scan",
        "hologram-scan",
        "A projector scans the window in and beams it out",
    ),
    "scan-and-shatter": (
        "hologram-scan",
        "shattered-glass",
        "A hologram becomes solid, then breaks like glass",
    ),
    "paper-to-ash": ("page-roll", "burn-away", "A page unrolls, then burns to ash"),
    "torn-away": ("page-roll", "torn-fabric", "A page unrolls, then rips in two like cloth"),
    "first-frost": (
        "deep-freeze",
        "deep-freeze",
        "The window thaws out of feathered frost, then freezes over",
    ),
    "hourglass": (
        "golden-sand",
        "golden-sand",
        "Golden sand rises into a window, then pours away",
    ),
    "up-in-smoke": (
        "smoke-form",
        "smoke-form",
        "Smoke gathers into a window, then drifts off",
    ),
    "ice-and-smoke": (
        "deep-freeze",
        "smoke-form",
        "Frost clears from the window, which leaves as smoke",
    ),
    "metamorphosis": (
        "butterfly-flight",
        "butterfly-flight",
        "Butterflies settle into a window, then take flight",
    ),
    "portal-jump": (
        "spark-portal",
        "spark-portal",
        "A ring of sparks lets the window in, then takes it away",
    ),
    "stormbreak": (
        "thunderstrike",
        "thunderstrike",
        "Lightning strikes the window into place, then burns it away",
    ),
    "paper-flight": (
        "paper-plane",
        "paper-plane",
        "A paper plane lands and unfolds, then folds up and flies off",
    ),
}
PROFILE_MOTIONS = {f"{key}-motion": value for key, value in MOTION_PACKS.items()}
PROFILE_RECIPES.update(
    {
        name: (recipe.opening, recipe.closing, recipe.description)
        for name, recipe in ACTION_SETS.items()
    }
)

# A compact complete-combo selection, independent of the single-style starters.
# Keep fragments first and the descriptions sourced from the same recipes shown
# in CLI, Studio and shell pickers. This is browsing metadata, not saved settings.
RECOMMENDED_PROFILES = {
    name: PROFILE_RECIPES[name][2]
    for name in (
        "fragment-flow",
        "breaking-glass",
        "holodeck",
        "paper-to-ash",
        "torn-away",
        "first-frost",
        "portal-jump",
        "stormbreak",
        "soft-landing",
        "slow-burn",
        "ribbon-current",
        "snappy",
        "event-horizon",
        "playful-motion",
        "honeycomb",
        "spotlight",
        "geometric-flow",
    )
}

# Refine only the action being used: choosing a finished combo must not mutate
# its source presets or opt into resize/movement. Equal piece/strip counts help
# paired effects feel related; shorter exits and damped springs keep the sequence
# readable without delaying everyday interaction. Unlisted fields keep following
# the source preset, so renderer fixes and shared settings still reach the combo.
PROFILE_TUNING = {
    "fragment-flow": {
        "open": {"open_ms": 560, "scatter": 105, "spin": 140, "stagger": 0.12},
        "close": {
            "close_ms": 520,
            "particles": 720,
            "gravity_strength": 1.3,
            "spin": 160,
            "stagger": 0.12,
        },
    },
    "soft-landing": {
        "open": {
            "open_ms": 480,
            "elastic_strength": 0.28,
            "elastic_damping": 3.6,
            "elastic_stretch": 0.16,
            "elastic_twist": 1,
        },
        "close": {"close_ms": 600, "edge_width": 0.06, "edge_saturation": 0.2},
    },
    "ribbon-current": {
        "open": {
            "open_ms": 760,
            "slice_distance": 135,
            "slice_stagger": 0.12,
            "slice_rotation": 3,
            "wave_strength": 0.75,
        },
        "close": {
            "close_ms": 640,
            "slice_count": 18,
            "slice_distance": 135,
            "slice_stagger": 0.1,
            "slice_rotation": 3,
            "wave_strength": 0.35,
        },
    },
    "playful-motion": {
        "open": {
            "open_ms": 760,
            "elastic_strength": 0.68,
            "elastic_frequency": 2,
            "elastic_damping": 2.4,
        },
        "close": {
            "close_ms": 620,
            "scatter": 130,
            "gravity_strength": 0.65,
            "spin": 65,
            "stagger": 0.12,
        },
    },
    "geometric-flow": {
        "open": {
            "open_ms": 680,
            "particles": 480,
            "scatter": 140,
            "gravity_strength": 0.6,
            "spin": 150,
            "stagger": 0.07,
        },
        "close": {
            "close_ms": 620,
            "particles": 480,
            "scatter": 120,
            "spin": 90,
            "swirl": 18,
            "stagger": 0.07,
        },
    },
    "snappy": {
        "open": {
            "open_ms": 220,
            "elastic_strength": 0.05,
            "elastic_damping": 4,
            "elastic_stretch": 0.05,
            "elastic_twist": 0,
        },
        "close": {
            "close_ms": 180,
            "elastic_strength": 0.05,
            "elastic_damping": 4,
            "elastic_stretch": 0.05,
            "elastic_twist": 0,
        },
    },
    "spotlight": {
        "open": {"open_ms": 520, "iris_softness": 0.03},
        "close": {"close_ms": 440, "iris_softness": 0.03},
    },
    "event-horizon": {
        "open": {"open_ms": 700},
        "close": {"close_ms": 640, "swirl": 140, "particles": 1100},
    },
    "sliding-halves": {
        "open": {"open_ms": 640, "slice_count": 2, "slice_distance": 340, "slice_stagger": 0},
        "close": {"close_ms": 560, "slice_count": 2, "slice_distance": 340, "slice_stagger": 0},
    },
    "window-blinds": {
        "open": {"open_ms": 620, "slice_count": 12, "slice_stagger": 0.3, "slice_order": "forward"},
        "close": {
            "close_ms": 540,
            "slice_count": 12,
            "slice_stagger": 0.3,
            "slice_order": "forward",
        },
    },
    "lost-signal": {"open": {"open_ms": 420}, "close": {"close_ms": 460}},
    "ink-wash": {"open": {"open_ms": 800}, "close": {"close_ms": 760}},
    "slow-burn": {
        "open": {
            "open_ms": 780,
            "edge_width": 0.12,
            "edge_hue": 24,
            "edge_saturation": 0.95,
            "edge_brightness": 1,
            "edge_char": 0.35,
        },
        "close": {
            "close_ms": 800,
            "edge_width": 0.12,
            "edge_hue": 24,
            "edge_saturation": 0.95,
            "edge_brightness": 1,
            "edge_char": 0.35,
        },
    },
    "honeycomb": {
        "open": {"open_ms": 720, "hex_size": 30},
        "close": {"close_ms": 680, "hex_size": 30},
    },
    "gravity-drop": {
        "open": {"open_ms": 620, "particles": 260, "gravity_strength": 1.5, "scatter": 40},
        "close": {"close_ms": 600, "particles": 260, "gravity_strength": 1.8, "scatter": 40},
    },
    "tile-sweep": {"open": {"open_ms": 760}, "close": {"close_ms": 700}},
    "starfall": {
        "open": {
            "open_ms": 720,
            "fragment_shape": "star",
            "fragment_secondary": "star",
            "particles": 96,
            "spin": 120,
            "gravity_strength": 0.9,
        },
        "close": {
            "close_ms": 760,
            "fragment_shape": "star",
            "fragment_secondary": "star",
            "particles": 96,
            "spin": 120,
            "gravity_strength": 1.3,
        },
    },
    "jelly-twist": {"open": {"open_ms": 760}, "close": {"close_ms": 600}},
    "inferno": {
        "open": {"open_ms": 1000, "light_intensity": 1.2},
        "close": {"close_ms": 1050, "light_intensity": 1.2},
    },
    "spirit-fire": {"open": {"open_ms": 1000}, "close": {"close_ms": 1050}},
    "breaking-glass": {"open": {"open_ms": 800}, "close": {"close_ms": 800}},
    "molten-gold": {"open": {"open_ms": 900}, "close": {"close_ms": 950}},
    "holodeck": {"open": {"open_ms": 800}, "close": {"close_ms": 750}},
    "scan-and-shatter": {
        "open": {"open_ms": 900, "edge_hue": 195},
        "close": {"close_ms": 1000, "edge_hue": 195, "edge_saturation": 0.65},
    },
    "paper-to-ash": {"open": {"open_ms": 780}, "close": {"close_ms": 800}},
    "torn-away": {"open": {"open_ms": 780}, "close": {"close_ms": 800}},
    "first-frost": {"open": {"open_ms": 800}, "close": {"close_ms": 800}},
    "hourglass": {"open": {"open_ms": 950}, "close": {"close_ms": 1050}},
    "up-in-smoke": {"open": {"open_ms": 900}, "close": {"close_ms": 950}},
    "ice-and-smoke": {"open": {"open_ms": 900}, "close": {"close_ms": 950}},
    "metamorphosis": {"open": {"open_ms": 1050}, "close": {"close_ms": 1150}},
    "portal-jump": {"open": {"open_ms": 800}, "close": {"close_ms": 800}},
    "stormbreak": {"open": {"open_ms": 800}, "close": {"close_ms": 800}},
    "paper-flight": {"open": {"open_ms": 1000}, "close": {"close_ms": 1050}},
}


# The look a new Studio opens on. It is a gallery card, so the first screen shows
# which look is selected and what Apply would do.
FIRST_LOOK = "fragment-flow"


def _profile(name, opening, closing):
    tuning = PROFILE_TUNING.get(name, {})
    return Profile(
        replace(PRESETS[opening], **tuning["open"]) if "open" in tuning else PRESETS[opening],
        replace(PRESETS[closing], **tuning["close"]) if "close" in tuning else PRESETS[closing],
        motion=PROFILE_MOTIONS.get(name),
    )


PROFILES = {
    name: _profile(name, opening, closing)
    for name, (opening, closing, _) in PROFILE_RECIPES.items()
}
PROFILES.update({name: recipe.profile() for name, recipe in ACTION_SETS.items()})
STYLES = PRESETS | PROFILES

# Collections describe a look across renderer families. Membership is editorial,
# not inferred from parameters: a changed shader must not silently move a style.
# Keep document schemas free of this browsing metadata.
COLLECTIONS = {
    "action-sets": {
        "label": "Coordinated action sets",
        "description": "Finished looks with matching resize and movement choices",
        "styles": tuple(ACTION_SETS),
    },
    "materials": {
        "label": "Light and materials",
        "description": "Fire, glass, ice, lightning, portals, butterflies, paper and more with real light",
        "styles": (
            "breaking-glass",
            "holodeck",
            "paper-to-ash",
            "inferno",
            "spirit-fire",
            "molten-gold",
            "scan-and-shatter",
            "torn-away",
            "first-frost",
            "hourglass",
            "up-in-smoke",
            "ice-and-smoke",
            "metamorphosis",
            "portal-jump",
            "stormbreak",
            "paper-flight",
            "burn-away",
            "blue-flame",
            "shattered-glass",
            "molten-pour",
            "liquid-gold",
            "hologram-scan",
            "emerald-scan",
            "page-roll",
            "torn-fabric",
            "side-rip",
            "deep-freeze",
            "violet-frost",
            "sandfall",
            "golden-sand",
            "smoke-form",
            "emerald-smoke",
            "butterfly-flight",
            "blue-morpho",
            "spark-portal",
            "arcane-portal",
            "thunderstrike",
            "crimson-storm",
            "paper-plane",
            "indigo-glider",
        ),
    },
    "classic": {
        "label": "Classic desktop",
        "description": "Magic Lamp, Burn, Beam Up and other effects from the Compiz years",
        "styles": (
            "compiz-classic",
            "compiz-fire",
            "compiz-lamp",
            "compiz-beam",
            "compiz-show",
            "compiz-dream",
            "glide-away",
            "zoom-back",
            "sidekick-spin",
            "magic-lamp",
            "wavy-lamp",
            "beam-up",
            "fire-line",
            "mystic-fire",
            "block-burst",
            "leaf-spread",
            "domino-fall",
            "curved-fold",
            "dream-wave",
        ),
    },
    "desktop": {
        "label": "Desktop motion",
        "description": "Coordinated window effects and workspace, camera and overview springs",
        "styles": ("gentle-motion", "balanced-motion", "playful-motion"),
    },
    "movement": {
        "label": "Movement and swaps",
        "description": "Timed fragments, ribbons, springs, pixels and distortion for rearranging windows",
        "styles": (
            "fragment-wake",
            "ribbon-transfer",
            "ribbon-cascade",
            "momentum-glide",
            "spring-rebound",
            "pixel-relay",
            "ripple-transit",
            "vortex-transit",
        ),
    },
    "everyday": {
        "label": "Everyday",
        "description": "Compact movement and readable arrivals",
        "styles": (
            "subtle",
            "balanced",
            "momentum-glide",
            "soft-phase",
            "soft-swirl",
            "fragment-flow",
            "soft-landing",
            "snappy",
            "spotlight",
        ),
    },
    "bursts": {
        "label": "Explosions and gravity",
        "description": "Outward blasts, inward collapses and drifting debris",
        "styles": (
            "explosion",
            "implosion",
            "dramatic",
            "earth",
            "black-hole",
            "space",
            "vortex",
            "confetti",
            "core-detonation",
            "corner-burst",
            "orbital-collapse",
            "burst-and-drift",
            "event-horizon",
            "gravity-drop",
        ),
    },
    "shapes": {
        "label": "Geometric pieces",
        "description": "Triangles, circles, rectangles and hexagonal layouts",
        "styles": (
            "triangle-shatter",
            "circle-burst",
            "rectangle-confetti",
            "hex-swarm",
            "bubble-burst",
            "mosaic-burst",
            "hexagon-burst",
            "hive-collapse",
            "geometric-flow",
            "mixed-confetti",
            "orbiting-shapes",
            "honeycomb",
            "starfall",
            "tile-sweep",
        ),
    },
    "ribbons": {
        "label": "Slices and ribbons",
        "description": "Alternating strips, folds, hinges and flowing waves",
        "styles": (
            "slide-apart",
            "alternating-blinds",
            "diagonal-shear",
            "split-curtain",
            "ribbon-wave",
            "shuffled-slats",
            "venetian-sweep",
            "hinged-fan",
            "venetian-shutter",
            "ribbon-fold",
            "zipper",
            "slice-exchange",
            "ribbon-transfer",
            "orbital-ribbons",
            "ribbon-exit",
            "ribbon-current",
            "sliding-halves",
            "window-blinds",
        ),
    },
    "playful": {
        "label": "Wobble and bounce",
        "description": "Elastic sheets, twists and springy settling",
        "styles": (
            "spring-wobble",
            "rubber-band",
            "jelly",
            "twist-snap",
            "flag-wave",
            "corner-spring",
            "accordion",
            "spring-and-ember",
            "jelly-twist",
        ),
    },
    "atmospheric": {
        "label": "Soft and atmospheric",
        "description": "Frost, wisps, ink and restrained distortion",
        "styles": (
            "frost-vanish",
            "noise-dissolve",
            "ember-erosion",
            "ghost-wisps",
            "ink-current",
            "ink-spread",
            "ink-bloom",
            "ripple-collapse",
            "soft-swirl",
            "frost-and-fragments",
            "ghost-and-shockwave",
            "soft-landing",
            "ink-wash",
            "slow-burn",
            "spotlight",
        ),
    },
    "pixels": {
        "label": "Pixels and glitches",
        "description": "Pixel wipes, chunky breakup and digital disruption",
        "styles": (
            "pixel-wipe",
            "pixelate",
            "pixel-dust",
            "dust-drift",
            "signal-glitch",
            "chromatic-glitch",
            "pixel-transfer",
            "pixel-shuffle",
            "lost-signal",
            "tile-sweep",
        ),
    },
}


def collection_names(name):
    return tuple(key for key, collection in COLLECTIONS.items() if name in collection["styles"])


def collection_documents():
    """Fresh browsing metadata; portable style documents remain unchanged."""
    return {key: dict(value, styles=list(value["styles"])) for key, value in COLLECTIONS.items()}


def title(name):
    return name.replace("-", " ").title()


def families(style):
    effects = (
        (style.open, style.close, style.resize, style.movement, style.swap)
        if isinstance(style, Profile)
        else (style,)
    )
    return tuple(dict.fromkeys(effect.family for effect in effects if isinstance(effect, Effect)))


def documents(styles=STYLES):
    """Normalized, portable documents for pickers; returned values are fresh copies."""
    return {name: effect_document(title(name), style) for name, style in styles.items()}


def summaries(keys):
    """Discover looks without serializing every control for every action.

    Keys use the same filters and ordering as the full catalog. Consumers can
    fetch only their chosen document after comparing these short descriptions.
    """
    result = {}
    for key in keys:
        style = STYLES[key]
        profile = isinstance(style, Profile)
        opening, closing = (style.open, style.close) if profile else (style, style)
        optional = []
        if style.resize:
            optional.append("resize")
        if profile:
            optional.extend(
                action
                for action in ("movement", "swap", "motion", "pointer")
                if getattr(style, action)
            )
        result[key] = {
            "name": title(key),
            "kind": "profile" if profile else "effect",
            "families": list(families(style)),
            "description": PROFILE_RECIPES[key][2]
            if profile
            else RECOMMENDED.get(key, FAMILIES[style.family]["label"]),
            "open_ms": opening.open_ms if isinstance(opening, Effect) else None,
            "close_ms": closing.close_ms if isinstance(closing, Effect) else None,
            "optional_actions": optional,
        }
    return result
