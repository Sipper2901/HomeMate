#!/bin/bash
set -eu
base=$(pwd)
python build.py
python tests/package.py
testdir=$(mktemp -d)
cd "$testdir"
touch .homemate-test
if [[ "${VIA_OPTIONS:-}" == 1 ]]; then touch via-options; fi
mkdir custom_components
unzip -q "${PREVIOUS_ZIP:-$base/dist/homemate.zip}" -d custom_components/homemate
for phase in install start restart; do
  if [[ "$phase" == restart && -n "${PREVIOUS_ZIP:-}" ]]; then
    mv custom_components/homemate previous
    unzip -q "$base/dist/homemate.zip" -d custom_components/homemate
    timeout 100 python "$base/tests/smoke.py" upgrade
    if [[ -f check-restore ]]; then
      timeout 100 python "$base/tests/smoke.py" restore
      timeout 100 python "$base/tests/smoke.py" reapply
    fi
  fi
  timeout 100 python "$base/tests/smoke.py" "$phase"
done
