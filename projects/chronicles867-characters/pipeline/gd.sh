#!/bin/bash
# Godot on the invisible desktop
exec python "$(cd "$(dirname "$0")"; pwd -W)/hidden.py" "$GODOT" "$@"
