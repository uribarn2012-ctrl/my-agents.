# FROST 3D

A third-person downhill ski game in Unreal Engine 5.8 (C++). One ~330 m run with S-turns, a hairpin with a rock island,
a kicker that shortcuts the hairpin, safety nets, gates, and a finish arch. Golden-morning light, Lumen, Nanite,
Virtual Shadow Maps, volumetric clouds, procedural snow materials.

## How to play

* **A / D** (or arrows) steer, **W** tuck (faster, harder to turn), **S** brake (skid), **Space** small pop, **R** restart (also Enter / Space on the finish screen), **Esc** quit.
* Gamepad: left stick steer, right trigger tuck, left trigger brake, A pop.
* Touch (ready for a phone build): left 40% of the screen steers left, right 40% steers right, the middle brakes.
* Crash rules: hard landing (> ~11.5 m/s into the slope), landing sideways (> ~57 deg off the travel direction, after more than 0.35 s in the air),
  hitting a tree/rock above ~6.5 m/s, a safety net above ~9.5 m/s, or leaving the course far into the forest.

## Project layout

| Path | What it is |
|---|---|
| `Source/Frost/FrostSkier.*` | The pawn: ski physics, crash/finish state machine, camera, spray, tracks, audio, autopilot |
| `Source/Frost/FrostPoser.*` | Procedural skier pose on the UE5 Mannequin (two-bone IK legs/arms, spine/neck FK, finger curl) |
| `Source/Frost/FrostAnimInstance.*` | Native anim instance whose proxy outputs the procedural pose (so the ragdoll starts from it) |
| `Source/Frost/FrostWorld.*` | Places terrain tiles, forest, rocks, gates, nets and arches from `FrostTrackData.h` |
| `Source/Frost/FrostEnvironment.*` | Sun, sky atmosphere, sky light, height fog, clouds, post process (tweak in Details panel) |
| `Source/Frost/FrostTrack.*` | Centerline queries (distance along the course, lateral offset, heading, width, curvature) |
| `Source/Frost/FrostTrackData.h` | **Generated** by `Tools/gen_world.py`: centerline, kicker, trees, rocks, gates, nets, obstacles |
| `Source/Frost/FrostSpray.*` | CPU snow-spray particles rendered as camera-facing instanced quads |
| `Source/Frost/FrostTrails.*` | Carved ski-track ribbons (kept across runs) |
| `Source/Frost/FrostHUD.*` | Minimal UI: clock, progress, best time, speed, messages |
| `Tools/gen_world.py` | Terrain + course generator (glb tiles, header, `plan.png` overview) |
| `Tools/gen_props.py` | Spruces, rocks, skis, boots, helmet, goggles, poles, gates, nets, arch, spray quad |
| `Tools/gen_textures.py` | Tileable snow / sastrugi / rock / needles / bark / fabric maps, banners, ski graphic |
| `Tools/gen_audio.py` | Wind, carve, landing, crash, finish sounds |
| `Tools/ue_build.py` | Headless Unreal step: imports everything, builds all materials (HLSL Custom nodes), creates `L_Frost` |
| `Generated/` | Output of the Python generators (inputs for `ue_build.py`) |
| `Reference/FROST-prototype/` | The original prototype, untouched |

## Rebuild pipeline

```
python -I Tools/gen_world.py          # terrain, course, FrostTrackData.h
python -I Tools/gen_props.py all      # meshes
python -I Tools/gen_textures.py       # textures
python -I Tools/gen_audio.py          # sounds
Build.bat Frost3DEditor Win64 Development -Project=C:/Frost3D/Frost3D.uproject
UnrealEditor-Cmd.exe C:/Frost3D/Frost3D.uproject -run=pythonscript -script=C:/Frost3D/Tools/ue_build.py -unattended -nullrhi
```
`FROST_STEPS=mat,assign` (environment variable) re-runs only some steps of `ue_build.py`.

## Testing without a player

`UnrealEditor.exe Frost3D.uproject -game -frostauto` runs an autopilot down the course (it lines up with the kicker),
writes screenshots to `Saved/Shots/` (`-frostshots=1,3,5` to choose the times) and logs `FROST t=... s=... v=...`
telemetry, then quits.

`-frostkeys` presses the real keys (W, D, A, Space, S, R, Esc) through the player controller and logs the result, so the
keyboard path is tested without the autopilot. `Tools/rebuild_and_run.sh` chains the import and an autopilot run.

## Packaging

```
RunUAT.bat BuildCookRun -project=C:/Frost3D/Frost3D.uproject -noP4 -platform=Win64 -clientconfig=Shipping -cook -build -stage -pak -iostore -archive -archivedirectory=C:/Frost3D/Build
```

## Known gaps / next steps

* Gamepad and touch input are written but have not been tested on real devices. No phone build exists.
* Sounds are synthesized in Python; nobody has judged them by ear yet.
* Handling was tuned with an autopilot. A human play-test should decide the final steering values.
* Snow spray is a CPU particle system (not Niagara). No Fab assets are used.
* If tree sizes change in `gen_props.py`, update `GTreeH` in `FrostSkier.cpp` (camera avoidance).

## Physics in one paragraph

Fixed 240 Hz step. Gravity is applied in 3D (x1.3 on the snow, x1.0 in the air so jump arcs match the landing
profile the generator designed). Contact is a downward trace on the terrain's complex collision; leaving the ground
happens naturally on crests and the kicker. On the snow the tangential velocity is turned together with the skis
("carving", factor 0.97, lower when braking), sideways slip is removed by edge grip (that energy is lost = skid,
spray, sound), and along the skis there is snow friction, v^2 air drag (less in a tuck), braking and deep-snow drag
off the piste. Turn rate falls with speed (2.3 rad/s slow, 1.05 rad/s at 28 m/s). Body inclination comes from the
real lateral acceleration (atan(v*w/g)).
