"""SI conversion table of the A-sha DSL profile v0 (subset of osc.standard physical units)."""

# unit -> (physical type, factor to SI)
UNITS: dict[str, tuple[str, float]] = {
    "m": ("length", 1.0), "km": ("length", 1000.0), "cm": ("length", 0.01),
    "s": ("time", 1.0), "ms": ("time", 0.001), "min": ("time", 60.0),
    "mps": ("speed", 1.0), "kph": ("speed", 1 / 3.6), "kmph": ("speed", 1 / 3.6),
    "mpsps": ("acceleration", 1.0),
}
SI_UNIT: dict[str, str] = {"length": "m", "time": "s", "speed": "m/s", "acceleration": "m/s^2"}
PHYSICAL_TYPES = frozenset(SI_UNIT)


def to_si(x: float, unit: str) -> float:
    return x * UNITS[unit][1]


def from_si(x: float, unit: str) -> float:
    return x / UNITS[unit][1]
