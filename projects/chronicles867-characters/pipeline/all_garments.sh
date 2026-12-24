#!/bin/bash
# all clothing for both sexes, 5 blender processes at a time
. "$(dirname "$0")/env.sh"; cd "$(dirname "$0")/.."
g(){ "$BL" -b --factory-startup -P pipeline/garments.py -- "$@" 2>&1 | grep -E "Error|Traceback|line |^[a-z]+ [mf] "; }
g m tunic robe belt sash highsash warbelt shoes boots & g m mail caftan vest trousers & g m cloak mantle lamellar & g f gown robe belt sash highsash shoes & g f tunic cloak caftan & wait
g m cape stole jerkin wrap longwrap & g f highgown chestwrap mantle & g f cape stole vest trousers boots & g f longwrap mail jerkin lamellar warbelt & wait
