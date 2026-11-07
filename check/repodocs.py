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

VERSION = "2"
IMAGE = "structurizr/structurizr@sha256:8aebde645a7cc8d3b9e1e774cd6d75a84ce45d74ae70eb783876182fe7db31a2"
NEEDS = {"cogapp": "3.6.0", "PyYAML": "6.0.3"}
SECTIONS = ["Purpose", "Use it", "How it works", "Who does what", "Verify"]
MARKERS = {"diagrams": "How it works", "crates": "How it works", "patterns": "How it works", "roles": "Who does what", "raci": "Who does what"}
VIEW_KINDS = ["systemLandscapeViews", "systemContextViews", "containerViews", "componentViews", "dynamicViews", "deploymentViews"]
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


def needs():
    for package, version in NEEDS.items():
        try:
            found = metadata.version(package)
        except metadata.PackageNotFoundError:
            fail(f"{package} is not installed: pip install {package}=={version}")
        if found != version:
            fail(f"{package} is {found}, not {version}: pip install {package}=={version}")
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


def inputs():
    digest = hashlib.sha256(f"{VERSION}\0{IMAGE}\0".encode())
    for path in sorted(p for p in (ROOT / "docs").rglob("*") if p.is_file() and p.name != "raci.toml"):
        digest.update(str(path.relative_to(ROOT)).encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def exported():
    path = OUT / "workspace.json"
    if not path.is_file():
        return False
    try:
        ws = json.loads(path.read_text())
    except json.JSONDecodeError:
        return False
    return all((OUT / f"structurizr-{v['key']}.mmd").is_file() for v in views(ws))


def export():
    needs()
    if not (ROOT / "docs" / "workspace.dsl").is_file():
        fail("docs/workspace.dsl is missing")
    digest = inputs()
    stamp = OUT / "inputs.sha256"
    image = subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, text=True).returncode == 0
    if image and stamp.is_file() and stamp.read_text() == digest and exported():
        return
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    r = structurizr("validate", "-workspace", "docs/workspace.dsl")
    if r.returncode != 0:
        fail(f"Structurizr validate failed:\n{r.stdout}{r.stderr}")
    r = structurizr("inspect", "-workspace", "docs/workspace.dsl")
    report = [line for line in (r.stdout + r.stderr).splitlines() if re.match(r"(ERROR|WARNING|INFO|IGNORE)\s*\|", line)]
    found = [line for line in report if line.startswith(("ERROR", "WARNING"))]
    if found or (r.returncode != 0 and not report):
        fail("Structurizr inspect found errors:\n" + ("\n".join(found) or r.stdout + r.stderr))
    for form in ("json", "mermaid"):
        r = structurizr("export", "-workspace", "docs/workspace.dsl", "-format", form, "-output", "out")
        if r.returncode != 0:
            fail(f"Structurizr export {form} failed:\n{r.stdout}{r.stderr}")
    if not exported():
        fail("Structurizr exported no workspace.json or a view's Mermaid")
    stamp.write_text(digest)


def workspace():
    path = OUT / "workspace.json"
    if not path.is_file():
        fail(f"{path.relative_to(ROOT)} is missing: run repodocs.py export")
    return json.loads(path.read_text())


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
    return tomllib.loads(path.read_text())


def cell(text):
    return " ".join(str(text).split()).replace("|", "\\|")


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def views(ws):
    found = [v for kind in VIEW_KINDS for v in ws["views"].get(kind, [])]
    return sorted(found, key=lambda v: v.get("order", 0))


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
    return ", ".join(model[i]["name"] if i in model else i for i in ids)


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
    rows = [(model[i]["name"], model[i]["kind"], model[i].get("description", ""), "; ".join(as_list(a.get("expects")))) for i, a in actors.items() if i in model]
    return "### Roles\n\n" + table(["Who", "Kind", "What it is", "What is expected of it"], rows)


def raci():
    model = elements()
    rows = [(a.get("name", ""), names(as_list(a.get("r")), model), names(as_list(a.get("a")), model), names(as_list(a.get("c")), model), names(as_list(a.get("i")), model)) for a in raci_file().get("activity", [])]
    return "### RACI\n\nR does the work, A answers for it (one per activity), C is asked first, I is told after.\n\n" + table(["Activity", "Responsible", "Accountable", "Consulted", "Informed"], rows)


def members():
    if not rust():
        return None
    locked = ["--locked"] if (ROOT / "Cargo.lock").is_file() else []
    try:
        r = subprocess.run(["cargo", "metadata", "--no-deps", "--format-version", "1", *locked], cwd=ROOT, capture_output=True, text=True)
    except OSError as e:
        fail(f"cargo could not run: {e}")
    if r.returncode != 0:
        fail(f"cargo metadata failed:\n{r.stderr}")
    meta = json.loads(r.stdout)
    return [p for p in meta["packages"] if p["id"] in meta["workspace_members"]]


def crates():
    packages = members()
    if not packages:
        return ""
    ours = {p["name"] for p in packages}
    node = lambda n: n.replace("-", "_")
    edges = []
    outside = set()
    for p in sorted(packages, key=lambda p: p["name"]):
        for d in sorted(p["dependencies"], key=lambda d: (d["name"], d.get("kind") or "")):
            if d.get("path"):
                arrow = "-.->|tests|" if d.get("kind") == "dev" else "-->"
                edges.append(f"  {node(p['name'])} {arrow} {node(d['name'])}")
                if d["name"] not in ours:
                    outside.add(d["name"])
    lines = ["graph LR"]
    lines += [f'  {node(n)}["{n}"]' for n in sorted(ours)]
    lines += [f'  {node(n)}["{n}"]:::outside' for n in sorted(outside)]
    lines += edges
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


def coverage():
    import yaml

    ws = workspace()
    model = elements(ws)
    fails = []
    if not ws["views"].get("dynamicViews"):
        fails.append("docs/workspace.dsl has no dynamic view of the main flow")
    packages = members()
    if packages is not None:
        crates_named = named(model, "crate", {"Component"})
        ours = {p["name"] for p in packages}
        fails += [f"crate {n} has no component whose crate property names it" for n in sorted(ours - set(crates_named))]
        fails += [f"{crates_named[n]} names crate {n}, which is not in the workspace" for n in sorted(set(crates_named) - ours)]
    services = named(model, "compose")
    for f in yaml_files(["compose*.yaml", "compose*.yml", "docker-compose*.yaml", "docker-compose*.yml"]):
        for s in sorted((yaml.safe_load(f.read_text()) or {}).get("services", {})):
            if s not in services:
                fails.append(f"Compose service {s} has no element whose compose property names it ({f.relative_to(ROOT)})")
    jobs = named(model, "ci")
    for f in yaml_files([".github/workflows/*.yml", ".github/workflows/*.yaml"]):
        for j in sorted((yaml.safe_load(f.read_text()) or {}).get("jobs", {})):
            if j not in jobs:
                fails.append(f"CI job {j} has no element whose ci property names it ({f.relative_to(ROOT)})")
    rc = raci_file()
    actors = rc.get("actors", {})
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
        if expects is not None and not (isinstance(expects, list) and all(isinstance(e, str) and e.strip() for e in expects)):
            fails.append(f"{ident}'s expects must be a list of strings")
    for ident, el in sorted(model.items()):
        if el["kind"] in ("Person", "Container"):
            if ident not in seen:
                fails.append(f"{ident} is in no activity")
            if not actors.get(ident, {}).get("expects"):
                fails.append(f"{ident} has no expectations in docs/raci.toml")
    return fails


def readme():
    path = ROOT / "README.md"
    if not path.is_file():
        fail("README.md is missing")
    lines = path.read_text().splitlines()
    found = [line[3:].strip() for line in lines if line.startswith("## ")]
    if [s for s in found if s in SECTIONS] != SECTIONS:
        return [f"README.md lacks the sections {', '.join(SECTIONS)} in that order (found {', '.join(found)})"]
    section = None
    seen = {m: [] for m in MARKERS}
    for line in lines:
        if line.startswith("## "):
            section = line[3:].strip()
        for m in re.finditer(r"\[\[\[cog\b.*?\brepodocs\.(\w+)\(\)", line):
            if m.group(1) in seen:
                seen[m.group(1)].append(section)
    fails = []
    for marker, want in MARKERS.items():
        if marker == "crates" and not rust():
            continue
        placed = seen[marker].count(want)
        if placed != 1 or len(seen[marker]) != 1:
            fails.append(f"README.md needs exactly one {marker}() marker under {want}, has {placed}")
    return fails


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
    fails = readme()
    r = cog("--check")
    tool = Path(__file__).resolve().relative_to(ROOT)
    if r.returncode == 5:
        fails.append(f"README.md is stale: run python3 {tool} gen")
    elif r.returncode != 0:
        fails.append(f"cog could not run the README's markers (exit {r.returncode}):\n{r.stdout}{r.stderr}")
    fails += coverage()
    if fails:
        fail("repo docs:\n- " + "\n- ".join(fails))
    print(f"PASS README.md is current and docs/workspace.dsl and docs/raci.toml cover the repo (repodocs {VERSION})")


if __name__ == "__main__":
    commands = {"export": export, "gen": gen, "check": check}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        fail(f"usage: repodocs.py {'|'.join(commands)}")
    commands[sys.argv[1]]()
