"""Everyday circuit sums, answered with parts you can actually buy. Needs no camera, model or internet."""
from __future__ import annotations

from dataclasses import dataclass
from math import floor, log, log10, pi

from benchmate.vision.resistor import E24

E12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]
WATTAGES = [0.125, 0.25, 0.5, 1, 2, 5, 10]
# Typical forward voltages at 10-20 mA. A datasheet always wins over these.
LED_FORWARD_V = {"red": 2.0, "yellow": 2.1, "green": 2.2, "blue": 3.2, "white": 3.2}


def _positive(**values: float) -> None:
    for name, value in values.items():
        if not 0 < value < float("inf"):
            raise ValueError(f"{name.replace('_', ' ').capitalize()} must be more than zero.")


def standard_values(ohms: float, series: list[float] = E12) -> tuple[float, float]:
    """The nearest values you can buy at or below, and at or above, the exact one."""
    decade = floor(log10(ohms))
    choices = [round(base * 10.0 ** d, 6) for d in (decade - 1, decade, decade + 1) for base in series]
    slack = ohms * 1e-9
    return max(c for c in choices if c <= ohms + slack), min(c for c in choices if c >= ohms - slack)


def wattage_for(watts: float) -> float:
    """The smallest common rating that runs at half its limit or less."""
    for rating in WATTAGES:
        if rating >= 2 * watts:
            return rating
    raise ValueError(f"This wastes {watts:.1f} W as heat, too much for an ordinary resistor.")


def format_ohms(ohms: float) -> str:
    for size, unit in ((1e6, "MΩ"), (1e3, "kΩ")):
        if ohms >= size:
            return f"{ohms / size:.4g} {unit}"
    return f"{ohms:.4g} Ω"


@dataclass(frozen=True)
class LedResistor:
    exact_ohms: float
    ohms: float
    current_ma: float
    resistor_w: float
    rating_w: float


def led_resistor(supply_v: float, forward_v: float, current_ma: float, leds: int = 1) -> LedResistor:
    """Resistor for LEDs in series. Rounds up, so the current never exceeds what was asked for."""
    _positive(supply_voltage=supply_v, forward_voltage=forward_v, current=current_ma, number_of_LEDs=leds)
    spare_v = supply_v - forward_v * leds
    if spare_v <= 0:
        raise ValueError(f"{supply_v:g} V cannot light {leds} LED{'s' if leds > 1 else ''} needing {forward_v * leds:g} V.")
    exact = spare_v / (current_ma / 1000)
    chosen = standard_values(exact)[1]
    current = spare_v / chosen
    watts = spare_v * current
    return LedResistor(exact, chosen, current * 1000, watts, wattage_for(watts))


@dataclass(frozen=True)
class Divider:
    out_v: float
    unloaded_v: float
    current_ma: float


def voltage_divider(in_v: float, top_ohms: float, bottom_ohms: float, load_ohms: float | None = None) -> Divider:
    """Output across the bottom resistor, including the droop when a load is attached."""
    _positive(input_voltage=in_v, top_resistor=top_ohms, bottom_resistor=bottom_ohms)
    lower = bottom_ohms
    if load_ohms is not None:
        _positive(load=load_ohms)
        lower = bottom_ohms * load_ohms / (bottom_ohms + load_ohms)
    current = in_v / (top_ohms + lower)
    return Divider(current * lower, in_v * bottom_ohms / (top_ohms + bottom_ohms), current * 1000)


def divider_for(in_v: float, out_v: float, total_ohms: float = 10_000) -> tuple[float, float]:
    """The E24 pair, near the given total, whose output is closest to the target."""
    _positive(input_voltage=in_v, output_voltage=out_v, total_resistance=total_ohms)
    if out_v >= in_v:
        raise ValueError("A divider can only lower a voltage. The output must be less than the input.")
    ideal_top = total_ohms * (1 - out_v / in_v)
    pairs = []
    for scale in (0.7, 0.8, 0.9, 1.0, 1.1, 1.25, 1.4):
        for top in standard_values(ideal_top * scale, E24):
            for bottom in standard_values(top * out_v / (in_v - out_v), E24):
                pairs.append((top, bottom))
    # Differences below a millivolt do not matter, so prefer the pair nearest the requested total.
    return min(pairs, key=lambda p: (round(abs(in_v * p[1] / (p[0] + p[1]) - out_v), 3), abs(sum(p) - total_ohms)))


@dataclass(frozen=True)
class RcTiming:
    time_constant_s: float
    half_s: float
    full_s: float
    cutoff_hz: float


def rc_timing(ohms: float, microfarads: float) -> RcTiming:
    """How long a capacitor takes to charge through a resistor. 'Full' is five time constants, or 99.3%."""
    _positive(resistance=ohms, capacitance=microfarads)
    tau = ohms * microfarads * 1e-6
    return RcTiming(tau, tau * log(2), tau * 5, 1 / (2 * pi * tau))


def format_seconds(seconds: float) -> str:
    for size, unit in ((1, "s"), (1e-3, "ms"), (1e-6, "µs")):
        if seconds >= size:
            return f"{seconds / size:.3g} {unit}"
    return f"{seconds / 1e-9:.3g} ns"
