"""Command-line entry points. No camera or microphone needed for these.

  python -m benchmate.cli ask "what is the pinout of the NE555?"
  python -m benchmate.cli ingest data/datasheets
  python -m benchmate.cli projects
  python -m benchmate.cli report
  python -m benchmate.cli calc led 9 2 20        (supply V, LED V, mA)
  python -m benchmate.cli calc divider 5 3.3     (input V, output V)
  python -m benchmate.cli calc rc 10000 100      (ohms, microfarads)
"""
from __future__ import annotations

import argparse
import sys

from benchmate.config import get_config


def cmd_ask(args) -> int:
    from benchmate.core.assistant import Benchmate

    lens = Benchmate.from_config(get_config())
    s = lens.ask_stream(" ".join(args.question), pointed=None)
    for tok in s:
        sys.stdout.write(tok)
        sys.stdout.flush()
    print()
    a = s.answer
    print(f"\n[backend={a.backend} latency={a.latency_s:.2f}s cached={a.cached}]")
    for c in a.citations[:3]:
        print(f"  - {c.source} p.{c.page}")
    return 0


def cmd_ingest(args) -> int:
    from benchmate.rag.store import build_store

    store = build_store(get_config())
    n = store.build_from_dir(args.dir)
    print(f"indexed {n} new chunks; total {len(store.chunks)} from {len(store.sources())} files")
    return 0


def cmd_projects(args) -> int:
    from benchmate.guided.engine import list_projects

    for pid, p in list_projects(get_config().path("guided.projects_dir", "benchmate/guided/projects")).items():
        print(f"{pid:20s} {len(p.steps)} steps  {p.title}")
    return 0


def cmd_report(args) -> int:
    from benchmate.dashboard.events import EventLog, stuck_report
    from benchmate.config import ROOT

    ev = EventLog(get_config().path("dashboard.db_path", "data/benchmate_events.sqlite"))
    print(stuck_report(ev.dataframe()).to_string(index=False) or "no step events yet")
    return 0


def cmd_calc(args) -> int:
    from benchmate.core import calculator as calc

    ohms = calc.format_ohms
    try:
        if args.kind == "led":
            r = calc.led_resistor(args.supply, args.forward, args.ma, args.leds)
            print(f"Use {ohms(r.ohms)}, {r.rating_w:g} W. The LED gets {r.current_ma:.1f} mA (exact value {ohms(r.exact_ohms)}).")
        elif args.kind == "divider":
            top, bottom = calc.divider_for(args.input, args.output)
            out = calc.voltage_divider(args.input, top, bottom).out_v
            print(f"Use {ohms(top)} on top and {ohms(bottom)} below. The output is {out:.2f} V with nothing connected.")
        else:
            t = calc.rc_timing(args.ohms, args.uf)
            fmt = calc.format_seconds
            print(f"Time constant {fmt(t.time_constant_s)}. Half charged in {fmt(t.half_s)}, full in about {fmt(t.full_s)}.")
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


def main(argv=None) -> int:
    # Windows pipes default to an old encoding that has no Ω or µ.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="benchmate")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ask", help="ask a text question (no camera)")
    a.add_argument("question", nargs="+")
    a.set_defaults(fn=cmd_ask)
    i = sub.add_parser("ingest", help="index a folder of datasheet PDFs")
    i.add_argument("dir")
    i.set_defaults(fn=cmd_ingest)
    sub.add_parser("projects", help="list guided build projects").set_defaults(fn=cmd_projects)
    sub.add_parser("report", help="instructor dashboard: where students get stuck").set_defaults(fn=cmd_report)
    c = sub.add_parser("calc", help="LED resistor, voltage divider and RC timing sums")
    c.set_defaults(fn=cmd_calc)
    kinds = c.add_subparsers(dest="kind", required=True)
    led = kinds.add_parser("led", help="resistor for an LED")
    led.add_argument("supply", type=float)
    led.add_argument("forward", type=float)
    led.add_argument("ma", type=float)
    led.add_argument("--leds", type=int, default=1, help="LEDs in series")
    div = kinds.add_parser("divider", help="resistors for a lower voltage")
    div.add_argument("input", type=float)
    div.add_argument("output", type=float)
    rc = kinds.add_parser("rc", help="capacitor charging time")
    rc.add_argument("ohms", type=float)
    rc.add_argument("uf", type=float)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
