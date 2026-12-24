#!/bin/bash
# hair_all.sh m|f : rebuild every hair style of one sex, five at a time
. "$(dirname "$0")/pipeline/env.sh"; cd "$(dirname "$0")"
g(){ timeout 110 "$BL" -b --factory-startup -P pipeline/groom.py -- "$@" 2>&1 | grep -E "Error|Traceback|line "|head -5; }
if [ $1 = m ]; then g m crop bowl swept tousled & g m curls coils halo shoulder & g m wavylong straightlong backlong & g m sidebraids steppebraids tail topknot & g m tonsure lock balding rows &
else g f curls coils halo & g f shoulder wavylong straightlong & g f backlong frontbraids steppebraids & g f tail highbun lowbun & g f sidebun crownbraid rows & fi; wait
