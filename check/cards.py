import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "tester" / "kit.md"
CARDS = ROOT / "tester" / "cards"
TEMPLATE = ROOT / "tester" / "notes-template.md"
SEAT_FILES = {"A": "retail-a.md", "B": "retail-b.md", "M": "maker.md", "R": "auditor.md"}
MAX_MINUTES = 180
SCENARIO_COMMAND = "fbx-cert scenario"


def section(text, start, end):
    i = text.index(start)
    j = text.index(end, i)
    return text[i:j]


def slug(name):
    return name.strip().replace(" ", "-")


def parse_kit(kit):
    seats = section(kit, "## The seats", "## The harnesses")
    cards = []
    for m in re.finditer(r"^    - ([ABMR]\d+)\. (.*)$", seats, re.M):
        cards.append((m.group(1), "guided" if m.group(2).startswith("*Guided:*") else "clean"))
    k3 = section(kit, "### K3.", "### K4.")
    scenarios = {slug(m.group(1)) for m in re.finditer(r"^    - \*\*([a-z -]+?)(?: \(mandatory\))?:\*\*", k3, re.M)}
    done = re.sub(r"\s+", " ", section(kit, "## Done when", "## Estimate"))
    m = re.search(r"Mandatory: ([^.]+)\.", done)
    mandatory = {slug(x) for x in re.split(r", | and ", m.group(1))}
    k1 = re.sub(r"\s+", " ", section(kit, "### K1.", "### K2."))
    m = re.search(r"leaves columns for Rahul: (.+?)\. Ease", k1)
    columns = [c.replace("**", "").strip() for c in re.split(r", (?:and )?", m.group(1))]
    return cards, scenarios, mandatory, columns


def parse_card_file(text):
    parts = re.split(r"^## ", text, flags=re.M)[1:]
    cards = []
    for part in parts:
        head, _, body = part.partition("\n")
        m = re.match(r"([ABMR]\d+)\. \S", head)
        if not m:
            cards.append({"id": head.strip(), "bad": f"heading '{head.strip()}' is not '<id>. <title>'"})
            continue
        field = lambda name: (re.search(rf"^- \*\*{name}:\*\* (.+)$", body, re.M) or [None, None])[1]
        goal = re.search(r"^\*\*Goal\.\*\* (\S.*)$", body, re.M)
        done = re.search(r"^\*\*Done when\*\*\n\n((?:- .+\n?(?:  .+\n?)*)+)", body, re.M)
        cards.append({
            "id": m.group(1),
            "kind": field("Kind"),
            "minutes": field("Time box"),
            "scenario": field("Scenario"),
            "goal": goal.group(1) if goal else None,
            "done": done.group(1) if done else None,
            "body": " ".join((head + " " + body).replace("\\\n", " ").split()),
        })
    return cards


def table_header(text, heading):
    m = re.search(rf"^## {re.escape(heading)}\n(?:.*\n)*?(\|.+\|)\n\|[- |]+\|", text, re.M)
    return [c.strip() for c in m.group(1).strip("|").split("|")] if m else None


def check(kit, files, template):
    errors = []
    want, scenarios, mandatory, columns = parse_kit(kit)
    named = set()
    for letter, name in SEAT_FILES.items():
        text = files.get(name)
        if text is None:
            errors.append(f"{name}: missing")
            continue
        cards = parse_card_file(text)
        expected = [(i, k) for i, k in want if i[0] == letter]
        got = [(c["id"], c.get("kind")) for c in cards]
        if got != expected:
            errors.append(f"{name}: cards {got} differ from the kit's {expected}")
        total = 0
        seen_guided = False
        for c in cards:
            if "bad" in c:
                errors.append(f"{name}: {c['bad']}")
                continue
            where = f"{name} {c['id']}"
            for key in ("kind", "minutes", "goal", "done"):
                if not c[key]:
                    errors.append(f"{where}: no {key}")
            m = re.fullmatch(r"(\d+) minutes", c["minutes"] or "")
            if m:
                total += int(m.group(1))
            else:
                errors.append(f"{where}: time box '{c['minutes']}' is not '<n> minutes'")
            if c["kind"] == "clean":
                if seen_guided:
                    errors.append(f"{where}: a clean card after a guided one")
                if re.search(r"fbx-cert\W+scenario", c["body"]) or c["scenario"]:
                    errors.append(f"{where}: a clean card names a scenario")
            elif c["kind"] == "guided":
                seen_guided = True
                runs = re.fullmatch(rf"`{SCENARIO_COMMAND} run [a-z-]+`(?:, then `{SCENARIO_COMMAND} run [a-z-]+`)*", c["scenario"] or "")
                runs = re.findall(rf"`{SCENARIO_COMMAND} run ([a-z-]+)`", c["scenario"]) if runs else []
                if not runs or not set(runs) <= scenarios:
                    errors.append(f"{where}: scenario '{c['scenario']}' is not a list of K3 scenario runs")
                named.update(runs)
                if f"{SCENARIO_COMMAND} check" not in (c["done"] or ""):
                    errors.append(f"{where}: done-when lacks the scenario check")
        if total > MAX_MINUTES:
            errors.append(f"{name}: time boxes add up to {total} minutes, over {MAX_MINUTES}")
    for s in sorted(mandatory - named):
        errors.append(f"mandatory scenario '{s}' has no guided card")
    for heading in ("Clean tasks", "Guided experiments"):
        header = table_header(template, heading)
        want_header = ["Card"] + [c[0].upper() + c[1:] for c in columns]
        if header != want_header:
            errors.append(f"notes template '{heading}' header {header} is not {want_header}")
    return errors


def mutations(kit, files, template):
    a = files["retail-a.md"]
    b = files["retail-b.md"]
    first_guided = re.search(r"^- \*\*Kind:\*\* guided$", b, re.M)
    yield "a card removed", kit, {**files, "retail-a.md": re.sub(r"^## A5\..*?(?=^## )", "", a, flags=re.M | re.S)}, template
    yield "a guided card marked clean", kit, {**files, "retail-b.md": b[: first_guided.start()] + "- **Kind:** clean" + b[first_guided.end():]}, template
    yield "a clean card with a scenario command", kit, {**files, "retail-a.md": a.replace("**Done when**", f"Run `{SCENARIO_COMMAND} run tie`.\n\n**Done when**", 1)}, template
    yield "a scenario command split over two lines", kit, {**files, "retail-a.md": a.replace("**Done when**", f"Run `fbx-cert\nscenario run tie`.\n\n**Done when**", 1)}, template
    yield "a scenario command split by a shell line continuation", kit, {**files, "retail-a.md": a.replace("**Done when**", "Run `fbx-cert \\\nscenario run tie`.\n\n**Done when**", 1)}, template
    yield "a scenario command in a clean card's heading", kit, {**files, "retail-a.md": a.replace("## A2. Buy", f"## A2. Run {SCENARIO_COMMAND} run tie, then buy", 1)}, template
    yield "a time box over the seat's three hours", kit, {**files, "retail-a.md": re.sub(r"\*\*Time box:\*\* \d+ minutes", "**Time box:** 181 minutes", a, count=1)}, template
    yield "a card with no goal", kit, {**files, "retail-a.md": a.replace("**Goal.**", "Goal:", 1)}, template
    yield "a card with no done-when list", kit, {**files, "retail-a.md": a.replace("**Done when**", "Done when:", 1)}, template
    yield "a mandatory scenario with no card", kit.replace("Mandatory: tie,", "Mandatory: tie, queue-jump,"), files, template
    yield "a template missing a K1 column", kit, files, template.replace("| Objections ", "", 1)
    yield "a seat file missing", kit, {k: v for k, v in files.items() if k != "auditor.md"}, template


def main():
    kit = KIT.read_text()
    files = {p.name: p.read_text() for p in CARDS.glob("*.md")} if CARDS.is_dir() else {}
    template = TEMPLATE.read_text() if TEMPLATE.is_file() else ""
    errors = check(kit, files, template)
    for e in errors:
        print(f"FAIL {e}")
    ok = not errors
    if ok:
        print("PASS the cards' ids, kinds and required parts, and the notes template's columns, match the tester kit")
        for name, k, f, t in mutations(kit, files, template):
            caught = bool(check(k, f, t))
            print(("PASS" if caught else "FAIL") + f" the check catches {name}")
            ok &= caught
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
