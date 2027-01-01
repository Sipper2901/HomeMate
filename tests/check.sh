#!/bin/bash
set -eu
base=$(pwd)
python build.py
testdir=$(mktemp -d)
cd "$testdir"
touch .homemate-test
mkdir custom_components
unzip -q "${PREVIOUS_ZIP:-$base/dist/homemate.zip}" -d custom_components/homemate
for phase in install start restart; do
  if [[ "$phase" == restart && -n "${PREVIOUS_ZIP:-}" ]]; then
    mv custom_components/homemate previous
    unzip -q "$base/dist/homemate.zip" -d custom_components/homemate
    timeout 100 python "$base/tests/smoke.py" upgrade
  fi
  timeout 100 python "$base/tests/smoke.py" "$phase"
done
