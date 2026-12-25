#!/bin/bash
# Runs the test suites side by side, without a window. Exits with 1 if any check failed.
#   GODOT=/path/to/godot tests/run.sh [suite ...]
# A suite can take arguments: tests/run.sh products "night hard 7"
cd "$(dirname "$0")/.." || exit 1
godot="${GODOT:-godot}"
suites=("$@")
[ $# -eq 0 ] && for scene in tests/*.tscn; do suites+=("$(basename "$scene" .tscn)"); done
logs=$(mktemp -d)

# A suite that doesn't compile never quits by itself.
run_suite() {
	local log="$logs/$1.log"
	local words=($1)
	timeout "${LIMIT:-240}" "$godot" --headless --path . "res://tests/${words[0]}.tscn" -- "${words[@]:1}" > "$log" 2>&1 &
	local game=$!
	while kill -0 $game 2> /dev/null; do
		sleep 1
		grep -qE 'Parse Error|Compile Error' "$log" && kill $game 2> /dev/null
	done
	wait $game
	echo "exit $?" >> "$log"
}

"$godot" --headless --path . --import > "$logs/import.txt" 2>&1
for suite in "${suites[@]}"; do
	run_suite "$suite" &
	while [ "$(jobs -rp | wc -l)" -ge "${JOBS:-5}" ]; do wait -n; done
done
wait
failed=0
for suite in "${suites[@]}"; do
	grep -vE '^$|Failed to compile depended|\.gd:0\)$|backtrace|^ +\[([2-9]|[1-9][0-9])\]|^Godot Engine|^exit 0|ObjectDB instances|Unreferenced static|string_name\.cpp|Thread object|wait_to_finish|~Thread|RID allocations|PagedAllocator|resources still in use|core/(io/resource|object/object)\.cpp' "$logs/$suite.log" | cut -c1-220 | uniq -c | head -"${LINES_EACH:-40}" | sed 's/^ *1 //'
	grep -q '^exit 0' "$logs/$suite.log" && ! grep -q 'SCRIPT ERROR' "$logs/$suite.log" || failed=1
done
rm -r "$logs"
exit $failed
