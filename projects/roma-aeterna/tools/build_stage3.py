"""Stage 3: decisions, Roman conquest war, historical events, Senate, triumphs, Julian dynasty."""
import os, re
import pdx

G = pdx.GAME


def ev(eid, title, desc, theme, options, immediate="", trigger="", portrait="root"):
    opts = ""
    for name, eff in options:
        opts += f"\toption = {{\n\t\tname = roma.{eid}.{name}\n\t\t{eff}\n\t}}\n"
    return f"""roma.{eid} = {{
	type = character_event
	title = roma.{eid}.t
	desc = roma.{eid}.desc
	theme = {theme}
	left_portrait = {{ character = {portrait} animation = personality_bold }}
	{('trigger = { ' + trigger + ' }') if trigger else ''}
	{('immediate = { ' + immediate + ' }') if immediate else ''}
{opts}}}

"""


def run(OUT, write, loc, block_span):
    # ---------------------------------------------------------- war reason: Roman conquest
    text = pdx.read(os.path.join(G, "common/casus_belli_types/00_conquest.txt"))
    s, e = block_span(text, "duchy_conquest_cb")
    cb = text[s:e].replace("duchy_conquest_cb = {", "roma_conquest_cb = {", 1)
    a1, a2 = block_span(cb, "allowed_for_character")
    cb = cb[:a1] + """allowed_for_character = {
		culture = culture:roman
		highest_held_title_tier >= tier_kingdom
	}""" + cb[a2:]
    d1, d2 = block_span(cb, "allowed_for_character_display_regardless")
    cb = cb[:d1] + "allowed_for_character_display_regardless = { prestige_level >= 1 }" + cb[d2:]
    v1, v2 = block_span(cb, "valid_to_start")
    cb = cb[:v1] + "valid_to_start = { scope:target = { is_landless_type_title = no } }" + cb[v2:]
    cb = cb.replace('cb_name = "CONQUEST_DUCHY_CB_NAME"', 'cb_name = "roma_conquest_cb"')
    cb = cb.replace("icon = duchy_conquest_cb", "icon = norman_conquest_cb", 1)
    cb = cb.replace("attacker_score_from_occupation_scale = 150", "attacker_score_from_occupation_scale = 200", 1)
    cb = cb.replace("multiply = common_cb_prestige_cost_multiplier",
                    "multiply = common_cb_prestige_cost_multiplier\n\t\t\tmultiply = { value = 0.5 desc = ROMA_CB_LEGION_DISCOUNT }")
    # client kingdom: vassalize a foreign ruler (Roman style)
    vt = pdx.read(os.path.join(G, "common/casus_belli_types/00_vassalization.txt"))
    s, e = block_span(vt, "vassalization_cb")
    vc = vt[s:e].replace("vassalization_cb = {", "roma_client_kingdom_cb = {", 1)
    vc = vc.replace("ai_only_against_neighbors = yes", "", 1)
    a1, a2 = block_span(vc, "allowed_for_character")
    vc = vc[:a1] + """allowed_for_character = {
		culture = culture:roman
		highest_held_title_tier >= tier_kingdom
	}""" + vc[a2:]
    a1, a2 = block_span(vc, "allowed_against_character_display_regardless")
    vc = vc[:a1] + "allowed_against_character_display_regardless = { scope:attacker = { is_landed = yes } }" + vc[a2:]
    a1, a2 = block_span(vc, "allowed_against_character")
    vc = vc[:a1] + """allowed_against_character = {
		scope:defender = {
			top_liege = this
			NOR = {
				any_held_title = { is_holy_order = yes }
				AND = { exists = faith.religious_head faith.religious_head = this }
			}
		}
		scope:attacker.primary_title.tier > scope:defender.primary_title.tier
	}""" + vc[a2:]
    vc = vc.replace("multiply = vassalization_cb_prestige_cost_mulitiplier", "multiply = 0.4", 1)
    vc = vc.replace('cb_name = "VASSALIZATION_CB_NAME"', 'cb_name = "roma_client_kingdom_cb"')
    cb += "\n" + vc
    write("common/casus_belli_types/roma_aeterna_cb.txt", cb + "\n")
    loc.update({"roma_client_kingdom_cb": "Roman Client Kingdom",
                "roma_client_kingdom_cb_desc": "Defeat a foreign king and make him a client of Rome. He keeps his lands, faith and culture, but his realm joins the Empire: he pays you taxes and sends you soldiers."})
    loc["ROMA_CB_LEGION_DISCOUNT"] = "Roman Conquest"
    loc.update({"roma_conquest_cb": "Roman Conquest",
                "roma_conquest_cb_desc": "Rome brings law, roads and legions. Conquer any duchy, even with no shared border. Costs half the prestige of Conquer Duchy, occupied land counts 33% more toward victory, and winning brings a Roman Triumph."})

    # ---------------------------------------------------------- dynasty / triumph modifiers
    write("common/modifiers/roma_aeterna_modifiers_stage3.txt", """roma_divus_iulius = {
	icon = prestige_positive
	monthly_prestige_gain_mult = 0.15
	vassal_opinion = 5
	monthly_piety_gain_mult = 0.1
}

roma_triumph = {
	icon = prestige_positive
	monthly_prestige = 2
	vassal_opinion = 10
	courtier_and_guest_opinion = 10
}

roma_senate_honoured = {
	icon = diplomacy_positive
	vassal_opinion = 10
}

roma_senate_slighted = {
	icon = diplomacy_negative
	vassal_opinion = -10
}
""")
    loc.update({"roma_divus_iulius": "Divus Iulius", "roma_divus_iulius_desc": "This family descends from a god. Its members carry the name of the Divine Julius.",
                "roma_triumph": "Roman Triumph", "roma_triumph_desc": "The city has seen you ride in triumph through its streets, crowned with laurel.",
                "roma_senate_honoured": "The Senate Honoured", "roma_senate_honoured_desc": "The senators feel respected.",
                "roma_senate_slighted": "The Senate Slighted", "roma_senate_slighted_desc": "The senators feel ignored and whisper in the Curia."})

    # ---------------------------------------------------------- decisions
    write("common/decisions/roma_aeterna_decisions.txt", """roma_raise_legions_decision = {
	picture = { reference = "gfx/interface/illustrations/decisions/decision_realm.dds" }
	desc = roma_raise_legions_decision_desc
	selection_tooltip = roma_raise_legions_decision_tooltip
	decision_group_type = roman
	ai_check_interval = 120

	is_shown = {
		has_title = title:e_italy
		NOT = { has_character_flag = roma_legions_raised }
	}
	effect = {
		add_character_flag = roma_legions_raised
		if = {
			limit = { NOT = { has_character_modifier = roma_imperium_romanum } }
			add_character_modifier = roma_imperium_romanum
		}
		spawn_army = {
			name = roma_army_caesar
			uses_supply = yes
			inheritable = yes
			men_at_arms = { type = roma_legionaries stacks = 60 }
			location = capital_province
		}
	}
	ai_will_do = { base = 100 }
}

roma_cross_rubicon_decision = {
	picture = { reference = "gfx/interface/illustrations/decisions/decision_realm.dds" }
	desc = roma_cross_rubicon_decision_desc
	selection_tooltip = roma_cross_rubicon_decision_tooltip
	decision_group_type = roman
	ai_check_interval = 120

	is_shown = {
		culture = culture:roman
		is_independent_ruler = no
		highest_held_title_tier >= tier_duchy
		top_liege = { has_title = title:e_italy }
		NOT = { has_character_flag = roma_crossed_rubicon }
	}
	is_valid = {
		prestige_level >= 2
		martial >= 10
	}
	effect = {
		add_character_flag = roma_crossed_rubicon
		add_pressed_claim = title:e_italy
		add_prestige = 300
		top_liege = { add_opinion = { target = root modifier = angry_opinion opinion = -50 } }
		trigger_event = roma.1
	}
	ai_will_do = {
		base = 0
		modifier = { add = 20 has_trait = ambitious }
		modifier = { add = 30 opinion = { target = top_liege value <= -30 } }
	}
}

roma_divus_iulius_decision = {
	picture = { reference = "gfx/interface/illustrations/decisions/decision_dynasty_house.dds" }
	desc = roma_divus_iulius_decision_desc
	selection_tooltip = roma_divus_iulius_decision_tooltip
	decision_group_type = roman
	ai_check_interval = 120

	is_shown = {
		has_title = title:e_italy
		dynasty = dynasty:roma_dyn_iulii
		NOT = { dynasty = { has_dynasty_modifier = roma_divus_iulius } }
	}
	is_valid = {
		piety_level >= 2
		prestige_level >= 3
	}
	cost = { piety = 500 prestige = 500 }
	effect = {
		dynasty = {
			add_dynasty_modifier = { modifier = roma_divus_iulius }
			add_dynasty_prestige = 500
		}
		trigger_event = roma.6
	}
	ai_will_do = { base = 100 }
}

roma_unite_gaul_decision = {
	picture = { reference = "gfx/interface/illustrations/decisions/decision_found_kingdom.dds" }
	desc = roma_unite_gaul_decision_desc
	selection_tooltip = roma_unite_gaul_decision_tooltip
	decision_group_type = major
	ai_check_interval = 60

	is_shown = {
		culture = culture:gallic
		is_independent_ruler = yes
		NOT = { exists = title:k_france.holder }
	}
	is_valid = {
		prestige_level >= 2
		any_realm_county = { count >= 20 }
	}
	cost = { prestige = 500 }
	effect = {
		get_title = title:k_france
		title:k_france = { set_title_name = roma_name_gallia }
		add_prestige = 1000
	}
	ai_will_do = { base = 100 }
}
""")
    loc.update({
        "roma_raise_legions_decision": "Raise the Legions", "roma_raise_legions_decision_desc": "Call the veteran legions of Rome to the standards.", "roma_raise_legions_decision_tooltip": "Get 6,000 Legionaries and the Imperium Romanum bonuses.", "roma_raise_legions_decision_confirm": "To the standards!",
        "roma_cross_rubicon_decision": "Cross the Rubicon", "roma_cross_rubicon_decision_desc": "Lead your legions across the little river into Italy and claim Rome itself. There is no way back.",
        "roma_cross_rubicon_decision_tooltip": "Claim the Imperium Romanum. The Imperator will never forgive you.",
        "roma_cross_rubicon_decision_confirm": "Alea iacta est!",
        "roma_divus_iulius_decision": "Proclaim Divus Iulius", "roma_divus_iulius_decision_desc": "Have the Senate and the priests declare the founder of our house a god of Rome.",
        "roma_divus_iulius_decision_tooltip": "The Julian family becomes divine: more prestige, piety and loyal vassals for every member.",
        "roma_divus_iulius_decision_confirm": "Make him a god",
        "roma_unite_gaul_decision": "Unite Gaul", "roma_unite_gaul_decision_desc": "The tribes of Gaul have quarrelled for centuries. Bring them under one king before Rome comes.",
        "roma_unite_gaul_decision_tooltip": "Become King of Gallia.", "roma_unite_gaul_decision_confirm": "One Gaul!",
        "roma_name_gallia": "Gallia", "roma_name_gallia_adj": "Gallic",
    })

    # ---------------------------------------------------------- events
    evs = "namespace = roma\n\n"
    evs += ev(1, "Alea Iacta Est", "", "war", [("a", "add_prestige = 100")])
    evs += ev(2, "", "", "war", [("a", "add_prestige = 500\n\t\tadd_character_modifier = { modifier = roma_triumph years = 10 }")])
    evs += ev(3, "", "", "intrigue", [
        ("a", "random = { chance = 50 death = { death_reason = death_murder } }\n\t\tadd_prestige = 200"),
        ("b", "add_prestige = -200\n\t\tadd_stress = 20"),
        ("c", "add_dread = 30\n\t\tadd_character_modifier = { modifier = roma_senate_slighted years = 10 }"),
    ], trigger="is_alive = yes has_title = title:e_italy")
    evs += ev(4, "", "", "war", [
        ("a", "remove_short_term_gold = 100\n\t\tadd_prestige = 400\n\t\tadd_character_modifier = { modifier = roma_triumph years = 5 }"),
        ("b", "add_prestige = 100"),
    ])
    evs += ev(5, "", "", "seduction", [
        ("a", "add_prestige = 200\n\t\tif = { limit = { exists = title:e_italy.holder } title:e_italy.holder = { add_opinion = { target = root modifier = respect_opinion opinion = 40 } } add_opinion = { target = title:e_italy.holder modifier = respect_opinion opinion = 40 } }"),
        ("b", "add_prestige = 50"),
    ], trigger="is_alive = yes has_title = title:k_egypt")
    evs += ev(6, "", "", "faith", [("a", "add_piety = 200")])
    evs += ev(10, "", "", "realm", [
        ("a", "remove_short_term_gold = 50\n\t\tadd_character_modifier = { modifier = roma_senate_honoured years = 2 }"),
        ("b", "add_character_modifier = { modifier = roma_senate_slighted years = 2 }\n\t\tadd_prestige = 50"),
    ], immediate="trigger_event = { id = roma.10 years = 1 }", trigger="is_alive = yes has_title = title:e_italy")
    write("events/roma_aeterna_events.txt", evs)
    loc.update({
        "roma.1.t": "Alea Iacta Est", "roma.1.desc": "At the banks of the Rubicon the legions halt. Beyond it lies Italy, and the law forbids any general to cross with his army. You look at the water for a long moment, then speak: 'The die is cast.'",
        "roma.1.a": "To Rome!",
        "roma.2.t": "Alesia", "roma.2.desc": "Rings of walls around the hill fort, rings of walls facing outward against the relief army. The Gauls broke against them. Their leaders come out and throw down their arms at your feet.",
        "roma.2.a": "Gaul is Roman.",
        "roma.3.t": "The Ides of March", "roma.3.desc": "A soothsayer warns: 'Beware the Ides of March.' Last night your wife dreamt of your death, and today the senators gather in the Theatre of Pompey, many with daggers hidden under their togas.",
        "roma.3.a": "I fear nothing. To the Senate!", "roma.3.b": "Listen to my wife and stay home.", "roma.3.c": "Have the guards seize the plotters.",
        "roma.4.t": "A Roman Triumph", "roma.4.desc": "The war is won. The Senate grants you a triumph: you will ride through Rome in a chariot, your face painted red like Jupiter's, while a slave whispers in your ear: 'Remember, you are mortal.'",
        "roma.4.a": "A grand triumph, with games and gifts for the people!", "roma.4.b": "A modest procession is enough.",
        "roma.5.t": "Cleopatra and Caesar", "roma.5.desc": "Your brother's men hold Alexandria's gates. You could have yourself carried, hidden in a rolled carpet, before the most powerful man in the world, and win Rome to your side.",
        "roma.5.a": "Unroll the carpet before Caesar.", "roma.5.b": "Egypt needs no Roman master.",
        "roma.6.t": "Divus Iulius", "roma.6.desc": "A comet blazed over Rome for seven days. The people say it is the soul of the great Julius rising to the gods. A temple will be built in the Forum, and every Julian is now the child of a god.",
        "roma.6.a": "Our house is divine.",
        "roma.10.t": "The Senate Assembles", "roma.10.desc": "The senators gather in the Curia. They expect to be consulted, honoured and paid. Ignore them, and the whispers begin.",
        "roma.10.a": "Honour the Senate with offices and gifts.", "roma.10.b": "Rome is ruled by the Imperator, not by old men.",
    })
    return """
			character:roma_caesar ?= { if = { limit = { is_alive = yes } trigger_event = { id = roma.3 days = { 700 1500 } } trigger_event = { id = roma.10 days = 120 } } }
			character:roma_cleopatra ?= { if = { limit = { is_alive = yes } trigger_event = { id = roma.5 days = { 60 240 } } } }
"""


WAR_ON_ACTION = """
on_war_won_attacker = {
	on_actions = { roma_aeterna_war_won }
}

roma_aeterna_war_won = {
	effect = {
		scope:attacker = {
			if = {
				limit = { culture = culture:roman }
				if = {
					limit = { scope:defender = { culture = culture:gallic } }
					trigger_event = { id = roma.2 days = 1 }
				}
				else = {
					trigger_event = { id = roma.4 days = 1 }
				}
			}
		}
	}
}
"""
