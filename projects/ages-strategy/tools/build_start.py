#!/usr/bin/env python3
"""Builds data/traits.json and data/start_52bc.json (deterministic).

Run:  tools/.venv/Scripts/python tools/build_start.py   (or system python 3.12)
Historical names/dynasties follow projects/roma-aeterna/tools/data.py (read-only
reference); every other state gets a generated ruler from its culture's name pool.
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# ---------------------------------------------------------------- traits
# (id, nameHe, descHe, mods)
TRAITS = [
    ("greedy", "חמדן", "אוהב כסף: הכנסות גבוהות, אך הנתינים כועסים.", {"income": 0.1, "unrest": 0.05}),
    ("generous", "נדיב", "פותח את הכיס: העם אוהב אותו, האוצר סובל.", {"income": -0.1, "unrest": -0.1}),
    ("brave", "אמיץ", "לוחם ראשון בצבא: הצבא חזק יותר.", {"armyStrength": 0.1}),
    ("craven", "פחדן", "נרתע מקרב: הצבא חלש יותר.", {"armyStrength": -0.1}),
    ("strategist", "אסטרטג", "קורא שדה קרב כמו ספר פתוח.", {"armyStrength": 0.15}),
    ("cruel", "אכזר", "שליט קשוח: אף מלך לא רוצה בן ברית כזה.", {"diplomacy": -0.1, "unrest": 0.1}),
    ("merciful", "רחום", "סולח לאויבים: קל לעשות איתו שלום.", {"diplomacy": 0.1, "unrest": -0.05}),
    ("charming", "מקסים", "מנצח לבבות בשיחה אחת.", {"diplomacy": 0.15}),
    ("deceitful", "ערמומי", "משקר בקלות: ברית איתו שברירית.", {"diplomacy": -0.1}),
    ("honest", "ישר", "מילתו מילה: אמון בין מדינות.", {"diplomacy": 0.1}),
    ("wise", "חכם", "מנהל נכון: יותר הכנסות, פחות מהומות.", {"income": 0.05, "unrest": -0.05}),
    ("ambitious", "שאפתן", "רוצה עוד ועוד: צבא נלהב, שכנים חשדנים.", {"armyStrength": 0.05, "diplomacy": -0.05}),
    ("sickly", "חולני", "בריאות רופפת: חי פחות שנים.", {"lifespan": -10}),
    ("robust", "בריא כשור", "גוף חזק: חי שנים רבות.", {"lifespan": 10}),
    ("paranoid", "חשדן", "רואה אויבים בכל פינה.", {"diplomacy": -0.1, "unrest": 0.05}),
    ("lazy", "עצלן", "משאיר את העבודה לאחרים: הכנסות נמוכות.", {"income": -0.1}),
    ("diligent", "חרוץ", "עובד מבוקר עד ערב: הכנסות עולות.", {"income": 0.1}),
    ("just", "צודק", "שופט הוגן: הארץ שקטה.", {"unrest": -0.1}),
    ("corrupt", "מושחת", "מלא את כיסו: הכנסות נעלמות, העם מתמרמר.", {"income": -0.05, "unrest": 0.1}),
    ("zealous", "קנאי", "אדוק עד כלות: הלוחמים מתלהבים, המתווכחים נרתעים.", {"armyStrength": 0.05, "unrest": 0.05}),
    ("pious", "אדוק", "אוהב את האלים: העם רגוע.", {"unrest": -0.1}),
    ("drunkard", "שתיין", "הכוס תמיד מלאה: חי פחות, שופט גרוע.", {"lifespan": -5, "income": -0.05}),
    ("stubborn", "עקשן", "לא זז מדעתו: קשה לנהל איתו משא ומתן.", {"diplomacy": -0.1}),
    ("patient", "סבלני", "יודע לחכות: דיפלומטיה יציבה.", {"diplomacy": 0.1}),
    ("wrathful", "זעמן", "מתפרץ בקלות: לוחמים נלהבים, שלום רחוק.", {"armyStrength": 0.1, "diplomacy": -0.1}),
    ("frugal", "קמצן חכם", "מחשב כל מטבע: הכנסות עולות.", {"income": 0.1, "unrest": 0.05}),
    ("builder", "בנאי", "אוהב לבנות: כלכלה מתחזקת.", {"income": 0.1}),
    ("veteran", "ותיק מלחמות", "עבר מאה קרבות: הצבא סומך עליו.", {"armyStrength": 0.1, "lifespan": -5}),
    ("scholar", "משכיל", "קורא ולומד: חי ארוך, מנהל טוב.", {"income": 0.05, "lifespan": 5}),
]
TRAIT_IDS = [t[0] for t in TRAITS]
# Written to traits.json but never drawn for the starting characters (so the start data stays as it is).
EXTRA_TRAITS = [
    ("tactician", "טקטיקן", "מנצל כל גבעה ונחל כדי להכריע את הקרב.", {"armyStrength": 0.2}),
]
# traits that contradict each other are never drawn together
EXCLUSIVE = [
    {"brave", "craven"}, {"generous", "greedy", "frugal"}, {"cruel", "merciful"},
    {"honest", "deceitful"}, {"sickly", "robust"}, {"lazy", "diligent"},
    {"just", "corrupt"}, {"wise", "drunkard"}, {"pious", "zealous"},
]

# ---------------------------------------------------------------- culture pools
POOLS = {
    "roman": (["Aulus Postumius", "Lucius Tullius", "Quintus Flavius", "Titus Sempronius", "Publius Rutilius", "Gnaeus Cornelius", "Marcus Servilius", "Gaius Atilius"],
              ["Aemilia", "Valeria", "Fabia", "Sulpicia", "Licinia", "Domitia"]),
    "greek": (["Theodotos", "Euphranor", "Kallias", "Menandros", "Aristion", "Xenokles", "Dionysodoros", "Hegesias", "Nikostratos", "Pythodoros"],
              ["Alkmaionid", "Philaid", "Eteoboutad", "Kerykid", "Eumolpid", "Bakchiad"]),
    "gallic": (["Bellinorix", "Catuvolcos", "Dagovassos", "Eposmaros", "Vellaunos", "Ategnatos", "Cantorix", "Sacrotos", "Tasgetios", "Orgenos", "Luctoros", "Camulacos", "Cavarillos", "Moritasgos", "Drappos", "Ambicatos", "Segomaros", "Vertiscos", "Cingetos"],
               ["Arvernos", "Haeduos", "Carnutos", "Bellovacos", "Remos", "Lingonos", "Senonos", "Pictonos"]),
    "briton": (["Adminos", "Eprillos", "Toutomaros", "Eppaticos", "Vosenios", "Cunovindos", "Bodvoc", "Antedios", "Vericos", "Esunertos", "Tincomaros", "Volisios", "Dumnovellaunos", "Segomos"],
               ["Britannos", "Cornovios", "Ordovicos", "Deceangli", "Demetae", "Parisos"]),
    "german": (["Sigiwulf", "Hariwulf", "Liudgast", "Gannar", "Ansulf", "Wulfhari", "Gaisric", "Hrodmar", "Teuderik", "Alamar"],
               ["Amalungs", "Baltungs", "Wulfungs", "Harjungs", "Ingwaz", "Skilfings"]),
    "northern": (["Hagwulf", "Ansuz", "Wodurik", "Swanhild", "Harjis", "Ermanwulf", "Sigiwar", "Haukaz", "Rugnar", "Wihtaz", "Daukis", "Vytaras", "Kernius", "Aistis", "Yurma", "Kalvis", "Tarvis", "Lemmik"],
                 ["Ulfungs", "Skioldungs", "Ynglings", "Haddings", "Wendels", "Rugs"]),
    "balkan": (["Dolgas", "Mucapor", "Skuras", "Teutaras", "Dardas", "Bardulos", "Plator", "Verzo", "Daizos", "Epadas"],
               ["Odrysae", "Besses", "Dardani", "Daesitiates", "Breuci", "Autariatae"]),
    "dacian": (["Dromichaites", "Oroles", "Dekaneos", "Zalmodegikos", "Rubobostes", "Thiamarkos", "Bitos", "Zoltes"],
               ["Getae", "Costoboci", "Carpi", "Triballi", "Buri", "Cotini"]),
    "steppe": (["Pharzoios", "Arsakes", "Eubiotos", "Sardiakos", "Tasios", "Khoriene", "Amagas", "Siraxes", "Zorsines", "Eunones"],
               ["Aorsi", "Siraces", "Roxolani", "Iazyges", "Alani", "Sauromatae"]),
    "anatolian": (["Artamenes", "Kamnaskires", "Ormoges", "Tarkumbios", "Sibyrtios", "Zenodoros", "Moaphernes", "Hypsikrates"],
                  ["Orontid", "Tarkondimotid", "Attalid", "Kinnamid", "Ariarathid", "Mithridatid"]),
    "armenian": (["Zareh", "Vramshapuh", "Aramaneak", "Eruand", "Mushegh", "Hrachya", "Tiran", "Vahe"],
                 ["Artaxiad", "Orontid", "Zariadrid", "Mamikonian", "Bagratuni", "Gnuni"]),
    "persian": (["Bagadates", "Vahbarz", "Spitamos", "Pabagos", "Ardaxos", "Tiridoz", "Manuchihr", "Farnabazos"],
                ["Arsacid", "Karen", "Suren", "Frataraka", "Mihran", "Ispahbudhan"]),
    "mesopotamian": (["Sanatruq", "Barlaha", "Wael", "Ma'nu", "Nasru", "Shamsigeramos", "Bar-Ate", "Hairan"],
                     ["Abgarid", "Hatran", "Izates", "Monobazid", "Manuid", "Ma'nu"]),
    "hebrew": (["Eleazar", "Jonathan", "Joseph", "Matthias", "Ananias", "Hezekiah", "Nahum", "Zadok"],
               ["Tobiad", "Oniad", "Boethusian", "Hakkoz", "Jedaiah", "Zadokite"]),
    "arab": (["Zabdibel", "Taimallat", "Hubaishat", "Qaynu", "Salamallat", "Ghawth", "Imru", "Wahballat"],
             ["Nabataean", "Thamudic", "Lihyanite", "Kindite", "Qedarite", "Tayyi"]),
    "southarab": (["Karibil", "Ilsharah", "Yadamar", "Sumuhu", "Yasdhuq", "Dhamar", "Waraw", "Alhan"],
                  ["Yahdib", "Sumhu", "Dhu Raydan", "Hamdan", "Himyar", "Ma'in"]),
    "egyptian": (["Petosiris", "Harmachis", "Pasherenptah", "Padiusir", "Horemheb", "Nakhthorheb", "Wennefer", "Teos"],
                 ["Memphite", "Theban", "Saite", "Hermopolitan", "Bubastite", "Tanite"]),
    "nubian": (["Amanirenas", "Teriteqas", "Akinidad", "Natakamani", "Shorkaror", "Arkamani", "Amanikhabale", "Tanyidamani"],
               ["Napatan", "Meroitic", "Kushite", "Nobatae", "Blemmyes", "Kentake"]),
    "berber": (["Zelalsen", "Tacfarios", "Bagas", "Verminos", "Mastarab", "Lacumazes", "Eshmun", "Ideles", "Arabion", "Massugrada"],
               ["Massyli", "Masaesyli", "Gaetulian", "Garamantian", "Mauri", "Nasamones"]),
    "iberian": (["Indortes", "Corocotta", "Olindicus", "Retogenes", "Leucon", "Caros", "Megara", "Ambon"],
                ["Vaccaei", "Turduli", "Lusones", "Arevaci", "Callaeci", "Astures"]),
    "indian": (["Vasudeva", "Bhumimitra", "Narayana", "Susarman", "Devabhuti", "Gotamos", "Satamitra", "Haritiputa"],
               ["Kanvayana", "Satavahana", "Shunga", "Yaudheya", "Arjunayana", "Kuninda"]),
    "central_asian": (["Spalagadames", "Zeionises", "Liakos", "Patikos", "Sodarkos", "Rajamitra", "Agathodoros", "Hagana", "Artemidoros", "Sapaleizes"],
                      ["Saka", "Yuezhi", "Kushan", "Kangju", "Pahlava", "Sogdian"]),
}

CULTURE = {}
def _assign(culture, ids):
    for i in ids.split():
        CULTURE[i] = culture

_assign("roman", "rome")
_assign("greek", "massalia greek_free_cities rhodes bosporan_kingdom")
_assign("gallic", "arverni aedui sequani helvetii belgae treveri veneti carnutes aquitani pro_roman_gauls boii noricum raeti")
_assign("briton", "catuvellauni trinovantes cantiaci atrebates dumnonii dobunni silures iceni corieltauvi brigantes caledonii hibernia")
_assign("german", "suebi cherusci chatti ubii cimbri lugii gutones")
_assign("northern", "baltic_tribes finnic_tribes forest_tribes scandinavians")
_assign("balkan", "pannonians illyrians scordisci thrace")
_assign("dacian", "dacia")
_assign("steppe", "scythians sarmatians dahae_massagetae")
_assign("anatolian", "galatia cappadocia commagene pontus")
_assign("armenian", "armenia iberia_kartli caucasian_albania atropatene")
_assign("persian", "parthia persis elymais characene")
_assign("mesopotamian", "adiabene osrhoene")
_assign("hebrew", "judea")
_assign("arab", "nabataea arab_tribes")
_assign("southarab", "saba")
_assign("egyptian", "ptolemaic_egypt")
_assign("nubian", "kush")
_assign("berber", "libyan_tribes garamantes gaetuli numidia mauretania")
_assign("iberian", "lusitani celtiberi cantabri")
_assign("indian", "indian_republics kanva satavahana")
_assign("central_asian", "saka_sistan indo_scythians indo_greek yuezhi kangju")

# ---------------------------------------------------------------- named historical rulers
# state -> (name, dynasty name, birthYear (BC, negative), fixed traits)
NAMED = {
    "rome": ("Gaius Julius Caesar", "Julii", -100, ["ambitious", "strategist", "charming"]),
    "arverni": ("Vercingetorix", "Arverni", -82, ["brave", "ambitious", "charming"]),
    "aedui": ("Diviciacus", "Haedui", -110, ["wise", "patient"]),
    "treveri": ("Cingetorix", "Treveri", -90, ["honest", "patient"]),
    "atrebates": ("Commius", "Atrebates", -90, ["deceitful", "brave"]),
    "carnutes": ("Gutruatus", "Carnutes", -85, ["wrathful", "zealous"]),
    "catuvellauni": ("Cassivellaunus", "Catuvellauni", -87, ["strategist", "stubborn", "brave"]),
    "cimbri": ("Cimberius", "Cimbri", -87, ["brave", "wrathful"]),
    "dacia": ("Burebista", "Getae", -100, ["ambitious", "strategist", "zealous"]),
    "thrace": ("Cotys", "Odrysae", -87, ["wise", "diligent"]),
    "galatia": ("Deiotarus", "Tolistobogii", -105, ["wise", "patient", "veteran"]),
    "cappadocia": ("Ariobarzanes", "Ariobarzanids", -77, ["craven", "lazy"]),
    "bosporan_kingdom": ("Pharnaces", "Mithridatids", -97, ["ambitious", "brave", "wrathful"]),
    "armenia": ("Artavasdes", "Artaxiads", -77, ["wise", "pious", "patient"]),
    "parthia": ("Orodes", "Arsacids", -80, ["ambitious", "paranoid", "cruel"]),
    "persis": ("Darius", "Frataraka", -85, ["pious", "patient"]),
    "osrhoene": ("Abgar", "Abgarids", -87, ["deceitful", "charming", "greedy"]),
    "judea": ("Hyrcanus", "Hasmoneans", -110, ["pious", "lazy", "craven"]),
    "nabataea": ("Malichus", "Obodids", -87, ["greedy", "builder", "wise"]),
    "ptolemaic_egypt": ("Ptolemy XII Auletes", "Ptolemies", -117, ["greedy", "drunkard", "corrupt"]),
    "mauretania": ("Bocchus", "Bocchids", -77, ["deceitful", "ambitious", "diligent"]),
    "greek_free_cities": ("Eudamos", "Eteoboutad", -95, ["scholar", "wise"]),
}
NAMED["trinovantes"] = ("Mandubracius", "Trinovantes", -90, ["craven", "patient"])
NAMED["numidia"] = ("Juba", "Massyli", -85, ["ambitious", "brave", "veteran"])

# ---------------------------------------------------------------- capitals
# preferred capital province per state; fallback = first owned province in map order
CAPITAL_HINT = {
    "rome": "roma", "massalia": "massilia", "arverni": "gergovia", "aedui": "bibracte",
    "sequani": "vesontio", "helvetii": "aventicum", "belgae": "samarobriva", "treveri": "augusta_treverorum",
    "veneti": "darioritum", "carnutes": "cenabum", "aquitani": "burdigala", "pro_roman_gauls": "durocortorum",
    "catuvellauni": "verulamium", "trinovantes": "camulodunum", "cantiaci": "durovernum", "atrebates": "calleva",
    "dumnonii": "isca_dumnoniorum", "dobunni": "corinium", "silures": "venta_silurum", "iceni": "venta_icenorum",
    "corieltauvi": "ratae", "brigantes": "eboracum", "caledonii": "trimontium", "hibernia": "tara",
    "suebi": "mogontiacum", "cherusci": "teutoburg", "chatti": "fulda", "ubii": "colonia_agrippina",
    "boii": "boiohaemum", "cimbri": "aalborg", "lugii": "wroclaw", "gutones": "gdansk",
    "baltic_tribes": "vilnius", "finnic_tribes": "tallinn", "forest_tribes": "kyiv", "scandinavians": "stockholm",
    "raeti": "augusta_vindelicorum", "noricum": "virunum", "pannonians": "siscia", "illyrians": "scodra",
    "scordisci": "singidunum", "thrace": "seuthopolis", "dacia": "sarmizegetusa", "scythians": "crimea_scythian_neapolis",
    "sarmatians": "astrakhan", "bosporan_kingdom": "panticapaeum", "dahae_massagetae": "khwarazm",
    "greek_free_cities": "athens", "rhodes": "rhodes", "galatia": "ancyra", "cappadocia": "mazaca",
    "commagene": "samosata", "pontus": "sinope", "armenia": "artaxata", "iberia_kartli": "mtskheta",
    "caucasian_albania": "qabala", "atropatene": "takht_e_soleyman", "parthia": "ctesiphon", "persis": "persepolis",
    "elymais": "susa", "characene": "charax_spasinou", "adiabene": "arbela", "osrhoene": "edessa",
    "judea": "jerusalem", "nabataea": "petra", "arab_tribes": "tadmor_palmyra", "saba": "marib",
    "ptolemaic_egypt": "alexandria", "kush": "meroe", "libyan_tribes": "augila", "garamantes": "garama",
    "gaetuli": "sijilmasa", "numidia": "cirta", "mauretania": "iol_caesarea", "lusitani": "conimbriga",
    "celtiberi": "numantia", "cantabri": "asturica", "saka_sistan": "zaranj", "indo_scythians": "taxila",
    "indo_greek": "sagala", "yuezhi": "bactra", "kangju": "samarkand", "indian_republics": "mathura",
    "kanva": "vidisha", "satavahana": "nagpur",
}


def slug(s):
    return "".join(ch.lower() if ch.isalnum() else "_" for ch in s).strip("_")


def draw_traits(rng, fixed):
    chosen = [t for t in fixed if t in TRAIT_IDS]
    target = rng.choice([2, 3, 3, 4])
    pool = TRAIT_IDS[:]
    rng.shuffle(pool)
    for t in pool:
        if len(chosen) >= target:
            break
        if t in chosen or any(t in g and any(c in g for c in chosen) for g in EXCLUSIVE):
            continue
        chosen.append(t)
    return chosen[:5]


# Standing army on day one: START_ARMY_SHARE of the army cap (5 + 4 per province, see src/sim/economy.js),
# mostly infantry. It stands in the capital; nobody starts the game defenceless.
START_ARMY_SHARE = 0.6


def start_units(provinces):
    size = round(START_ARMY_SHARE * (5 + 4 * provinces))
    archers = round(size * 0.25)
    cavalry = round(size * 0.15)
    return {"infantry": size - archers - cavalry, "cavalry": cavalry, "archers": archers}


def main():
    states = json.loads((DATA / "states_52bc.json").read_text(encoding="utf-8"))
    mp = json.loads((DATA / "map_52bc.json").read_text(encoding="utf-8"))
    owned = {}
    for p in mp["provinces"]:
        owned.setdefault(p["owner"], []).append(p["id"])

    traits_out = [{"id": i, "nameHe": n, "descHe": d, "mods": m} for i, n, d, m in TRAITS + EXTRA_TRAITS]

    dynasties, dyn_ids = [], {}
    def dynasty(name):
        did = "dyn_" + slug(name)
        if did not in dyn_ids:
            dyn_ids[did] = name
            dynasties.append({"id": did, "name": name})
        return did

    out_states, chars = [], []
    used_capitals = set()
    used_names = {v[0] for v in NAMED.values()}
    for idx, s in enumerate(states):
        sid = s["id"]
        rng = random.Random(52_000 + idx)
        culture = CULTURE[sid]
        males, families = POOLS[culture]
        if sid in NAMED:
            name, dyn_name, birth, fixed = NAMED[sid]
        else:
            free = [n for n in males if n not in used_names]
            name = rng.choice(free) if free else rng.choice(males) + " II"
            dyn_name = rng.choice(families)
            birth = rng.randint(-120, -72)
            fixed = []
        used_names.add(name)
        traits = draw_traits(rng, fixed)
        cid = "c_" + sid
        chars.append({"id": cid, "name": name, "dynasty": dynasty(dyn_name),
                      "birthYear": birth, "traits": traits, "stateId": sid})
        cap = CAPITAL_HINT.get(sid)
        if cap not in owned.get(sid, []):
            cap = owned[sid][0]
        assert cap not in used_capitals
        used_capitals.add(cap)
        out_states.append({"id": sid, "name": s["name"], "color": s["color"],
                           "capital": cap, "rulerId": cid, "units": start_units(len(owned[sid]))})

    def dump(path, obj):
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    dump(DATA / "traits.json", traits_out)
    dump(DATA / "start_52bc.json", {"states": out_states, "characters": chars, "dynasties": dynasties})
    print(f"traits={len(traits_out)} states={len(out_states)} characters={len(chars)} dynasties={len(dynasties)}")


if __name__ == "__main__":
    main()
