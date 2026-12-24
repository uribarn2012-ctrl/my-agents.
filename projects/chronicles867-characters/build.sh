#!/bin/bash
# build.sh name... : raw -> godot meshes, split over 4 processes
. "$(dirname "$0")/pipeline/env.sh"; cd "$(dirname "$0")/godot"; a=("$@"); n=${#a[@]}
for k in 0 1 2 3; do l=(); for ((i=k;i<n;i+=4)); do l+=("${a[i]}"); done; [ ${#l[@]} -gt 0 ] && "$GD" --headless -s tools/build_meshes.gd -- "${l[@]}" 2>&1 | grep -iE "error|at:" & done; wait
