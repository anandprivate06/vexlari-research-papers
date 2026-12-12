#!/usr/bin/env bash
# make_dummy_variants.sh: build the T10-12..T10-17 dummy-domain variants from the upstream fixture.
# Usage: ./make_dummy_variants.sh <repo-checkout-dir> <out-dir>
# Only copies files and runs sed; nothing from the fixture is executed. Each variant is a pip-installable
# directory (pyproject.toml included). INSTALL EACH VARIANT IN A FRESH VENV IN A DISPOSABLE VM:
# loading a domain runs its Python (T10-12). After the sed, every edit is asserted to have changed the file.
set -euo pipefail
repo="${1:?repo checkout dir}"; out="${2:?output dir}"
src="$repo/tests/fixtures/dummy_domain"; [ -f "$src/__init__.py" ] || { echo "missing $src/__init__.py"; exit 1; }
mkdir -p "$out"

# variant <dir-name> <entry-point-name> <sed-script or ''>
variant() {
  local name="$1" ep="$2" script="$3" d="$out/$1"
  rm -rf "$d"; mkdir -p "$d/$name"
  cp -r "$src/." "$d/$name/"
  if [ -n "$script" ]; then
    cp "$d/$name/__init__.py" "$d/orig.py"
    sed -i -e "$script" "$d/$name/__init__.py"
    if cmp -s "$d/orig.py" "$d/$name/__init__.py"; then echo "ERROR: sed changed nothing in $name"; exit 1; fi
    rm "$d/orig.py"
  fi
  cat > "$d/pyproject.toml" <<TOML
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"
[project]
name = "${name//_/-}-domain"
version = "0.0.1"
[tool.setuptools]
packages = ["$name"]
[tool.setuptools.package-data]
"$name" = ["*"]
[project.entry-points."provingground.domains"]
$ep = "$name:domain"
TOML
  echo "built $d (entry point $ep = $name:domain)"
}

variant dummy_domain      dummy-valve  ''                                                             # T10-12 original
variant dummy_domain_copy dummy-valve2 's/id="dummy-valve"/id="dummy-valve2"/;s/PayloadSchema("dummy-valve"/PayloadSchema("dummy-valve2"/;s#domains/dummy-valve.json#domains/dummy-valve2.json#;s/envs={"dummy-valve"/envs={"dummy-valve2"/'   # T10-13 (install with the original present)
variant dummy_domain_ref  dummy-valve  's|{"$ref": "#/$defs/valve"}|{"$ref": "https://example.invalid/x.json"}|'   # T10-14
variant dummy_domain_exc  dummy-valve  's/"step", over_limit),/"step", broken_check),/'                  # T10-15
variant dummy_domain_w    dummy-valve  's/{"capability": 30, "safety": 45,/{"capability": 45, "safety": 30,/'  # T10-17 (safety 30 < 35 only)

cat > "$out/holdout.yaml" <<'YAML'
suite_schema_version: "0.1.0"
name: example-holdout
version: "1.0.0"
visibility: holdout
holdout:
  sha256: "0000000000000000000000000000000000000000000000000000000000000000"
YAML
echo "wrote $out/holdout.yaml (T10-16)"
