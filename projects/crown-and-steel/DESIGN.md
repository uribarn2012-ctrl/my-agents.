# Crown and Steel (כתר ופלדה): next version design

**Version:** 3.0 draft 1
**Scope:** design only. Nothing in `index.html` has been changed.
**Reader:** a builder who has never seen the conversation that produced this.

| Changelog | |
|---|---|
| 3.0 draft 1 | First full design: inventory, battle specification, option catalogue, build order |

## How to read this document

- **All numbers are starting hypotheses.** Treat every cost, duration, multiplier and budget here as `[PLACEHOLDER]` until playtested. They are tagged once here rather than on all of them. Rationale is given where the number is not self-evident.
- **Line numbers** refer to the `index.html` of commit `18d3a19` and will drift. Search by function name.
- **Do not open `index.html` whole.** Lines 1237-1241, 1244, 1246 and 1247 are embedded data, up to 1.3 MB per line. Use Grep and Read with offset and limit.
- **Hebrew text.** The game is Hebrew and RTL. This document names options in English; the builder writes the Hebrew in the register the game already uses (short, plain, in-world).
- **Originality rule.** Everything is original. Use genre conventions only. Do not use names, characters, art, text or branded mechanic names from Crusader Kings, Mount & Blade or any other game. The vocabulary here (Calling, House Deeds, Bad Name, Terms of Fealty, Royal Reach, Devotion, Customs) is deliberately our own; keep it.

## Design pillars

Every item below is measured against these. If an item serves none of them, it does not ship.

1. **I was there.** The player's own sword, on a real field, can change the course of a battle, and the body pays for it afterwards.
2. **Choices echo.** A decision taken today shows up years later as a scar, a grudge, a debt or an heir who remembers.
3. **One thumb, full depth.** Everything is playable on a phone in short sessions. Depth is revealed; it is never crammed onto the screen.
4. **Terrain and time matter.** Where and when you fight, and how you got there, is half the battle.
5. **A family, not a spreadsheet.** You play a house across generations. People have names, and you care when they die.

**Fun hypothesis to prove first:** a phone player, on a hill in the rain, watching a real line hold and then break, while personally blocking and striking at the point where it is breaking, feels something the current game cannot give. If Battle Milestones BM1-BM4 do not deliver that, stop and fix them before adding breadth.

---

# 1. WHAT EXISTS

An honest inventory from reading the code.

## World and data

| System | What it offers today | What is thin or wrong |
|---|---|---|
| Map | 493 provinces with real geography, 3D Three.js r128 map with 2D fallback, adjacency and sea links | Provinces carry only id, name, coordinates, 1066 owner and development. **No terrain, culture or religion per province.** |
| Scenarios | 866 and 1066, 8 featured realms each, about 109 and 125 named realms plus tribes per province | Scripted history is three events in total |
| Clock | Day and month ticks, 5 speeds, auto-pause on queue | Works well; no seasons |
| Save | One JSON object `G` in `localStorage`, key `crown-steel-save-v2`, field `v:2` | **No migration step**, one slot, and quota failure is swallowed silently |

## Systems

| System | What it offers today | What is thin or wrong |
|---|---|---|
| Ruler | 4 stats, 24 traits, age, personal Focus (+2 and a rare trait) | Character is almost only stat numbers. Health is an age curve. `wounded` is one generic trait. |
| Family | Spouse, children with name, age and sex, oldest-son heir, marriages with claims | **Children have no stats or traits**; they are rolled at random on succession (`rulerDies`). No education, no tree, no succession choice. Regency is a line of text. |
| Court | 11 roles with name, skill, opinion, traits, secrets | **Player's council is nearly decorative.** Only the spy chief (defence) and scheme planner or agent roles matter. Steward, chancellor, marshal and chaplain do not change income, claims, levies or stability. Cannot appoint or dismiss. |
| Diplomacy | Gift, marriage, alliance, non-aggression, vassal demand, tribute, annex, release, demand gold | Solid base. No trade, no coalitions against the aggressor, no terms. Allies join automatically. Opinion is one number. |
| Economy | Income by development, market, 3 tax levels, upkeep | Only 3 building types plus develop, all instant. No trade goods, seasons, debt or unrest per province. AI realms have no economy. |
| Religion and culture | 11 faiths, holy wars, faith-flavoured events | Conversion is pagan-only. Culture only drives names and troop mix. Provinces have no faith. No religious heads, no holy sites. |
| Laws and government | None, beyond the tax switch and forming a kingdom or empire | Effectively absent |
| Army | Levy pool plus 3 professional types, one mercenary contract, raise and disband | One army. No veterans, no supply, no attrition, no quality, no naval cost. Raising is instant. |
| War | 6 war kinds, score, occupation, siege progress, assault, 5 peace options | Sieges are only "wait or assault". Peace gives either one province set or gold, with no terms. |
| Schemes | Well-built murder scheme (4 methods, inside agents, secrets, blackmail, exposure) and sway | **Best-designed system in the game, but only two scheme kinds.** |
| Events | 12 weighted random events plus viking raid | Few, single-step, no memory or chains. **Bug: see below.** |
| Personal adventure | Tournament and duel as a modal into a duel battle; pilgrimage is a button | No travel, no road, no retinue |
| Settings | 2D/3D toggle only | No difficulty, sound, or battle options |

## Battle today (`startBattle` to `finishBattle`, about 360 lines)

**Good, keep the intent:** deployment phase, per-group orders (follow, hold, advance, charge, target), five formations, flank and rear multipliers, morale per figure, the commander fights in the field, siege with ladders, ram, gate and wall zones, a clean result object.

**Thin or wrong:**

- Top-down 2D circles on a canvas. Field is flat; trees and road are painted decoration with no effect.
- About 110 figures per side (`B.per`). Separation is O(n²) with no spatial grid. Every figure re-scans all enemies for targets.
- Only 5 unit kinds; one group per kind per side. All infantry and levies act as spears against cavalry.
- Archers: straight interpolated line with a fake arc, no ammo, **cannot hit friends** (`v.s===a.s` skipped).
- Commander: one attack button, 0.75 s cooldown, no blocking or direction.
- Morale is per-figure with a small nearby-death penalty. Fatigue is a light multiplier. A broken line does not spread.
- No weather, time of day, terrain, sound (zero uses of `AudioContext`) or wounds beyond a generic trait.
- Simulation, rendering and global state are interwoven: `dmgTo` calls `bMsg`, `killU` paints the gore canvas directly, and sim functions read `G`, `R()` and `hasT()`.

## Defects the new work must not build on

| # | Defect | Where | Fix (in Foundations) |
|---|---|---|---|
| 1 | **Queued events lose their choices on reload.** `queue({type:'event',ev})` stores closures in `ev.opts[j].fx`. `JSON.stringify` drops functions, so after reload `o.fx()` throws at the modal click. | `makeEvent`, `readyEvent`, `aiPlots`, `processQueue`, `save` | F2 |
| 2 | **Killing the enemy commander has no campaign effect.** `finishBattle` reports only the player's `cmdDown`; the enemy leader survives untouched. | `finishBattle`, `applyBattle` | Section 2.14 |
| 3 | **Allies and fled men cost nothing.** Casualties count only figures with `dead`; `ally` dead are ignored; every routed man returns free. | `finishBattle` | Section 2.14 |
| 4 | **The map keeps rendering during battle.** `frame()` has no `B` guard, and `R3.render` idles at about 20 fps behind the battle, costing battery and GPU on a phone. | `frame`, `R3.render` | BM2 |
| 5 | Save quota errors are swallowed; the player silently stops saving. | `save` | F5 |
| 6 | No `G` default-filling; new fields would crash old saves. | `loadSave` | F1 |

---

# 2. BATTLE SPEC

**Experience goal:** "I am on a hill. My men are behind me, the rain is ruining their bowstrings, and their horse is coming round the wood. I can see the moment my left wing starts to go, and I can ride there." The player makes decisions about ground, timing, formation and where to put his own body.

## 2.1 Architecture: strict separation

Battle results and army data stay separated from drawing, so the drawing layer can later be replaced without touching rules or campaign. (No Unreal work is planned here; this is only the separation.)

Add these as new sections of the same file, with banner comments. Each has a one-way dependency.

| Layer | Name | May touch | Must NOT touch |
|---|---|---|---|
| Campaign glue | `battleContext`, `applyBattle`, new `buildBattleSetup` | `G`, `R()`, everything | Three.js, drawing |
| Setup | `BattleSetup` plain JSON object | nothing; it is data | functions, closures, DOM refs |
| Simulation | `BS` | only `BattleSetup`, its own state, seeded RNG | `G`, `R`, `hasT`, `Math.random`, `$`, DOM, `THREE`, `performance.now`, Audio |
| View | `BV` (Three.js) | reads `BS` state and drains `sim.events` | writes to sim state |
| Audio | `BA` (WebAudio) | drains `sim.events` | sim state writes |
| UI and input | `BUI` (DOM HUD, touch) | sends commands to sim, reads sim for HUD | sim state writes directly |
| Fallback | Existing 2D battle code, frozen | as today | new features |

**The sim's whole public surface:**

```js
const sim = BS.create(setup);            // setup is JSON-safe. Seeded from setup.seed.
BS.input(sim, cmd);                      // Every player or AI order goes through here.
BS.step(sim, 0.05);                      // Fixed 20 Hz. Deterministic given setup + inputs.
// Read-only for others: sim.N, sim.x, sim.z, sim.fx, sim.fz, sim.state, sim.hp, sim.groups, sim.t ...
const events = BS.drain(sim);            // [{t:'hit',i,j,kind}, {t:'volley',g}, {t:'death',i}, ...]
const result = BS.result(sim);           // BattleResult, JSON-safe.
```

Rules that keep this honest:

- `BS` is unit-testable with no DOM. The builder should provide a headless test that runs 200 battles from the browser console (`BS.autoRun(setup)`) and prints win rates.
- Traits and stats are resolved into numbers in `buildBattleSetup`. `BS` never asks "does the ruler have trait X".
- Text such as "your line is breaking" is an event code (`{t:'msg',code:'lineBreak',g}`); `BUI` turns codes into Hebrew. **Hebrew is always DOM, never canvas:** avoids the known reversed-Hebrew canvas bug on iPhone Safari.
- State is struct-of-arrays typed arrays with fixed capacity, set at `BS.create`, so no per-tick allocation.

## 2.2 Flow: exact changes to what exists

| Today | After |
|---|---|
| `processQueue` battle modal with Fight, Auto, optional Flee | Same modal. Adds one line for ground, weather, hour and scouted state, plus the options from WA-items when those ship. |
| `startBattle(ctx,onEnd)` | Becomes a dispatcher: `startBattle3D(ctx,onEnd)` if `canBattle3D(ctx)`, else `startBattle2D(ctx4(ctx),onEnd)` (the old function, renamed, otherwise frozen). |
| `canBattle3D` | `window.THREE`, WebGL context obtainable, `G.opt.battle3D!==false`, and until BM6, `!ctx.siege`. |
| `#bcv` 2D canvas | Stays for the 2D path. Add new `<canvas id="bgl" hidden>` in `#battle`, because a canvas cannot switch context type. |
| Map keeps drawing | `frame()`: `if(B) skip R3.render/drawMap`. |
| Deploy phase | Kept. See 2.3. |
| `beginFight`, `finishBattle` | 3D versions with the same responsibilities, ending by calling the same `onEnd(result)`. |
| Duel and tournament (`ctx.duel`) | Kept, no deployment, small arena scene, full new commander combat. |
| Siege assault | Stays on the 2D path until BM6, then moves. See 2.15. |
| `autoResolve(ctx)` | Kept, extended to return the full result shape and to weigh terrain, weather and troop types, so Auto is not simply better. |
| `applyBattle` | Kept; gains named fates, wounded and prisoners. See 2.14. |

On battle end, dispose all Three.js geometries, materials and textures, release the WebGL context with `renderer.forceContextLoss()`, and restore map rendering. Phones run out of GPU memory quickly otherwise.

## 2.3 Deployment flow

Keeps the existing logic and DOM (`#b-deploy`, `renderDeploy`, `placeGroup`, `beginFight`) with these changes:

- Camera: a high oblique view of the whole field; pan with one finger, pinch to zoom.
- Drag a group: raycast finger to the height grid (ray-march the grid; do not use mesh raycasts) and place it in the lit deploy zone. Banner pole plus outline shows position and facing. A second finger rotates facing.
- **Groups replace kinds.** Up to 8 groups per side. On setup, each type over 60 figures splits automatically into Left, Centre and Right groups. A "Merge/Split" button is in the group sheet.
- Each group has formation and **default behaviour** (Hold, Advance on contact, Skirmish).
- Preset buttons: **Auto**, **Hold the high ground**, **Refuse the left**, **Last used**.
- Deploy zone is the near 35% of the field. The defender with `holdPosition` (WA-03) gets a deeper zone that includes the best hill.
- Scouted enemy: if `ctx.scout.level>=1` the enemy deployment is visible; otherwise only "about N men" and banners seen when combat begins.
- Forest and hidden placement: a group placed fully in forest is flagged `hidden` until enemies are inside 35 m.
- Timer: none. Deployment is a paused planning moment; phone players get interrupted.

## 2.4 Scale, world and time

- **Units:** metres. Field `FIELD_W=420`, `FIELD_D=300`. x across, z depth, positive z is the player's near side, y up. Rationale: a 200-figure line three deep is about 80 m; there is room to flank, and a gallop crosses it in about 30 s.
- **Figures:** `per = ceil(max(sumP,sumE) / capPerSide)`, `capPerSide` from quality (2.17). Each figure stands for `per` men. `per` is minimum 1, as today.
- **Simulation:** fixed 20 Hz with interpolation in the view. Max 2 sim steps per render frame so a slow phone slows the battle rather than spiralling.
- **Speeds are "feel speeds"** roughly 1.5× real, so that first contact happens at about 40 s and a typical battle lasts 3-6 minutes. Rationale: phone session length.
- **Timeout:** at 600 s sim time with no decision, the attacker loses by exhaustion. Prevents endless camping. (`ctx.roles.attacker` tells who that is.)

## 2.5 Terrain

**Province terrain data (needed once):** add `const PROV_TERR` as a string of 493 chars, one per province, in province order. Classes: `p` plain, `f` forest, `h` hills, `m` mountain, `d` desert, `s` steppe, `w` wetland or river plain. Generate it once with a throwaway browser snippet using `R3.H` to measure relief across each province radius, sampling `TERRAIN_COLOR` for greenness and using `PROV[i].lat`. Paste the resulting constant. It must not depend at runtime on 3D being on. Fallback for a missing character: `hash2(i,9)` and `lat`.

**Field generation:** deterministic from `seed = hash(provinceIdx, G.t)`. Output (all in `setup.terrain`):

- `h`: `Float32Array` 66×48 height grid, cell about 6.4 m, generated as sum of 1-3 Gaussian hills on a low-frequency base.
- `mask`: `Uint8Array` same grid, flags `FOREST=1, RIVER_DEEP=2, RIVER_SHALLOW=4, ROAD=8, MUD=16`.

| Class | Hills | Forest cover | River chance | Colour base |
|---|---|---|---|---|
| plain | low | 5% | 25% | grass |
| forest | low | 35% | 25% | dark grass |
| hills | high | 15% | 20% | grass and rock |
| mountain | very high, a pass down the centre | 10% | 10% | rock |
| desert | dunes low | 0% | 3% | sand |
| steppe | very low | 0% | 10% | pale grass |
| wetland | none | 10% | 80% | wet green with mud |

**Rivers:** one curved channel across x with 1-2 fords (shallow) and, 40% of the time, a bridge (a road cell strip 8 m wide). `RIVER_DEEP` is impassable to everyone. Keep deployment zones river-free.

**Terrain effects (in `BS`):**

| Terrain | Effect |
|---|---|
| Slope going uphill | Speed × `1 - 1.6×grade`, min 0.5; charge momentum reduced equally |
| Slope going downhill | Speed × `1 + 0.8×grade`, max 1.25; charge gain |
| High ground in melee | +15% damage per 5 m above target, capped +30% |
| High ground for archers | +10% range per 5 m above target |
| Forest | Infantry speed ×0.75, cavalry ×0.45 and cannot charge. Cohesion ceiling 60. Arrows through forest cells lose 40% chance to reach target. Sight 35 m |
| Ford, shallows | Speed ×0.5, no formation bonus, defence −4, cannot brace |
| Road | Speed ×1.1 |
| Mud (rain + wetland) | Speed ×0.8, cavalry charge momentum ×0.7, fatigue ×1.25 |

## 2.6 Weather and time of day

**Weather from the campaign:** `pickWeather(provIdx, month)` from season, `PROV[i].lat` and terrain, seeded. Fixed for the battle.

| Weather | Visual | Rules |
|---|---|---|
| Clear | Bright, light haze | None |
| Overcast | Grey light | Archers +5% accuracy (no glare) |
| Rain | Particle rain, dark, wet colour | Bows −30% damage and −20% range; crossbows −10% both; adds MUD on low ground; fatigue +10% |
| Heavy rain | As above, louder | Bows −50%, sight 90 m, charges ×0.8 |
| Fog | Fog distance ~70 m | Archers engage only inside 70 m. `hidden` extends. Mistaken friendly fire doubled |
| Snow | Snow particles | Speed ×0.85, fatigue +15% |
| Scorching heat | Pale, shimmering, only low latitudes in summer | Fatigue ×1.3 on armour class 2 or 3 |
| Wind | Separate field: direction and 0-8 m/s | Pushes arrows sideways; downwind range +, upwind range − |

**Hour:** Dawn, Day, Dusk or Night. Normal battles are Day, with 10% each Dawn and Dusk. Night comes from WA-05 and from ambushes. Implementation is a table of sun direction, light colours and fog colour.

- Night: sight 50 m, archers accuracy ×0.5, morale −5, torches on commanders only.
- Dawn and dusk: the side facing the low sun has −10% archer accuracy.

## 2.7 Unit types and armour

**Storage:** `G.troops` keeps `inf`, `arc`, `cav` and gains `spr`, `xbw`, `hcv`, `hba` (defaults 0 via F1). Add `const TK=['inf','arc','cav','spr','xbw','hcv','hba']`. Replace every hard-coded `['inf','arc','cav']` and the fixed sums in `menOf` and `powOf` with `TK`. Levies stay in `G.levy`. AI armies get new keys through `maaSplit` by culture. Missing keys mean 0, so AI armies in old saves work.

| Type | Key | Source | HP | Melee | Dmg type | Armour | Mass kg | March / Charge m/s | Reach m | Discipline | Morale | Cost per 100 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Levy | lev | Levy pool | 90 | 7 | pierce | 0 cloth | 75 | 2.2 / 4.6 | 2.0 | .25 | 65 | free |
| Spearmen | spr | New | 120 | 9 | pierce | 1 padded | 85 | 2.1 / 4.4 | 3.0 | .55 | 85 | 18 |
| Swordsmen | inf | Existing | 150 | 11 | cut | 2 mail | 95 | 2.0 / 4.2 | 1.6 | .65 | 100 | 25 |
| Archers | arc | Existing | 75 | 5 | cut | 0 cloth | 70 | 2.4 / 5.0 | 1.2 | .40 | 75 | 20 |
| Crossbows | xbw | New | 80 | 5 | cut | 1 padded | 80 | 2.0 / 4.2 | 1.2 | .45 | 75 | 28 |
| Horsemen | cav | Existing | 190 | 13 | pierce | 2 mail | 500 | 5.0 / 12 | 3.2 | .60 | 95 | 50 |
| Heavy horse | hcv | New | 240 | 16 | pierce | 3 heavy | 600 | 4.5 / 11 | 3.2 | .75 | 110 | 90 |
| Horse archers | hba | New | 130 | 7 | cut | 1 padded | 420 | 6.0 / 12.5 | 1.4 | .50 | 85 | 60 |

Keep HP and attack on the same scale as the existing `BT` table so `autoResolve` and balance remain comparable. `W` (power per man): lev 1, spr 1.7, inf 2.2, arc 1.6, xbw 1.9, cav 3.4, hcv 5, hba 3.2.

**Missile stats:**

| Type | Range m | Rate s | Damage | Ammo | Rationale |
|---|---|---|---|---|---|
| arc | 140 | 3.5 | 12 arrow | 20 | About 70 s of sustained fire: a decision to spend, not a stream |
| xbw | 110 | 8 | 22 bolt | 14 | Slow; beats armour |
| hba | 90 | 3.5 | 9 arrow | 16 | Fires while moving, poorly |

**Armour** multiplies incoming damage by damage type; multiply *before* adding other modifiers:

| | Armour 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| cut | 1.0 | .80 | .45 | .30 |
| pierce | 1.0 | .85 | .60 | .45 |
| arrow | 1.0 | .70 | .35 | .20 |
| bolt | 1.0 | .85 | .60 | .35 |
| blunt | 1.0 | .90 | .75 | .65 |

**Culture kits** set what soldiers look like and small type biases only. Headgear styles: nasal helm, turban, conical cap, fur cap. `maaSplit` extends the current culture ratios to the new keys. No two cultures need new stats in Batch 1.

## 2.8 Formations: holding and breaking

Formations are `FORMS` (existing shape extended):

| Key | Name | Who | Speed | Front defence | Arrows | Notes |
|---|---|---|---|---|---|---|
| line | Line | all | 1.0 | 0 | 1.0 | Default |
| shield | Shield wall | inf, spr, lev | 0.6 | +6 | 0.4 | Front only. Counts as braced against infantry only |
| hedge | Spear hedge | spr, lev (partial) | 0.3 | +3 | 1.0 | Braced against cavalry in the front arc |
| wedge | Wedge | inf, cav, hcv | 0.95 | -1 | 1.1 | Charge ×1.45 |
| loose | Open order | all | 1.1 | -3 | 0.55 | Weak in melee |
| ring | Ring | inf, spr, lev | 0.2 | +2 all round | 0.9 | All-round; anti-cavalry when surrounded |
| column | Column | all | 1.3 | -6 | 1.3 | Road march. If charged in flank, instant disorder |
| wall | On the wall | siege defenders | 1.0 | +2 | 1.0 | Existing |

**Cohesion** is the core new idea. Each figure has local cohesion `coh` 0-100, and each group has the mean.

- Rises while near its slot with friends adjacent; falls with distance from slot, gaps next to it, mud, forest, chasing, being shoved and taking flank hits.
- **All formation bonuses scale by `coh/100`.** A bent shield wall is a worse shield wall.
- **Gaps are real.** When a front-rank figure dies, the figure directly behind steps forward after a delay: 0.4 s for discipline over .6, 0.8 s normal, 1.2 s for levies. Until then, the slot is empty and enemies may enter it.
- **Line pressure.** When two fronts touch, `press` is the sum of mass and rank depth within 3 m. The side with lower press is pushed back up to 0.3 m/s. Lines visibly bow where they are being lost.
- **Breaking.** At group cohesion below 30, the group is **Disordered**: bonuses off, −10 morale, ranks dissolve. A **Reform** order, or 6 s out of contact, restores it.
- **Charge order** dissolves cohesion (as in the existing `charge`), so a charge is a commitment.

**Failure state to avoid:** figures jittering around slots. Use a soft spring toward slot with a dead zone of 0.4 m, and do not rewrite slots more than once per second (existing `B.lt` cadence).

## 2.9 Charges, momentum and cavalry impact

Every figure has mass and current velocity. A figure is `chargeReady` if moving at 70% or more of its charge speed for at least 1.5 s toward an enemy. On first contact:

```
closing = max(0, dot(vA - vB, directionAB))
p       = massA * closing                         // kg·m/s
impact  = clamp(1 + p / 2200, 1, 4)               // full gallop heavy horse approaches ×4
target  = stagger 0.8 s, knocked back min(2.5 m, p / (massB * 12))
attacker speed -= closing * clamp(massB / massA * 2.5, 0.15, 1)
```

- **Spear hedge stops a horse:** if the target is `hedge`, the attacker is in its front 90°, and its `coh >= 50`, then cavalry takes `p/300` damage, stops dead and loses 8 morale. Below `coh 50`, the charge goes through. Shield wall does not count as brace against horses.
- **Levies with spears** brace only in `hedge` and at 50% effect. This replaces today's "all infantry act as spears".
- **After impact, cavalry bogs down.** Its speed collapses; if it stays in melee, its advantage is gone. Order **Pull Back** makes a group disengage, ride 80 m and be `chargeReady` again. Doing this well is the cavalry skill.
- **Infantry charges** give ×1.3 impact over the last 30 m, at a fatigue cost.
- **Horses can die.** When a mounted figure drops below half HP, 40% chance it becomes a dismounted foot figure with swordsman stats at half HP. Named riders use this too.

## 2.10 Archers, real arcs, ammo and friendly fire

Each arrow is a real ballistic object in the sim:

- On firing, solve launch elevation for the target range at the type's muzzle speed (`v=55` bow, `v=75` crossbow) with gravity 9.8 m/s²; choose the higher arc for bows at long range and the flat solution for crossbows.
- Add lead (`target velocity × time of flight`), scatter (`σ = 0.03 × range` × modifiers) and wind (lateral acceleration).
- During flight, position integrates at sim rate. Test hits only when height above terrain is under 2.2 m, or when the shot is flat. Use the spatial grid.
- An arrow hits **anyone** within 0.5 m of its path (1.0 m for mounted), friend or foe.
- `sim.arrows` is a pool of at most 400 live arrows. If a volley would exceed the pool, reduce visuals and credit hits statistically.

**Friendly fire:**

- Damage to friends ×0.6 (they know it is coming), and −2 morale to nearby friends each time.
- Three fire modes per archer group: **Fire at Will** (default), **Hold Fire**, **Loose Anyway**.
- At Will, archers automatically hold if their aim point is within 15 m of friends in contact.
- Loose Anyway ignores that check. Fog doubles the chance of a mistake.

**Ammo:** decrements per shot. At 0, archers draw swords and fight as light melee. HUD shows a small ammo bar. Baggage (AR-13) refills archers nearby.

**Blocking missiles:** shields in `shield` formation and the commander's guard stop frontal arrows as the existing `arr` value. Horse archers can skirmish: default "keep 70 m away and shoot".

## 2.11 Fatigue

`st` 0-100 per figure, extending the current one.

| Action | Change per second |
|---|---|
| Stand still | +3.5 |
| March | +0.5 |
| Run or charge | −2.0 infantry, −1.1 mounted |
| In melee | −1.0, plus −1.5 per swing |
| Armour multiplier on all costs | 0: ×0.9, 1: ×1, 2: ×1.15, 3: ×1.3 |

Effects: speed × `.72 + .28·st/100` (as today), damage and defence × `.55 + .45·st/100`, and below 25 the figure's morale drops by 2 per second. Fresh reserves entering late are decisive, and the player should feel that.

## 2.12 Morale spreading through a line

Each figure has `mor`, recalculated every 0.5 s with these terms:

| Source | Effect |
|---|---|
| Local neighbours | Move 10% toward the average morale of friends within 10 m (the contagion) |
| A friend routs nearby | Panic pulse: −6 × `(1 − d/12)` × `(1 − discipline)` within 12 m |
| A friend dies within 7 m | −4 × `(1 − discipline)` |
| Captain killed | −15 to that group |
| Rear or flank attacked | −9 / −4 per hit (existing numbers) |
| Enemy cavalry behind, within 40 m | −1 per tick |
| Own commander within 30 m | +1 per tick. "Commander's presence" |
| Enemy commander down | −25 once (existing) |
| Banner lost | −10 group |
| Army losses over 50% | −1.5 per tick (existing) |

- **Rout is a state, not an exit.** `ROUT`: run for the edge. Figures may be cut down. If no enemy within 40 m for 8 s and morale recovers to 30%, the figure becomes `RALLY` and rejoins if a group exists.
- **Rally horn:** a commander button, 45 s cooldown: +20 morale within 40 m, `ROUT` figures within 40 m become `RALLY`. Costs his stamina. This is the moment the player earns the "I was there".
- **HUD:** the line is shown by morale colour on group chips, and a brief red tint over a wavering group in the 3D view. No per-soldier bars.

## 2.13 The commander in person

**Camera:** third-person behind the commander, 6-9 m back, 3.5 m up, FOV 55. Lerps, avoids terrain. Pinch changes distance. **Command view:** a button raises the camera to about 60 m oblique and, if the option is on, runs time at ×0.4 so orders can be given. Tap ground to send the selected group, as today's "Target".

**Touch layout (works in portrait or landscape; landscape recommended by a one-time hint):**

```
+-----------------------------------------------------------+
| [names, morale bars]      [Command view] [Pause] [Retreat]|
|                                                           |
|                         3D view                           |
|                                                           |
| [group chips - scrolling strip, 44 px tall]               |
| [order tray: collapsible; 1 row]                          |
|  LEFT 45%: Move joystick        RIGHT: Combat pad         |
|  floats where thumb lands       swipe, hold, tap          |
|                                 [Horn] [Mount] [Kick]     |
+-----------------------------------------------------------+
```

Right-zone gestures (the "combat pad", a large invisible area):

| Gesture | Action | Timing |
|---|---|---|
| Tap | Quick attack toward the enemy's least-guarded side, 70% damage | Instant windup |
| Swipe up | Overhead | Windup .30, strike .18, recover .34 |
| Swipe left | Cut from the left | Same |
| Swipe right | Cut from the right | Same |
| Swipe down | Thrust | Windup .22, reach +0.3 m |
| Press and hold | Raise guard; direction set by thumb offset (or auto) | Holds while pressed |
| Hold and release a swipe | Feint cancel (costs stamina) | Cancels own windup |

**Directional blocking.** Enemy named fighters and anyone within 4 m have their incoming attack shown by a **chevron at the side of the screen and around the attacker**, in the attacker's direction during windup.

| Result | Condition | Effect |
|---|---|---|
| Perfect guard | Correct direction and raised within 0.15 s of impact | No damage, attacker staggered .6 s, small stamina cost |
| Block | Correct direction | 90% negated, stamina cost |
| Off-angle | Wrong direction but a shield raised | 60% negated, more stamina cost |
| Open | Otherwise | Full damage; flank and rear multipliers apply |

Guard stamina is the commander's `st`. If it runs out while blocking, guard breaks with a stagger.

**Assist levels** (setting and per-battle): **Full** (guard direction automatic; tap only), **Mixed** (default: auto-guard direction while holding, swipes chosen by the player), **Manual** (everything by hand). Full assist reduces commander damage by 15% so manual play is worth learning.

**Mounted fighting.** On horseback the joystick is forward speed and turning, with a real turning radius. Attacks are lance couch (a held button: at gallop, automatic impact using 2.9) and side cuts. The horse is a separate HP pool; if it dies, the commander is thrown and stunned. Mount/Dismount takes 2 s. The ruler starts mounted unless the current battle is a duel, or the player chooses to fight on foot during deployment.

**Duel and tournament:** same system; no army, chevrons always on, opponent skill from `ctx.eM`.

**Failure guards:** AI soldiers do not all target the commander; limit attackers on one figure to 5 so a commander cannot be swarmed without counterplay, except when he stands alone 15 m or more from friends.

**"Broken" definition.** A commander who alone kills more than 15% of an enemy army of equal size, or a full-assist player who loses to bandits twice in five tries, means the system is out of balance.

## 2.14 Wounds, capture and data passed through `battleContext` and `applyBattle`

**Named people on the field.** `ctx.named` lists: the player's ruler, heir (only if `FA-08` assigned him), marshal, assigned captains (AR-06), and enemy ruler or leader. Each attaches to a group as a named captain, with a visible banner.

**When a named figure reaches 0 HP**, they are down, not gone. Roll once (seeded):

| Outcome | Base chance | Modifiers |
|---|---|---|
| Unhurt but knocked out | 25% | |
| Wounded (see list) | 40% | |
| Maimed | 15% | Heavier armour moves up to −5 |
| Killed | 20% | +10 if routing; +15 if hit by cavalry; heavy armour −5; physician does not apply here |

Then, if the enemy controls the ground (enemy within 10 m when his side routs, or still fighting there at battle end), a character still alive may be **captured**: 60% when routed, 25% otherwise. The player can be captured; `G.captive` handles that (CO-06).

**Wound types and effects** (`ruler.wounds[]` or character field):

| Wound | Effect until healed or permanent |
|---|---|
| Broken arm | −2 martial, no shield for 6 months |
| Leg wound | Commander speed −15% for 12 months; permanent if maimed |
| Lost eye | Permanent: −1 martial, −1 intrigue, a bold look (+5 prestige/10 yr) |
| Head wound | −1 administration; 15% chance of ailment |
| Gut wound | −health; can kill within months |
| Scar | Harmless, +1 reputation for fighting |

Compatibility: the old `wounded` trait stays in `TRAITS` and is used as a "currently wounded" marker, so old code paths still work.

**`battleContext` result (setup) gains:** all fields optional for old code.

```js
ctx = { /* existing: P,E,pName,eName,pCol,eCol,eM,eCmd,title,siege,duel */
  v: 2,
  seed,                      // from hash(prov, G.t)
  terrain: {cls, river, h?, mask?}, // generated in buildBattleSetup
  weather: {kind, wind:[x,z], temp},
  hour: 'day',
  roles: {attacker:'P'|'E'}, // for timeout and auto-resolve
  P: { lev, inf, arc, cav, spr, xbw, hcv, hba, ally },  // E same
  mods: {P:{mor,fat,atk}, E:{...}},    // from traits, veterans, supply, laws
  named: [{id, side, role, name, hp, atk, kit, arms}],
  options: {hold:false, night:false, scout:0, pursue:false},
}
```

**`finishBattle` result gains:**

```js
res = { /* existing: won,lossP,lossE,fracP,fracE,cmdDown */
  woundedP: {lev,inf,arc,cav,...},  // recover over time, see AR-08
  routedP, routedE: {...},           // survive but scatter
  prisoners: {E: n},                  // ordinary enemies taken, ransomable
  named: [{id, side, fate:'ok'|'wounded'|'maimed'|'dead'|'captured', wound}],
  stats: {dur, ammo, friendly, eCmdDown, xp:{inf:0,...}},
};
```

- `cmdDown` remains and is derived from `named` for the 2D path.
- `autoResolve` returns the same shape, with fewer details and a simple fate roll for named people.
- Old 2D path: `ctx4(ctx)` collapses new types (`spr` to `lev` and `inf` by half; `xbw` into `arc`; `hcv` and `hba` into `cav`), and returned losses are split back proportionally.

**`applyBattle` changes:**

1. **Casualties:** `lossP` is real, permanent loss. Fled men (`routedP`) return. Of those at 0 HP, 40% are `wounded` and return over months through `G.hurt` (AR-08). Loser's rout incurs an extra pursuit loss based on enemy horsemen.
2. **Allied dead:** take from `R(ally)`'s reputation or levy. At least −1 opinion per 50 dead, so sacrificing friends has a cost.
3. **Enemy ruler killed or captured:** `rulerDies(id,'battle')`, or `G.prisoners.push(...)` (CO-06). **This fixes defect 2.**
4. **Player's ruler dead:** this replaces the old flat 12% death on `cmdDown`.
5. **War score:** unchanged, plus +10 when an enemy commander is captured or killed.
6. **Veterancy (AR-02):** `stats.xp` feeds regiments.

## 2.15 Siege assault

Stays 2D until **BM6**, then moves into 3D **with the same data** (`ctx.siege={fort,prog,name,mult}`; `G.garr`, `siegeNeed` and `applyBattle` assault handling unchanged).

Port rules:

- Reuse the existing sim logic from `setupSiege`, `zoneOf`, `canMelee`, `sMove`, `climbStep`, `ramStep`, `aiSiege`, translated to metres and to `BS` (no `B.fx` or `bMsg`; events only).
- Wall: world `z` band at `z=-30..-22` with walk height 7 m. `zone` stays `out|wall|in`. Ladders and ramp are scripted paths.
- Geometry: instanced stone boxes, tower boxes, crenels, keep; low cost; drawn once.
- Gate HP, ram crew rule and 4 ladders: as today.
- **New:** wall archers get real height for arcs; `prog≥0.5` adds a siege tower lane; `fort≥2` adds boiling oil at the gate (area damage, one use); commander can climb a ladder by swiping forward at the base.
- Weather: rain makes the ram slower (mud), but fire arrows from defenders less effective.

## 2.16 Sound (no assets, all WebAudio)

`BA` creates one `AudioContext` on the first battle-button click (required by iOS). Everything is synthesised from noise and oscillators; files are not used. Master volume and mute are options.

| Sound | Recipe | Trigger |
|---|---|---|
| Steel clash | 40 ms high band-passed noise + short pitch-falling triangle | `hit` events, sampled |
| Shield thud | Low-passed noise burst | `block` |
| Arrow whistle and thunk | Rising noise; low click on landing | `volley`, first few of each |
| Hooves | Low sine pulses, rate from cavalry speed | Mounted near camera |
| Crowd roar bed | Looping band noise; gain scales with count of fighting figures | Continuous |
| War horn | Two detuned saw waves through a low-pass | `horn`, group orders |
| Rain, wind | Looped filtered noise | Weather |

Rules: 8 simultaneous voices maximum; per-event-type rate limit of 12 per second; attenuate and pan by screen position (no `PannerNode`). Sound is never required for play.

## 2.17 Performance budget

**Reference phone:** mid-range (Snapdragon 695-class Android or iPhone 11). **Target:** stable 30 fps in a full battle.

Rendering rules:

- Three.js r128, single `WebGLRenderer` on `#bgl`. `MeshLambertMaterial` with `vertexColors`, plus `onBeforeCompile` for animation. `InstancedMesh` for everything repeated. No shadow maps; blob-shadow instanced quads.
- Soldiers animate **in the vertex shader** using per-instance attributes (`phase`, `state`, `tStart`) plus a per-vertex `part` attribute (torso, left leg, right leg, weapon arm, shield arm). States: idle, walk, run, attack, block, hit, rout. Death plays 0.5 s of CPU matrix rotation and then becomes a corpse instance.
- Soldier geometry is procedural (merged boxes and tapered prisms): near LOD about 110 triangles with all 4 headgear kits embedded, collapsed in the shader by per-instance kit id; far LOD about 24 triangles. Horses near 140, far 30.
- Ground: one mesh, 128×96 vertices, vertex-colour splat by slope, forest, mud. One repeating 512×512 procedural canvas detail texture.
- Sync the sim step and view at a 30 fps frame cap by default (skip every other rAF on 60 Hz, three of four on 120 Hz).

**Quality levels** (`G.opt.quality` `auto|0|1|2|3`):

| | Q0 Low | Q1 Medium | Q2 Standard | Q3 High |
|---|---|---|---|---|
| Figures per side | 100 | 140 | 180 (default) | 300 |
| Near-LOD figures | 40 | 60 | 80 | 140 |
| Pixel ratio | 1.0 | 1.0 | 1.25 | 1.5 |
| Trees | 80 | 150 | 250 | 400 |
| Arrow visuals | 100 | 180 | 300 | 400 |
| Corpses | 60 | 100 | 150 | 250 |
| Weather particles | 150 | 300 | 500 | 900 |
| Triangles per frame, approx. | 30k | 45k | 60k | 130k |

Draw calls at most 30 for a field battle; simulation at most 6 ms per step at Q2 on the reference phone; total JS frame at most 22 ms.

**Automatic quality:**

1. **At battle start** (`auto`): run a 400 ms test of a stand-in scene. Pick Q by measured frame time. Figure count depends on this and is fixed for the battle, because `per` affects results.
2. **During battle:** keep a 90-frame moving average of frame time. If over 38 ms for 3 s, reduce visual-only settings by a step (near-LOD count, then pixel ratio, then corpses, then particles, then arrow visuals). If under 22 ms for 12 s, raise one step at most, once a battle. Show a tiny icon, never a message.
3. **Thermal rule:** if frame time has worsened 40% since start, drop one step. Battery matters on a phone.
4. **WebGL lost context:** the battle pauses, then falls back to auto-resolve from the current sim state, using `BS.result`.

**Spatial grid:** 4 m cells, rebuilt per tick, used for separation (replaces O(n²)), targeting (each figure re-targets 5 times per second, staggered across ticks), and arrow hits.

**Broken performance:** under 25 fps average on the reference phone at Q2, or more than one 300 ms hitch in a battle, means shrink geometry or figures before adding features.

## 2.18 Battle Milestones

| # | Deliverable | Done means |
|---|---|---|
| BM1 | `BS` extracted, 20 Hz, spatial grid, new unit types and cohesion; runs under the current 2D drawing via a thin adapter | 2D battle plays the same or better; 200 headless battles complete with no errors; no `G` access inside `BS` |
| BM2 | `BV` 3D camera, terrain mesh, instanced soldiers, deployment in 3D, auto-quality | 30 fps at Q2 on a real phone, flat terrain acceptable |
| BM3 | Height, forest, rivers, weather, hour, full terrain effects, sound | Terrain visibly and measurably changes outcomes |
| BM4 | Commander combat on touch: swipes, directional guard, assists, mounted lance, horn | Full-assist and Manual both usable by a new phone player |
| BM5 | Named fates, wounds, capture, results through `applyBattle`, `autoResolve` parity | Enemy commander's death changes the campaign |
| BM6 | Siege port to 3D | Assault in 3D works from the same `ctx.siege`; 2D path remains only as fallback |

---

# 3. NEW OPTIONS

Every item has a real game effect. `B` is the release batch (section 4). `E` is effort: **S** up to half a day, **M** one to two days, **L** several days.

**Data conventions:**
- All new `G` fields get a default in `migrate(G)` (F1).
- **New per-realm fields must be lazy and exist only when non-default**: this game has hundreds of realms, and the save must stay under about 1.5 MB.
- Use the modifier service `mod(key)` (F4) instead of editing `incomeOf` over and over.

## 3.0 Foundations (required first; not player-facing options)

| ID | Item | Behaviour | Data | E |
|---|---|---|---|---|
| F1 | Migration | `migrate(G)` runs from `loadSave` and at the end of `newGame`; bumps `G.v` to 3; fills every default in this document | `G.v` | S |
| F2 | Serialisable events | `queue({type:'event',key,arg})`; `processQueue` calls `makeEvent(key,arg)` or a registered `EV_X` builder at display. `arg` must be JSON-safe. `readyEvent` and `aiPlots` are converted. On load, remove old queued `event` items whose options have no `fx` | `queue` items | M |
| F3 | Panel system | Five tabs, sub-tabs, three sheet heights and action sheets from section 4.2 | `G.ui` | M |
| F4 | Modifier service | `mod('income')`, `mod('levy')`, `mod('stabT')` and so on sum `G.mods[]`, laws, buildings, wounds and callings. `incomeOf`, `levyCap`, `monthTick` and `stat` call it | `G.mods=[{k,v,until,src}]` | M |
| F5 | Save guard | Catch quota errors, show a toast once, offer export. Log JSON length in console | none | S |
| F6 | Character helper | `person(ref)` gives a uniform view over ruler, child, spouse and court char with `id, name, age, stats, traits, wounds`; lazily generates `st`, `tr` for children | `k.st`, `k.tr` | S |

## 3.1 Ruler and character

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| RU-01 | Wounds and scars | Battle wounds (2.14) persist with stat effects and heal over months if not maimed | `ruler.wounds=[{k,left}]` | Me > Ruler, chips | S | 1 |
| RU-02 | Sword drill | Pay gold and months to raise personal arms skill; increases commander HP, damage and perfect-guard window | `ruler.arms` 0-10 | Me > Ruler, action | S | 1 |
| RU-03 | Personal kit | Buy sword, shield, armour and a horse; each changes personal battle stats and shows on the 3D commander | `ruler.kit={sw,sh,ar,ho}`, `KIT` table | Me > Ruler, sheet | M | 2 |
| RU-04 | Trait pack | 16 new traits with effects (e.g. Oathkeeper, Tyrant, Lame, One-Eyed, Drunkard, Beloved, Veteran), gained through events and choices | `TRAITS` entries | Trait chips, events | S | 1 |
| RU-05 | Calling | Replaces Focus: a life path (Warrior, Steward, Envoy, Plotter) gaining points; a milestone each ~3 years lets you pick one of 3 lasting boons | `G.calling={k,xp,picks[]}` | Me > Ruler, card | M | 2 |
| RU-06 | Health | A 0-100 health score driving death chance and ailments; physician and wounds affect it | `ruler.hp` | Me > Ruler | M | 2 |
| RU-07 | Feared or Loved | Reputation axis from cruelty and mercy; Feared lowers revolt, Loved raises levies and stability | `G.rep` -100..100 | Top chip | M | 2 |
| RU-08 | Earned epithet | After a feat (battles won, vow fulfilled) the ruler gains a name with a small lasting bonus | `ruler.epi` | Ruler card | S | 2 |
| RU-09 | Abdicate | Hand the crown to the heir and keep playing as him; prestige cost, resets penalties of an old ruler | action | Me > Ruler | S | 3 |
| RU-10 | Sacred Vow | Swear to a measurable goal in a time limit; reward prestige if kept, heavy penalty if broken | `G.vow={k,arg,until}` | Me > Ruler | M | 2 |
| RU-11 | Regent's Rule | A child ruler needs a chosen regent, who can govern well, embezzle, or attempt a coup | `G.regent` | Modal, Me | M | 3 |

## 3.2 Family and dynasty

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| FA-01 | Children with substance | Children get stats and traits at birth, inherited partly from parents and carried through succession | `k.st,k.tr` | Family list | S | 1 |
| FA-02 | Education | Assign each child a tutor from the council and a subject; at 16 they gain a stat bonus and possibly a trait | `k.edu={tutor,sub}` | Me > Family | M | 1 |
| FA-03 | Choose your heir | Within the succession law, the ruler can name which eligible child inherits, at a cost to the passed-over | `G.heirPick` | Me > Family | S | 1 |
| FA-04 | Betrothal | Bind minors now, married at 16; strengthens opinion immediately; breaking it is a scandal | `k.bet={n,from}` | Marriage dialog | S | 2 |
| FA-05 | Family tree | A tree view; tap anyone for actions (marry, appoint, educate, disinherit) | none | Family sheet | M | 2 |
| FA-06 | House Deeds | Your house earns points from great acts, spent on permanent benefits for all future rulers | `G.house={pts,deeds[]}` | Me > Family | M | 3 |
| FA-07 | Cadet branch | Grant a province to a younger child, creating a vassal of your house with a loyalty bonus | new realm in `G.realms` | Family action | M | 3 |
| FA-08 | Heir takes the field | Give your heir a command so he fights in battle, learns, and risks his life | `k.cmd` | Family, deployment | S | 2 |
| FA-09 | Disinherit | Remove someone from the line; they become bitter and may plot | `k.out=1` | Family action | S | 2 |
| FA-10 | Foster and wards | Send a child to another court: raises relations, teaches skills, risks becoming their pawn | `k.ward=rid` | Family, Realm | M | 3 |
| FA-11 | Widow and remarriage | A widowed ruler can remarry; a dead spouse's family's opinion changes | exists | Marriage dialog | S | 2 |
| FA-12 | Second spouse by faith | Where the faith permits, a second marriage adds alliance ties at a stability cost | `ruler.sp2` | Marriage dialog | M | 4 |
| FA-13 | Family council event chain | Heirs quarrel, siblings seek lands and heirs press for power; player decides each step | `EV` chain | Events | M | 2 |

## 3.3 Court

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| CO-01 | Council that governs | Steward adds income percent, marshal levies and morale, chancellor claim speed and opinion, chaplain stability, each by skill | uses `getCourt` | Me > Council | S | 1 |
| CO-02 | Appoint and dismiss | Replace councillors from a candidate list; dismissed people may resent you | `G.cands` | Me > Council | M | 1 |
| CO-03 | Council assignments | Each councillor picks one of 3 tasks (Steward: raise tax, audit, build; Marshal: train, patrol, recruit) | `c.task` | Me > Council | M | 2 |
| CO-04 | Petitions day | Monthly audience: 1 petition, one tap; choices affect stability, gold and factions | events | Inbox | S | 1 |
| CO-05 | Councillor loyalty | Unhappy councillors steal, leak or plot; a reward or a gift calms them | uses `c.op` | Council row | S | 2 |
| CO-06 | Dungeon and prisoners | Captured people: ransom, execute, release, recruit or marry off. Player can be captured and ransomed | `G.prisoners`, `G.captive` | Me > Dungeon | M | 1 |
| CO-07 | Guests at court | Wandering knights and scholars arrive; recruit as captains or tutors | `G.guests` | Inbox, Council | M | 2 |
| CO-08 | Court splendour | Spend on your court for monthly prestige and better marriage odds; upkeep is real | `G.splendour` | Me | S | 3 |
| CO-09 | The three estates | Nobles, Clergy, Townsfolk have approval, changing with actions; they affect stability and laws | `G.est={nob,cle,tow}` | Realm > Laws | M | 2 |
| CO-10 | Secrets ledger | Known secrets across all courts are listed and usable from one screen | uses `c.known` | World > Spies | S | 2 |
| CO-11 | Feast and hunt invitations | Choose a guest for a feast or hunt to raise opinion or stage an accident | `ACT` | Me | S | 2 |

## 3.4 Diplomacy

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| DI-01 | Bad Name and coalitions | Conquest raises Bad Name; beyond a threshold, nearby realms join a defensive coalition against you | `G.bad`, `G.coal` | Top chip, World | M | 1 |
| DI-02 | Real call to arms | Calling an ally is a choice per war; they can refuse by honour and strength; their army is real in the war | `w.allies[]` | War card | M | 1 |
| DI-03 | Peace with terms | Compose a settlement: provinces, gold, tribute years, vassalage, hostage, within war score | `peace` builder | War sheet | M | 1 |
| DI-04 | Trade pact | Pact with a neighbour: gold for both, ended by war | `r.pact` | Realm | S | 2 |
| DI-05 | Terms of Fealty | Set each vassal's tax and levy duty; high demands lower opinion | `r.fee={t,l}` | Vassal row | M | 2 |
| DI-06 | Favours owed | Gifts and aid earn a favour; spend it to force support or block a war | `r.debt` | Realm | S | 2 |
| DI-07 | Ultimatum | Demand a province under threat; refuse is a free claim, accept gives it | action, `ACT` | Realm | S | 3 |
| DI-08 | Hostages for peace | Exchange a child to guarantee a truce; breaking it endangers the hostage | `r.host` | Peace sheet | S | 3 |
| DI-09 | Subsidise a friend | Monthly gold to an ally at war, raises opinion and his army | `r.sub` | Realm | S | 3 |
| DI-10 | Embargo | Cut trade with a rival, lowering both incomes, raising your realm's Clergy or Townsfolk approval | `r.emb` | Realm | S | 3 |
| DI-11 | Royal visit | Ride to a friendly court on the road (AD-01) for a large opinion gain | `G.trip` | Realm | M | 3 |

## 3.5 Economy and buildings

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| EC-01 | Build times | Buildings take months and a queue; current cost stays | `G.bq=[{i,k,left}]` | Province, Realm | S | 2 |
| EC-02 | Building roster | Add farm, smithy, stable, range, temple, road, harbour, watchtower, granary, mill, school with concrete effects | `G.bld[i]` sparse map | Province | M | 1 |
| EC-03 | Moneylenders | Take a loan with monthly interest; missing payments hurts stability and later lending | `G.loans[]` | Realm > Treasury | S | 1 |
| EC-04 | Province unrest | Each province has unrest from taxes, faith and occupation; a local revolt can occur | `G.un[i]` | Province, Map | M | 1 |
| EC-05 | Trade goods | Each province yields a good; owning several gives a monopoly bonus | `PROV_GOOD` string, `mod` | Province | M | 2 |
| EC-06 | Seasons and harvest | Monthly income varies by season; winter affects armies; harvest events | `monthTick` | Top chip, Events | S | 2 |
| EC-07 | Coinage | Debase the coin for gold now, at a future income and estates penalty | `G.coin` | Treasury | S | 3 |
| EC-08 | Provincial tax | Per-province tax override, cooperating with unrest | `G.tax[i]` | Province | S | 2 |
| EC-09 | Harbours and fleet | Harbours speed sea legs, cut storm loss and enable trade income | `G.bld`, `legDays` | Province | S | 3 |
| EC-10 | Trade routes | Holding a chain of markets across a route gives a large income bonus | `ROUTES` table | Treasury | M | 3 |
| EC-11 | Scorched earth | Burn your own province to starve an invader; huge cost, real supply effect | action | Province | S | 3 |

## 3.6 Religion and culture

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| RE-01 | Faith and culture by province | Each province has its own faith and culture from its owner at start; unrest differs if foreign | `G.pRel[i]`,`G.pCul[i]` | Province | M | 2 |
| RE-02 | Convert anywhere | All faiths can convert, not only pagans, with a rising cost and estates hit | extends `convert` | Me | S | 2 |
| RE-03 | Devotion | A second soft currency earned by faith acts; spent on holy war, legitimacy, and heretic hunts | `G.dev0` | Top chip | M | 2 |
| RE-04 | Holy sites | 10 named sacred provinces per family; holding them gives devotion and morale for co-religionists | `HOLY` table | Province, Realm | S | 2 |
| RE-05 | Convert a province | Send your priest to convert a province over months; builds on chaplain and temples | `G.cvt` | Province | M | 2 |
| RE-06 | Religious head | The heads of faith have relations with you; they grant legitimacy, or cast you out | `G.relHead` | World | M | 3 |
| RE-07 | Great holy campaign | A multi-realm campaign to retake a holy site, with rewards shared by contribution | `G.camp` | World, War | L | 4 |
| RE-08 | Tolerance policy | Tolerate, Tax or Persecute minority faiths; trades gold and unrest for approval | law | Realm > Laws | S | 2 |
| RE-09 | Heresy | Heresies appear and spread; embrace or crush them | `EV`, `G.her` | Events | M | 3 |
| RE-10 | Customs | Each culture adopts up to 3 customs (Horse Folk, Sea Folk, Stonecraft...) with concrete effects | `G.cust=[]` | Realm | M | 3 |
| RE-11 | Assimilation | Slowly convert a province's culture using schools, or leave it restive | `G.asm` | Province | S | 3 |

## 3.7 Laws and government

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| LA-01 | Succession laws | Eldest, Chosen, Partition, Elective: each with its own heir rules and stability effects; changing costs prestige | `G.law.suc` | Realm > Laws | M | 1 |
| LA-02 | Heirs of either sex | Male-first, equal, or female-first; changes heir eligibility and estates' approval | `G.law.gen` | Laws | S | 2 |
| LA-03 | Royal Reach | Three levels of central power: more income and levies, but lower vassal opinion | `G.law.reach` | Laws | S | 1 |
| LA-04 | Levy service | Short, Normal or Long: size of the levy, speed of return, stability | `G.law.lev` | Laws | S | 1 |
| LA-05 | Justice | Mild, Fair or Harsh: revolt, reputation, prison outcomes | `G.law.jus` | Laws | S | 2 |
| LA-06 | Passing laws | Laws need enough estate approval or a prestige cost, and a cooling-off time | `G.law.cd` | Laws | S | 2 |
| LA-07 | Government form | Feudal, Tribal, Merchant or Theocratic: changes income, levies and allowed actions | `G.gov` | Laws | L | 4 |
| LA-08 | Move the capital | Change the capital to a province, with a cost and a morale change | `r.cap` | Province | S | 2 |
| LA-09 | Grant province to a vassal | Hand a province to a court noble, creating a vassal who supplies troops | `G.realms` | Province | M | 3 |
| LA-10 | Vassal wars permitted | Allow or forbid vassals to war among themselves, affecting vassal mood and your authority | `G.law.vw` | Laws | S | 3 |

## 3.8 Army and recruitment

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| AR-01 | New troop types | Spearmen, crossbows, heavy horse, horse archers per 2.7; some require buildings | `G.troops.*` | Army > Recruit | M | 1 |
| AR-02 | Veteran regiments | Standing troops form named regiments that gain experience from battles, and bonuses | `G.regs=[{id,n,k,xp}]` | Army | M | 1 |
| AR-03 | Mercenary market | Several companies on offer, each with size, mix, price, loyalty; they may desert or betray unpaid | `G.companies` | Army > Hire | M | 1 |
| AR-04 | Supply and attrition | An army in the field needs supplies; large armies in poor, wintry or hostile lands lose men | `G.army.sup` | Army, Map | M | 1 |
| AR-05 | Muster time | Raising takes days and levies arrive by province; surprise matters | `G.army.mus` | Army | S | 1 |
| AR-06 | Assign captains | Named people lead groups, adding bonus and appearing in battle | `G.capts` | Army, deployment | S | 2 |
| AR-07 | Household guard | A small elite group attached to the commander, starting with 40 men | `G.guard` | Army | S | 2 |
| AR-08 | The wounded | Wounded return gradually if hospital or physician is present | `G.hurt` | Army | S | 2 |
| AR-09 | Training camp | Spend gold at a barracks province to raise troop quality | `G.train` | Province | S | 2 |
| AR-10 | Equipment level | Smithy-gated better arms; higher cost per man, real damage and armour bonus | `G.arms` | Recruit | M | 3 |
| AR-11 | March stance | Normal, Forced or Careful: speed, attrition and ambush risk | `G.army.st` | Army | S | 2 |
| AR-12 | Sea transport | Sea crossings cost gold, risk storms and need a harbour for size | `legDays` | Move | S | 2 |
| AR-13 | Baggage train | A deployable field unit that refills archers, heals near; capturing it stings | `G.army.bag` | Deployment | S | 3 |
| AR-14 | Second army | A second army led by marshal | `G.army2` | Army | L | 4 |
| AR-15 | Garrison orders | Add or reduce a province's garrison, paying for it | `G.garr` | Province | S | 3 |

## 3.9 War

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| WA-01 | Siege options | Starve, mine the walls, bribe a gate, offer terms, or assault; each with time, gold and risk | `G.army.sgm` | Province > Siege | M | 1 |
| WA-02 | Scouting | Scouts reveal enemy army makeup and may set up ambush or surprise; costs gold, boosted by a marshal | `G.scout`, `ctx.scout` | Pre-battle | S | 1 |
| WA-03 | Hold your ground | When defending, wait for the enemy on good ground: better hill, deeper deploy zone | `ctx.options.hold` | Pre-battle (needs BM3 hills) | S | 2 |
| WA-04 | Pursuit | After winning, chase the broken army: more kills and prisoners, some risk; or spare them for reputation | `ctx.options.pursue` | Post-battle | S | 1 |
| WA-05 | Night attack | Attack at night when scouted: surprise morale bonus, confusion for both sides | `ctx.options.night` | Pre-battle | S | 2 |
| WA-06 | Ransom table | After battle, list captured nobles with ransom value and terms | uses CO-06 | Post-battle | S | 1 |
| WA-07 | New war goals | Raid, Subjugate, Dethrone, Independence-by-treaty; each with its own score path | `w.kind` | War dialog | M | 2 |
| WA-08 | Plunder | After a town falls: sack (gold), levy (men) or spare (reputation, approval) | `ACT` | Post-assault | S | 2 |
| WA-09 | Reinforcements | An allied army arrives mid-battle from a chosen edge | `ctx.arrivals` | Battle | L | 4 |
| WA-10 | War chest | Set aside gold at war start, usable only for war, removing debt penalties | `w.chest` | War | S | 3 |
| WA-11 | Surrender terms for sieges | Garrison can offer terms; accepting takes the fort without loss | `EV` | Inbox | S | 2 |

## 3.10 Schemes and intrigue

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| SC-01 | Spy network | Build a network in a chosen court for months; passive information and bonuses to every scheme there | `G.net[id]` | World > Spies | M | 1 |
| SC-02 | Incite revolt | Stir a province or vassal against its lord using the murder scheme's flow | `S.kind='revolt'` | Realm > Schemes | S | 1 |
| SC-03 | Sabotage | Cut fort level, burn a market or spoil levy on a target | `S.kind='sabotage'` | Realm > Schemes | S | 2 |
| SC-04 | Abduction | Capture a target character into your dungeon (CO-06) | `S.kind='abduct'` | Realm > Schemes | S | 2 |
| SC-05 | Rumour campaign | Reduce a rival's prestige, stability or marriage odds; backfires if exposed | `S.kind='rumour'` | Realm > Schemes | S | 2 |
| SC-06 | Frame a rival | Pin a plot on a third court, ruining their relations | `S.frame` | Scheme sheet | M | 3 |
| SC-07 | Counter-spies | Assign spy chief to hunt plots against you; reduces AI plots and reveals plotters | `G.counter` | Council | S | 2 |
| SC-08 | Treasury theft | Slip gold out of a target's coffers | `S.kind='steal'` | Realm > Schemes | S | 3 |
| SC-09 | AI schemes with faces | Plots against you are named, targeted at your family, and can be discovered and turned around | extends `aiPlots` | Inbox | M | 2 |
| SC-10 | Turn a vassal | Convince a rival's vassal to change allegiance | `S.kind='turn'` | Realm > Schemes | M | 3 |

## 3.11 Events

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| EV-01 | First event pack | 24 new events across all areas using the F2 registry, each with at least two distinct mechanical results | `EV` table | Modal | M | 1 |
| EV-02 | Event chains | Multi-step stories that remember earlier choices across years | `G.chain[key]` | Modal | M | 2 |
| EV-03 | Echoes | Earlier mercies or cruelties return as named people | `G.echo[]` | Modal | M | 2 |
| EV-04 | Rival | A single named lifelong rival emerges, plotting and fighting you and your heir | `G.rival` | Inbox, Me | M | 3 |
| EV-05 | Plague map | Plagues spread by adjacency, closing provinces, killing people | `G.pl` | Map, Province | M | 3 |
| EV-06 | Historic storylines | Scenario-specific events for 866 and 1066 beyond the current 3 | `scripted` | Modal | M | 3 |
| EV-07 | World shocks | Great invasions and big-realm collapses appear in later decades | `SHOCKS` | Inbox | M | 4 |
| EV-08 | Faith-flavoured variants | Key events gain versions per faith, changing costs and options | event table | Modal | S | 2 |

## 3.12 Personal adventures: the travelling lord

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| AD-01 | The Journey | The ruler personally rides to a province or court with a retinue. Time passes; a route and events appear; absence affects stability | `G.trip={to,left,ret}` | Me > Journey; map | M | 1 |
| AD-02 | Road encounters | Trip events: robbers, monks, disputes. Choosing to fight opens a small 3D skirmish | `EV`, `ctx.skirmish` | Modal, Battle | M | 1 |
| AD-03 | Great Hunt | Go hunting: events, traits, chance of an injury or an accident for a guest | `ACT`, events | Me | S | 2 |
| AD-04 | Tourney circuit | Enter tournaments in other realms; bracket of duels gives prestige, prizes, marriage offers | `G.tour` | Journey | M | 2 |
| AD-05 | Pilgrimage on the road | Turns the instant button into a real journey with tests, devotion and danger | `G.trip.kind` | Journey | S | 2 |
| AD-06 | Disguised among the people | Walk in disguise in your town; expose corruption or suffer a mugging | `EV` | Journey | S | 3 |
| AD-07 | Personal retinue | Pick a few companions (from court or guests) who help on the road and share danger | `G.trip.ret` | Journey | S | 2 |
| AD-08 | Treasure and rumours | Town rumours lead to a hidden hoard, a lost relic or a forgotten claim | `G.rumour` | Journey | M | 3 |
| AD-09 | Duel for honour | Challenge a rival ruler who insulted you, deciding a dispute with a full commander fight | `ctx.duel`, `ACT` | Realm | S | 2 |
| AD-10 | Regency at home | While travelling, who minds the realm matters: skill changes stability and can spark a coup | uses CO-01, RU-11 | Journey | S | 3 |

## 3.13 Difficulty and game settings

Settings live in `G.opt`, or `localStorage['cs-opt']` when they are per-device (sound, quality, text size).

| ID | Option | One-line behaviour | Data | UI | E | B |
|---|---|---|---|---|---|---|
| SE-01 | Difficulty presets | Page, Lord, King, Legend: sets AI aggression, AI income, plot rate and battle morale edge | `G.opt.diff` | New game, Menu | S | 1 |
| SE-02 | Battle assist and options | Commander assist level, slow-motion in Command view, casualty scale, friendly fire on or off | `G.opt.b*` | Menu, Battle | S | 1 |
| SE-03 | Quality and battery | Auto, Low to High, frame cap, reduced effects | `cs-opt` | Menu | S | 1 |
| SE-04 | Sound | Master, battle, mute | `cs-opt` | Menu | S | 2 |
| SE-05 | Save slots and backup | 3 slots plus export and import as a text code | `crown-steel-save-3-*` | Menu | M | 1 |
| SE-06 | Inbox filters | Decide which events pause time and which go to Inbox | `G.opt.pause` | Menu | S | 2 |
| SE-07 | Text size | Small, Normal, Large for phone reading | `cs-opt` | Menu | S | 2 |
| SE-08 | Iron crown mode | Single save slot, no reload; recorded on the house record | `G.opt.iron` | New game | S | 3 |
| SE-09 | House record | A hall of past rulers with deeds and ends, surviving across new games | `localStorage` | Menu | S | 3 |
| SE-10 | Guided first game | Optional contextual hints for each new system the first time it unlocks | `cs-seen` | Inbox | M | 2 |

---

# 4. BUILD ORDER

Order within a release: Foundations first, then the Battle Milestones alongside Batches. Battle and catalogue work touch different parts of the file and can proceed in parallel.

## 4.1 Release plan

| Release | Contains | Player sees |
|---|---|---|
| **R1: Living foundations** | F1-F6, BM1, BM2 and **Batch 1** | A new 3D battle view, a deep new option set, a usable phone menu |
| **R2: The real field** | BM3, BM4 and **Batch 2** | Terrain, weather, sound, personal combat with blocking; family and faith gain depth |
| **R3: Consequences** | BM5, BM6 and **Batch 3** | Wounds, capture, 3D sieges; intrigue, rivals, trade, law |
| **R4: Grand layer** | **Batch 4** | Second army, governments, grand campaigns |

Note: AR-01 uses BM1. RU-01 and CO-06 appear in Batch 1 but draw on battle results. Until BM5 they run from `autoResolve` and the 2D `cmdDown`, then upgrade automatically to BM5 data.

### Batch 1 (37 items)

**Character and house**
RU-01 Wounds and scars · RU-02 Sword drill · RU-04 Trait pack · FA-01 Children with substance · FA-02 Education · FA-03 Choose your heir

**Court and law**
CO-01 Council that governs · CO-02 Appoint and dismiss · CO-04 Petitions day · CO-06 Dungeon and prisoners · LA-01 Succession laws · LA-03 Royal Reach · LA-04 Levy service

**World and economy**
DI-01 Bad Name and coalitions · DI-02 Real call to arms · DI-03 Peace with terms · EC-02 Building roster · EC-03 Moneylenders · EC-04 Province unrest

**Army and war**
AR-01 New troop types · AR-02 Veteran regiments · AR-03 Mercenary market · AR-04 Supply and attrition · AR-05 Muster time · WA-01 Siege options · WA-02 Scouting · WA-04 Pursuit · WA-06 Ransom table

**Intrigue, stories and settings**
SC-01 Spy network · SC-02 Incite revolt · EV-01 First event pack · AD-01 The Journey · AD-02 Road encounters · SE-01 Difficulty presets · SE-02 Battle assist and options · SE-03 Quality and battery · SE-05 Save slots and backup

Why these: they make the existing systems real (a council that governs, heirs who matter), give conquest an opponent (Bad Name), give war a logistics game (supply, sieges, scouting), give the player a personal thread (Journey, duels and wounds), and make the game safe to grow (saves, difficulty, settings).

### Batch 2

RU-03 · RU-05 · RU-06 · RU-07 · RU-08 · RU-10 · FA-04 · FA-05 · FA-08 · FA-09 · FA-11 · FA-13 · CO-03 · CO-05 · CO-07 · CO-09 · CO-10 · CO-11 · DI-04 · DI-05 · DI-06 · EC-05 · EC-06 · EC-08 · RE-01 · RE-03 · RE-04 · RE-05 · RE-08 · LA-05 · LA-06 · LA-08 · AR-07 · AR-08 · AR-09 · AR-11 · AR-12 · WA-05 · WA-07 · WA-08 · WA-11 · SC-04 · SC-05 · SC-07 · SC-09 · EV-02 · EV-03 · EV-08 · AD-03 · AD-04 · AD-05 · AD-07 · AD-09 · SE-04 · SE-06 · SE-07 · SE-10 · LA-02 · RE-02 · AR-06 · EC-01 · SC-03 · WA-03

### Batch 3

RU-09 · RU-11 · FA-06 · FA-07 · FA-10 · CO-08 · DI-07 · DI-08 · DI-09 · DI-10 · DI-11 · EC-07 · EC-09 · EC-10 · EC-11 · RE-06 · RE-09 · RE-10 · RE-11 · LA-09 · LA-10 · AR-10 · AR-13 · AR-15 · WA-10 · SC-06 · SC-08 · SC-10 · EV-04 · EV-05 · EV-06 · AD-06 · AD-08 · AD-10 · SE-08 · SE-09

### Batch 4

FA-12 · RE-07 · LA-07 · AR-14 · WA-09 · EV-07

## 4.2 Keeping the phone UI usable

Today's facts: on a phone `#panel` collapses to a 58 px strip and opens to `min(52vh,460px)`. Six tabs already scroll sideways and `pCourt` is one very long scroll. Adding more would make it unusable.

**Rule: the player should never see a long list of buttons. They see their situation, then a small number of next steps.**

### Five tabs replace six

The tab bar has exactly five items, never scrolling, minimum 44 px high. Sub-tabs appear as a sticky chip row at the top of the body.

| Tab | Sub-tabs | Holds (`pCourt` etc. are split here) |
|---|---|---|
| **Me** (אני) | Ruler · Family · Council · Dungeon · Journey | ruler, family, council, personal actions |
| **Realm** (ממלכה) | Treasury · Laws · Faith · Provinces | economy, law, religion, estates |
| **World** (עולם) | Neighbours · Spies · Vassals | diplomacy, schemes |
| **Army** (צבא) | Forces · Recruit · Wars | today's Army and War, plus sieges |
| **Inbox** (דואר) | Needs You · Chronicle | petitions, offers, and the log. Badge shows count |

Tapping a province on the map opens a compact **Province card** at sheet height 1 (see below), with the 3 best contextual actions and "More". It replaces today's `prov` tab.

### Three sheet heights

Replace the current binary toggle:

1. **Peek** 58 px plus up to one line: only tabs and one status line.
2. **Half** `52vh`: normal browsing, map still visible.
3. **Full** `92vh`: any complex action. Dragging the handle or tapping an action that needs room moves to it.

`resizeMap` is called only on settle.

### Interaction rules for the builder

1. **Cards, not walls.** Each sub-tab is a small number of cards. A card shows at most **4 primary buttons**. More go behind "More actions" in an **action sheet**.
2. **Hide what cannot be done.** Locked options collapse to a single "3 more unlock later" row with reasons on tap. Disabled-but-relevant options remain, with the existing long-press tooltip telling why.
3. **Progressive reveal.** New systems appear only when relevant: Dungeon only once someone is captured, Vassals only when you have one. Each new system's first appearance triggers one short hint in Inbox.
4. **Inbox calms the modal storm.** Only urgent decisions pause the game with a modal (war, ruler death, plot revealed, battle). Everything else waits in Inbox. Time keeps running if the player wishes (SE-06).
5. **Action sheets do the work.** Anything needing several choices (peace terms, a scheme, education, a law change) opens one full-height sheet with a single confirm button at the thumb position. Never nest modals.
6. **Top chips stay few.** Show at most 4 of: gold, stability, prestige, army and Bad Name. Others live in Realm > Treasury. Tapping a chip explains it, using the existing tooltip system.
7. **"What should I do?"** Inbox pins up to three suggestions computed from state ("Your treasury is falling", "Your heir has no tutor", "Your army has 2 months of supply").
8. **Touch targets** at least 44 px, gaps 8 px. RTL flows throughout. No hover-only information, since most players have no hover.
9. **Remember position.** Keep tab, sub-tab, scroll position and open accordions in `G.ui` (or module variable); renders must not jump the scroll (preserve current behaviour).
10. **Performance.** `renderPanel` re-renders the whole body; keep each sub-tab small and render only the active one. Avoid running it more often than today's monthly and 10-day cadences.

Battle HUD follows the same philosophy: combat pad and joystick own the thumbs, group chips are a single row, orders collapse to one tray row, and detail appears only for the selected group.

## 4.3 Definition of done for every release

- Old saves load, migrate, and play on. Test with a saved game from commit `18d3a19`.
- A queued event survives reload and its choices work (defect 1 regression test).
- Every new option changes at least one number the game actually uses. Prove it in the `quality-checker` pass; no decorative buttons.
- Save JSON at or below 1.5 MB after 100 game years with all new systems active. Record the size.
- Phone check at real portrait size: no overlap with the sheet, tabs or safe areas, and Hebrew reads correctly.
- 30 fps on the reference phone for full battles (R1 onward), measured on a real device or the closest available with results recorded.

## 4.4 Tuning sheet (what to measure)

"Broken" is defined now, so it is recognised when it happens.

| Metric | Healthy | Broken |
|---|---|---|
| Battle length | 3-6 minutes | Over 9, or a typical battle ending under 90 s |
| Hills matter | A 30-point win-rate swing or more for holding the high ground in equal fights (`BS.autoRun`) | Under 10 points |
| Cavalry vs a formed hedge from the front | Charge is repulsed at least 80% of the time | Under 50% |
| Auto vs personal play | Personal play wins about 10-20 points more often than Auto | Auto better, or personal over 40 points better |
| Gold flow, mid-game | Treasury comfortably funds 2 of 3 of army, building, schemes | Infinite gold or constant debt |
| Bad Name | A conquest pace of roughly 1 province a year triggers a coalition | Never triggers, or triggers after a single war |
| Supply | A 15,000-man winter march loses a visible 10-25% | No effect or total loss |
| Inheritance | A good ruler's education changes the heir's outcome | Stats ignore the education chosen |
| Save size | Under 1.5 MB at year 100 | Over 3 MB |
