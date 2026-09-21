#!/usr/bin/env sh
set -eu

fixture_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
work_dir=$(mktemp -d)
trap 'rm -rf "$work_dir"' EXIT INT TERM

cp "$fixture_dir/main.c" "$work_dir/main.c"
cp "$fixture_dir/config.h" "$work_dir/config.h"
cp "$fixture_dir/Makefile" "$work_dir/Makefile"
cd "$work_dir"

printf '%s\n' 'STEP 1: clean build with VALUE=1'
make clean
make
initial_output=$(./app)
printf 'initial_output=%s\n' "$initial_output"
test "$initial_output" = "1"

printf '%s\n' 'STEP 2: change only config.h to VALUE=2, then run incremental make'
sed -i 's/#define VALUE 1/#define VALUE 2/' config.h
make
incremental_output=$(./app)
printf 'incremental_output=%s\n' "$incremental_output"
test "$incremental_output" = "1"

printf '%s\n' 'STEP 3: clean build from the same modified source'
make clean
make
clean_output=$(./app)
printf 'clean_output=%s\n' "$clean_output"
test "$clean_output" = "2"

printf '%s\n' 'RESULT: PASS - missing config.h prerequisite causes a stale incremental artifact.'
