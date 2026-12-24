"""Roma Aeterna stage 4: Roman council names and the Legacy of the Julii.

- Council: the vanilla council file is copied and ONE extra triggered_desc is put first in the
  `name` of five positions; it only fires for rulers of Roman culture.
- Legacy: a new dynasty legacy track, shown only to the Julian dynasty (roma_dyn_iulii).
"""
import os, re, shutil
import pdx

G = pdx.GAME

COUNCIL = {
    "councillor_chancellor": ("Consul", "Consul's"),
    "councillor_marshal": ("Magister Militum", "Magister Militum's"),
    "councillor_steward": ("Quaestor", "Quaestor's"),
    "councillor_spymaster": ("Frumentarius", "Frumentarius'"),
    "councillor_court_chaplain": ("Pontifex", "Pontifex's"),
}


def council(OUT, write, loc):
    rel = "common/council_positions/00_council_positions.txt"
    text = pdx.read(os.path.join(G, rel))
    for pos, (name, poss) in COUNCIL.items():
        start = re.search(rf"(?m)^﻿?{pos} = \{{", text).start()
        n = text.index("\tname = {", start)
        fv = text.index("first_valid = {", n)
        assert fv - n < 40, pos                      # the first_valid really is the name's
        ins = text.index("\n", fv) + 1
        branch = ("\t\t\ttriggered_desc = {  # Roma Aeterna\n"
                  "\t\t\t\ttrigger = { culture = culture:roman }\n"
                  f"\t\t\t\tdesc = roma_{pos}\n"
                  "\t\t\t}\n")
        text = text[:ins] + branch + text[ins:]
        loc[f"roma_{pos}"] = name
        loc[f"roma_{pos}_possessive"] = poss
    write(rel, text)


PERKS = [
    ("Heirs of Venus", "Descended from Aeneas and the goddess herself.",
     "monthly_prestige_gain_mult = 0.15\n\t\tmonthly_dynasty_prestige_mult = 0.1"),
    ("Caesar's Legions", "The legions remember who led them.",
     "heavy_infantry_damage_mult = 0.15\n\t\theavy_infantry_toughness_mult = 0.15"),
    ("Clementia Caesaris", "Mercy to the defeated wins friends in every province.",
     "vassal_opinion = 10\n\t\tgeneral_opinion = 5"),
    ("Orator and Scholar", "A Julian is taught to speak in the Forum and to write history.",
     "diplomacy = 2\n\t\tlearning = 2"),
    ("Divine Lineage", "The Julii stand above other families, close to the gods.",
     "monthly_prestige = 1\n\t\tdynasty_opinion = 15\n\t\tvassal_opinion = 5"),
]


def legacy(OUT, write, loc):
    track = "roma_julii_legacy_track"
    write(f"common/dynasty_legacies/roma_aeterna_legacies.txt",
          f"{track} = {{\n\tis_shown = {{ dynasty = dynasty:roma_dyn_iulii }}\n}}\n")
    loc[f"{track}_name"] = "Legacy of the Julii"
    loc[f"{track}_desc"] = "The glory of the gens Julia, heirs of Aeneas and Venus"
    txt = ""
    for i, (name, desc, mods) in enumerate(PERKS, 1):
        key = f"roma_julii_legacy_{i}"
        txt += (f"{key} = {{\n\tlegacy = {track}\n\n\tcharacter_modifier = {{\n\t\tname = {key}_name\n"
                f"\t\t{mods}\n\t}}\n")
        if i == 1:
            txt += ("\n\tai_chance = {\n\t\tvalue = 11\n\t\tif = {\n\t\t\tlimit = { can_start_new_legacy_track_trigger = no }\n"
                    "\t\t\tmultiply = 0\n\t\t}\n\t}\n")
        txt += "}\n\n"
        loc[f"{key}_name"] = name
        loc[f"{key}_desc"] = desc
    write("common/dynasty_perks/roma_aeterna_dynasty_perks.txt", txt)
    # icons: the track uses the Glory pictures
    for sub in ("icons/dynasty", "illustrations/legacy_tracks"):
        dst = os.path.join(OUT, "gfx", "interface", sub, track + ".dds")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy(os.path.join(G, "gfx", "interface", sub, "glory_legacy_track.dds"), dst)


def run(OUT, write, loc):
    council(OUT, write, loc)
    legacy(OUT, write, loc)
