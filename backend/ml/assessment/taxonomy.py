"""Damage taxonomy grounded in insurance-adjuster practice.

Structure mirrors how carriers and Xactimate-style estimating workflows
organize a loss:

- **peril / damage category** — what caused it (water, fire, wind, hail, ...)
- **component** — the building trade affected (roofing, drywall, ...)
- **severity** — a four-level scale (minor / moderate / major / severe),
  the scale field adjusters commonly use to triage claims

Each ``DamageType`` also carries the natural-language ``query`` sent to the
grounding model, so this file is the single source of truth mapping vision
queries to assessment semantics.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Peril(str, Enum):
    WATER = "water"
    FIRE_SMOKE = "fire_smoke"
    WIND_STORM = "wind_storm"
    HAIL = "hail"
    STRUCTURAL = "structural"
    MOLD_ENVIRONMENTAL = "mold_environmental"
    WEAR_IMPACT = "wear_impact"


class Component(str, Enum):
    ROOFING = "roofing"
    SIDING_EXTERIOR = "siding_exterior"
    WINDOWS_DOORS = "windows_doors"
    GUTTERS = "gutters"
    DRYWALL_CEILING = "drywall_ceiling"
    FLOORING = "flooring"
    PAINT_FINISHES = "paint_finishes"
    FOUNDATION_STRUCTURE = "foundation_structure"
    LANDSCAPE_DEBRIS = "landscape_debris"


class Severity(str, Enum):
    MINOR = "minor"
    MODERATE = "moderate"
    MAJOR = "major"
    SEVERE = "severe"

    @property
    def rank(self) -> int:
        return list(Severity).index(self)


@dataclass(frozen=True)
class DamageType:
    slug: str
    query: str  # natural-language grounding query for LocateAnything
    peril: Peril
    component: Component
    # (low, high) USD repair range per severity level, per occurrence.
    # Figures approximate national averages from published restoration-cost
    # guides; the assessment reports ranges, never point estimates.
    cost_ranges: dict[Severity, tuple[int, int]]
    next_steps: tuple[str, ...]


DAMAGE_TYPES: tuple[DamageType, ...] = (
    DamageType(
        slug="water_stain",
        query="water stain, water damage, or discoloration on a ceiling or wall",
        peril=Peril.WATER,
        component=Component.DRYWALL_CEILING,
        cost_ranges={
            Severity.MINOR: (150, 500),
            Severity.MODERATE: (500, 1500),
            Severity.MAJOR: (1500, 4000),
            Severity.SEVERE: (4000, 10000),
        },
        next_steps=(
            "Locate and stop the moisture source before cosmetic repair",
            "Check for hidden moisture with a meter; dry out affected cavity",
        ),
    ),
    DamageType(
        slug="mold_growth",
        query="mold or mildew growth on a wall, ceiling, or surface",
        peril=Peril.MOLD_ENVIRONMENTAL,
        component=Component.DRYWALL_CEILING,
        cost_ranges={
            Severity.MINOR: (100, 400),
            Severity.MODERATE: (500, 1500),
            Severity.MAJOR: (1500, 6000),
            Severity.SEVERE: (6000, 20000),
        },
        next_steps=(
            "Engage a certified mold remediation contractor for testing",
            "Address underlying humidity or leak before remediation",
        ),
    ),
    DamageType(
        slug="wall_crack",
        query="crack in a wall, ceiling, or foundation",
        peril=Peril.STRUCTURAL,
        component=Component.FOUNDATION_STRUCTURE,
        cost_ranges={
            Severity.MINOR: (100, 400),
            Severity.MODERATE: (400, 1200),
            Severity.MAJOR: (1200, 5000),
            Severity.SEVERE: (5000, 25000),
        },
        next_steps=(
            "Have a structural engineer evaluate cracks wider than 1/4 inch",
            "Monitor crack width over time before cosmetic patching",
        ),
    ),
    DamageType(
        slug="drywall_hole",
        query="hole or puncture in drywall or a wall",
        peril=Peril.WEAR_IMPACT,
        component=Component.DRYWALL_CEILING,
        cost_ranges={
            Severity.MINOR: (75, 250),
            Severity.MODERATE: (250, 600),
            Severity.MAJOR: (600, 1500),
            Severity.SEVERE: (1500, 4000),
        },
        next_steps=("Patch and refinish; verify no utilities behind the opening",),
    ),
    DamageType(
        slug="peeling_paint",
        query="peeling, bubbling, or flaking paint on a wall or ceiling",
        peril=Peril.WATER,
        component=Component.PAINT_FINISHES,
        cost_ranges={
            Severity.MINOR: (100, 300),
            Severity.MODERATE: (300, 900),
            Severity.MAJOR: (900, 2500),
            Severity.SEVERE: (2500, 6000),
        },
        next_steps=("Investigate moisture intrusion before repainting",),
    ),
    DamageType(
        slug="roof_shingle_damage",
        query="missing, cracked, curled, or lifted roof shingles",
        peril=Peril.WIND_STORM,
        component=Component.ROOFING,
        cost_ranges={
            Severity.MINOR: (150, 600),
            Severity.MODERATE: (600, 2000),
            Severity.MAJOR: (2000, 8000),
            Severity.SEVERE: (8000, 25000),
        },
        next_steps=(
            "Tarp exposed decking to prevent interior water intrusion",
            "Obtain a licensed roofer's inspection of the full slope",
        ),
    ),
    DamageType(
        slug="hail_dents",
        query="hail dents or impact marks on a roof, siding, gutters, or metal surface",
        peril=Peril.HAIL,
        component=Component.ROOFING,
        cost_ranges={
            Severity.MINOR: (200, 800),
            Severity.MODERATE: (800, 3000),
            Severity.MAJOR: (3000, 10000),
            Severity.SEVERE: (10000, 30000),
        },
        next_steps=(
            "Document hail size and storm date for the carrier",
            "Inspect soft metals (vents, gutters) to corroborate hail impact",
        ),
    ),
    DamageType(
        slug="broken_window",
        query="broken, cracked, or shattered window glass",
        peril=Peril.WIND_STORM,
        component=Component.WINDOWS_DOORS,
        cost_ranges={
            Severity.MINOR: (150, 400),
            Severity.MODERATE: (400, 1000),
            Severity.MAJOR: (1000, 2500),
            Severity.SEVERE: (2500, 6000),
        },
        next_steps=("Board up openings to secure the property",),
    ),
    DamageType(
        slug="siding_damage",
        query="dented, cracked, warped, or missing siding on an exterior wall",
        peril=Peril.WIND_STORM,
        component=Component.SIDING_EXTERIOR,
        cost_ranges={
            Severity.MINOR: (200, 600),
            Severity.MODERATE: (600, 2000),
            Severity.MAJOR: (2000, 7000),
            Severity.SEVERE: (7000, 20000),
        },
        next_steps=("Check sheathing and moisture barrier behind damaged panels",),
    ),
    DamageType(
        slug="fire_smoke_damage",
        query="fire damage, charring, burn marks, or soot and smoke staining",
        peril=Peril.FIRE_SMOKE,
        component=Component.DRYWALL_CEILING,
        cost_ranges={
            Severity.MINOR: (500, 2000),
            Severity.MODERATE: (2000, 8000),
            Severity.MAJOR: (8000, 30000),
            Severity.SEVERE: (30000, 100000),
        },
        next_steps=(
            "Do not occupy until structural and electrical systems are cleared",
            "Engage a fire restoration contractor for smoke/odor mitigation",
        ),
    ),
    DamageType(
        slug="structural_collapse",
        query="collapsed, sagging, or leaning wall, roof, or structural framing",
        peril=Peril.STRUCTURAL,
        component=Component.FOUNDATION_STRUCTURE,
        cost_ranges={
            Severity.MINOR: (2000, 6000),
            Severity.MODERATE: (6000, 20000),
            Severity.MAJOR: (20000, 60000),
            Severity.SEVERE: (60000, 200000),
        },
        next_steps=(
            "Restrict access; treat the area as unsafe until engineer review",
            "Emergency shoring may be required before any other repair",
        ),
    ),
    DamageType(
        slug="flooring_damage",
        query="warped, buckled, stained, or water-damaged flooring",
        peril=Peril.WATER,
        component=Component.FLOORING,
        cost_ranges={
            Severity.MINOR: (200, 600),
            Severity.MODERATE: (600, 2500),
            Severity.MAJOR: (2500, 8000),
            Severity.SEVERE: (8000, 20000),
        },
        next_steps=("Check subfloor moisture before replacing finish flooring",),
    ),
    DamageType(
        slug="burned_flooring",
        query="burned, scorched, or singed carpet or flooring",
        peril=Peril.FIRE_SMOKE,
        component=Component.FLOORING,
        cost_ranges={
            Severity.MINOR: (150, 500),
            Severity.MODERATE: (500, 1500),
            Severity.MAJOR: (1500, 5000),
            Severity.SEVERE: (5000, 15000),
        },
        next_steps=(
            "Patch or replace the affected carpet/flooring section",
            "Inspect padding and subfloor beneath the burn for hidden damage",
        ),
    ),
    DamageType(
        slug="fallen_debris",
        query="fallen tree, large branch, or storm debris on or against a structure",
        peril=Peril.WIND_STORM,
        component=Component.LANDSCAPE_DEBRIS,
        cost_ranges={
            Severity.MINOR: (300, 1000),
            Severity.MODERATE: (1000, 3000),
            Severity.MAJOR: (3000, 8000),
            Severity.SEVERE: (8000, 20000),
        },
        next_steps=(
            "Arrange safe debris removal before assessing impact damage beneath",
        ),
    ),
    DamageType(
        slug="gutter_damage",
        query="damaged, detached, dented, or sagging gutter or downspout",
        peril=Peril.WIND_STORM,
        component=Component.GUTTERS,
        cost_ranges={
            Severity.MINOR: (100, 300),
            Severity.MODERATE: (300, 800),
            Severity.MAJOR: (800, 2000),
            Severity.SEVERE: (2000, 5000),
        },
        next_steps=("Restore drainage promptly to protect the foundation",),
    ),
)

BY_QUERY: dict[str, DamageType] = {d.query: d for d in DAMAGE_TYPES}
BY_SLUG: dict[str, DamageType] = {d.slug: d for d in DAMAGE_TYPES}
ALL_QUERIES: tuple[str, ...] = tuple(d.query for d in DAMAGE_TYPES)
