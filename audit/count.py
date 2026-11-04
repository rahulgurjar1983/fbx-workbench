import collections
import glob
import gzip
import json
import re
import sys

src_root, diag = sys.argv[1], sys.argv[2]

seen = set()
lints = collections.Counter()
lints_outside_test_files = collections.Counter()
for line in gzip.open(diag, "rt"):
    try:
        m = json.loads(line)
    except json.JSONDecodeError:
        continue
    if m.get("reason") != "compiler-message":
        continue
    msg = m["message"]
    if not msg.get("code"):
        continue
    spans = [s for s in msg["spans"] if s.get("is_primary")]
    if not spans:
        continue
    s = spans[0]
    key = (msg["code"]["code"], s["file_name"], s["line_start"], s["column_start"])
    if key in seen:
        continue
    seen.add(key)
    code = msg["code"]["code"].replace("clippy::", "")
    lints[code] += 1
    if "/tests/" not in s["file_name"]:
        lints_outside_test_files[code] += 1

print(f"unique (lint, file, line, column) findings: {sum(lints.values())}")
print(f"  outside tests/ directories (inline #[cfg(test)] modules still included): {sum(lints_outside_test_files.values())}")
for c in ("cast_possible_wrap", "cast_possible_truncation", "cast_sign_loss", "map_err_ignore", "missing_panics_doc", "missing_errors_doc", "too_long_first_doc_paragraph"):
    print(f"  {c}: {lints[c]}")


def non_test(text):
    i = text.find("#[cfg(test)]")
    return text if i < 0 else text[:i]


k = collections.Counter()
for f in glob.glob(f"{src_root}/crates/*/src/**/*.rs", recursive=True):
    t = non_test(open(f).read())
    k["files"] += 1
    k["lines"] += t.count("\n")
    k["module_docs"] += t.lstrip().startswith("//!")
    k["unwrap"] += len(re.findall(r"\.unwrap\(\)", t))
    k["expect"] += len(re.findall(r"\.expect\(", t))
    k["print"] += len(re.findall(r"\b(e?println|dbg)!\(", t))
    k["tracing"] += len(re.findall(r"\b(tracing::|info!|warn!|error!|debug!)", t))
    k["string_error"] += len(re.findall(r"Result<[^;{]*,\s*String>", t))
    k["error_enum"] += len(re.findall(r"pub enum \w*Error\b", t))
    k["error_struct"] += len(re.findall(r"pub struct \w*Error\b", t))
    k["pub_fn"] += len(re.findall(r"^\s*pub (async )?fn", t, re.M))
    k["pub_fn_documented"] += len(re.findall(r"///[^\n]*\n(\s*#\[[^\n]*\n)*\s*pub (async )?fn", t))
print("non-test source (crates/*/src, text before the first #[cfg(test)]):")
for key, val in k.items():
    print(f"  {key}: {val}")
