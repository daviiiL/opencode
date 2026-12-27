"""Build a standalone guide from plain-text JSON, without third-party packages."""
import argparse
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile


def fields(obj, names, where, collection=None):
    if not isinstance(obj, dict):
        raise ValueError(f"{where}: expected an object")
    if set(obj).difference(names.split(), {collection}):
        raise ValueError(f"{where}: unexpected field; remove extra metadata")
    for name in names.split():
        if not isinstance(obj.get(name), str) or not obj[name].strip():
            raise ValueError(f"{where}: missing text for {name}")
        if name == "id" and not re.fullmatch("[a-z][a-z0-9-]{0,63}", obj[name]):
            raise ValueError(f"{where}: use a short lowercase slug for id")


def rows(obj, name, where, minimum=1):
    items = obj.get(name)
    if not isinstance(items, list) or len(items) < minimum:
        raise ValueError(f"{where}: expected at least {minimum} {name}")
    for i, item in enumerate(items, 1):
        yield item, f"{where}.{name}[{i}]"


def validate(data):
    fields(data, "id title", "guide", "phases")
    ids, procedures = set(), set()
    for phase, path in rows(data, "phases", "guide"):
        fields(phase, "title", path, "steps")
        for step, where in rows(phase, "steps", path):
            fields(step, "id title interface goal verify recovery", where, "actions")
            if step["id"] in ids:
                raise ValueError(f"{where}: duplicate step id")
            ids.add(step["id"])
            sequence = []
            for action, label in rows(step, "actions", where, 2):
                fields(action, "text code" if isinstance(action, dict) and "code" in action else "text", label)
                sequence.append((action["text"].strip(), action.get("code", "")))
            if tuple(sequence) in procedures:
                raise ValueError(f"{where}: repeated procedure; write distinct instructions")
            procedures.add(tuple(sequence))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".html" or args.source.resolve() == args.output.resolve():
        parser.error("choose a separate .html output")
    try:
        data = json.loads(args.source.read_text(encoding="utf8"))
        validate(data)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    template = Path(__file__).resolve().parents[1] / "assets/guide.html"
    payload = json.dumps(data, allow_nan=False).replace("<", r"\u003c")
    page = template.read_text(encoding="utf8").replace("__GUIDE_DATA__", payload)
    with NamedTemporaryFile("w", dir=args.output.parent, delete=False, encoding="utf8") as f:
        f.write(page)
    Path(f.name).replace(args.output)


if __name__ == "__main__":
    main()
