import argparse
import datetime
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = "docs/landscape.dsl"
OWNED_PROPS = ("fbx.repo", "fbx.paths", "fbx.spec", "fbx.owner", "fbx.reuse", "fbx.build")
EXTERNAL_PROPS = ("fbx.reuse", "fbx.link")
STATUSES = ("built", "partly built", "in progress", "proposed")
PROGRESS = ("added", "modified")
CLASS = {"built": "stbuilt", "partly built": "stpartly", "in progress": "stprogress", "proposed": "stproposed"}
SPEC_URL = re.compile(r"^https://github\.com/([^/]+/[^/]+)/blob/(.+)$")


class Fatal(Exception):
    pass


def image():
    m = re.search(r'IMAGE = "(structurizr/structurizr@sha256:[0-9a-f]{64})"', (ROOT / "check" / "repodocs.py").read_text())
    if not m:
        raise Fatal("check/repodocs.py names no pinned Structurizr image")
    return m.group(1)


def export():
    with tempfile.TemporaryDirectory() as out:
        base = ["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{ROOT / 'docs'}:/w/docs:ro", "-v", f"{out}:/w/out", "-w", "/w", image()]
        for args in (["validate", "-workspace", MODEL], ["export", "-workspace", MODEL, "-format", "json", "-output", "out"]):
            try:
                r = subprocess.run(base + args, capture_output=True, text=True, timeout=600)
            except FileNotFoundError as e:
                raise Fatal("docker is not installed; the landscape runs the pinned Structurizr image") from e
            if r.returncode != 0:
                raise Fatal(f"structurizr {args[0]} failed: {(r.stderr or r.stdout)[-2000:]}")
        return json.loads((Path(out) / "landscape.json").read_text())


def flatten(ws):
    out = []

    def add(e, kind, parent, system):
        props = {k: v for k, v in (e.get("properties") or {}).items() if not k.startswith("structurizr.")}
        tags = (e.get("tags") or "").split(",")
        out.append({
            "id": e["id"], "key": (e.get("properties") or {}).get("structurizr.dsl.identifier", e["id"]),
            "name": e["name"], "description": e.get("description", ""), "technology": e.get("technology", ""),
            "kind": kind, "parent": parent, "system": system, "external": "External" in tags, "props": props,
        })

    model = ws.get("model") or {}
    for p in model.get("people", []):
        add(p, "person", None, None)
    for s in model.get("softwareSystems", []):
        add(s, "system", None, s["id"])
        for c in s.get("containers", []):
            add(c, "container", s["id"], s["id"])
            for k in c.get("components", []):
                add(k, "component", c["id"], s["id"])
    return out


def relations(ws):
    out = []
    model = ws.get("model") or {}

    def take(e):
        for r in e.get("relationships", []):
            if r.get("linkedRelationshipId"):
                continue
            out.append({"id": r["id"], "source": r["sourceId"], "dest": r["destinationId"],
                        "description": r.get("description", ""), "technology": r.get("technology", "")})

    for p in model.get("people", []):
        take(p)
    for s in model.get("softwareSystems", []):
        take(s)
        for c in s.get("containers", []):
            take(c)
            for k in c.get("components", []):
                take(k)
    return out


def owned(e):
    return e["kind"] != "person" and not e["external"]


def check_model(elements, rels):
    errors = []
    names = {e["id"]: e["name"] for e in elements}
    for e in elements:
        if e["kind"] == "person":
            continue
        need = OWNED_PROPS if owned(e) else EXTERNAL_PROPS
        for prop in need:
            if not str(e["props"].get(prop, "")).strip():
                errors.append(f"{e['name']}: {prop} is missing or empty")
        if not owned(e):
            link = e["props"].get("fbx.link", "")
            if link and not link.startswith("https://"):
                errors.append(f"{e['name']}: fbx.link is not an https URL")
            continue
        owner = e["props"].get("fbx.owner", "")
        if len(re.findall(r"(?:^|;)\s*A:", owner)) != 1:
            errors.append(f"{e['name']}: fbx.owner must name exactly one A (accountable)")
        if e["props"].get("fbx.repo") and not re.fullmatch(r"[\w.-]+/[\w.-]+", e["props"]["fbx.repo"]):
            errors.append(f"{e['name']}: fbx.repo is not owner/name")
        if e["props"].get("fbx.spec") and not e["props"]["fbx.spec"].startswith("https://"):
            errors.append(f"{e['name']}: fbx.spec is not an https URL")
        if e["props"].get("fbx.paths") is not None and not [p for p in e["props"]["fbx.paths"].split(",") if p.strip()]:
            errors.append(f"{e['name']}: fbx.paths names no path")
    for r in rels:
        what = f"{names.get(r['source'], r['source'])} -> {names.get(r['dest'], r['dest'])}"
        if not r["description"].strip():
            errors.append(f"{what}: the relationship has no description (what flows)")
        if not r["technology"].strip():
            errors.append(f"{what}: the relationship has no technology (how)")
    return errors


class GitHub:
    def __init__(self, token):
        if not token:
            raise Fatal("GH_TOKEN is not set; the landscape reads private repos with it")
        self.token = token

    def get(self, path):
        req = urllib.request.Request("https://api.github.com" + path, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "fbx-landscape"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, None
            raise Fatal(f"GET {path} answered {e.code}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            raise Fatal(f"GET {path} failed: {e}") from e


def under(name, path):
    p = path.rstrip("/")
    return name == p or name.startswith(p + "/")


class Resolver:
    def __init__(self, gh):
        self.gh = gh
        self.repos = {}
        self.paths = {}

    def _paged(self, path):
        items, page = [], 1
        while True:
            status, body = self.gh.get(f"{path}&page={page}")
            if status != 200:
                raise Fatal(f"GET {path}&page={page} answered {status}")
            if not body:
                return items
            items.extend(body)
            page += 1

    def repo(self, name):
        if name in self.repos:
            return self.repos[name]
        status, body = self.gh.get(f"/repos/{name}")
        if status == 404:
            self.repos[name] = None
            return None
        branch = body["default_branch"]
        status, head = self.gh.get(f"/repos/{name}/commits/{urllib.parse.quote(branch, safe='/')}")
        if status != 200:
            raise Fatal(f"GET /repos/{name}/commits/{branch} answered {status}")
        pulls = []
        for pr in self._paged(f"/repos/{name}/pulls?state=open&per_page=100"):
            files = self._paged(f"/repos/{name}/pulls/{pr['number']}/files?per_page=100")
            pulls.append({"number": pr["number"], "ref": pr["head"]["ref"], "files": [(f["filename"], f["status"]) for f in files]})
        info = {"branch": branch, "sha": head["sha"][:7], "pulls": pulls}
        self.repos[name] = info
        return info

    def exists(self, name, ref, path):
        key = (name, ref, path)
        if key not in self.paths:
            status, _ = self.gh.get(f"/repos/{name}/contents/{urllib.parse.quote(path.strip('/'), safe='/')}?ref={urllib.parse.quote(ref, safe='/')}")
            self.paths[key] = status == 200
        return self.paths[key]

    def spec(self, url):
        m = SPEC_URL.match(url)
        if not m:
            return "plan"
        name, rest = m.groups()
        info = self.repo(name)
        if info is None:
            raise Fatal(f"dead spec link: {url} (no repo {name})")
        refs = [info["branch"]] + [p["ref"] for p in info["pulls"]]
        candidates = [rest[len(r) + 1:] for r in sorted(set(refs), key=len, reverse=True) if rest.startswith(r + "/")]
        candidates += [rest.split("/", i)[-1] for i in range(1, rest.count("/") + 1) if rest.split("/", i)[-1] not in candidates]
        for path in candidates:
            if self.exists(name, info["branch"], path):
                return "approved"
        for path in candidates:
            for pr in info["pulls"]:
                if self.exists(name, pr["ref"], path) or any(f == path and st in PROGRESS for f, st in pr["files"]):
                    return "draft"
        raise Fatal(f"dead spec link: {url}")

    def status(self, e):
        props = e["props"]
        name = props["fbx.repo"]
        paths = [p.strip() for p in props["fbx.paths"].split(",") if p.strip()]
        info = self.repo(name)
        if info is None:
            present, prs, commit = [], [], None
        else:
            present = [p for p in paths if self.exists(name, info["branch"], p)]
            prs = [pr["number"] for pr in info["pulls"] if any(st in PROGRESS and under(f, p) for f, st in pr["files"] for p in paths)]
            commit = info["sha"]
        missing = [p for p in paths if p not in present]
        if present and not missing:
            state = "built"
        elif present:
            state = "partly built"
        elif prs:
            state = "in progress"
        else:
            state = "proposed"
        return {"status": state, "present": present, "missing": missing, "prs": prs, "spec": self.spec(props["fbx.spec"]), "commit": commit}


def resolve(elements, gh):
    r = Resolver(gh)
    results = {e["id"]: r.status(e) for e in elements if owned(e)}
    commits = {n: i["sha"] for n, i in sorted(r.repos.items()) if i}
    return results, commits


def status_json(elements, results, meta):
    by_id = {e["id"]: e for e in elements}
    return json.dumps({"made": meta["made"], "commits": meta["commits"],
                       "elements": {by_id[i]["key"]: {"name": by_id[i]["name"], "status": s["status"]} for i, s in results.items()}}, indent=2, sort_keys=True)


def moved(elements, results, previous):
    if not previous:
        return []
    by_id = {e["id"]: e for e in elements}
    before = previous.get("elements", {})
    out = []
    for i, s in results.items():
        key = by_id[i]["key"]
        if key in before and before[key]["status"] != s["status"]:
            out.append((by_id[i]["name"], before[key]["status"], s["status"]))
    return out


def label(text):
    return " ".join(text.split()).replace('"', "#quot;").replace("|", "#124;")


def klass(results, ident):
    return CLASS.get((results.get(ident) or {}).get("status"), "stproposed")


def mermaid(elements, rels, results):
    by_id = {e["id"]: e for e in elements}
    lines = ["flowchart LR"]
    for e in elements:
        if e["kind"] == "person":
            lines.append(f'  e{e["id"]}(["{label(e["name"])}"])')
            lines.append(f'  class e{e["id"]} stperson')
    for s in (e for e in elements if e["kind"] == "system"):
        kids = [c for c in elements if c["parent"] == s["id"]]
        if not kids:
            shape = f'[["{label(s["name"])}"]]' if s["external"] else f'["{label(s["name"])}"]'
            lines.append(f'  e{s["id"]}{shape}')
            lines.append(f'  class e{s["id"]} {"stexternal" if s["external"] else klass(results, s["id"])}')
            continue
        lines.append(f'  subgraph e{s["id"]}["{label(s["name"])}"]')
        for c in kids:
            lines.append(f'    e{c["id"]}["{label(c["name"])}"]')
        lines.append("  end")
        lines.append(f'  class e{s["id"]} {"stexternal" if s["external"] else klass(results, s["id"])}')
        for c in kids:
            lines.append(f'  class e{c["id"]} {klass(results, c["id"])}')
    for r in rels:
        if r["source"] in by_id and r["dest"] in by_id:
            lines.append(f'  e{r["source"]} -->|"{label(r["description"])}"| e{r["dest"]}')
    for name in ("stbuilt", "stpartly", "stprogress", "stproposed", "stexternal", "stperson"):
        lines.append(f"  classDef {name} stroke-width:1.5px")
    return "\n".join(lines)


def esc(text):
    return html.escape(str(text), quote=True)


def gh_link(repo, path=""):
    return f"https://github.com/{repo}" + (f"/tree/HEAD/{path}" if path else "")


PAGE = """<title>FBX Landscape</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root {
  --bg: #f6f7f9; --panel: #ffffff; --fg: #18202b; --muted: #5b6676; --rule: #d9dee6; --accent: #1f5fbf;
  --built: #1d7a46; --built-bg: #e3f3ea; --partly: #9a6a00; --partly-bg: #fbf0d6;
  --progress: #1f5fbf; --progress-bg: #e2ecfb; --proposed: #6b7482; --proposed-bg: #eef0f3;
  --external: #7a5ab8; --external-bg: #efe9fa;
  --sans: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif; --mono: "IBM Plex Mono", ui-monospace, Menlo, monospace;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg: #11161d; --panel: #18202a; --fg: #e6ebf2; --muted: #9aa6b5; --rule: #2a3442; --accent: #7fb0ff;
  --built: #6fd29b; --built-bg: #173326; --partly: #f0c35b; --partly-bg: #3a2f12; --progress: #8db8ff; --progress-bg: #1a2a45;
  --proposed: #a3adba; --proposed-bg: #232b36; --external: #c4a8ff; --external-bg: #2a2140; color-scheme: dark } }
:root[data-theme="dark"] {
  --bg: #11161d; --panel: #18202a; --fg: #e6ebf2; --muted: #9aa6b5; --rule: #2a3442; --accent: #7fb0ff;
  --built: #6fd29b; --built-bg: #173326; --partly: #f0c35b; --partly-bg: #3a2f12; --progress: #8db8ff; --progress-bg: #1a2a45;
  --proposed: #a3adba; --proposed-bg: #232b36; --external: #c4a8ff; --external-bg: #2a2140; color-scheme: dark }
body { background: var(--bg); color: var(--fg); font-family: var(--sans); line-height: 1.5;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); padding-block: 24px 48px; }
main { max-width: 1280px; margin: 0 auto; display: grid; gap: 28px; }
h1 { font-size: 1.6rem; font-weight: 600; margin: 0; text-wrap: balance; }
h2 { font-size: 1.05rem; font-weight: 600; margin: 0 0 10px; text-wrap: balance; }
a { color: var(--accent); }
.meta { color: var(--muted); font-size: .85rem; font-family: var(--mono); }
.strip { display: flex; flex-wrap: wrap; gap: 10px; }
.count { display: flex; align-items: baseline; gap: 8px; padding: 8px 12px; border-radius: 6px; font-variant-numeric: tabular-nums; }
.count b { font-size: 1.3rem; }
.pill { display: inline-block; padding: 1px 8px; border-radius: 999px; font-size: .78rem; font-weight: 500; white-space: nowrap; }
.built { background: var(--built-bg); color: var(--built); }
.partly { background: var(--partly-bg); color: var(--partly); }
.progress { background: var(--progress-bg); color: var(--progress); }
.proposed { background: var(--proposed-bg); color: var(--proposed); }
.external { background: var(--external-bg); color: var(--external); }
.note { color: var(--muted); font-size: .85rem; max-width: 70ch; }
.diagram { overflow-x: auto; background: var(--panel); border: 1px solid var(--rule); border-radius: 8px; padding: 12px; }
.diagram .stbuilt rect, .diagram .stbuilt polygon { fill: var(--built-bg) !important; stroke: var(--built) !important; }
.diagram .stpartly rect, .diagram .stpartly polygon { fill: var(--partly-bg) !important; stroke: var(--partly) !important; }
.diagram .stprogress rect, .diagram .stprogress polygon { fill: var(--progress-bg) !important; stroke: var(--progress) !important; }
.diagram .stproposed rect, .diagram .stproposed polygon { fill: var(--proposed-bg) !important; stroke: var(--proposed) !important; stroke-dasharray: 4 3; }
.diagram .stexternal rect, .diagram .stexternal polygon, .diagram .stexternal path { fill: var(--external-bg) !important; stroke: var(--external) !important; }
.diagram .cluster.stbuilt > rect { fill: transparent !important; stroke: var(--built) !important; }
.diagram .cluster.stpartly > rect { fill: transparent !important; stroke: var(--partly) !important; }
.diagram .cluster.stprogress > rect { fill: transparent !important; stroke: var(--progress) !important; }
.diagram .cluster.stproposed > rect { fill: transparent !important; stroke: var(--proposed) !important; stroke-dasharray: 4 3; }
.diagram .stperson rect, .diagram .stperson path { fill: var(--panel) !important; stroke: var(--muted) !important; }
.moved li { font-family: var(--mono); font-size: .85rem; }
.ledger { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; min-width: 980px; font-size: .86rem; }
th { text-align: left; font-weight: 600; color: var(--muted); font-size: .75rem; letter-spacing: .04em; text-transform: uppercase; padding: 8px; border-bottom: 1px solid var(--rule); }
td { vertical-align: top; padding: 9px 8px; border-bottom: 1px solid var(--rule); }
tr.system td { background: var(--panel); }
tr.system td:first-child { font-weight: 600; }
td.part { padding-left: 22px; }
code, .path { font-family: var(--mono); font-size: .8rem; }
.missing { color: var(--muted); text-decoration: line-through; }
.desc { color: var(--muted); }
</style>
"""


def render(elements, rels, results, meta, previous):
    counts = {s: sum(1 for r in results.values() if r["status"] == s) for s in STATUSES}
    pill = {"built": "built", "partly built": "partly", "in progress": "progress", "proposed": "proposed"}
    by_id = {e["id"]: e for e in elements}
    out = [PAGE, "<main>", "<header>", "<h1>FBX Landscape</h1>",
           f'<p class="meta">made {esc(meta["made"])} from ' + ", ".join(
               f'<a href="https://github.com/{esc(n)}/commit/{esc(s)}">{esc(n.split("/")[-1])}@{esc(s)}</a>' for n, s in sorted(meta["commits"].items())) + "</p>",
           '<p class="note">The end state of specs 1 to 5 and the platform plan. Each part\'s status is measured from GitHub when the page is made: '
           "<b>built</b> means every path it names is on the repo's main branch, which is evidence its code exists, not proof it is finished; "
           "<b>in progress</b> means an open pull request adds or changes files there; <b>proposed</b> means neither, often because the repo does not exist yet.</p>",
           "</header>", '<section class="strip" aria-label="Parts by status">']
    for s in STATUSES:
        out.append(f'<div class="count {pill[s]}"><b>{counts[s]}</b> {esc(s)}</div>')
    out.append(f'<div class="count external"><b>{sum(1 for e in elements if e["external"])}</b> outside systems reused</div>')
    out.append("</section>")
    changes = moved(elements, results, previous)
    if previous is not None:
        out.append('<section class="moved"><h2>Since the last run</h2>')
        if changes:
            out.append("<ul>" + "".join(f"<li>{esc(n)}: {esc(a)} → {esc(b)}</li>" for n, a, b in changes) + "</ul>")
        else:
            out.append(f'<p class="note">No part changed status since {esc(previous.get("made", "the last run"))}.</p>')
        out.append("</section>")
    out.append('<section><h2>How the parts connect</h2><div class="diagram"><pre class="mermaid">')
    out.append(mermaid(elements, rels, results).replace("&", "&amp;").replace("<", "&lt;"))
    out.append("</pre></div></section>")
    out.append('<section><h2>Every part</h2><div class="ledger"><table><thead><tr>'
               "<th>Part</th><th>Status</th><th>Lives in</th><th>Spec</th><th>Owner</th><th>Reuses</th><th>We build</th><th>Talks to</th></tr></thead><tbody>")
    flows = {}
    for r in rels:
        if r["dest"] in by_id:
            flows.setdefault(r["source"], []).append(f'{by_id[r["dest"]]["name"]}: {r["description"]} ({r["technology"]})')
    order = [e for e in elements if e["kind"] == "person"] + [e for e in elements if e["kind"] == "system" and not e["external"]] + [e for e in elements if e["external"]]
    for e in order:
        rows = [e] + ([c for c in elements if c["parent"] == e["id"]] if e["kind"] == "system" else [])
        for x in rows:
            cls = "system" if x is e else ""
            first = f'<td class="{"" if x is e else "part"}"><div>{esc(x["name"])}</div><div class="desc">{esc(x["description"])}</div></td>'
            if x["kind"] == "person":
                cells = '<td><span class="pill proposed">person</span></td><td></td><td></td><td></td><td></td><td></td>'
            elif x["external"]:
                cells = (f'<td><span class="pill external">reused</span></td><td><a href="{esc(x["props"].get("fbx.link", ""))}">{esc(x["props"].get("fbx.link", ""))}</a></td>'
                         f'<td></td><td></td><td>{esc(x["props"].get("fbx.reuse", ""))}</td><td></td>')
            elif x["id"] not in results:
                cells = '<td><span class="pill proposed">unknown</span></td><td></td><td></td><td></td><td></td><td></td>'
            else:
                s = results[x["id"]]
                repo = x["props"]["fbx.repo"]
                paths = " ".join(f'<span class="path{"" if p in s["present"] else " missing"}">{esc(p)}</span>' for p in s["present"] + s["missing"])
                prs = "".join(f' <a href="https://github.com/{esc(repo)}/pull/{n}">#{n}</a>' for n in s["prs"])
                cells = (f'<td><span class="pill {pill[s["status"]]}">{esc(s["status"])}</span>{prs}</td>'
                         f'<td><a href="{esc(gh_link(repo))}">{esc(repo)}</a><div>{paths}</div></td>'
                         f'<td><a href="{esc(x["props"]["fbx.spec"])}">{esc(s["spec"])}</a></td>'
                         f'<td>{esc(x["props"]["fbx.owner"])}</td><td>{esc(x["props"]["fbx.reuse"])}</td><td>{esc(x["props"]["fbx.build"])}</td>')
            talks = "<br>".join(esc(f) for f in flows.get(x["id"], []))
            out.append(f'<tr id="row-{esc(x["key"])}" class="{cls}">{first}{cells}<td>{talks}</td></tr>')
    out.append("</tbody></table></div></section></main>")
    return "\n".join(out)


def load_previous(path):
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        raise Fatal(f"{path} does not exist")
    return json.loads(p.read_text())


def main(argv=None):
    ap = argparse.ArgumentParser(description="The FBX landscape: the end-state model with each part's status measured from GitHub")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    st = sub.add_parser("status")
    st.add_argument("--json", action="store_true")
    rd = sub.add_parser("render")
    rd.add_argument("--out", required=True)
    rd.add_argument("--status-out")
    rd.add_argument("--previous")
    args = ap.parse_args(argv)
    try:
        ws = export()
        elements, rels = flatten(ws), relations(ws)
        errors = check_model(elements, rels)
        if errors:
            for e in errors:
                print(f"FAIL {e}")
            return 1
        if args.cmd == "check":
            print(f"PASS the landscape model: {len(elements)} elements, {len(rels)} relationships, every owned part with its properties")
            return 0
        results, commits = resolve(elements, GitHub(os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")))
        meta = {"made": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "commits": commits}
        names = {e["id"]: e["name"] for e in elements}
        if args.cmd == "status":
            if args.json:
                print(status_json(elements, results, meta))
            else:
                for i, s in results.items():
                    print(f'{s["status"]:<13} {s["spec"]:<9} {names[i]}')
            return 0
        previous = load_previous(args.previous)
        Path(args.out).write_text(render(elements, rels, results, meta, previous))
        Path(args.status_out or Path(args.out).with_name("status.json")).write_text(status_json(elements, results, meta))
        print(f"wrote {args.out}")
        for n, a, b in moved(elements, results, previous):
            print(f"moved {n}: {a} -> {b}")
        return 0
    except Fatal as e:
        print(f"FAIL {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
