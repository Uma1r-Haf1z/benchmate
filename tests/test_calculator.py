import os
import subprocess
import sys

import pytest

from benchmate.cli import main
from benchmate.core.calculator import (divider_for, format_ohms, format_seconds, led_resistor, rc_timing, standard_values,
                                       voltage_divider, wattage_for)


def test_led_resistor_rounds_up_so_the_led_is_safe():
    r = led_resistor(9, 2.0, 20)
    assert (r.exact_ohms, r.ohms, r.rating_w) == (pytest.approx(350), 390, 0.5)
    assert r.current_ma == pytest.approx(17.95, abs=0.01)
    assert led_resistor(5, 2.0, 30).ohms == 100, "an exact standard value is kept"


def test_leds_in_series_share_the_supply():
    assert led_resistor(9, 2.0, 10, leds=3).ohms == 330
    with pytest.raises(ValueError, match="cannot light 5 LEDs needing 10 V"):
        led_resistor(9, 2.0, 10, leds=5)


@pytest.mark.parametrize("ohms,expected", [(330, (330, 330)), (331, (330, 390)), (9.9, (8.2, 10)), (0.95, (0.82, 1.0)), (1000, (1000, 1000))])
def test_standard_values_around_a_number(ohms, expected):
    assert standard_values(ohms) == expected


def test_wattage_leaves_headroom():
    assert [wattage_for(w) for w in (0.05, 0.125, 0.13, 1)] == [0.125, 0.25, 0.5, 2]
    with pytest.raises(ValueError, match="too much"):
        wattage_for(6)


def test_divider_droops_under_load():
    assert voltage_divider(9, 10_000, 10_000).out_v == pytest.approx(4.5)
    loaded = voltage_divider(9, 10_000, 10_000, load_ohms=10_000)
    assert (loaded.out_v, loaded.unloaded_v) == (pytest.approx(3.0), pytest.approx(4.5))


@pytest.mark.parametrize("in_v,out_v", [(5, 3.3), (9, 5), (12, 3.3), (12, 11.5), (12, 0.5)])
def test_divider_for_finds_a_close_pair(in_v, out_v):
    top, bottom = divider_for(in_v, out_v)
    assert voltage_divider(in_v, top, bottom).out_v == pytest.approx(out_v, rel=0.03)
    assert 5_000 < top + bottom < 20_000


def test_rc_timing():
    t = rc_timing(10_000, 100)
    assert (t.time_constant_s, t.full_s) == (pytest.approx(1), pytest.approx(5))
    assert t.half_s == pytest.approx(0.693, abs=0.001) and t.cutoff_hz == pytest.approx(0.159, abs=0.001)


@pytest.mark.parametrize("bad", [0, -1, float("nan"), float("inf")])
def test_impossible_inputs_are_refused(bad):
    for call in (lambda: led_resistor(bad, 2, 20), lambda: voltage_divider(5, bad, 100), lambda: rc_timing(bad, 1), lambda: divider_for(5, bad)):
        with pytest.raises(ValueError):
            call()


def test_values_read_like_the_label_on_the_part():
    assert [format_ohms(x) for x in (4.7, 330, 4700, 1e6)] == ["4.7 Ω", "330 Ω", "4.7 kΩ", "1 MΩ"]
    assert [format_seconds(x) for x in (2, 0.0047, 1e-5, 5e-8)] == ["2 s", "4.7 ms", "10 µs", "50 ns"]


def test_command_line(capsys):
    assert main(["calc", "led", "9", "2", "20"]) == 0
    assert "390 Ω" in capsys.readouterr().out
    assert main(["calc", "divider", "5", "3.3"]) == 0
    assert "V" in capsys.readouterr().out
    assert main(["calc", "rc", "10000", "100"]) == 0
    assert "1 s" in capsys.readouterr().out
    assert main(["calc", "led", "2", "3", "20"]) == 1
    assert "cannot light" in capsys.readouterr().err


def test_output_can_be_piped_where_the_default_encoding_has_no_ohm_sign():
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    done = subprocess.run([sys.executable, "-m", "benchmate.cli", "calc", "led", "9", "2", "20"], capture_output=True, env=env)
    assert done.returncode == 0, done.stderr
    assert "390 Ω" in done.stdout.decode("utf-8")
