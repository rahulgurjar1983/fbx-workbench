import hashlib
import json
import os
import shutil
import subprocess
import sys
import tomllib
from importlib import metadata
from pathlib import Path

VERSION = "1"
IMAGE = "structurizr/structurizr@sha256:8aebde645a7cc8d3b9e1e774cd6d75a84ce45d74ae70eb783876182fe7db31a2"
NEEDS = {"cogapp": "3.6.0", "PyYAML": "6.0.3"}
SECTIONS = ["Purpose", "Use it", "How it works", "Who does what", "Verify"]
VIEW_KINDS = ["systemLandscapeViews", "systemContextViews", "containerViews", "componentViews", "dynamicViews", "deploymentViews"]
ROOT = Path.cwd()
OUT = ROOT / "target" / "repodocs"
HERE = Path(__file__).resolve().parent


def fail(message):
    sys.exit(f"FAIL {message}")


def needs():
    for package, version in NEEDS.items():
        try:
            found = metadata.version(package)
        except metadata.PackageNotFoundError:
            fail(f"{package} is not installed: pip install {package}=={version}")
        if found != version:
            fail(f"{package} is {found}, not {version}: pip install {package}=={version}")


def structurizr(*args):
    r = subprocess.run(
        ["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{ROOT / 'docs'}:/w/docs:ro", "-v", f"{OUT}:/w/out", "-w", "/w", IMAGE, *args],
        capture_output=True,
        text=True,
    )
    return r


def export():
    if shutil.which("docker") is None:
        fail("docker is not installed; repodocs runs Structurizr in it")
    if not (ROOT / "docs" / "workspace.dsl").is_file():
        fail("docs/workspace.dsl is missing")
    digest = hashlib.sha256(IMAGE.encode())
    for path in sorted(p for p in (ROOT / "docs").rglob("*") if p.is_file() and p.name != "raci.toml"):
        digest.update(str(path.relative_to(ROOT)).encode() + b"\0" + path.read_bytes() + b"\0")
    stamp = OUT / "inputs.sha256"
    if stamp.is_file() and stamp.read_text() == digest.hexdigest():
        return
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    r = structurizr("validate", "-workspace", "docs/workspace.dsl")
    if r.returncode != 0:
        fail(f"Structurizr validate failed:\n{r.stdout}{r.stderr}")
    for form in ("json", "mermaid"):
        r = structurizr("export", "-workspace", "docs/workspace.dsl", "-format", form, "-output", "out")
        if r.returncode != 0:
            fail(f"Structurizr export {form} failed:\n{r.stdout}{r.stderr}")
    stamp.write_text(digest.hexdigest())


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
    rows = [(model[i]["name"], model[i]["kind"], model[i].get("description", ""), "; ".join(a.get("expects", []))) for i, a in actors.items() if i in model]
    return "### Roles\n\n" + table(["Who", "Kind", "What it is", "What is expected of it"], rows)


def raci():
    model = elements()
    rows = [(a.get("name", ""), names(as_list(a.get("r")), model), names(as_list(a.get("a")), model), names(as_list(a.get("c")), model), names(as_list(a.get("i")), model)) for a in raci_file().get("activity", [])]
    return "### RACI\n\nR does the work, A answers for it (one per activity), C is asked first, I is told after.\n\n" + table(["Activity", "Responsible", "Accountable", "Consulted", "Informed"], rows)


def members():
    if not (ROOT / "Cargo.toml").is_file():
        return None
    r = subprocess.run(["cargo", "+1.96.0", "metadata", "--no-deps", "--format-version", "1", "--locked"], cwd=ROOT, capture_output=True, text=True)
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
    lines = ["graph LR"]
    lines += [f'  {node(p["name"])}["{p["name"]}"]' for p in sorted(packages, key=lambda p: p["name"])]
    for p in sorted(packages, key=lambda p: p["name"]):
        for d in sorted(p["dependencies"], key=lambda d: (d["name"], d.get("kind") or "")):
            if d["name"] in ours and d.get("path"):
                arrow = "-.->|tests|" if d.get("kind") == "dev" else "-->"
                lines.append(f"  {node(p['name'])} {arrow} {node(d['name'])}")
    return "### Crates\n\nEach crate and the crates it uses.\n\n```mermaid\n" + "\n".join(lines) + "\n```\n"


def named(model, prop):
    found = {}
    for ident, el in model.items():
        for name in filter(None, (n.strip() for n in el.get("properties", {}).get(prop, "").split(","))):
            found[name] = ident
    return found


def yaml_files(patterns):
    skip = {"target", ".git", "node_modules"}
    return sorted(p for pat in patterns for p in ROOT.rglob(pat) if not skip & set(p.relative_to(ROOT).parts))


def coverage():
    import yaml

    model = elements()
    fails = []
    packages = members()
    if packages is not None:
        crates_named = named(model, "crate")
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
        for letter in "rac" + "i":
            for ident in as_list(a.get(letter)):
                seen.add(ident)
                if ident not in model:
                    fails.append(f"RACI names {ident}, which is not in the model ({name})")
    fails += [f"RACI names {i}, which is not in the model (actors)" for i in sorted(actors) if i not in model]
    for ident, el in sorted(model.items()):
        if el["kind"] in ("Person", "Container"):
            if ident not in seen:
                fails.append(f"{ident} is in no activity")
            if not actors.get(ident, {}).get("expects"):
                fails.append(f"{ident} has no expectations in docs/raci.toml")
    return fails


def sections():
    found = [line[3:].strip() for line in (ROOT / "README.md").read_text().splitlines() if line.startswith("## ")]
    order = [s for s in found if s in SECTIONS]
    if order != SECTIONS:
        return [f"README.md lacks the sections {', '.join(SECTIONS)} in that order (found {', '.join(found)})"]
    return []


def cog(*args):
    return subprocess.run([sys.executable, "-m", "cogapp", "-I", str(HERE), *args, "README.md"], cwd=ROOT, capture_output=True, text=True)


def gen():
    needs()
    export()
    r = cog("-r")
    if r.returncode != 0:
        fail(f"cog failed:\n{r.stdout}{r.stderr}")
    print("README.md regenerated")


def check():
    needs()
    export()
    fails = sections()
    r = cog("--check")
    if r.returncode != 0:
        fails.append(f"README.md is stale: run python3 {Path(__file__).relative_to(ROOT) if Path(__file__).is_relative_to(ROOT) else __file__} gen\n{r.stdout}{r.stderr}")
    fails += coverage()
    if fails:
        fail("repo docs:\n- " + "\n- ".join(fails))
    print(f"PASS README.md is current and docs/workspace.dsl and docs/raci.toml cover the repo (repodocs {VERSION})")


if __name__ == "__main__":
    commands = {"export": export, "gen": gen, "check": check}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        fail(f"usage: repodocs.py {'|'.join(commands)}")
    commands[sys.argv[1]]()
