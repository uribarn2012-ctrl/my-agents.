#!/bin/bash
# builds the Windows app into build/  (needs the Godot 4.5.1 release template as .bin/release.exe)
. "$(dirname "$0")/pipeline/env.sh"; cd "$(dirname "$0")"; mkdir -p build; P=godot/export_presets.cfg
sed -i "s#^custom_template/release=.*#custom_template/release=\"$(pwd -W)/.bin/release.exe\"#" $P
"$GD" --headless --path godot --export-release Windows "$(pwd -W)/build/עורך הדמויות 867.exe" 2>&1 | grep -iE "error|fail" | grep -v BUG
sed -i 's#^custom_template/release=.*#custom_template/release=""#' $P
