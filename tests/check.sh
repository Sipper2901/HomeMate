#!/bin/bash
set -eu
base=$(pwd)
python build.py
testdir=$(mktemp -d)
cd "$testdir"
touch .homemate-test
mkdir custom_components
unzip -q "$base/dist/homemate.zip" -d custom_components/homemate
for phase in install start restart; do
  timeout 100 python "$base/tests/smoke.py" "$phase"
done
