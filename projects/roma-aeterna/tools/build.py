"""Build the Roma Aeterna mod (stage 1) from vanilla data + data.py.

Run:  python build.py          -> writes ../mod/roma_aeterna and copies it to the game's mod folder
"""
import os, re, glob, random, shutil, json
import pdx, titles
from data import *

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "mod", "roma_aeterna"))
USER_MOD = r"C:\Users\User\OneDrive\מסמכים\Paradox Interactive\Crusader Kings III\mod"
G = pdx.GAME
random.seed(52)
dt = pdx.date_tuple
DT = dt(D)

tree = titles.load()
counties = lambda k: titles.counties(tree, k)
duchies_of = lambda k: [c for c in tree[k]["children"] if c.startswith("d_")]


def capital_county(d):
    cap = tree[d]["capital"]
    kids = [c for c in tree[d]["children"] if c.startswith("c_")]
    return cap if cap in kids else kids[0]


# ------------------------------------------------------------------ regions
ITALY_K = ["k_italy", "k_romagna", "k_sicily", "k_sardinia", "k_venice"]
NARBO = ["d_provence", "d_languedoc", "d_toulouse", "d_dauphine", "d_savoie"]
region = {}   # duchy -> tag
for k in ITALY_K:
    for d in duchies_of(k):
        region[d] = "italy"
for k in ["k_thessalonika", "k_epirus", "k_hellas", "k_krete"]:
    for d in duchies_of(k):
        if d != "d_thrace":
            region[d] = "greece"
for d in NARBO:
    region[d] = "narbo"
for d in ["d_tunis", "d_kairouan"]:
    region[d] = "africa"
region["d_cyrenaica"] = "cyrene"
HISP_NORTH = ["k_castille", "k_leon", "k_spanish_galicia", "k_portugal", "k_navarra", "k_aragon"]
HISP_SOUTH = ["k_andalusia", "k_badajoz", "k_valencia"]
for k in HISP_NORTH + HISP_SOUTH:
    for d in duchies_of(k):
        region[d] = "hisp"
for d in GAUL_TRIBES:
    region[d] = "gaul"
for d in duchies_of("k_egypt"):
    if d != "d_cyrenaica":
        region[d] = "egypt"
for tag, r in WORLD.items():          # the world around Rome (data.WORLD)
    for d in r["duchies"]:
        region[d] = tag
TRIBAL_TAGS = {"gaul"} | {t for t, r in WORLD.items() if r["tribal"]}

REGION_COUNTIES = set(c for d in region for c in counties(d))
kingdom_of = lambda t: titles.ancestor(tree, t, "k_")

# county culture / rite inside the bookmark
def county_culture_rite(c, vanilla_culture):
    tag = region[tree[c]["parent"]]
    if tag in WORLD:
        r = WORLD[tag]
        return r.get("cult", {}).get(tree[c]["parent"], r["culture"]), r["rite"]
    if tag == "italy" or tag == "narbo":
        return "roman", "roman_pagan"
    if tag in ("greece", "cyrene"):
        return "greek", "hellenic_pagan"
    if tag == "africa":
        return "carthaginian", "roman_pagan"
    if tag == "hisp":
        return vanilla_culture, "roman_pagan"
    if tag == "gaul":
        return "gallic", "druidism"
    if tag == "egypt":
        return ("greek" if c == "c_alexandria" else "ancient_egyptian"), "kemetism"


# ------------------------------------------------------------------ vanilla title history
def load_history(folder, recursive=False):
    """key -> {'file': path, 'span': (s,e), 'items': items}  (last definition wins)."""
    out = {}
    pattern = os.path.join(G, "history", folder, "**", "*.txt") if recursive else os.path.join(G, "history", folder, "*.txt")
    for path in sorted(glob.glob(pattern, recursive=recursive)):
        text = pdx.read(path)
        items, spans = pdx.parse(text)
        for k, v in items:
            if isinstance(v, list) and k in spans:
                out[k] = {"file": path, "span": spans[k][-1], "items": v}
    return out


def state_as_of(items, keys, date):
    """Return dict of the last value of each key at or before date (base values first)."""
    st = {}
    for k, v in items:
        if k in keys:
            st[k] = v
    dated = sorted([(dt(k), v) for k, v in items if pdx.is_date(k) and isinstance(v, list)], key=lambda x: x[0])
    for d, v in dated:
        if d > date:
            break
        for k2, v2 in v:
            if k2 in keys:
                st[k2] = v2
    return st


def dates_in(items):
    return set(k for k, v in items if pdx.is_date(k))


print("reading vanilla history ...")
THIST = load_history("titles", recursive=True)
PHIST = load_history("provinces")

# ------------------------------------------------------------------ characters
CHARS = {}          # id -> dict
DYN_USED = {}       # dyn key -> (name, prefix, culture)
HOUSE_USED = {}


def add_named(key):
    c = dict(C[key])
    CHARS[c["id"]] = c
    return c["id"]


for k in C:
    add_named(k)

gen_n = 0


def rand_birth(min_age=22, max_age=62):
    y = DT[0] - random.randint(min_age, max_age)
    return f"{y}.{random.randint(1, 12)}.{random.randint(1, 28)}"


def gen_char(culture, rite, name, dyn):
    global gen_n
    gen_n += 1
    cid = f"roma_g{gen_n:04d}"
    CHARS[cid] = dict(id=cid, name=name, dyn=dyn, birth=rand_birth(), culture=culture, rite=rite, generated=True)
    return cid


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def pool_dyn(name, prefix, culture):
    key = "g_" + slug(name)
    DYNASTIES.setdefault(key, (name, prefix, culture))
    return key


def gen_noble(tag, county=None):
    if tag in ("italy", "narbo", "africa", "hisp"):
        gens = random.choice(ROMAN_GENTES)
        return gen_char("roman", "roman_pagan", random.choice(PRAENOMINA), pool_dyn(gens, None, "roman"))
    if tag in ("greece", "cyrene"):
        return gen_char("greek", "hellenic_pagan", random.choice(GREEK_MALE), pool_dyn(random.choice(GREEK_FAMILIES), None, "greek"))
    if tag == "egypt":
        if random.random() < 0.4:
            return gen_char("macedonian", "kemetism", random.choice(GREEK_MALE), pool_dyn(random.choice(GREEK_FAMILIES), None, "macedonian"))
        return gen_char("ancient_egyptian", "kemetism", random.choice(EGYPT_MALE), pool_dyn(random.choice(EGYPT_PLACES), "dynnp_of", "ancient_egyptian"))
    raise ValueError(tag)


def world_noble(tag, d, duke):
    r = WORLD[tag]
    if r.get("roman") and duke:
        return gen_noble("italy")          # a Roman governor
    cul = r.get("cult", {}).get(d, r["culture"]) if tag in ("germania", "rome_east") else r["culture"]
    names = r["names"] or {"gallic": GALLIC_MALE, "assyrian": SYRIAN_MALE}.get(cul, GREEK_MALE)
    if "tribes" in r:
        dyn = pool_dyn("the " + r["tribes"][d], "dynnp_of", cul)
    elif r["fams"]:
        dyn = pool_dyn(random.choice(r["fams"]), r["prefix"], cul)
    elif cul == "assyrian":
        dyn = pool_dyn(random.choice(SYRIA_PLACES), "dynnp_of", cul)
    else:
        dyn = pool_dyn(random.choice(GREEK_FAMILIES), None, cul)
    return gen_char(cul, r["rite"], random.choice(names), dyn)


def gallic(tribe_duchy):
    tribe = GAUL_TRIBES[tribe_duchy]
    key = "arverni" if tribe == "Arverni" else pool_dyn("the " + tribe, "dynnp_of", "gallic")
    return gen_char("gallic", "druidism", random.choice(GALLIC_MALE), key)


# ------------------------------------------------------------------ title assignment
warnings = []
# title -> (holder id or "0", liege title or None, extra lines)
ASSIGN = {}
ID = lambda k: "roma_" + k


def give(title, who, liege=None, extra=None):
    ASSIGN[title] = (who, liege, extra or [])


give("e_italy", ID("caesar"))
give("k_romagna", ID("caesar"), "e_italy")
give("k_italy", ID("antony"), "e_italy")
give("k_sicily", ID("cato"), "e_italy")
give("k_thessalonika", ID("metellus"), "e_italy")
give("k_hellas", ID("metellus"), "e_italy")
give("k_castille", ID("pompey"), "e_italy")
give("k_andalusia", ID("pompey"), "e_italy")
give("k_egypt", ID("cleopatra"))
for t, (who, liege) in WORLD_TITLES.items():
    tag = next(g for g, r in WORLD.items() if r["top"] == t)
    give(t, ID(who), liege, ["government = tribal_government"] if tag in TRIBAL_TAGS else [])

# named duchies: duchy -> (holder, liege, [counties held personally])
NAMED_DUCHIES = {
    "d_latium": ("caesar", "e_italy", ["c_roma", "c_viterbo", "c_tivoli"]),
    "d_spoleto": ("caesar", "e_italy", ["c_spoleto", "c_orvieto", "c_teramo", "c_lanciano"]),
    "d_lombardia": ("antony", "k_italy", ["c_lombardia", "c_pavia"]),
    "d_sicily": ("cato", "k_sicily", ["c_palermo", "c_siracusa"]),
    "d_thessalonika": ("metellus", "k_thessalonika", ["c_thessalonika"]),
    "d_athens": ("brutus", "e_italy", ["c_attica"]),
    "d_capua": ("cicero", "e_italy", ["c_capua", "c_napoli"]),
    "d_apulia": ("cassius", "e_italy", ["c_apulia"]),
    "d_toscana": ("piso", "e_italy", ["c_firenze"]),
    "d_romagna": ("marcellus", "e_italy", ["c_ravenna"]),
    "d_provence": ("labienus", "e_italy", ["c_provence"]),
    "d_cordoba": ("pompey", "k_andalusia", ["c_cordoba", "c_calatrava"]),
    "d_toledo": ("pompey", "k_castille", ["c_toledo"]),
    "d_sevilla": ("pompey_minor", "k_andalusia", None),
    "d_barcelona": ("pompey", "k_castille", ["c_barcelona"]),   # held by Pompey himself: as a vassal duchy it came out independent
    "d_alexandria": ("cleopatra", "k_egypt", ["c_alexandria"]),
    "d_delta": ("cleopatra", "k_egypt", ["c_damietta", "c_al-buhaira", "c_al-gharbiya", "c_sharkiya"]),
    "d_cairo": ("ptolemy13", "k_egypt", ["c_cairo", "c_giza"]),
    "d_auvergne": ("vercingetorix", None, ["c_clermont_sur_allier"]),
}
NAMED_DUCHIES.update(WORLD_DUCHIES)
NAMED_COUNTS = {"c_auvergne": "critognatus", "c_thiers": "gobannitio", "c_velay": "vercassivellaunus",
                "c_sens": "drappes"}

# Gallic chiefs become characters
for d, (key, name, birth, traits) in GAUL_CHIEFS.items():
    tribe = GAUL_TRIBES[d]
    dyn = pool_dyn("the " + tribe, "dynnp_of", "gallic")
    C[key] = dict(id=ID(key), name=name, dyn=dyn, birth=birth, culture="gallic", rite="druidism",
                  traits=traits)
    add_named(key)
    NAMED_DUCHIES[d] = (key, None, None)
for c, (key, name, birth, traits) in GAUL_COUNTS.items():
    d = tree[c]["parent"]
    dyn = pool_dyn("the " + GAUL_TRIBES[d], "dynnp_of", "gallic")
    C[key] = dict(id=ID(key), name=name, dyn=dyn, birth=birth, culture="gallic", rite="druidism", traits=traits)
    add_named(key)
    NAMED_COUNTS[c] = key


def duchy_liege(d):
    tag = region[d]
    k = kingdom_of(d)
    if tag == "italy":
        return {"k_italy": "k_italy", "k_venice": "k_italy", "k_sicily": "k_sicily"}.get(k, "e_italy")
    if tag == "greece":
        return "k_hellas" if k in ("k_hellas", "k_krete") else "k_thessalonika"
    if tag == "hisp":
        return "k_castille" if k in HISP_NORTH else "k_andalusia"
    if tag == "egypt":
        return "k_egypt"
    if tag == "gaul":
        return None
    if tag in WORLD:
        return WORLD[tag]["top"]
    return "e_italy"


TRIBAL = []
for d in sorted(region):
    tag = region[d]
    cs = [c for c in tree[d]["children"] if c.startswith("c_")]
    if d in NAMED_DUCHIES:
        holder_key, liege, held = NAMED_DUCHIES[d]
        duke = ID(holder_key)
        if liege is None and tag != "gaul":
            liege = duchy_liege(d)
        held = held or [capital_county(d)]
    else:
        duke = gallic(d) if tag == "gaul" else world_noble(tag, d, True) if tag in WORLD else gen_noble(tag)
        liege = duchy_liege(d)
        held = [capital_county(d)]
    extra = ["government = tribal_government"] if tag in TRIBAL_TAGS else []
    give(d, duke, liege, extra)
    for c in cs:
        if c in held:
            give(c, duke, d, extra)   # like vanilla: a duke's own county sits under his duchy
        else:
            if c in NAMED_COUNTS:
                who = ID(NAMED_COUNTS[c])
            elif tag == "gaul":
                who = gallic(d)
            elif tag in WORLD:
                who = world_noble(tag, d, False)
            else:
                who = gen_noble(tag, c)
            give(c, who, d, extra)
        if tag in TRIBAL_TAGS:
            TRIBAL.append(c)

# Titles fully inside the regions that nobody gets: emptied for the bookmark
for t, node in tree.items():
    if t[:2] in ("e_", "k_", "d_") and t not in ASSIGN:
        cs = counties(t)
        if cs and all(c in REGION_COUNTIES for c in cs):
            ASSIGN[t] = ("0", None, [])

# Baronies with their own history inside the regions go to the new count.
# (Giving a barony that has a holding no holder makes the game assert and later crash.)
for c in REGION_COUNTIES:
    for i, b in enumerate(titles.baronies(tree, c)):
        if b in THIST:
            st = state_as_of(THIST[b]["items"], {"holder"}, DT)
            if st.get("holder", "0") != "0":
                if c in TRIBAL and i > 0:
                    ASSIGN[b] = ("0", None, [])          # tribal county: this barony has no holding
                else:
                    ASSIGN[b] = (ASSIGN[c][0], None, [])   # baronies may not set a liege

# 9th-century rulers who lose all their land to the new world also lose their other titles
# (a king with a title but no land has no capital, which crashes the game later).
VH = {t: state_as_of(h["items"], {"holder"}, DT).get("holder", "0") for t, h in THIST.items()}
by_holder = {}
for t, h in VH.items():
    if h != "0":
        by_holder.setdefault(h, []).append(t)
for h, ts in by_holder.items():
    if not any(t in ASSIGN for t in ts):
        continue
    if any(t[:2] in ("c_", "b_") and t not in ASSIGN for t in ts):
        continue
    for t in ts:
        if t not in ASSIGN and t in tree and tree[t]["landless"] != "yes" and not t.startswith("b_"):
            ASSIGN[t] = ("0", None, [])
            warnings.append(f"landless old ruler {h}: {t} emptied")

# ------------------------------------------------------------------ title history output
NEW_TITLE_BLOCKS = {}
FILE_INSERTS = {}   # file -> list of (pos, text)


def title_block_text(t, who, liege, extra, restore):
    lines = [f"\t{T} = {{  # Roma Aeterna (52 BC bookmark)"]
    if liege:
        lines.append(f"\t\tliege = {liege}")
    elif t[:2] in ("c_", "d_", "k_") and who != "0":
        lines.append("\t\tliege = 0")
    lines += [f"\t\t{e}" for e in extra]
    lines.append(f"\t\tholder = {who}")
    lines.append("\t}")
    if restore is not None:
        lines.append(f"\t{R} = {{  # Roma Aeterna: back to the normal 9th-century world")
        for k in ("de_jure_liege", "liege", "holder"):
            if k in restore:
                lines.append(f"\t\t{k} = {restore[k]}")
        lines.append("\t}")
    return "\n".join(lines) + "\n"


TT = dt(T)
for t, (who, liege, extra) in ASSIGN.items():
    if t in THIST:
        h = THIST[t]
        if any(TT <= dt(x) <= dt(R) for x in dates_in(h["items"])):
            warnings.append(f"date clash in {t}")
        st = state_as_of(h["items"], {"holder", "liege", "de_jure_liege"}, DT)
        restore = {"holder": st.get("holder", "0"), "liege": st.get("liege", "0")}
        if t.startswith("b_") or (t.startswith("e_") and "liege" not in st):
            restore.pop("liege", None)
        # In 865 some Iberian duchies are still de jure Frankish/Asturian; in 52 BC they are Hispania.
        dj = st.get("de_jure_liege")
        if t.startswith("d_") and dj and dj != tree[t]["parent"] and region.get(t) == "hisp":
            extra = extra + [f"de_jure_liege = {tree[t]['parent']}"]
            restore["de_jure_liege"] = dj
        txt = title_block_text(t, who, liege, extra, restore)
        s, e = h["span"]
        FILE_INSERTS.setdefault(h["file"], []).append((e - 1, txt))
    else:
        restore = {"holder": "0"}
        NEW_TITLE_BLOCKS[t] = title_block_text(t, who, liege, extra, restore)

# Titles outside the regions whose liege at D is a title we hand out -> keep them under their old realm
reassigned = set(t for t, a in ASSIGN.items())


def vanilla_liege(t):
    return state_as_of(THIST[t]["items"], {"liege"}, DT).get("liege") if t in THIST else None


for t, h in list(THIST.items()):
    if t in ASSIGN or t.startswith("b_"):
        continue
    st = state_as_of(h["items"], {"liege", "holder"}, DT)
    lg = st.get("liege")
    if not (lg and lg in reassigned and st.get("holder", "0") != "0"):
        continue
    if tree.get(t, {}).get("landless") == "yes":
        new = (f"\t\tholder = 0\n", f"\t\tholder = {st['holder']}\n\t\tliege = {lg}\n")   # no 9th-century church offices in 52 BC
    else:
        up = lg
        while up and up in reassigned:
            up = vanilla_liege(up)
        new = (f"\t\tliege = {up or 0}\n", f"\t\tliege = {lg}\n")
    txt = f"\t{T} = {{  # Roma Aeterna\n{new[0]}\t}}\n\t{R} = {{  # Roma Aeterna: restore\n{new[1]}\t}}\n"
    FILE_INSERTS.setdefault(h["file"], []).append((h["span"][1] - 1, txt))
    warnings.append(f"kept outside title {t} out of the Roman realm ({new[0].strip()})")

# ------------------------------------------------------------------ holes in vanilla history at 865
# Vanilla history is only tidy for 867; in 865 some titles are still held by people who already died.
# Give those titles to their next vanilla holder a little early (only in this bookmark).
CH_CACHE = os.path.join(HERE, "_chars_cache.json")
if os.path.exists(CH_CACHE):
    LIFE = json.load(open(CH_CACHE))
else:
    LIFE = {}
    for p in glob.glob(os.path.join(G, "history", "characters", "*.txt")):
        items, _ = pdx.parse(pdx.read(p))
        for cid, v in items:
            if not isinstance(v, list):
                continue
            b = dd = None
            for k, e in v:
                if pdx.is_date(k) and isinstance(e, list):
                    for k2, v2 in e:
                        if k2 == "birth":
                            b = k
                        elif k2 == "death":
                            dd = k
            LIFE[cid] = [b, dd]
    json.dump(LIFE, open(CH_CACHE, "w"))


def alive(cid):
    b, dd = LIFE.get(cid, [None, None])
    return b is not None and dt(b) <= DT and (dd is None or dt(dd) > DT)


holes = 0
for t, h in THIST.items():
    if t in ASSIGN:
        continue
    cur = state_as_of(h["items"], {"holder"}, DT).get("holder", "0")
    if cur == "0" or cur not in LIFE or alive(cur):
        continue
    nxt = None
    for d, e in sorted([(dt(k), e) for k, e in h["items"] if pdx.is_date(k) and isinstance(e, list)], key=lambda x: x[0]):
        if d <= DT:
            continue
        hv = pdx.get(e, "holder")
        if hv:
            if hv != "0" and alive(hv):
                nxt = hv
            break
    if not nxt:
        continue
    txt = f"\t{T} = {{  # Roma Aeterna: fill a gap in 865 history\n\t\tholder = {nxt}\n\t}}\n\t{R} = {{  # Roma Aeterna: restore\n\t\tholder = {cur}\n\t}}\n"
    FILE_INSERTS.setdefault(h["file"], []).append((h["span"][1] - 1, txt))
    holes += 1
warnings.append(f"filled {holes} holes in vanilla 865 history")

# ------------------------------------------------------------------ province history output
PROV_INSERTS = {}
NEW_PROV_BLOCKS = {}
for c in sorted(REGION_COUNTIES):
    bars = titles.baronies(tree, c)
    for i, b in enumerate(bars):
        pid = tree[b]["province"]
        if pid is None:
            continue
        h = PHIST.get(pid)
        items = h["items"] if h else []
        st = state_as_of(items, {"culture", "rite", "holding", "buildings"}, DT)
        d_lines, r_lines = [], []
        if i == 0:
            cul, rite = county_culture_rite(c, st.get("culture"))
            if cul:
                d_lines.append(f"culture = {cul}")
            d_lines.append(f"rite = {rite}")
            if "culture" in st:
                r_lines.append(f"culture = {st['culture']}")
            if "rite" in st:
                r_lines.append(f"rite = {st['rite']}")
        if c in TRIBAL:
            d_lines.append("holding = " + ("tribal_holding" if i == 0 else "none"))
            r_lines.append("holding = " + str(st.get("holding", "auto")))
            if "buildings" in st:
                d_lines.append("buildings = { }")
                r_lines.append("buildings = { " + " ".join(v for k, v in st["buildings"]) + " }")
        if not d_lines:
            continue
        txt = f"\t{D} = {{  # Roma Aeterna\n" + "".join(f"\t\t{l}\n" for l in d_lines) + "\t}\n"
        if r_lines:
            txt += f"\t{R} = {{  # Roma Aeterna: restore\n" + "".join(f"\t\t{l}\n" for l in r_lines) + "\t}\n"
        if h:
            PROV_INSERTS.setdefault(h["file"], []).append((h["span"][1] - 1, txt))
        else:
            NEW_PROV_BLOCKS[pid] = txt


def write(rel, text, bom=True):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig" if bom else "utf-8", newline="\n") as f:
        f.write(text)


def apply_inserts(inserts, sub):
    for path, ins in inserts.items():
        text = pdx.read(path)
        for pos, txt in sorted(ins, key=lambda x: -x[0]):
            text = text[:pos] + "\n" + txt + text[pos:]
        rel = os.path.relpath(path, G)
        write(rel, text)


if os.path.isdir(OUT):
    shutil.rmtree(OUT)
apply_inserts(FILE_INSERTS, "titles")
apply_inserts(PROV_INSERTS, "provinces")
write("history/titles/zz_roma_aeterna_titles.txt",
      "".join(f"{t} = {{\n{txt}}}\n\n" for t, txt in sorted(NEW_TITLE_BLOCKS.items())))
if NEW_PROV_BLOCKS:
    write("history/provinces/zz_roma_aeterna_provinces.txt",
          "".join(f"{p} = {{\n{txt}}}\n\n" for p, txt in sorted(NEW_PROV_BLOCKS.items())))

# ------------------------------------------------------------------ characters file
def char_text(c):
    L = [f"{c['id']} = {{", f"\tname = \"{c['name']}\""]
    if c.get("female"):
        L.append("\tfemale = yes")
    if c.get("house"):
        L.append(f"\tdynasty_house = roma_house_{c['house']}")
        HOUSE_USED[c["house"]] = HOUSES[c["house"]]
        DYN_USED[HOUSES[c["house"]][1]] = DYNASTIES[HOUSES[c["house"]][1]]
    elif c.get("dyn"):
        L.append(f"\tdynasty = roma_dyn_{c['dyn']}")
        DYN_USED[c["dyn"]] = DYNASTIES[c["dyn"]]
    for s, v in (c.get("stats") or {}).items():
        L.append(f"\t{s} = {v}")
    L.append(f"\tculture = {c['culture']}")
    L.append(f"\trite = {c['rite']}")
    for t in c.get("traits") or []:
        L.append(f"\ttrait = {t}")
    if c.get("father"):
        L.append(f"\tfather = {ID(c['father'])}")
    if c.get("mother"):
        L.append(f"\tmother = {ID(c['mother'])}")
    if c.get("generated"):
        pass
    else:
        L.append("\tdisallow_random_traits = yes") if len(c.get("traits") or []) >= 3 else None
    birth = c["birth"]
    L.append(f"\t{birth} = {{ birth = yes }}")
    if c.get("nickname"):
        L.append(f"\t{birth} = {{ give_nickname = {c['nickname']} }}")
    if c.get("employer"):
        emp = CHARS[ID(c["employer"])]
        when = D   # lords get their land at T, a week earlier, so the court exists
        L.append(f"\t{when} = {{ employer = {ID(c['employer'])} }}")
    for when, who in c.get("spouses") or []:
        L.append(f"\t{when} = {{ add_spouse = {ID(who)} }}")
    for when, eff in c.get("effects") or []:
        L.append(f"\t{when} = {{ effect = {{ {eff} }} }}")
    death = c.get("death") or X
    L.append(f"\t{death} = {{ death = yes }}")
    L.append("}")
    return "\n".join(L) + "\n"


chars_txt = "# Roma Aeterna characters. All of them leave the world right after the 52 BC start,\n# so the normal bookmarks are unchanged.\n\n"
chars_txt += "\n".join(char_text(c) for c in CHARS.values())
write("history/characters/roma_aeterna_characters.txt", chars_txt)

# ------------------------------------------------------------------ dynasties & houses
dyn_txt, loc = "", {}
for k, (name, prefix, cul) in sorted(DYN_USED.items()):
    dyn_txt += f"roma_dyn_{k} = {{\n"
    if prefix:
        dyn_txt += f"\tprefix = \"{prefix}\"\n"
    dyn_txt += f"\tname = \"dynn_roma_{k}\"\n\tculture = \"{cul}\"\n}}\n"
    loc[f"dynn_roma_{k}"] = name
write("common/dynasties/roma_aeterna_dynasties.txt", dyn_txt)
house_txt = ""
for k, (name, dyn) in sorted(HOUSE_USED.items()):
    house_txt += f"roma_house_{k} = {{\n\tname = \"dynn_roma_house_{k}\"\n\tdynasty = roma_dyn_{dyn}\n}}\n"
    loc[f"dynn_roma_house_{k}"] = name
write("common/dynasty_houses/roma_aeterna_houses.txt", house_txt)

# Every new dynasty and house gets a fixed coat of arms (court banners are made from them;
# a banner from a family with no coat of arms crashed the game in the throne room).
EMB = {"roman": "ce_eagle.dds", "gallic": "ce_wheel.dds", "macedonian": "ce_sun.dds",
       "greek": "ce_tower.dds", "ancient_egyptian": "ce_sun.dds"}
COLS = [("red", "yellow"), ("purple", "yellow"), ("blue", "white"), ("green", "yellow"),
        ("black", "yellow"), ("red", "white"), ("blue", "yellow"), ("green", "white")]
coa = ""
for i, (k, (name, prefix, cul)) in enumerate(sorted(DYN_USED.items())):
    c1, c2 = ("purple", "yellow") if k == "iulii" else COLS[i % len(COLS)]
    block = (f'\tpattern = "pattern_solid.dds"\n\tcolor1 = "{c1}"\n\tcolor2 = "{c2}"\n'
             f'\tcolored_emblem = {{\n\t\ttexture = "{EMB.get(cul, "ce_circle.dds")}"\n\t\tcolor1 = "{c2}"\n\t\tcolor2 = "{c2}"\n'
             f'\t\tinstance = {{ position = {{ 0.5 0.5 }} scale = {{ 0.8 0.8 }} }}\n\t}}\n')
    coa += f"roma_dyn_{k} = {{\n{block}}}\n"
    for hk, (hn, hd) in HOUSE_USED.items():
        if hd == k:
            coa += f"roma_house_{hk} = {{\n{block}}}\n"
write("common/coat_of_arms/coat_of_arms/roma_aeterna_coas.txt", coa)

json.dump({"assign": {k: v[0] for k, v in ASSIGN.items()}, "warnings": warnings}, open(os.path.join(HERE, "_build_report.json"), "w"), indent=1)
print("titles assigned:", len(ASSIGN), " characters:", len(CHARS), " generated:", gen_n)
print("title files changed:", len(FILE_INSERTS), " province files changed:", len(PROV_INSERTS),
      " new title blocks:", len(NEW_TITLE_BLOCKS), " new province blocks:", len(NEW_PROV_BLOCKS))
print("warnings:", *warnings, sep="\n  ")

import build_stage2, build_stage3, build_content
extra = build_stage3.run(OUT, write, loc, build_content.block_span)
import build_stage5
extra += build_stage5.run(OUT, write, loc, build_content.block_span)
build_stage2.run(OUT, write, loc, extra, build_stage3.WAR_ON_ACTION)
import build_stage4
build_stage4.run(OUT, write, loc)
import build_content
build_content.run(OUT, write, loc, CHARS)
