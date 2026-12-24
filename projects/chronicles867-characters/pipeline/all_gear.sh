#!/bin/bash
. "$(dirname "$0")/env.sh"; cd "$(dirname "$0")/.."
g(){ "$BL" -b --factory-startup -P pipeline/gear.py -- "$@" 2>&1 | grep -E "Error|Traceback|line |^(hat|jewel)_"; }
H1="circlet fillet diadem crown stemma cap skullcap captall pointed furhat mukuta khmer earhoop eardrop earmoon nosering"
J="beads beads3 pearls torc cross hammer amulet maniakis plates broochdisc broochring armring armlet"
g m $H1 $J helm & g m turban turbanbig headwrap & g m helmmail helmsteppe helmspec hood futou kanmuri & g f $H1 $J broochoval temple pins headwrap & g f veil veilband hood headscarf helm turban & wait
