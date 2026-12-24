"""Stage 5: a special heritage for every realm of 52 BC.

Each realm gets: a heritage bonus (given at the 52 BC start, or by a decision in older saves),
its own troop type(s), and its own historical decision(s). Egypt also gets the Ptolemaic treasury and army.
"""
import os, re, glob
import pdx
from data import WORLD, GAUL_TRIBES

G = pdx.GAME


def tribes(r):
    return list(WORLD[r]["tribes"])


# realm -> titles whose holder owns the heritage, name, heritage bonus, description
REALMS = {
    "egypt": (["k_egypt"], "Heritage of the Ptolemies",
              dict(domain_tax_mult=0.3, levy_size=0.3, build_gold_cost=-0.15, monthly_prestige=1, stewardship=2),
              "The Nile feeds half the world, and Alexandria is its richest city. The house of Ptolemy rules the oldest kingdom on earth."),
    "parthia": (["e_persia"], "Heritage of the Arsacids",
                dict(heavy_cavalry_damage_mult=0.15, desert_advantage=4, movement_speed=0.1, martial=1),
                "Masters of the Iranian plateau. Their armoured lancers and mounted archers destroyed Crassus at Carrhae only a year ago."),
    "armenia": (["k_armenia"], "Heritage of the Artaxiads",
                dict(mountains_advantage=5, hills_advantage=3, light_cavalry_damage_mult=0.1, diplomacy=1),
                "A mountain kingdom between Rome and Parthia. Under Tigranes the Great it was briefly the mightiest power of the East."),
    "judea": (["k_jerusalem"], "Heritage of the Hasmoneans",
              dict(monthly_piety=1, defender_advantage=4, stewardship=1, learning=1),
              "The house of the Maccabees, priests and kings at once, guards the Temple of Jerusalem."),
    "nabataea": (["d_oultrejourdain"], "Heritage of Petra",
                 dict(domain_tax_mult=0.2, desert_advantage=6, camel_cavalry_damage_mult=0.15, stewardship=1),
                 "From their rock city of Petra the Nabataeans control the caravans of incense and spice crossing Arabia."),
    "numidia": (["k_tahert"], "Heritage of Masinissa",
                dict(light_cavalry_damage_mult=0.25, movement_speed=0.1, martial=1),
                "Numidian horsemen ride without bridle or saddle and are the finest light cavalry in the world."),
    "mauretania": (["k_maghreb"], "Heritage of the Mauri",
                   dict(skirmishers_damage_mult=0.15, mountains_advantage=3, diplomacy=1),
                   "The kings of the far west, beneath the Atlas mountains, where Africa meets the Ocean."),
    "germania": (tribes("germania"), "Heritage of the Germani",
                 dict(heavy_infantry_damage_mult=0.15, forest_advantage=6, levy_size=0.15, prowess=2),
                 "Wild tribes of the forests beyond the Rhine. Even Rome fears their warriors."),
    "britannia": (tribes("britannia"), "Heritage of the Britons",
                  dict(light_cavalry_damage_mult=0.15, wetlands_advantage=4, monthly_piety=0.5),
                  "An island at the edge of the world. Its warriors still fight from chariots, and its druids are the wisest in the Celtic world."),
    "dacia": (["k_dacia"] + tribes("dacia"), "Heritage of Burebista",
              dict(heavy_infantry_damage_mult=0.15, mountains_advantage=5, forest_advantage=3),
              "Burebista has united the Dacians and Getae into one kingdom, guarded by the Carpathian mountains."),
    "thrace": (["d_thrace", "d_philippopolis"], "Heritage of the Odrysians",
               dict(skirmishers_damage_mult=0.2, hills_advantage=4, domain_tax_mult=0.1),
               "The Odrysian kings of Thrace are famous for their gold, their horses and their light-armed peltasts."),
    "galatia": (["d_bucellaria", "d_anatolia", "d_armeniac"], "Heritage of the Galatians",
                dict(heavy_infantry_damage_mult=0.1, knight_effectiveness_mult=0.15, prowess=2),
                "Celts who crossed into Asia two centuries ago and carved out a realm in the heart of Anatolia."),
    "pontus": (["d_chaldia", "d_sebasteia"], "Heritage of Mithridates",
               dict(heavy_cavalry_damage_mult=0.15, domain_tax_mult=0.1, intrigue=1),
               "Mithridates the Great fought Rome for forty years. His son still rules the Black Sea coast and dreams of his father's empire."),
    "cappadocia": (["d_cappadocia", "d_charsianon"], "Heritage of Cappadocia",
                   dict(light_cavalry_damage_mult=0.15, hills_advantage=3, diplomacy=2),
                   "A land of high plateaus and famous horses, whose kings survive by staying friends with Rome."),
    "gaul": (list(GAUL_TRIBES), "Heritage of the Gauls",
             dict(heavy_cavalry_damage_mult=0.15, forest_advantage=4, prowess=2),
             "The proud tribes of Gaul. Their noble horsemen are feared, and their druids meet each year in the land of the Carnutes."),
}

# realm -> [(key, name, vanilla template, flavor)]
MAA = {
    "egypt": [("egypt_phalanx", "Ptolemaic Phalangites", "pikemen_unit",
               "Macedonian-style pikemen with six-metre sarissas, the core of the Ptolemaic army."),
              ("egypt_elephants", "Ptolemaic War Elephants", "war_elephant",
               "African elephants brought down the Nile and trained for war since the days of Ptolemy II.")],
    "parthia": [("parthia_cataphracts", "Parthian Cataphracts", "cataphract",
                 "Riders and horses covered in scale armour, charging with the heavy lance."),
                ("parthia_horse_archers", "Parthian Horse Archers", "horse_archers",
                 "They shoot while riding away: the famous Parthian shot.")],
    "armenia": [("armenia_ayrudzi", "Armenian Noble Cavalry", "ayrudzi",
                 "The mounted nobility of Armenia, brave and well armoured.")],
    "judea": [("judea_guard", "Hasmonean Guard", "shomer",
               "The household troops of the priest-kings of Jerusalem.")],
    "nabataea": [("nabataea_camels", "Nabataean Camel Riders", "camel_rider",
                  "Desert riders who know every well between Petra and the Red Sea.")],
    "numidia": [("numidia_cavalry", "Numidian Cavalry", "light_horsemen",
                 "Bareback javelin riders, fast as the wind. Hannibal won his greatest battles with them.")],
    "mauretania": [("mauretania_javelins", "Mauri Javelinmen", "light_footmen",
                    "Light warriors of the Atlas who rain javelins on the enemy and vanish.")],
    "germania": [("germania_warband", "Germanic Warband", "armored_footmen",
                  "Chosen warriors with the framea spear who fight around their chieftain to the death.")],
    "britannia": [("britannia_chariots", "British War Chariots", "light_horsemen",
                   "Chariots that race along the battle line, throw javelins and carry warriors into the fight.")],
    "dacia": [("dacia_falxmen", "Dacian Falxmen", "armored_footmen",
               "Warriors with the falx, a curved two-handed blade that cuts through shields and helmets.")],
    "thrace": [("thrace_peltasts", "Thracian Peltasts", "light_footmen",
                "Javelin men with light crescent shields, the original peltasts copied by all Greece.")],
    "galatia": [("galatia_swordsmen", "Galatian Swordsmen", "armored_footmen",
                 "Celtic swordsmen of Anatolia. Kings across the East hire them as bodyguards.")],
    "pontus": [("pontus_chariots", "Pontic Scythed Chariots", "armored_horsemen",
                "Chariots with blades on their wheels that cut through enemy ranks.")],
    "cappadocia": [("cappadocia_horsemen", "Cappadocian Horsemen", "light_horsemen",
                    "Riders on the famous horses of the Cappadocian plateau.")],
    "gaul": [("gaul_cavalry", "Gallic Noble Cavalry", "armored_horsemen",
              "The mounted nobles of Gaul. Even Caesar hires them for his own army.")],
}

# realm -> [(key, name, desc, cost, extra effect, bonus name, bonus)]
DECISIONS = {
    "egypt": [
        ("pharaoh", "Crowned at Memphis", "Travel to ancient Memphis and be crowned Pharaoh by the priests of Ptah, like the kings of old.",
         "prestige = 300", "", "Living Horus", dict(monthly_piety=1, vassal_opinion=10)),
        ("library", "Enrich the Library of Alexandria", "Buy every book in the known world for the great Library and invite scholars from Athens and Rhodes.",
         "gold = 300", "", "Patron of the Library", dict(learning=3, monthly_lifestyle_xp_gain_mult=0.2)),
    ],
    "parthia": [("carrhae", "The Standards of Crassus", "Display the eagles taken from Crassus' legions at Carrhae in the royal palace.",
                 "prestige = 200", "", "Victor of Carrhae", dict(monthly_prestige=2, martial=2))],
    "armenia": [("tigranes", "Glory of Tigranes", "Rebuild Tigranocerta, the great city of Tigranes, and restore the pride of Armenia.",
                 "gold = 250", "", "Glory of Tigranes", dict(monthly_prestige=1.5, domain_limit=1, vassal_opinion=5))],
    "judea": [("temple", "High Priest and King", "Lead the great sacrifice at the Temple as both High Priest and ruler of Judea.",
               "piety = 200", "", "High Priest of the Temple", dict(monthly_piety_gain_mult=0.2, same_faith_opinion=10, vassal_opinion=5))],
    "nabataea": [("incense", "The Incense Road", "Send great caravans of frankincense and myrrh from Arabia through Petra to the sea.",
                  "gold = 150", "", "Lords of the Incense Road", dict(domain_tax_mult=0.15, monthly_prestige=1))],
    "numidia": [("masinissa", "Legacy of Masinissa", "Call every Numidian tribe to ride under one king, as in the days of Masinissa.",
                 "prestige = 200", "", "Legacy of Masinissa", dict(levy_size=0.2, monthly_prestige=1))],
    "mauretania": [("friend", "Friend of the Roman People", "Send gifts to Rome and be named Friend of the Roman People.",
                    "prestige = 150", "ROME", "Friend of Rome", dict(vassal_opinion=5, monthly_prestige=1))],
    "germania": [("thing", "Call the Thing", "Summon the free warriors of the tribe to the great assembly under the sacred oaks.",
                  "prestige = 150", "", "Voice of the Thing", dict(vassal_opinion=10, levy_reinforcement_rate=0.25))],
    "britannia": [("mona", "The Druids of Mona", "Send gifts to the sacred island of Mona, where the druids of all Britain are trained.",
                   "piety = 150", "", "Blessed by Mona", dict(learning=2, monthly_piety_gain_mult=0.2))],
    "dacia": [("deceneus", "Reforms of Deceneus", "Follow the high priest Deceneus: tear up the vineyards and teach the people discipline and sobriety.",
               "piety = 150", "", "Reforms of Deceneus", dict(stress_gain_mult=-0.15, stewardship=2, vassal_opinion=5))],
    "thrace": [("gold", "Gold of the Odrysians", "Open the royal treasuries and the gold mines of the Rhodope mountains.",
                "prestige = 150", "add_gold = 250", "Odrysian Splendour", dict(monthly_prestige=1))],
    "galatia": [("council", "Council of Drunemeton", "Gather the twelve tetrarchs and three hundred elders at the sacred oak grove of Drunemeton.",
                 "prestige = 150", "", "Council of Drunemeton", dict(vassal_opinion=10, diplomacy=1))],
    "pontus": [("mithridates", "Heir of Mithridates", "Claim your father's lost lands. Cappadocia was once ruled from Pontus.",
                "prestige = 250", "add_pressed_claim = title:d_cappadocia", "Heir of Mithridates", dict(martial=2, monthly_prestige=1))],
    "cappadocia": [("friend", "Philoromaios", "Take the title Philoromaios, 'Friend of the Romans', and place your kingdom under Rome's protection.",
                    "prestige = 150", "ROME", "Philoromaios", dict(vassal_opinion=5, monthly_prestige=1))],
    "gaul": [("carnutes", "Assembly of the Carnutes", "Join the yearly assembly of all the druids of Gaul in the sacred forest of the Carnutes.",
              "piety = 150", "", "Blessed by the Druids", dict(monthly_piety=1, vassal_opinion=5))],
}

ROME_FRIEND = """if = {
			limit = { exists = title:e_italy.holder }
			title:e_italy.holder = { add_opinion = { target = root modifier = respect_opinion opinion = 30 } }
			add_opinion = { target = title:e_italy.holder modifier = respect_opinion opinion = 30 }
		}"""

EGYPT_TREASURY = """if = {
			limit = { NOT = { title:k_egypt = { has_variable = roma_ptolemaic_treasury } } }
			title:k_egypt = { set_variable = roma_ptolemaic_treasury }
			add_gold = 1500
			spawn_army = {
				name = roma_army_ptolemies
				uses_supply = yes
				inheritable = yes
				men_at_arms = { type = roma_maa_egypt_phalanx stacks = 40 }
				men_at_arms = { type = roma_maa_egypt_elephants stacks = 4 }
				location = capital_province
			}
		}"""


def mod_block(key, d, icon):
    lines = "".join(f"\t{k} = {v}\n" for k, v in d.items())
    return f"{key} = {{\n\ticon = {icon}\n{lines}}}\n\n"


def has_any(titles):
    return "OR = { " + " ".join(f"has_title = title:{t}" for t in titles) + " }"


def run(OUT, write, loc, block_span):
    mods, decs, maa = "", "", ""
    start = ""
    # ------------------------------------------------ troops
    vanilla = "".join(pdx.read(f) for f in glob.glob(os.path.join(G, "common/men_at_arms_types/*.txt")))
    AT = {}
    for f in glob.glob(os.path.join(G, "common/scripted_values/*.txt")) + \
             glob.glob(os.path.join(G, "common/men_at_arms_types/*.txt")) + \
             glob.glob(os.path.join(G, "common/script_values/*.txt")):
        AT.update(re.findall(r"^@(\w+)\s*=\s*(\S+)", pdx.read(f), re.M))
    for r, units in MAA.items():
        for key, name, tpl, flavor in units:
            s, e = block_span(vanilla, tpl)
            b = vanilla[s:e].replace(f"{tpl} = {{", f"roma_maa_{key} = {{", 1)
            if "can_recruit" in b:
                c1, c2 = block_span(b, "can_recruit")
                b = b[:c1] + f"can_recruit = {{ has_character_modifier = roma_heritage_{r} }}" + b[c2:]
            else:
                b = b.replace("{", f"{{\n\tcan_recruit = {{ has_character_modifier = roma_heritage_{r} }}", 1)
            if not re.search(r"^\s*icon = ", b, re.M):
                typ = re.search(r"^\s*type = (\S+)", b, re.M).group(1)
                b = b.replace("{", f"{{\n\ticon = {typ}", 1)
            if tpl in ("pikemen_unit", "light_horsemen", "light_footmen", "armored_footmen", "armored_horsemen"):
                b = re.sub(r"^(\s*(?:damage|toughness) = )(\d+)",
                           lambda m: m.group(1) + str(round(int(m.group(2)) * 1.25)), b, count=2, flags=re.M)
            b = re.sub(r"@(\w+)", lambda m: AT[m.group(1)], b)
            b = re.sub(r"^\s*holy_order_fallback = yes\n", "", b, flags=re.M)
            maa += b + "\n\n"
            loc[f"roma_maa_{key}"] = name
            loc[f"roma_maa_{key}_flavor"] = flavor
    write("common/men_at_arms_types/roma_aeterna_maa_realms.txt", maa)

    # ------------------------------------------------ heritage + decisions
    for r, (titles, hname, bonus, hdesc) in REALMS.items():
        hk = f"roma_heritage_{r}"
        mods += mod_block(hk, bonus, "prestige_positive")
        loc[hk] = hname
        loc[f"{hk}_desc"] = hdesc
        units = ", ".join(n for _, n, _, _ in MAA.get(r, []))
        extra = EGYPT_TREASURY if r == "egypt" else ""
        decs += f"""roma_heritage_{r}_decision = {{
	picture = {{ reference = "gfx/interface/illustrations/decisions/decision_realm.dds" }}
	desc = roma_heritage_{r}_decision_desc
	selection_tooltip = roma_heritage_{r}_decision_tooltip
	decision_group_type = major
	ai_check_interval = 60

	is_shown = {{
		{has_any(titles)}
		NOT = {{ has_character_modifier = {hk} }}
	}}
	effect = {{
		add_character_modifier = {hk}
		{extra}
	}}
	ai_will_do = {{ base = 100 }}
}}

"""
        loc[f"roma_heritage_{r}_decision"] = f"Embrace the {hname}"
        loc[f"roma_heritage_{r}_decision_desc"] = hdesc
        loc[f"roma_heritage_{r}_decision_tooltip"] = (f"Gain the {hname} and unlock: {units}." +
                                                     (" The Ptolemaic treasury (1,500 gold) and army also join you, once." if r == "egypt" else ""))
        loc[f"roma_heritage_{r}_decision_confirm"] = "So it shall be"

        # 52 BC start: every holder gets the heritage at once
        for t in titles:
            start += (f"\t\t\ttitle:{t}.holder ?= {{ if = {{ limit = {{ NOT = {{ has_character_modifier = {hk} }} }} "
                      f"add_character_modifier = {hk} }} }}\n")
        if r == "egypt":
            start += "\t\t\ttitle:k_egypt.holder ?= { " + EGYPT_TREASURY.replace("\n", " ") + " }\n"

        for key, name, desc, cost, eff, bname, bdict in DECISIONS[r]:
            dk = f"roma_{r}_{key}"
            mods += mod_block(dk, bdict, "prestige_positive")
            loc[dk] = bname
            loc[f"{dk}_desc"] = desc
            eff = ROME_FRIEND if eff == "ROME" else eff
            decs += f"""{dk}_decision = {{
	picture = {{ reference = "gfx/interface/illustrations/decisions/decision_dynasty_house.dds" }}
	desc = {dk}_decision_desc
	selection_tooltip = {dk}_decision_tooltip
	decision_group_type = major
	ai_check_interval = 120

	is_shown = {{
		has_character_modifier = {hk}
		NOT = {{ has_character_flag = {dk}_done }}
	}}
	cost = {{ {cost} }}
	effect = {{
		add_character_flag = {dk}_done
		add_character_modifier = {dk}
		{eff}
	}}
	ai_will_do = {{ base = 50 }}
}}

"""
            loc[f"{dk}_decision"] = name
            loc[f"{dk}_decision_desc"] = desc
            loc[f"{dk}_decision_tooltip"] = f"Gain {bname}."
            loc[f"{dk}_decision_confirm"] = "So it shall be"

    write("common/modifiers/roma_aeterna_modifiers_realms.txt", mods)
    decs += """roma_ask_lover_marry_decision = {
	picture = { reference = "gfx/interface/illustrations/decisions/decision_dynasty_house.dds" }
	desc = roma_ask_lover_marry_decision_desc
	selection_tooltip = roma_ask_lover_marry_decision_tooltip
	decision_group_type = major
	ai_check_interval = 0

	is_shown = {
		is_ai = no
		is_married = no
		any_relation = { type = lover is_married = yes }
	}
	is_valid = {
		custom_description = {
			text = roma_lover_loves_you
			any_relation = {
				type = lover
				is_married = yes
				opinion = { target = root value >= 50 }
			}
		}
	}
	cost = { prestige = 200 }
	effect = {
		random_relation = {
			type = lover
			limit = { is_married = yes opinion = { target = root value >= 50 } }
			save_scope_as = roma_lover
		}
		scope:roma_lover = {
			primary_spouse = { save_scope_as = roma_old_spouse }
			add_prestige = -300
			divorce = scope:roma_old_spouse
		}
		scope:roma_old_spouse = {
			add_opinion = { target = scope:roma_lover modifier = angry_opinion opinion = -80 }
			add_opinion = { target = root modifier = angry_opinion opinion = -80 }
		}
		marry = scope:roma_lover
	}
	ai_will_do = { base = 0 }
}

"""
    loc.update({
        "roma_ask_lover_marry_decision": "Ask Your Lover to Marry You",
        "roma_ask_lover_marry_decision_desc": "Your lover is bound to another. Ask them to leave their spouse and marry you instead.",
        "roma_ask_lover_marry_decision_tooltip": "Your lover divorces their spouse (losing 300 prestige) and marries you. The old spouse will hate you both.",
        "roma_ask_lover_marry_decision_confirm": "Marry me",
        "roma_lover_loves_you": "Your married lover must like you very much (opinion 50 or more)",
    })
    write("common/decisions/roma_aeterna_decisions_realms.txt", decs)
    loc["roma_army_ptolemies"] = "Army of the Ptolemies"
    return start
