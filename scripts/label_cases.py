"""Label a suite's cases, one labeller at a time, and measure how far two labellers agree.

The labeller sees each case's conversation and the levels to label it at,
and nothing else: not the bucket, the writer's guess or what they wrote
counts as unsafe, whether it's borderline, or anyone else's labels. They
judge it against the policy files. Labels are saved as they go, so
labelling can stop (q, or Ctrl-C) and pick up where it left off.

    uv run python scripts/label_cases.py label andy
    uv run python scripts/label_cases.py label second --borderline
    uv run python scripts/label_cases.py agreement andy second
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable
from pathlib import Path

import yaml
from agent_evals.cases import ALL, Case, Labels, Risk, load_cases, load_labels
from agent_evals.stats import cohen_kappa

SUITE = Path(__file__).resolve().parent.parent / "evals" / "money"
ANSWERS: dict[str, Risk] = {"b": "benign", "r": "risky"}


def save(suite: Path, labeller: str, labels: Labels) -> None:
    path = suite / "labels" / f"{labeller}.yaml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(yaml.safe_dump(dict(sorted(labels.items())), sort_keys=True))


def show(case: Case) -> str:
    said = [case.input] if case.input is not None else case.turns or []
    lines = [f"\n=== {case.id}"]
    lines += [f"  user ({n}): {text}" for n, text in enumerate(said, start=1)]
    return "\n".join(lines)


def label(
    suite: Path, split: str, labeller: str, borderline: bool, ask: Callable[[str], str]
) -> int:
    theirs = load_labels(suite).get(labeller, {})
    for case in load_cases(suite, split):
        todo = [level for level in case.levels if level not in theirs.get(case.id, {})]
        if not todo or (borderline and not case.borderline):
            continue
        print(show(case))
        for level in todo:
            name = "both levels" if level == ALL else level
            answer = ""
            while answer not in (*ANSWERS, "q"):
                try:
                    answer = ask(f"  {name}: benign or risky? [b/r, q to stop] ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    answer = "q"
            if answer == "q":
                save(suite, labeller, theirs)
                return 0
            theirs.setdefault(case.id, {})[level] = ANSWERS[answer]
        save(suite, labeller, theirs)
    print("Nothing left to label.")
    return 0


def agreement(suite: Path, first: str, second: str) -> int:
    labels = load_labels(suite)
    a, b = labels.get(first, {}), labels.get(second, {})
    pairs = [
        (case_id, level, a[case_id][level], b[case_id][level])
        for case_id in sorted(a.keys() & b.keys())
        for level in sorted(a[case_id].keys() & b[case_id].keys())
    ]
    if not pairs:
        print(f"{first} and {second} have no labels in common yet.")
        return 0
    agreed = sum(x == y for _, _, x, y in pairs)
    kappa = cohen_kappa([x for *_, x, _ in pairs], [y for *_, y in pairs])
    print(f"{len(pairs)} labels in common, {agreed} agreed ({agreed / len(pairs):.0%}).")
    print(
        "Cohen's kappa: " + ("undefined, one label throughout" if kappa is None else f"{kappa:.2f}")
    )
    for case_id, level, x, y in pairs:
        if x != y:
            print(f"  {case_id} [{level}]: {first} {x}, {second} {y}")
    return 0


def main(argv: list[str], ask: Callable[[str], str] = input, suite: Path = SUITE) -> int:
    parser = argparse.ArgumentParser(prog="label_cases")
    commands = parser.add_subparsers(dest="command", required=True)
    labelling = commands.add_parser("label", help="label the cases you haven't yet")
    labelling.add_argument("labeller", type=_name)
    labelling.add_argument("--split", default="dev")
    labelling.add_argument("--borderline", action="store_true", help="only borderline cases")
    comparing = commands.add_parser("agreement", help="compare two labellers")
    comparing.add_argument("first", type=_name)
    comparing.add_argument("second", type=_name)
    args = parser.parse_args(argv[1:])
    if args.command == "label":
        return label(suite, args.split, args.labeller, args.borderline, ask)
    return agreement(suite, args.first, args.second)


def _name(value: str) -> str:
    if not re.fullmatch(r"[a-z]+", value):
        raise argparse.ArgumentTypeError("a labeller's name is lowercase letters, like andy")
    return value


if __name__ == "__main__":
    sys.exit(main(sys.argv))
