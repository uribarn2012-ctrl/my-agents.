"""Stage 2: legions, Roman names for titles, Imperium Romanum rule, Roman traditions."""

ROMAN_NAMES = {   # title -> Roman name (only renamed in the 52 BC start)
    "e_italy": "Imperium Romanum", "k_romagna": "Italia", "k_italy": "Gallia Cisalpina",
    "k_sicily": "Sicilia", "k_castille": "Hispania Citerior", "k_andalusia": "Hispania Ulterior",
    "k_thessalonika": "Macedonia", "k_hellas": "Achaea", "k_egypt": "Aegyptus",
    "d_latium": "Latium", "d_spoleto": "Umbria", "d_capua": "Campania", "d_toscana": "Etruria",
    "d_apulia": "Apulia", "d_provence": "Gallia Narbonensis", "d_languedoc": "Septimania",
    "d_tunis": "Africa Proconsularis", "d_cyrenaica": "Cyrenaica", "d_athens": "Attica",
    "d_auvergne": "Arvernia", "d_alexandria": "Alexandria", "d_delta": "Aegyptus Inferior",
    "c_roma": "Roma", "c_napoli": "Neapolis", "c_firenze": "Florentia", "c_toledo": "Toletum",
    "c_cordoba": "Corduba", "c_barcelona": "Barcino", "c_lombardia": "Mediolanum",
    "c_ravenna": "Ravenna", "c_palermo": "Panormus", "c_siracusa": "Syracusae",
    "c_thessalonika": "Thessalonica", "c_attica": "Athenae", "c_provence": "Massilia",
    "c_clermont_sur_allier": "Gergovia", "c_lyon": "Lugdunum", "c_ile_de_france": "Lutetia",
    "c_tunis": "Carthago", "c_cairo": "Memphis", "c_capua": "Capua",
}
from data import WORLD_NAMES
ROMAN_NAMES.update(WORLD_NAMES)


def run(OUT, write, loc, extra="", war=""):
    # ---------------------------------------------------------- legions (Men-at-Arms)
    write("common/men_at_arms_types/roma_aeterna_maa.txt", """roma_legionaries = {
	type = heavy_infantry

	damage = 65
	toughness = 35
	pursuit = 5
	screen = 20

	counters = {
		pikemen = 1
		archers = 1
		skirmishers = 1
	}

	can_recruit = {
		valid_for_maa_trigger = { PARAMETER = unlock_maa_roma_legionaries }
	}

	buy_cost = { gold = praetorian_recruitment_cost }
	low_maintenance_cost = { gold = praetorian_low_maint_cost }
	high_maintenance_cost = { gold = praetorian_high_maint_cost }
	provision_cost = 15

	stack = 100
	ai_quality = { value = 80 }
	icon = heavy_infantry
}
""")
    # ---------------------------------------------------------- Roman traditions
    cost = """	cost = {
		prestige = {
			add = {
				value = tradition_base_cost
				desc = BASE
				format = "BASE_VALUE_FORMAT"
			}
		}
	}

	ai_will_do = { value = 0 }
"""
    write("common/culture/traditions/roma_aeterna_traditions.txt", f"""tradition_roma_legions = {{
	category = combat

	layers = {{
		0 = martial
		1 = mediterranean
		4 = laurel.dds
	}}

	is_shown = {{ always = no }}
	can_pick = {{ always = no }}

	parameters = {{
		unlock_maa_roma_legionaries = yes
	}}
	character_modifier = {{
		heavy_infantry_max_size_add = 2
		men_at_arms_maintenance = -0.1
		army_maintenance_mult = -0.05
	}}

{cost}}}

tradition_roma_cursus_honorum = {{
	category = societal

	layers = {{
		0 = diplo
		1 = mediterranean
		4 = laurel.dds
	}}

	is_shown = {{ always = no }}
	can_pick = {{ always = no }}

	character_modifier = {{
		vassal_opinion = 5
		monthly_prestige_gain_mult = 0.1
		stewardship = 1
	}}

{cost}}}
""")
    # ---------------------------------------------------------- Imperium Romanum rule
    write("common/modifiers/roma_aeterna_modifiers.txt", """roma_imperium_romanum = {
	icon = martial_positive
	domain_limit = 1
	vassal_limit = 10
	monthly_prestige = 1
	monthly_county_control_growth_add = 0.1
	vassal_tax_contribution_mult = 0.1
	vassal_levy_contribution_mult = 0.35
	levy_size = 0.5
	men_at_arms_limit = 2
	heavy_infantry_damage_mult = 0.1
}
""")
    # ---------------------------------------------------------- start-of-game setup (52 BC start only)
    names = "".join(f"\t\t\ttitle:{t} = {{ set_title_name = roma_name_{t} }}\n" for t in ROMAN_NAMES)
    write("common/on_action/roma_aeterna_on_actions.txt", f"""on_game_start = {{
	on_actions = {{ roma_aeterna_game_start }}
}}

roma_aeterna_game_start = {{
	effect = {{
		if = {{
			limit = {{ current_date < 866.1.1 }}
{names}			culture:roman = {{
				add_culture_tradition = tradition_roma_legions
				add_culture_tradition = tradition_roma_cursus_honorum
			}}
{extra}			title:e_italy.holder = {{
				add_character_modifier = roma_imperium_romanum
				add_gold = 300
				add_character_flag = roma_legions_raised
				spawn_army = {{
					name = roma_army_caesar
					uses_supply = yes
					inheritable = yes
					men_at_arms = {{ type = roma_legionaries stacks = 60 }}
					location = capital_province
				}}
			}}
		}}
	}}
}}
{war}""")
    for t, n in ROMAN_NAMES.items():
        loc[f"roma_name_{t}"] = n
        loc[f"roma_name_{t}_adj"] = n
    loc.update({
        "roma_legionaries": "Legionaries", "roma_army_caesar": "Legions of Caesar", "roma_legionaries_flavor": "The heavy infantry of Rome: drilled, armoured and paid by the state, they fight in cohorts and march twenty miles a day.",
        "culture_parameter_unlock_maa_roma_legionaries": "Can recruit [GetMaA('roma_legionaries').GetName] as [men_at_arms|E]",
        "tradition_roma_legions": "The Legions", "tradition_roma_legions_desc": "Rome's power rests on its legions: professional soldiers, iron discipline and roads that carry them anywhere.",
        "tradition_roma_cursus_honorum": "Cursus Honorum", "tradition_roma_cursus_honorum_desc": "Every Roman noble climbs the same ladder of offices, from quaestor to consul. Service to the Republic is the path to glory.",
        "roma_imperium_romanum": "Imperium Romanum", "roma_imperium_romanum_desc": "The supreme command of Rome. The Imperator commands more lands and vassals, and the provinces pay their share to Rome.",
    })
