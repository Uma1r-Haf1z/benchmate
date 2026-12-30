"""Command-line entry points. No camera or microphone needed for these.

  python -m benchmate.cli ask "what is the pinout of the NE555?"
  python -m benchmate.cli ingest data/datasheets
  python -m benchmate.cli projects
  python -m benchmate.cli report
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


def main(argv=None) -> int:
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
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
