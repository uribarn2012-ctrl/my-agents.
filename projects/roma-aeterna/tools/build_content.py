"""Second half of the stage-1 build: cultures, religions, bookmark, localization, checks."""
import os, re, glob, shutil, struct
import pdx
from data import *

G = pdx.GAME


def block_span(text, start_key, start=0):
    """Return (s, e) of 'start_key = { ... }' found at/after start (e is after the closing brace)."""
    m = re.compile(r"(^|\n)([ \t]*)" + re.escape(start_key) + r"\s*=\s*\{").search(text, start)
    s = m.start(2)
    i = m.end()
    depth = 1
    while depth:
        ch = text[i]
        if ch == "#":
            i = text.index("\n", i)
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        i += 1
    return s, i


# ------------------------------------------------------------------ religion localization
ROLES = "HighGod|Creator|HealthGod|FertilityGod|WealthGod|HouseholdGod|FateGod|KnowledgeGod|WarGod|TricksterGod|NightGod|WaterGod|Devil|DeathDeity|WitchGod"
PRON = {"SheHe": {"m": "CHARACTER_SHEHE_HE", "f": "CHARACTER_SHEHE_SHE", "t": "CHARACTER_SHEHE_THEY"},
        "HerHis": {"m": "CHARACTER_HERHIS_HIS", "f": "CHARACTER_HERHIS_HER", "t": "CHARACTER_HERHIS_THEIR"},
        "HerHim": {"m": "CHARACTER_HERHIM_HIM", "f": "CHARACTER_HERHIM_HER", "t": "CHARACTER_HERHIM_THEM"},
        "HerselfHimself": {"m": "CHARACTER_HIMSELF", "f": "CHARACTER_HERSELF", "t": "CHARACTER_THEMSELVES"}}


def poss(n):
    return n + ("'" if n.endswith("s") else "'s")


def religion_loc(prefix, gods, base_items, loc):
    """Build a localization = { } block modelled on vanilla Hellenism, with our own gods."""
    out = []
    n = [0]

    def key(text):
        n[0] += 1
        k = f"{prefix}_loc_{n[0]}"
        loc[k] = text
        return k

    for k, v in base_items:
        if isinstance(v, list):   # GoodGodNames / EvilGodNames
            names = gods["good"] if k == "GoodGodNames" else gods["evil"]
            out.append(f"\t\t{k} = {{ " + " ".join(key(x) for x in names) + " }")
            continue
        m = re.fullmatch(f"({ROLES})(.*)", k)
        new = v
        if m:
            role, rest = m.groups()
            g = gods.get(role)
            if rest in ("Name",):
                new = key(g[0])
            elif rest == "Name2":
                new = key(gods["HighGod2"][0])
            elif rest == "NamePossessive":
                new = key(poss(g[0]))
            elif rest == "NameAlternate":
                new = key(gods["HighGodAlt"][0])
            elif rest == "NameAlternatePossessive":
                new = key(poss(gods["HighGodAlt"][0]))
            else:
                r2 = rest.replace("Name", "")
                if r2 in PRON:
                    new = PRON[r2][g[1]]
                elif r2 == "MistressMaster":
                    new = "mistress" if g[1] == "f" else "master"
                elif r2 == "MotherFather":
                    new = "mother" if g[1] == "f" else "father"
        else:
            mm = re.fullmatch(r"(ReligiousSymbol|ReligiousText|DivineRealm|PositiveAfterLife|NegativeAfterLife)(\d?)", k)
            idx = int(mm.group(2) or 1) - 1 if mm else 0
            if mm and mm.group(1) == "ReligiousSymbol":
                new = key(gods["symbol"][idx])
            elif mm and mm.group(1) == "ReligiousText":
                new = key(gods["text"][idx])
            elif mm and mm.group(1) == "DivineRealm":
                new = key(gods["realm"][idx])
            elif mm and mm.group(1) == "PositiveAfterLife":
                new = key(gods["afterlife"][idx])
            elif mm and mm.group(1) == "NegativeAfterLife":
                new = key(gods["neg_afterlife"][idx])
            elif k in ("ReligiousHeadName", "ReligiousHeadNameFemale"):
                new = key(gods["head"])
            elif k.startswith("Priest"):
                pair = gods["priestess"] if "Female" in k else gods["priest"]
                new = key(pair[1] if k.endswith("Plural") else pair[0])
            elif k.startswith("Bishop"):
                pair = gods["bishop"]
                if "Female" in k:
                    pair = ("High " + gods["priestess"][0], "High " + gods["priestess"][1])
                new = key(pair[1] if k.endswith("Plural") else pair[0])
        out.append(f"\t\t{k} = {new}")
    return "\tlocalization = {\n" + "\n".join(out) + "\n\t}\n"


def run(OUT, write, loc, CHARS):
    hel_text = pdx.read(os.path.join(G, "common/religion/religion_types/00_hellenism.txt"))
    hel_items, _ = pdx.parse(hel_text)
    hel = pdx.get(hel_items, "hellenism_religion")
    hel_loc = pdx.get(hel, "localization")
    rs, re_ = block_span(hel_text, "hellenism_religion")
    hel_block = hel_text[rs:re_]
    ls, le = block_span(hel_block, "localization")
    hs, he = block_span(hel_block, "holy_order_names")

    # ------------------------------------------------------------ religions (Celtic, Egyptian)
    def new_religion(key, prefix, gods, orders, maa, doctrine_swaps):
        b = hel_block
        b = b[:ls] + religion_loc(prefix, gods, hel_loc, loc).lstrip("\t") + b[le:]
        hs2, he2 = block_span(b, "holy_order_names")
        b = b[:hs2] + "holy_order_names = {\n" + "".join(f"\t\t{{ name = \"{o}\" }}\n" for o in orders) + "\t}" + b[he2:]
        b = re.sub(r"holy_order_maa = \{[^}]*\}", f"holy_order_maa = {{ {maa} }}", b)
        b = b.replace("hellenism_religion", key, 1)
        for a, z in doctrine_swaps:
            assert a in b, a
            b = b.replace(a, z)
        return b + "\n"

    rel_txt = new_religion("celtic_religion", "roma_celtic", CELTIC_GODS,
                           ["holy_order_roma_sacred_oak", "holy_order_roma_sons_of_taranis"], "teulu",
                           [("graphical_faith = \"catholic_gfx\"", "graphical_faith = \"pagan_gfx\"")])
    rel_txt += new_religion("egyptian_religion", "roma_egyptian", EGYPT_GODS,
                            ["holy_order_roma_medjay", "holy_order_roma_sons_of_horus"], "archers_of_the_nile",
                            [("graphical_faith = \"catholic_gfx\"", "graphical_faith = \"pagan_gfx\""),
                             ("doctrine_consanguinity_aunt_nephew_and_uncle_niece", "doctrine_consanguinity_unrestricted")])
    write("common/religion/religion_types/roma_aeterna_religions.txt", rel_txt)
    loc.update({
        "celtic_religion": "Celtic", "celtic_religion_adj": "Celtic", "celtic_religion_adherent": "Celt",
        "celtic_religion_adherent_plural": "Celts",
        "celtic_religion_desc": "The old faith of Gaul, kept by the druids in sacred groves. The Gauls honour Taranis of the thunder, Lugus of all the arts and Teutates of the tribe, and believe the soul passes on to the Otherworld.",
        "egyptian_religion": "Egyptian", "egyptian_religion_adj": "Egyptian", "egyptian_religion_adherent": "Egyptian",
        "egyptian_religion_adherent_plural": "Egyptians",
        "egyptian_religion_desc": "The ancient faith of the Nile. Pharaoh stands between the gods and the people, Amun-Ra rules the sky, and Osiris judges the dead in the Hall of Two Truths.",
        "holy_order_roma_sacred_oak": "Warriors of the Sacred Oak", "holy_order_roma_sons_of_taranis": "Sons of Taranis",
        "holy_order_roma_medjay": "Medjay of the Temples", "holy_order_roma_sons_of_horus": "Sons of Horus",
    })

    # ------------------------------------------------------------ faiths and rites
    roman_loc = religion_loc("roma_roman", ROMAN_GODS, hel_loc, loc)
    faiths = f"""roman_pagan = {{
	main_rite = roman_pagan
	faith_details = {{
		religion = hellenism_religion
		color = {{ 0.8 0.05 0.12 }}
		icon = hellenic
		reformed_icon = hellenic_reformed
	}}

	eminent_holy_sites = {{
		rome
		olympus
	}}

	holy_sites = {{
		athens
		alexandria
		carthage
	}}

	tenets = {{
		tenet_ancestor_worship
		tenet_astrology
		tenet_communal_identity
	}}

	doctrines = {{
		unreformed_faith_doctrine
	}}

{roman_loc}}}

druidism = {{
	main_rite = druidism
	faith_details = {{
		religion = celtic_religion
		color = {{ 0.2 0.55 0.2 }}
		icon = custom_faith_tree_01
		reformed_icon = custom_faith_tree_02
	}}

	eminent_holy_sites = {{
		roma_carnutes
		roma_gergovia
	}}

	holy_sites = {{
		lyon
		roma_alesia
		bordeaux
	}}

	tenets = {{
		tenet_sacred_groves_placeholder
	}}

	doctrines = {{
		unreformed_faith_doctrine
	}}
}}

kemetism = {{
	main_rite = kemetism
	faith_details = {{
		religion = egyptian_religion
		color = {{ 0.85 0.7 0.2 }}
		icon = custom_faith_ankh
		reformed_icon = kushism_reformed
	}}

	eminent_holy_sites = {{
		memphis
		roma_thebes
	}}

	holy_sites = {{
		alexandria
		aswan
		roma_abydos
	}}

	tenets = {{
		tenet_ancestor_worship
		tenet_esotericism
		tenet_divine_marriage
	}}

	doctrines = {{
		unreformed_faith_doctrine
	}}
}}
"""
    TENETS = {"roman_pagan": ["tenet_ancestor_worship", "tenet_astrology", "tenet_communal_identity"],
              "druidism": ["tenet_sacred_childbirth", "tenet_ritual_hospitality", "tenet_communal_identity"],
              "kemetism": ["tenet_ancestor_worship", "tenet_esotericism", "tenet_divine_marriage"]}
    faiths = faiths.replace("\t\ttenet_sacred_groves_placeholder\n", "".join(f"\t\t{t}\n" for t in TENETS["druidism"]))
    write("common/religion/faith_types/roma_aeterna_faiths.txt", faiths)
    rites = ""
    for f, col, cul in [("roman_pagan", "0.8 0.05 0.12", "roman"), ("druidism", "0.2 0.55 0.2", "gallic"),
                        ("kemetism", "0.85 0.7 0.2", "ancient_egyptian macedonian")]:
        rites += f"{f} = {{\n\tfaith = {f}\n\n\tcolor = {{ {col} }}\n\n\ttenets = {{\n" + "".join(
            f"\t\t{t}\n" for t in TENETS[f]) + f"\t}}\n\n\tdoctrines = {{\n\t\tunreformed_faith_doctrine\n\t}}\n\n\tcultures = {{ {cul} }}\n}}\n\n"
    write("common/religion/rite_types/roma_aeterna_rites.txt", rites)
    loc.update({
        "roman_pagan": "Religio Romana", "roman_pagan_adj": "Roman", "roman_pagan_adherent": "Roman worshipper",
        "roman_pagan_adherent_plural": "Roman worshippers",
        "roman_pagan_desc": "The religion of Rome: Jupiter Best and Greatest on the Capitol, Mars the father of the city, Vesta of the eternal flame. Rome keeps the peace of the gods through sacrifice, augury and the Sibylline Books.",
        "druidism": "Druidism", "druidism_adj": "Druidic", "druidism_adherent": "Druid", "druidism_adherent_plural": "Druids",
        "druidism_desc": "Once a year the druids of all Gaul meet in the forest of the Carnutes to judge disputes and keep the sacred lore, which may never be written down.",
        "kemetism": "Kemetism", "kemetism_adj": "Kemetic", "kemetism_adherent": "Kemetic", "kemetism_adherent_plural": "Kemetics",
        "kemetism_desc": "The worship of the gods of Kemet. The Ptolemies rule as Pharaohs, honouring Amun-Ra, Ptah of Memphis and Isis, the great mother.",
    })

    # ------------------------------------------------------------ holy sites
    hs = ""
    for k, county, mod in [("roma_carnutes", "c_chartres", "learning = 1"), ("roma_gergovia", "c_clermont_sur_allier", "martial = 1"),
                           ("roma_alesia", "c_dijon", "prowess = 2"), ("roma_thebes", "c_qus", "learning = 1"),
                           ("roma_abydos", "c_asyut", "monthly_piety_gain_mult = 0.1")]:
        hs += f"{k} = {{\n\tcounty = {county}\n\n\tcounty_holder_character_modifier = {{\n\t\t{mod}\n\t}}\n\n\tfaith_character_modifier = {{\n\t\tmonthly_piety_gain_mult = 0.05\n\t}}\n}}\n\n"
    write("common/religion/holy_site_types/roma_aeterna_holy_sites.txt", hs)
    loc.update({"holy_site_roma_carnutes_name": "Forest of the Carnutes", "holy_site_roma_gergovia_name": "Gergovia",
                "holy_site_roma_alesia_name": "Alesia", "holy_site_roma_thebes_name": "Thebes",
                "holy_site_roma_abydos_name": "Abydos",
                "holy_site_roma_carnutes_effect_name": "Blessing of the Carnutes", "holy_site_roma_gergovia_effect_name": "Blessing of Gergovia",
                "holy_site_roma_alesia_effect_name": "Blessing of Alesia", "holy_site_roma_thebes_effect_name": "Blessing of Thebes",
                "holy_site_roma_abydos_effect_name": "Blessing of Abydos"})

    # ------------------------------------------------------------ Gallic culture
    write("common/culture/cultures/roma_aeterna_cultures.txt", """gallic = {
	color = { 0.3 0.6 0.25 }

	ethos = ethos_bellicose
	heritage = heritage_brythonic
	language = language_brythonic
	martial_custom = martial_custom_male_only
	head_determination = head_determination_domain
	traditions = {
		tradition_sacred_groves
		tradition_metal_craftsmanship
		tradition_storytellers
	}

	name_list = name_list_gallic

	coa_gfx = { breton_coa_gfx western_coa_gfx }
	building_gfx = { western_building_gfx }
	clothing_gfx = { breton_clothing_gfx western_clothing_gfx }
	unit_gfx = { western_unit_gfx }
	house_coa_frame = house_frame_24
	house_coa_mask_offset = { 0.0 0.055 }
	house_coa_mask_scale = { 0.9 0.9 }

	ethnicities = {
		30 = caucasian_blond
		30 = caucasian_ginger
		40 = caucasian_brown_hair
	}
}
""")
    tribes = sorted(set(GAUL_TRIBES.values()) | {"Senones"})
    q = lambda xs: "\n".join(f"\t\t{x}" for x in xs)
    write("common/culture/name_lists/roma_aeterna_name_lists.txt", f"""name_list_gallic = {{
	cadet_dynasty_names = {{
{q('"dynn_roma_g_the_' + t.lower() + '"' for t in tribes)}
	}}
	dynasty_names = {{
{q('"dynn_roma_g_the_' + t.lower() + '"' for t in tribes)}
	}}
	male_names = {{
{q(GALLIC_MALE + ["Vercingetorix", "Ambiorix", "Convictolitavis"])}
	}}
	female_names = {{
{q(GALLIC_FEMALE)}
	}}
	dynasty_of_location_prefix = "dynnp_of"
}}
""")
    loc.update({"gallic": "Gallic", "gallic_prefix": "Gallo", "gallic_collective_noun": "Gauls", "name_list_gallic": "Gallic"})
    for t in tribes:
        loc.setdefault(f"dynn_roma_g_the_{t.lower()}", "the " + t)

    # ------------------------------------------------------------ bookmark
    BM = "bm_roma_caesaris"
    picks = [
        ("caesar", "e_italy", "feudal_government", "roman", "roman_pagan", "roma_dyn_iulii", "BOOKMARK_CHARACTER_DIFFICULTY_MEDIUM", "{ 880 730 }", "war_over_win", "male"),
        ("pompey", "k_castille", "feudal_government", "roman", "roman_pagan", "roma_dyn_pompeii", "BOOKMARK_CHARACTER_DIFFICULTY_HARD", "{ 300 690 }", "personality_bold", "male"),
        ("vercingetorix", "d_auvergne", "tribal_government", "gallic", "druidism", "roma_dyn_arverni", "BOOKMARK_CHARACTER_DIFFICULTY_HARD", "{ 430 380 }", "war_attacker", "male"),
        ("cleopatra", "k_egypt", "feudal_government", "macedonian", "kemetism", "roma_dyn_ptolemies", "BOOKMARK_CHARACTER_DIFFICULTY_HARD", "{ 1180 430 }", "personality_cynical", "female"),
    ]
    bm = f"""{BM} = {{
	start_date = {D}
	is_playable = yes
	group = bm_group_roma

	weight = {{
		value = 0
	}}
"""
    for key, title, gov, cul, rel, dyn, diff, pos, anim, typ in picks:
        c = CHARS["roma_" + key]
        bm += f"""
	character = {{
		name = "bookmark_roma_{key}"
		dynasty = {dyn}
		dynasty_splendor_level = 1
		type = {typ}
		birth = {c['birth']}
		title = {title}
		government = {gov}
		culture = {cul}
		religion = {rel}
		difficulty = "{diff}"
		history_id = roma_{key}
		position = {pos}

		animation = {anim}
	}}
"""
    bm += "}\n"
    write("common/bookmarks/bookmarks/roma_aeterna_bookmarks.txt", bm)
    write("common/bookmarks/groups/roma_aeterna_bookmark_groups.txt", f"bm_group_roma = {{\n\tdefault_start_date = {D}\n}}\n")
    loc.update({
        "bm_group_roma": "52 BC",
        BM: "52 BC – Imperium Caesaris",
        BM + "_desc": "An age that never was. Rome did not fall to civil war: Gaius Julius Caesar already rules the Roman world as Imperator, the strongest realm on earth. Yet the Senate whispers, Pompey the Great holds Hispania and leads the senators, Gaul waits in an uneasy calm, and in Egypt the young Cleopatra fights her brother for the throne of the Pharaohs.\n\nBeyond the Roman lands the world is as it was in the ninth century.",
        "bookmark_roma_caesar": "Imperator Caesar",
        "bookmark_roma_caesar_subheading": "$BOOKMARK_SUBHEADING_DEFAULT$",
        "bookmark_roma_caesar_desc": "Conqueror, Pontifex Maximus and master of Rome. Caesar rules the greatest realm in the world, but his peers in the Senate fear a king, and Pompey, once his son-in-law, is now his rival. Keep the empire whole, and beware the Ides of March.",
        "bookmark_roma_pompey": "Pompey the Great",
        "bookmark_roma_pompey_subheading": "$BOOKMARK_SUBHEADING_DEFAULT$",
        "bookmark_roma_pompey_desc": "The greatest general of his day and the leader of the Senate. Pompey holds both Hispanias as Caesar's vassal, but he bows to no man. With the senators behind him, he could tear the purple from Caesar's shoulders.",
        "bookmark_roma_vercingetorix": "Vercingetorix of the Arverni",
        "bookmark_roma_vercingetorix_subheading": "$BOOKMARK_SUBHEADING_DEFAULT$",
        "bookmark_roma_vercingetorix_desc": "A young chieftain of the Arverni with a great name and greater ambition. Gaul is free and quiet for now, divided among proud tribes. Unite them before Rome's legions march north.",
        "bookmark_roma_cleopatra": "Queen Cleopatra",
        "bookmark_roma_cleopatra_subheading": "$BOOKMARK_SUBHEADING_DEFAULT$",
        "bookmark_roma_cleopatra_desc": "Seventeen years old, clever and speaking many tongues, Cleopatra holds the crown of Egypt. Her little brother Ptolemy XIII, guided by the eunuch Pothinus and the general Achillas, claims it too. Win Egypt, and perhaps Rome.",
    })

    # portraits (copied from vanilla bookmark portraits of similar sex/age) and images
    ports = []
    for p in glob.glob(os.path.join(G, "common/bookmark_portraits/*.txt")):
        t = pdx.read(p)
        m1 = re.search(r"\btype=(\w+)", t)
        m2 = re.search(r"\bage=([\d.]+)", t)
        if m1 and m2:
            ports.append((p, m1.group(1), float(m2.group(1)), t))
    ages = {"caesar": 0.47, "pompey": 0.53, "vercingetorix": 0.30, "cleopatra": 0.17}
    for key, *_rest in picks:
        typ = _rest[-1]
        best = min((x for x in ports if x[1] == typ), key=lambda x: abs(x[2] - ages[key]))
        t = best[3]
        old = re.search(r"^(\w+)\s*=\s*\{", t, re.M).group(1)
        t = t.replace(old, f"bookmark_roma_{key}", 1)
        write(f"common/bookmark_portraits/bookmark_roma_{key}.txt", t)
    imgdir = os.path.join(G, "gfx/interface/bookmarks")
    os.makedirs(os.path.join(OUT, "gfx/interface/bookmarks"), exist_ok=True)
    shutil.copy(os.path.join(imgdir, "bm_867_carolingians.dds"), os.path.join(OUT, "gfx/interface/bookmarks", BM + ".dds"))
    srcs = {"caesar": "bm_867_carolingians_bookmark_carolingians_king_louis.dds",
            "pompey": sorted(glob.glob(os.path.join(imgdir, "bm_867_iberia_bookmark_*.dds")))[0],
            "vercingetorix": "bm_867_carolingians_bookmark_carolingians_charles_the_bald.dds",
            "cleopatra": sorted(glob.glob(os.path.join(imgdir, "bm_867_persia_bookmark_*.dds")))[0]}
    for key, src in srcs.items():
        shutil.copy(os.path.join(imgdir, src), os.path.join(OUT, "gfx/interface/bookmarks", f"{BM}_bookmark_roma_{key}.dds"))

    # ------------------------------------------------------------ names need a loc entry each
    vanilla_loc = set()
    for p in glob.glob(os.path.join(G, "localization", "english", "**", "*.yml"), recursive=True):
        for m in re.finditer(r"^\s+([^\s:#]+):", pdx.read(p), re.M):
            vanilla_loc.add(m.group(1))
    used_names = set(GALLIC_MALE + GALLIC_FEMALE + ["Vercingetorix", "Ambiorix", "Convictolitavis"])
    used_names |= set(c["name"] for c in CHARS.values())
    for n in sorted(used_names):
        if n not in vanilla_loc:
            loc.setdefault(n, n)

    # ------------------------------------------------------------ localization + descriptor
    lines = ["l_english:"]
    for k, v in loc.items():
        v = v.replace('"', "'").replace("\n", "\\n")
        lines.append(f' {k}:0 "{v}"')
    write("localization/english/roma_aeterna_l_english.yml", "\n".join(lines) + "\n")
    desc = 'version="0.1"\ntags={\n\t"Alternative History"\n\t"Historical"\n}\nname="Roma Aeterna"\nsupported_version="1.20.0.2"\n'
    write("descriptor.mod", desc, bom=False)
    with open(os.path.join(os.path.dirname(OUT), "roma_aeterna.mod"), "w", encoding="utf-8") as f:
        f.write(desc + 'path="mod/roma_aeterna"\n')

    validate(OUT, CHARS)


# ------------------------------------------------------------------ checks: every key we use must exist
def keys_in(folder, pattern="*.txt"):
    ks = set()
    for p in glob.glob(os.path.join(folder, "**", pattern), recursive=True):
        for m in re.finditer(r"^[ \t]*([A-Za-z0-9_\-]+)\s*=\s*\{", pdx.read(p), re.M):
            ks.add(m.group(1))
    return ks


def validate(OUT, CHARS):
    both = lambda rel: keys_in(os.path.join(G, rel)) | keys_in(os.path.join(OUT, rel))
    sets = {
        "trait": both("common/traits"), "nickname": both("common/nicknames"),
        "culture": both("common/culture/cultures"), "rite": both("common/religion/rite_types"),
        "faith": both("common/religion/faith_types"),
        "doctrine": both("common/religion/doctrine_types") | both("common/religion/tenet_types"),
        "holy_site": both("common/religion/holy_site_types"), "tradition": both("common/culture/traditions"),
        "pillar": both("common/culture/pillars"), "maa": both("common/men_at_arms_types"),
        "government": both("common/governments"), "holding": both("common/holdings"),
        "ethnicity": both("common/ethnicities"),
    }
    errors = []
    chk = lambda kind, k: errors.append(f"unknown {kind}: {k}") if k not in sets[kind] else None
    for c in CHARS.values():
        for t in c.get("traits") or []:
            chk("trait", t)
        chk("culture", c["culture"])
        chk("rite", c["rite"])
        if c.get("nickname"):
            chk("nickname", c["nickname"])
    txt = lambda rel: pdx.read(os.path.join(OUT, rel))
    fa = txt("common/religion/faith_types/roma_aeterna_faiths.txt") + txt("common/religion/rite_types/roma_aeterna_rites.txt") + txt("common/religion/religion_types/roma_aeterna_religions.txt")
    for k in set(re.findall(r"\b((?:doctrine|tenet)_[a-z_]+)\b", fa)):
        chk("doctrine", k)
    for k in ["rome", "olympus", "athens", "alexandria", "carthage", "lyon", "bordeaux", "memphis", "aswan"]:
        chk("holy_site", k)
    cu = txt("common/culture/cultures/roma_aeterna_cultures.txt")
    for k in re.findall(r"\b(tradition_[a-z_]+)\b", cu):
        chk("tradition", k)
    for k in re.findall(r"\b((?:ethos|heritage|language|martial_custom|head_determination)_[a-z_]+)\b", cu):
        chk("pillar", k)
    for k in re.findall(r"\d+ = ([a-z_]+)", cu):
        chk("ethnicity", k)
    for k in ["teulu", "archers_of_the_nile"]:
        chk("maa", k)
    for k in ["tribal_government", "feudal_government"]:
        chk("government", k)
    for k in ["tribal_holding"]:
        chk("holding", k)
    for icon in ["hellenic", "hellenic_reformed", "custom_faith_tree_01", "custom_faith_tree_02", "custom_faith_ankh", "kushism_reformed"]:
        if not os.path.exists(os.path.join(G, "gfx/interface/icons/faith", icon + ".dds")):
            errors.append("missing icon " + icon)
    print("CHECK:", "all keys exist" if not errors else "\n  ".join(errors))
