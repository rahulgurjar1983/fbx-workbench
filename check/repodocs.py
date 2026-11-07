import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from importlib import metadata
from pathlib import Path

VERSION = "10"
IMAGE = "structurizr/structurizr@sha256:8aebde645a7cc8d3b9e1e774cd6d75a84ce45d74ae70eb783876182fe7db31a2"
NEEDS = {"cogapp": "3.6.0", "PyYAML": "6.0.3", "markdown-it-py": "4.0.0"}
SECTIONS = ["Purpose", "Use it", "How it works", "Who does what", "Verify"]
MARKERS = {"diagrams": "How it works", "crates": "How it works", "patterns": "How it works", "roles": "Who does what", "raci": "Who does what"}
NOT_MERMAID = {"imageViews"}
IGNORABLE = {"model.softwaresystem.documentation", "model.softwaresystem.decisions"}
BEFORE = "(before the first section)"
MARKER = re.compile(r"^<!-- \[\[\[cog import repodocs; cog\.out\(repodocs\.(\w+)\(\)\) \]\]\] -->$")
NOUNS = {"services": "service", "jobs": "job"}
HERE = Path(__file__).resolve().parent


def fail(message):
    sys.exit(f"FAIL {message}")


def find_root():
    for d in (HERE, *HERE.parents):
        if (d / "docs" / "workspace.dsl").is_file():
            return d
    fail(f"no docs/workspace.dsl in {HERE} or any folder above it")


ROOT = find_root()
OUT = ROOT / "target" / "repodocs"


def rust():
    return (ROOT / "Cargo.toml").is_file()


def package(name):
    version = NEEDS[name]
    try:
        found = metadata.version(name)
    except metadata.PackageNotFoundError:
        fail(f"{name} is not installed: pip install {name}=={version}")
    if found != version:
        fail(f"{name} is {found}, not {version}: pip install {name}=={version}")


def needs():
    for name in NEEDS:
        package(name)
    if shutil.which("docker") is None:
        fail("docker is not installed; repodocs runs Structurizr in it")
    if rust() and shutil.which("cargo") is None:
        fail("cargo is not installed; repodocs reads the workspace's crates with it")


def structurizr(*args):
    return subprocess.run(
        ["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{ROOT / 'docs'}:/w/docs:ro", "-v", f"{OUT}:/w/out", "-w", "/w", IMAGE, *args],
        capture_output=True,
        text=True,
    )


def includes():
    docs = (ROOT / "docs").resolve()
    for path in sorted(p for p in (ROOT / "docs").rglob("*") if p.is_file() and p != ROOT / "docs" / "raci.toml"):
        for m in re.finditer(r"^\s*!include\s+(\S+)", path.read_text(errors="replace"), re.M):
            target = (path.parent / m.group(1)).resolve()
            if "://" in m.group(1) or not target.is_relative_to(docs) or not target.exists():
                fail(f"{path.relative_to(ROOT)} includes {m.group(1)}, which is not a file inside docs/; the export cache hashes only docs/")


def inputs():
    digest = hashlib.sha256(f"{VERSION}\0{IMAGE}\0".encode() + Path(__file__).resolve().read_bytes())
    for path in sorted(p for p in (ROOT / "docs").rglob("*") if p.is_file() and p != ROOT / "docs" / "raci.toml"):
        digest.update(str(path.relative_to(ROOT)).encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def outputs():
    digest = hashlib.sha256()
    for path in sorted(OUT.glob("*.mmd")) + [OUT / "workspace.json"]:
        digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def exported():
    try:
        if (OUT / "outputs.sha256").read_text() != outputs():
            return False
        ws = json.loads((OUT / "workspace.json").read_text())
        props = ws.get("properties", {})
        if not isinstance(ws.get("model"), dict) or int(props["structurizr.inspection.error"]) or int(props["structurizr.inspection.warning"]):
            return False
        mermaid = [(OUT / f"structurizr-{v['key']}.mmd").read_text() for v in views(ws)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError, UnicodeDecodeError):
        return False
    whole = [[line for line in m.splitlines() if line.strip()] for m in mermaid]
    return bool(whole) and all(len(m) >= 2 and m[0].lstrip().startswith(("graph", "flowchart")) for m in whole)


def inspection(ws):
    props = ws.get("properties", {})
    try:
        return int(props["structurizr.inspection.error"]), int(props["structurizr.inspection.warning"])
    except (KeyError, ValueError):
        fail("Structurizr's export carries no inspection counts")


def export():
    needs()
    if not (ROOT / "docs" / "workspace.dsl").is_file():
        fail("docs/workspace.dsl is missing")
    includes()
    digest = inputs()
    stamp = OUT / "inputs.sha256"
    image = subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, text=True).returncode == 0
    try:
        same = stamp.is_file() and stamp.read_text() == digest
    except (OSError, UnicodeDecodeError):
        same = False
    if image and same and exported():
        return
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    r = structurizr("validate", "-workspace", "docs/workspace.dsl")
    if r.returncode != 0:
        fail(f"Structurizr validate failed:\n{r.stdout}{r.stderr}")
    r = structurizr("export", "-workspace", "docs/workspace.dsl", "-format", "json", "-output", "out")
    if r.returncode != 0:
        fail(f"Structurizr export json failed:\n{r.stdout}{r.stderr}")
    errors, warnings = inspection(json.loads((OUT / "workspace.json").read_text()))
    if errors or warnings:
        r = structurizr("inspect", "-workspace", "docs/workspace.dsl")
        found = [line for line in r.stdout.splitlines() + r.stderr.splitlines() if line.startswith(("ERROR", "WARNING"))]
        fail(f"Structurizr inspect found errors ({errors} errors, {warnings} warnings):\n" + "\n".join(found))
    r = structurizr("export", "-workspace", "docs/workspace.dsl", "-format", "mermaid", "-output", "out")
    if r.returncode != 0:
        fail(f"Structurizr export mermaid failed:\n{r.stdout}{r.stderr}")
    (OUT / "outputs.sha256").write_text(outputs())
    if not exported():
        fail("Structurizr exported no workspace.json or a view's Mermaid")
    stamp.write_text(digest)


def workspace():
    path = OUT / "workspace.json"
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError, UnicodeDecodeError) as e:
        fail(f"{path.relative_to(ROOT)} cannot be read ({e}): run repodocs.py export")


def elements(ws=None):
    ws = ws or workspace()
    found = {}

    def add(element, kind):
        ident = element.get("properties", {}).get("structurizr.dsl.identifier", element["id"])
        found[ident] = {**element, "kind": kind}

    for person in ws["model"].get("people", []):
        add(person, "Person")
    for system in ws["model"].get("softwareSystems", []):
        add(system, "Software system")
        for container in system.get("containers", []):
            add(container, "Container")
            for component in container.get("components", []):
                add(component, "Component")
    return found


def raci_file():
    path = ROOT / "docs" / "raci.toml"
    if not path.is_file():
        fail("docs/raci.toml is missing")
    try:
        rc = tomllib.loads(path.read_text())
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        fail(f"docs/raci.toml is not valid TOML: {e}")
    actors = rc.get("actors", {})
    if not isinstance(actors, dict) or not all(isinstance(a, dict) for a in actors.values()):
        fail("docs/raci.toml: actors must be a table of tables, one per actor")
    activity = rc.get("activity", [])
    if not isinstance(activity, list) or not all(isinstance(a, dict) for a in activity):
        fail("docs/raci.toml: activity must be an array of tables ([[activity]])")
    for a in activity:
        if not isinstance(a.get("name"), str) or not a["name"].strip():
            fail("docs/raci.toml: every activity needs a name")
        for letter in "raci":
            value = a.get(letter)
            if not (value is None or isinstance(value, str) or (isinstance(value, list) and all(isinstance(v, str) for v in value))):
                fail(f"docs/raci.toml: {a.get('name', 'an activity')}'s {letter} must be a name or a list of names")
    return rc


def cell(text):
    return " ".join(str(text).split()).replace("|", "\\|")


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def views(ws):
    found = [v for kind, vs in ws.get("views", {}).items() if kind.endswith("Views") and kind not in NOT_MERMAID for v in vs]
    return sorted(found, key=lambda v: (v.get("order", 0), v["key"]))


def diagrams():
    ws = workspace()
    parts = []
    for view in views(ws):
        path = OUT / f"structurizr-{view['key']}.mmd"
        if not path.is_file():
            fail(f"Structurizr exported no Mermaid for the view {view['key']}")
        mermaid = "\n".join(line.rstrip() for line in path.read_text().strip().splitlines())
        title = view.get("title") or view["name"]
        about = f"{view['description']}\n\n" if view.get("description") else ""
        parts.append(f"### {title}\n\n{about}```mermaid\n{mermaid}\n```\n")
    return "\n".join(parts)


def names(ids, model):
    return ", ".join(model[i]["name"] if i in model else str(i) for i in ids)


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def patterns():
    rows = []
    for el in elements().values():
        for entry in filter(None, (p.strip() for p in el.get("properties", {}).get("patterns", "").split(";"))):
            pattern, _, why = entry.partition(":")
            rows.append((el["name"], pattern.strip(), why.strip()))
    if not rows:
        return ""
    return "### Patterns\n\n" + table(["Where", "Pattern", "Why"], rows)


def roles():
    model = elements()
    actors = raci_file().get("actors", {})
    rows = [(model[i]["name"], model[i]["kind"], model[i].get("description", ""), "; ".join(str(e) for e in as_list(a.get("expects")))) for i, a in actors.items() if i in model]
    return "### Roles\n\n" + table(["Who", "Kind", "What it is", "What is expected of it"], rows)


def raci():
    model = elements()
    rows = [(a.get("name", ""), names(as_list(a.get("r")), model), names(as_list(a.get("a")), model), names(as_list(a.get("c")), model), names(as_list(a.get("i")), model)) for a in raci_file().get("activity", [])]
    return "### RACI\n\nR does the work, A answers for it (one per activity), C is asked first, I is told after.\n\n" + table(["Activity", "Responsible", "Accountable", "Consulted", "Informed"], rows)


def members():
    if not rust():
        return None
    locked = ["--locked"] if (ROOT / "Cargo.lock").is_file() else []
    r = subprocess.run(["cargo", "metadata", "--no-deps", "--format-version", "1", *locked], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        fail(f"cargo metadata failed:\n{r.stderr}")
    meta = json.loads(r.stdout)
    return [p for p in meta["packages"] if p["id"] in meta["workspace_members"]]


def crates():
    packages = members()
    if not packages:
        return ""
    ours = sorted({p["name"] for p in packages})
    outside = sorted({d["name"] for p in packages for d in p["dependencies"] if d.get("path") and d["name"] not in ours})
    ids = {n: f"c{i}" for i, n in enumerate(ours + outside)}
    arrows = {None: "-->", "normal": "-->", "dev": "-.->|tests|", "build": "-.->|build|"}
    lines = ["graph LR"]
    lines += [f'  {ids[n]}["{n}"]' for n in ours]
    lines += [f'  {ids[n]}["{n}"]:::outside' for n in outside]
    edges = set()
    for p in packages:
        for d in p["dependencies"]:
            if d.get("path"):
                edges.add(f"  {ids[p['name']]} {arrows.get(d.get('kind'), '-->')} {ids[d['name']]}")
    lines += sorted(edges)
    if outside:
        lines.append("  classDef outside fill:#eeeeee,stroke:#999999")
    about = "Each crate and the crates it uses by path; grey ones come from another repo."
    return f"### Crates\n\n{about}\n\n```mermaid\n" + "\n".join(lines) + "\n```\n"


def named(model, prop, kinds=None):
    found = {}
    for ident, el in model.items():
        if kinds and el["kind"] not in kinds:
            continue
        for name in filter(None, (n.strip() for n in el.get("properties", {}).get(prop, "").split(","))):
            found[name] = ident
    return found


def yaml_files(patterns):
    skip = {"target", ".git", "node_modules"}
    return sorted(p for pat in patterns for p in ROOT.rglob(pat) if not skip & set(p.relative_to(ROOT).parts))


def load_yaml(path):
    import yaml

    try:
        data = yaml.safe_load(path.read_text()) or {}
    except (yaml.YAMLError, UnicodeDecodeError) as e:
        fail(f"{path.relative_to(ROOT)} is not valid YAML: {e}")
    if not isinstance(data, dict):
        fail(f"{path.relative_to(ROOT)} must be a mapping at its top")
    return data


def mapping(path, data, key):
    value = data.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        fail(f"{path.relative_to(ROOT)}: {key} must be a mapping")
    for name, item in value.items():
        if not isinstance(name, str):
            fail(f"{path.relative_to(ROOT)}: {NOUNS[key]} names must be strings, not {type(name).__name__}")
        if not isinstance(item, dict):
            fail(f"{path.relative_to(ROOT)}: {NOUNS[key]} {name} must be a mapping")
    return value


def expects_ok(value):
    return isinstance(value, list) and bool(value) and all(isinstance(e, str) and e.strip() for e in value)


def coverage():
    ws = workspace()
    model = elements(ws)
    fails = []
    prefix = "structurizr.inspection."
    for key, value in sorted(ws.get("properties", {}).items()):
        if key.startswith(prefix) and str(value).lower() == "ignore" and key[len(prefix):] not in IGNORABLE:
            fails.append(f"docs/workspace.dsl ignores the inspection {key[len(prefix):]}, which spec 2 does not allow")
    if not any(len(v.get("relationships", [])) >= 2 for v in ws["views"].get("dynamicViews", [])):
        fails.append("docs/workspace.dsl needs a dynamic view of at least two steps, for the main flow")
    packages = members()
    if packages is not None:
        crates_named = named(model, "crate", {"Component"})
        fails += [f"{ident} carries the {prop} property but is a {el['kind']}; it belongs on a container" for ident, el in sorted(model.items()) for prop in ("ci", "compose") if prop in el.get("properties", {}) and el["kind"] != "Container"]
        fails += [f"{ident} names a crate but is a {el['kind']}; the crate property belongs on a component" for ident, el in sorted(model.items()) if "crate" in el.get("properties", {}) and el["kind"] != "Component"]
        ours = {p["name"] for p in packages}
        fails += [f"crate {n} has no component whose crate property names it" for n in sorted(ours - set(crates_named))]
        fails += [f"{crates_named[n]} names crate {n}, which is not in the workspace" for n in sorted(set(crates_named) - ours)]
    services = named(model, "compose")
    found_services = set()
    for f in yaml_files(["compose*.yaml", "compose*.yml", "docker-compose*.yaml", "docker-compose*.yml"]):
        for s in sorted(mapping(f, load_yaml(f), "services")):
            found_services.add(s)
            if s not in services:
                fails.append(f"Compose service {s} has no element whose compose property names it ({f.relative_to(ROOT)})")
    fails += [f"the model names Compose service {s}, which no Compose file has" for s in sorted(set(services) - found_services)]
    jobs = named(model, "ci")
    found_jobs = set()
    for f in yaml_files([".github/workflows/*.yml", ".github/workflows/*.yaml"]):
        for j in sorted(mapping(f, load_yaml(f), "jobs")):
            found_jobs.add(j)
            if j not in jobs:
                fails.append(f"CI job {j} has no element whose ci property names it ({f.relative_to(ROOT)})")
    fails += [f"the model names CI job {j}, which no workflow has" for j in sorted(set(jobs) - found_jobs)]
    rc = raci_file()
    actors = rc.get("actors", {})
    if not any(el["kind"] == "Person" for el in model.values()):
        fails.append("docs/workspace.dsl has no person: say who uses and runs the repo")
    if not rc.get("activity"):
        fails.append("docs/raci.toml has no activity")
    if not actors:
        fails.append("docs/raci.toml has no actors")
    seen = set()
    for a in rc.get("activity", []):
        name = a.get("name", "an unnamed activity")
        accountable = as_list(a.get("a"))
        if len(accountable) != 1:
            fails.append(f"{name} needs exactly one Accountable, has {len(accountable)}")
        if not as_list(a.get("r")):
            fails.append(f"{name} has no Responsible")
        for letter in "raci":
            for ident in as_list(a.get(letter)):
                seen.add(ident)
                if ident not in model:
                    fails.append(f"RACI names {ident}, which is not in the model ({name})")
    for ident, actor in sorted(actors.items()):
        if ident not in model:
            fails.append(f"RACI names {ident}, which is not in the model (actors)")
        expects = actor.get("expects")
        if expects is None or expects == []:
            fails.append(f"{ident} has no expectations in docs/raci.toml")
        elif not expects_ok(expects):
            fails.append(f"{ident}'s expects must be a list of non-empty strings")
    for ident, el in sorted(model.items()):
        if el["kind"] in ("Person", "Container"):
            if ident not in seen:
                fails.append(f"{ident} is in no activity")
            if ident not in actors:
                fails.append(f"{ident} has no expectations in docs/raci.toml")
    return fails


def read_readme():
    path = ROOT / "README.md"
    try:
        return path.read_text().splitlines()
    except FileNotFoundError:
        fail("README.md is missing")
    except (OSError, UnicodeDecodeError) as e:
        fail(f"README.md cannot be read: {e}")


def structure():
    from markdown_it import MarkdownIt

    tokens = MarkdownIt("commonmark").enable("table").parse("\n".join(read_readme()) + "\n")
    fails = []
    section = BEFORE
    headings = []
    placed = []
    body = {}
    tables = {}
    content = {"paragraph_open", "bullet_list_open", "ordered_list_open", "table_open", "blockquote_open"}
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t.type == "heading_open" and t.tag == "h2":
            section = tokens[i + 1].content.strip()
            headings.append(section)
            body[section] = []
            i += 3
            continue
        if t.type == "html_block":
            marker = MARKER.match(t.content.strip())
            if marker and marker.group(1) in MARKERS:
                placed.append((marker.group(1), section))
            else:
                fails += [f"README.md's {m.group(1)}() marker is inside an HTML comment" for m in re.finditer(r"\[\[\[cog\b[^\n]*?cog\.out\(repodocs\.(\w+)\(\)\)", t.content) if m.group(1) in MARKERS]
        elif t.type in ("fence", "code_block"):
            fails += [f"README.md's {m.group(1)}() marker is inside a code fence" for m in re.finditer(r"\[\[\[cog\b[^\n]*?cog\.out\(repodocs\.(\w+)\(\)\)", t.content) if m.group(1) in MARKERS]
        if t.type == "table_open":
            rows, row = [], None
            j = i
            while tokens[j].type != "table_close":
                if tokens[j].type == "tr_open":
                    row = []
                elif tokens[j].type == "inline" and row is not None:
                    row.append(tokens[j].content.strip())
                elif tokens[j].type == "tr_close":
                    rows.append(row)
                    row = None
                j += 1
            tables.setdefault(section, []).append(rows)
        if section in body and t.type in content:
            body[section].append(t.type)
        i += 1
    return fails, headings, placed, body, tables


def verify_table(tables):
    for rows in tables:
        if not rows or "Command" not in rows[0] or "Expected" not in rows[0]:
            continue
        c, e = rows[0].index("Command"), rows[0].index("Expected")
        body = [(r[0], r[c], r[e]) for r in rows[1:] if len(r) > max(c, e) and r[c] and r[e]]
        if body:
            return body
    return None


def readme():
    fails, headings, placed, body, tables = structure()
    if [s for s in headings if s in SECTIONS] != SECTIONS:
        return fails + [f"README.md lacks the sections {', '.join(SECTIONS)} in that order (found {', '.join(headings)})"]
    wanted = [m for m in MARKERS if m != "crates" or rust()]
    for marker in wanted:
        where = [s for m, s in placed if m == marker]
        if where != [MARKERS[marker]]:
            fails.append(f"README.md needs exactly one {marker}() marker, under {MARKERS[marker]}; found under {', '.join(where) or 'none'}")
    for sect in dict.fromkeys(MARKERS.values()):
        expected = [m for m in wanted if MARKERS[m] == sect]
        order = [m for m, s in placed if s == sect and m in expected]
        if sorted(order) == sorted(expected) and order != expected:
            fails.append(f"README.md's markers under {sect} must run {', '.join(expected)}, in that order")
    fails += [f"README.md's {name} section is empty" for name in ("Purpose", "Use it") if not body.get(name)]
    text = "\n".join(read_readme())
    for marker in ("diagrams", "roles", "raci"):
        m = re.search(rf"cog\.out\(repodocs\.{marker}\(\)\) \]\]\] -->\n(.*?)<!-- \[\[\[end\]\]\] -->", text, re.S)
        if m and not m.group(1).strip():
            fails.append(f"README.md's {marker}() block is empty: run gen")
    if verify_table(tables.get("Verify", [])) is None:
        fails.append("README.md's Verify section needs a table with Command and Expected columns and a row")
    return fails


def verify():
    if shutil.which("bash") is None:
        fail("bash is not installed; verify runs each counted row's command with it")
    package("markdown-it-py")
    table = verify_table(structure()[4].get("Verify", []))
    if table is None:
        fail("README.md's Verify section needs a table with Command and Expected columns and a row")
    fails = []
    counted = 0
    for what, command, expected in table:
        plain = expected.replace("`", "")
        claimed = [int(n) for n in re.findall(r"(\d+)\s+(?:tests?\s+)?passed", plain)]
        if not claimed:
            if re.search(r"\bpass(?:ed|es|ing)?\b", plain) and re.search(r"\btests?\b", plain):
                fails.append(f"README.md's Verify row {what[:60]!r} mentions passing tests but names no count")
            continue
        counted += 1
        spans = re.findall(r"`([^`]+)`", command)
        if not spans:
            fails.append(f"README.md's Verify row {what[:60]!r} claims counts but names no command")
            continue
        r = subprocess.run(["bash", "-c", " && ".join(spans)], cwd=ROOT, capture_output=True, text=True)
        out = r.stdout + r.stderr
        gave = [int(n) for n in re.findall(r"test result: \w+\. (\d+) passed", out) if int(n)]
        if r.returncode != 0:
            fails.append(f"README.md's Verify row {what[:60]!r}: the command failed (exit {r.returncode})\n{out[-2000:]}")
        elif sorted(gave) != sorted(n for n in claimed if n):
            fails.append(f"README.md's Verify row {what[:60]!r} claims {' and '.join(f'{n} passed' for n in claimed)}; the command gave {' and '.join(f'{n} passed' for n in gave) or 'no tests'}")
    if fails:
        fail("Verify table:\n- " + "\n- ".join(fails))
    print(f"PASS every count in README.md's Verify table holds ({counted} rows run)")


def cog(*args):
    return subprocess.run([sys.executable, "-m", "cogapp", "-I", str(HERE), *args, "README.md"], cwd=ROOT, capture_output=True, text=True)


def gen():
    export()
    r = cog("-r")
    if r.returncode != 0:
        fail(f"cog failed:\n{r.stdout}{r.stderr}")
    print("README.md regenerated")


def check():
    export()
    fails = readme() + coverage()
    r = cog("--check")
    tool = Path(__file__).resolve().relative_to(ROOT)
    if r.returncode == 5:
        fails.append(f"README.md is stale: run python3 {tool} gen")
    elif r.returncode != 0:
        fails.append(f"cog could not run the README's markers (exit {r.returncode}):\n{r.stdout}{r.stderr}")
    if fails:
        fail("repo docs:\n- " + "\n- ".join(fails))
    print(f"PASS README.md is current and docs/workspace.dsl and docs/raci.toml cover the repo (repodocs {VERSION})")


if __name__ == "__main__":
    commands = {"export": export, "gen": gen, "check": check, "verify": verify}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        fail(f"usage: repodocs.py {'|'.join(commands)}")
    commands[sys.argv[1]]()
