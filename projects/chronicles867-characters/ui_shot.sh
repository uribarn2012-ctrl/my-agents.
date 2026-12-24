#!/bin/bash
# ui_shot.sh out.png tab culture seed [scroll]
. "$(dirname "$0")/pipeline/env.sh"; cd "$(dirname "$0")"; o="$(pwd -W)/$1"; shift
timeout 50 "$GD" --path godot --resolution 1600x900 --position 40,2200 -- shot "$o" "$@" 2>&1 | grep -E "ERROR|WARN|at:" | grep -vE "BUG: Unref|string_name.cpp|render_forward" | head -12
