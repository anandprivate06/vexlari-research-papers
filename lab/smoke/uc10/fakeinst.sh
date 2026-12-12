#!/usr/bin/env bash
# fakeinst.sh <venv> <variant-dir>: emulate pip install (no setuptools offline)
v=$1; d=$2; sp=$(ls -d $v/lib/python3*/site-packages)
pkg=$(basename $d); ep=$(grep -A1 'entry-points' $d/pyproject.toml | tail -1 | sed 's/ *=.*//'); tgt=$(grep -A1 'entry-points' $d/pyproject.toml | tail -n+2 | sed -n 's/.*= "\(.*\)"/\1/p' | head -1)
cp -r $d/$pkg $sp/$pkg; di=$sp/${pkg}_domain-0.0.1.dist-info; mkdir -p $di
printf 'Metadata-Version: 2.1\nName: %s-domain\nVersion: 0.0.1\n' "${pkg//_/-}" > $di/METADATA
printf '[provingground.domains]\n%s = %s\n' "$ep" "$tgt" > $di/entry_points.txt
echo "installed $pkg ($ep = $tgt) into $v"
