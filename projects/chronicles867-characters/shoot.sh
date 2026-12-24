#!/bin/bash
# shoot.sh job.json out.png  (paths relative to project)
. "$(dirname "$0")/pipeline/env.sh"; cd "$(dirname "$0")"; R="$(pwd -W)"
timeout 110 "$GD" --path godot tools/shot.tscn -- "$R/$2" "$R/$1" 2>&1 | grep -iE "error|at:|warn" | grep -vE "render_forward|BUG: Unref|string_name.cpp" | head -${3:-12}
