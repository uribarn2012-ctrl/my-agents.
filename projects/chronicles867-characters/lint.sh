#!/bin/bash
# parse every script of the add-on and the tools
. "$(dirname "$0")/pipeline/env.sh"; cd "$(dirname "$0")/godot"; for f in $(ls addons/figures867/*.gd addons/figures867/ui/*.gd addons/figures867/editor/*.gd tools/*.gd 2>/dev/null); do "$GD" --headless --check-only -s "$f" 2>&1 | grep -E "SCRIPT ERROR|Parse Error|res://$f" | head -4 & done; wait
