"""Coordinated looks with optional companions, using ordinary profile documents.

Choosing a set supplies only open/close effects and desktop timing. A separate,
explicit choice adds resize or, for the NiriFX session, move, swap and drag. Keeping recommendations
outside the portable profile prevents an imported document from enabling them.
"""

from dataclasses import asdict, dataclass, replace

from .model import Effect
from .motion import MOTION_PACKS
from .pointer import PRESETS as POINTER_PRESETS
from .pointer import PointerWobble
from .presets import PRESETS
from .profiles import Profile


@dataclass(frozen=True)
class ActionSet:
    opening: str
    closing: str
    desktop: str
    resize: Effect
    movement: Effect
    description: str
    swap: Effect | None = None
    pointer: PointerWobble | None = None

    def profile(
        self,
        *,
        include_resize=False,
        include_movement=False,
        include_swap=False,
        include_pointer=False,
    ):
        """Build the exact requested actions; no companion is a default."""
        if include_swap and self.swap is None:
            raise ValueError("This look has no matching swap effect")
        if include_pointer and self.pointer is None:
            raise ValueError("This look has no matching drag wobble")
        return Profile(
            PRESETS[self.opening],
            PRESETS[self.closing],
            resize=self.resize if include_resize else None,
            movement=self.movement if include_movement else None,
            swap=self.swap if include_swap else None,
            pointer=self.pointer if include_pointer else None,
            motion=MOTION_PACKS[self.desktop],
        )


def _compiz(opening, closing, description):
    """Classic Compiz desktops shared one feel: only the open and close effects
    changed. Maximizing and moving wobble, a swap trades places in depth and a
    dragged window ripples from the point where it is held."""
    return ActionSet(
        opening,
        closing,
        "playful",
        replace(
            PRESETS["spring-wobble"],
            elastic_strength=1,
            elastic_frequency=2,
            elastic_damping=1.6,
            resize_strength=1,
            resize_ms=600,
        ),
        replace(
            PRESETS["momentum-glide"],
            elastic_strength=0.6,
            elastic_frequency=1.9,
            elastic_damping=2.6,
            movement_strength=0.7,
            movement_ms=700,
        ),
        description,
        swap=replace(PRESETS["zoom-back"], movement_strength=0.75, movement_ms=520),
        pointer=POINTER_PRESETS["wobbly-windows"].wobble,
    )


ACTION_SETS = {
    "fragments-motion": ActionSet(
        "mixed-confetti",
        "orbiting-shapes",
        "balanced",
        replace(
            PRESETS["mixed-confetti"],
            resize_mode="edge",
            resize_strength=0.42,
            resize_ms=380,
            spin=110,
        ),
        replace(
            PRESETS["fragment-wake"],
            fragment_secondary="triangle",
            fragment_mix=0.5,
            particles=800,
            movement_strength=0.45,
            movement_ms=800,
        ),
        "Mixed pieces assemble, orbit away and share restrained desktop timing",
    ),
    "ribbons-motion": ActionSet(
        "ribbon-wave",
        "zipper",
        "gentle",
        replace(
            PRESETS["ribbon-wave"],
            resize_strength=0.4,
            resize_ms=380,
            slice_rotation=3,
        ),
        replace(PRESETS["ribbon-transfer"], movement_strength=0.45, movement_ms=800),
        "Flowing ribbons arrive, a zipper closes them and gentle desktop springs settle",
    ),
    "elastic-motion": ActionSet(
        "spring-wobble",
        "rubber-band",
        "playful",
        replace(
            PRESETS["spring-wobble"],
            elastic_strength=0.28,
            elastic_frequency=1.4,
            elastic_damping=3.5,
            resize_strength=0.42,
            resize_ms=360,
        ),
        replace(PRESETS["momentum-glide"], movement_strength=0.42, movement_ms=750),
        "Springy arrivals, a rubber-sheet exit and lightly bouncing desktop timing",
    ),
    "compiz-classic": _compiz(
        "glide-away",
        "glide-away",
        "Windows tilt in from a distance and glide away again, the default of the Compiz years",
    ),
    "compiz-fire": _compiz(
        "glide-away",
        "fire-line",
        "Windows glide in and burn from the top down when they close",
    ),
    "compiz-lamp": _compiz(
        "magic-lamp",
        "magic-lamp",
        "Windows pour out of the bottom of the screen and are drawn back into it",
    ),
    "compiz-beam": _compiz(
        "beam-up",
        "beam-up",
        "Windows arrive and leave in a curtain of pale light beams",
    ),
    "compiz-show": _compiz(
        "domino-fall",
        "block-burst",
        "Rows of tiles fall into place like dominoes, then the window bursts into blocks",
    ),
    "compiz-dream": _compiz(
        "curved-fold",
        "dream-wave",
        "Windows unfold along a curve and drift away in slow waves",
    ),
}


def companion_documents():
    """Fresh editor suggestions, never part of saved or imported settings."""
    return {
        name: {
            "resize": asdict(recipe.resize),
            "movement": asdict(recipe.movement),
            **({"swap": asdict(recipe.swap)} if recipe.swap else {}),
            **({"pointer": recipe.pointer.settings()} if recipe.pointer else {}),
        }
        for name, recipe in ACTION_SETS.items()
    }
