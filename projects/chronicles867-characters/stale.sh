#!/bin/bash
# names of raw models newer than their built godot mesh
cd "$(dirname "$0")"; for j in raw/*.json; do n=$(basename $j .json); case $n in rig*|lm*) continue;; esac; [ $j -nt godot/addons/figures867/mesh/$n.res ] && echo $n; done
