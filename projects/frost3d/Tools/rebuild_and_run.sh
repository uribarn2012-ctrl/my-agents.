#!/bin/bash
# usage: rebuild_and_run.sh <steps or none> <meshes or -> <shots> <logname>
cd /c/Frost3D
UE="/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64"
if [ "$1" != "none" ]; then
  [ "$2" != "-" ] && export FROST_MESHES="$2"
  FROST_STEPS="$1" "$UE/UnrealEditor-Cmd.exe" "C:/Frost3D/Frost3D.uproject" -run=pythonscript -script="C:/Frost3D/Tools/ue_build.py" -unattended -nop4 -nosplash -nullrhi > Saved/ue_build.log 2>&1
  grep -E "FROSTPY (STEP FAILED|MESH|connect|property|no material|level saved|ALL DONE)|LogPython: Error" Saved/ue_build.log | cut -c60-240 | sort -u
fi
rm -f Saved/Shots/*.png
"$UE/UnrealEditor.exe" "C:/Frost3D/Frost3D.uproject" -game -windowed -ResX=1600 -ResY=900 -frostauto -frostshots=$3 -log -abslog="C:/Frost3D/Saved/$4.log" -nosplash -unattended
grep -E "FROST (crash|finish|auto|jump|land)|Failed to compile|: error:" Saved/$4.log | sed 's/.*Display: //' | cut -c1-240
grep "FROST t=" Saved/$4.log | sed 's/.*FROST //' | awk 'NR%4==1' | cut -c1-112 | head -60
