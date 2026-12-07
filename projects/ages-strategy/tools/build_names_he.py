"""Build data/province_names_he.json: {provinceId: Hebrew name} for every province in
data/map_52bc.json. Deterministic; fails loudly if the dictionary and the map disagree.

Run:  python tools/build_names_he.py

Names flagged "period" below replace modern or anachronistic names that appear in the
map itself (e.g. Kyiv, Djanet) with an ancient tribal/regional name; the map is not edited.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP = ROOT / "data" / "map_52bc.json"
OUT = ROOT / "data" / "province_names_he.json"

NAMES = {
    # --- Italy ---
    "roma": "רומא", "capua": "קפואה", "neapolis": "נאפוליס", "tarentum": "טרנטום",
    "brundisium": "ברונדיסיום", "rhegium": "רגיום", "croton": "קרוטון", "paestum": "פאסטום",
    "beneventum": "בנוונטום", "luceria": "לוקריה", "canusium": "קנוסיום", "corfinium": "קורפיניום",
    "ancona": "אנקונה", "ariminum": "אריאמינום", "ravenna": "רוונה", "bononia": "בונוניה",
    "mutina": "מוטינה", "placentia": "פלקנטיה", "mediolanum": "מדיולנום", "verona": "ורונה",
    "patavium": "פטביום", "aquileia": "אקוויליה", "augusta_taurinorum": "אוגוסטה טאורינורום",
    "genua": "גנואה", "arretium": "ארטיום", "pisae": "פיזה", "perusia": "פרוסיה",
    "tarquinii": "טרקוויניי", "volsinii": "וולסיניי", "augusta_praetoria": "אוגוסטה פרטוריה",
    "tridentum": "טרידנטום", "pola": "פולה",
    # --- Sicily, Sardinia, Corsica ---
    "syracusae": "סירקוזה", "messana": "מסאנה", "lilybaeum": "ליליבאום", "panormus": "פנורמוס",
    "agrigentum": "אגריגנטום", "catana": "קטנה", "enna": "אנה", "caralis": "קראליס",
    "olbia_sardinia": "אולביה שבסרדיניה", "tharros": "תרוס", "aleria": "אלריה", "calvi": "קלווי",
    # --- Southern Gaul and Alps ---
    "narbo": "נרבו", "tolosa": "טולוסה", "nemausus": "נמאוסוס", "aquae_sextiae": "אקווה סקסטיה",
    "vienna_allobrogum": "ויאנה", "genava": "גנאווה", "valentia_gallia": "ולנטיה הגאלית",
    "forum_iulii": "פורום יוליי", "cularo": "קולרו", "carcaso": "קרקאסו", "cemenelum": "קמנלום",
    "vapincum": "ואפינקום", "brigantio_alpina": "בריגנטיו",
    # --- Greece, Macedonia, Illyria, Crete, islands, Cyprus ---
    "macedonia_thessalonica": "תסלוניקי", "amphipolis": "אמפיפוליס", "lychnidos": "ליכנידוס",
    "apollonia_illyria": "אפולוניה", "dyrrhachium": "דירכיום", "ambracia": "אמברקיה",
    "dodona": "דודונה", "corcyra": "קורקירה", "corinth": "קורינתוס", "thebes_boeotia": "תבאי",
    "larissa": "לריסה", "delphi": "דלפי", "patrae": "פטראי", "messene": "מסנה",
    "olympia": "אולימפיה", "argos": "ארגוס", "gortyn": "גורטין", "cydonia": "קידוניה",
    "itanos": "איטנוס", "lesbos_mytilene": "מיטילני", "chios": "כיוס", "samos": "סמוס",
    "naxos": "נקסוס", "euboea_chalcis": "כלקיס", "thasos": "תאסוס", "salamis_cyprus": "סלמיס",
    "paphos": "פפוס", "soli_cyprus": "סולי", "salona": "סלונה", "narona": "נרונה", "iader": "יאדר",
    # --- Asia Minor ---
    "byzantion": "ביזנטיון", "pergamon": "פרגמון", "ephesus": "אפסוס", "smyrna": "סמירנה",
    "sardis": "סרדיס", "aphrodisias": "אפרודיסיאס", "cyzicus": "קיזיקוס", "nicaea": "ניקאיה",
    "nicomedia": "ניקומדיה", "prusa": "פרוסה", "heraclea_pontica": "הרקליאה הפונטית",
    "halicarnassus": "הליקרנסוס", "xanthos": "קסנתוס", "termessos": "טרמסוס", "perge": "פרגה",
    "antiochia_pisidiae": "אנטיוכיה שבפיסידיה", "iconium": "איקוניום", "tarsus": "טרסוס",
    "alexandretta": "אלכסנדרטה", "anazarbus": "אנזרבוס",
    "seleucia_calycadnus": "סלאוקיה שעל הקליקדנוס",
    # --- Levant, Cyrenaica, Africa ---
    "antiochia_syria": "אנטיוכיה", "laodicea_syria": "לאודיקיה", "apamea_syria": "אפמיה",
    "damascus": "דמשק", "emesa": "אמסה", "berytus": "ביריטוס", "tyrus": "צור",
    "ptolemais_akko": "עכו", "gaza": "עזה", "philadelphia_decapolis": "פילדלפיה",
    "gerasa": "גרשה", "cyrene": "קירני", "berenice_cyrenaica": "ברניקי הקירנאית",
    "leptis_magna": "לפטיס מגנה", "oea": "אאה", "carthago": "קרתגו", "hadrumetum": "הדרומטום",
    "thapsus": "תפסוס", "sufetula": "סופטולה", "theveste": "תבסטה",
    "gafsa": "קפסה",  # period: Capsa (map says Gafsa)
    # --- Spain, Balearics ---
    "tarraco": "טרקו", "barcino": "ברקינו", "emporion": "אמפוריון", "saguntum": "סגונטום",
    "carthago_nova": "קרתגו החדשה", "castulo": "קסטולו", "corduba": "קורדובה",
    "hispalis": "היספליס", "gades": "גאדס", "malaca": "מלקה", "acci": "אקי",
    "emerita_region": "אמריטה", "olisipo": "אוליסיפו", "ilerda": "אילרדה", "salduba": "סלדובה",
    "osca": "אוסקה", "calagurris": "קלגוריס", "pompaelo": "פומפאלו", "palma_balearica": "פלמה",
    "ebusus": "אבוסוס", "mago": "מגו", "ebora": "אבורה",
    # --- Gaul ---
    "massilia": "מסיליה", "gergovia": "גרגוביה", "alesia_arvernorum": "אלזיה",
    "ruessio": "רואסיו", "avaricum": "אווריקום", "lemonum_lemovices": "למונום",
    "divona": "דיבונה", "segodunum": "סגודונום", "limonum": "לימונום",
    "mediolanum_santonum": "מדיולנום סנטונום", "bibracte": "ביבראקטה", "cabillonum": "קביללונום",
    "noviodunum_aeduorum": "נוביודונום", "lugdunum_segusiavi": "לוגדונום סגוסיאבי",
    "vesontio": "ווזונטיו", "aventicum": "אוונטיקום", "augusta_raurica": "אוגוסטה ראוריקה",
    "turicum": "טוריקום", "samarobriva": "סמרוברייבה", "bratuspantium": "ברטוספנטיום",
    "bagacum": "בגקום", "atuatuca": "אטואטוקה", "ganda_menapii": "גנדה", "gesoriacum": "גסוריקום",
    "rotomagus": "רוטומגוס", "noviomagus_batavorum": "נוביומגוס בטבורום", "frisia": "פריזיה",
    "durocortorum": "דורוקורטורום", "andematunnum": "אנדמטונום", "tullum_leucorum": "טולום",
    "augusta_treverorum": "אוגוסטה טרוורורום", "divodurum": "דיבודורום", "darioritum": "דריוריטום",
    "condate_redonum": "קונדטה", "portus_namnetum": "פורטוס נמנטום",
    "corseul": "קורסול",  # unsure: modern Breton town, no better period name known
    "vorgium": "ורגיום", "iuliomagus": "יוליומגוס", "caesarodunum": "קיסרודונום",
    "vindinum_cenomani": "וינדינום", "noviomagus_lexoviorum": "נוביומגוס לקסוביורום",
    "bajocasses": "בייוקסס", "cenabum": "קנבום", "agedincum": "אגדינקום", "lutetia": "לוטטיה",
    "augustobona": "אוגוסטובונה", "burdigala": "בורדיגלה", "elusa": "אלוסה",
    "lugdunum_convenarum": "לוגדונום קונבנרום", "aquae_tarbellicae": "אקווה טרבליקה",
    # --- Britain ---
    "londinium": "לונדיניום", "verulamium": "ורולמיום", "camulodunum": "קמולודונום",
    "durovernum": "דורוורנום", "calleva": "קלבה", "noviomagus_regnorum": "נוביומגוס רגנורום",
    "durnovaria": "דורנובריה", "isca_dumnoniorum": "איסקה", "corinium": "קורינים",
    "aquae_sulis": "אקווה סוליס", "venta_silurum": "ונטה סילורום", "segontium": "סגונטיום",
    "moridunum": "מורידונום", "viroconium": "ויריקוניום", "venta_icenorum": "ונטה איקנורום",
    "ratae": "רטה", "lindum": "לינדום", "eboracum": "אבורקום", "cataractonium": "קטרקטוניום",
    "luguvalium": "לוגובליום", "mancunium": "מנקוניום", "trimontium": "טרימונטיום",
    "alauna": "אלאונה",
    "inverness": "קלדוניה",  # period: Caledonia
    "orcades": "אורקדס",
    # --- Ireland ---
    "tara": "תרה", "cashel": "מומו",  # period: Munster, Cashel is medieval
    "emain_macha": "אמין מחה", "cruachan": "קרוחן",
    "galway": "נגנטאי",  # period: Nagnatai (Ptolemy)
    "cork": "איוורני",  # period: Iverni (Ptolemy)
    "donegal": "ויניקניי",  # period: Venicnii (Ptolemy)
    # --- Germania, Denmark, Baltic ---
    "wurzburg": "הרמונדורי",  # period: Hermunduri
    "noricum_nuremberg": "נוריקום",
    "neckar_stuttgart": "אגרי דקומטס",  # period: Agri Decumates
    "freiburg_black_forest": "היער ההרקיני",  # period: Hercynian forest
    "argentorate": "ארגנטורטה",
    "berlin_semnones": "סמנונים",  # period: Semnones
    "leipzig": "לייפציג",  # unsure: no ancient name known
    "dresden": "דרזדן",  # unsure: no ancient name known
    "elbe_langobardi": "לנגובארדים", "mogontiacum": "מוגונטיאקום",
    "chauci_cuxhaven": "קאוצי",  # period: Chauci
    "hamburg": "המבורג",  # unsure: no ancient name known
    "weser": "ויסורגיס",  # period: Visurgis
    "teutoburg": "טויטובורג",
    "osnabruck": "ברוקטרי",  # period: Bructeri
    "fulda": "קטי",  # period: Chatti
    "kassel": "מטיאום",  # period: Mattium
    "colonia_agrippina": "אופידום אובייורום",  # period: Oppidum Ubiorum (Cologne pre-colony)
    "aalborg": "קימברי",  # period: Cimbri
    "ribe": "כרסונסוס הקימברית", "zealand": "זילנד", "fyn": "פיון",
    "lubeck": "טויטונים",  # period: Teutones
    "boiohaemum": "בויהמום",
    "brno": "קוטיני",  # period: Cotini
    "wroclaw": "סילינגים",  # period: Silingi
    "krakow": "לוגים",  # period: Lugii
    "warsaw": "ונדים",  # period: Venedi
    "gdansk": "גוטונים",  # period: Gutones
    "stettin": "רוגי",  # period: Rugii
    "vilnius": "גלינדים",  # period: Galindae
    "riga": "אסטי",  # period: Aestii
    "kaunas": "סודובים",  # period: Sudovians
    "minsk": "בודינים",  # period: Budini
    "tallinn": "פני",  # period: Fenni
    "tartu": "אסטונים",
    "novgorod": "נובגורוד",  # unsure: no ancient name known
    "yaroslavl": "ירוסלב",  # unsure: no ancient name known
    "nizhny": "ניז'ני",  # unsure: no ancient name known
    "kazan": "קזאן",  # unsure: no ancient name known
    "smolensk": "סמולנסק",  # unsure: no ancient name known
    "moscow_region": "אזור מוסקבה",  # unsure: no ancient name known
    "kyiv": "נאורי",  # period: Neuri (Herodotus), map says Kyiv
    "kursk": "קורסק",  # unsure: no ancient name known
    "ufa": "אופה",  # unsure: no ancient name known
    # --- Scandinavia ---
    "skane": "סקנדיה", "gothenburg": "גאוטאר", "stockholm": "סוביונים",
    "oslo": "הילביונים", "stavanger": "רוגלנד", "gotland": "גוטלנד",
    "kalmar": "קלמר",  # unsure: no ancient name known
    # --- Alps, Danube, Balkans ---
    "brigantium_raetorum": "בריגנטיום ראטיה", "curia": "קוריה", "veldidena": "ולדידנה",
    "augusta_vindelicorum": "אוגוסטה וינדליקורום",
    "munich": "וינדליקיה",  # period: Vindelicia
    "castra_regina": "קסטרה רגינה", "virunum": "ויורנום", "iuvavum": "יובבום", "celeia": "קלייה",
    "emona": "אמונה", "siscia": "סיסקיה", "sirmium": "סירמיום", "aquincum": "אקווינקום",
    "savaria": "סבריה", "sopianae": "סופיאנה", "scodra": "סקודרה",
    "sarajevo": "דאיסיטיאטי",  # period: Daesitiates
    "doclea": "דוקלאה", "delminium": "דלמיניום", "singidunum": "סינגידונום", "naissus": "נאיסוס",
    "ratiaria": "רטיריה", "scupi": "סקופי", "serdica": "סרדיקה", "philippopolis": "פיליפופוליס",
    "odessos": "אודסוס",
    "adrianople": "אוסקודמה",  # period: Uskudama (Hadrianopolis founded 2nd c. AD)
    "seuthopolis": "סאותופוליס", "novae": "נובה", "apollonia_pontica": "אפולוניה הפונטית",
    # --- Dacia, Black Sea, steppe ---
    "sarmizegetusa": "סרמיזגטוסה", "apulum": "אפולום", "napoca": "נפוקה",
    "maramures": "מרמורש",  # unsure: modern region name
    "histria": "היסטריה", "tyras": "טיראס",
    "iasi": "קרפי",  # period: Carpi
    "bucharest_region": "גטים",  # period: Getae
    "oltenia": "אלוטוס",  # period: Alutus (river Olt)
    "banat_tibiscum": "טיביסקום",
    "tisza_plain": "פתיסוס",  # period: Pathissus (river Tisza)
    "olbia": "אולביה", "borysthenes": "בוריסתנס",
    "crimea_scythian_neapolis": "נאפוליס הסקיתית",
    "perekop": "טפראי",  # period: Taphrae
    "dnipro": "דנאפריס",  # period: Danapris
    "panticapaeum": "פנטיקפאום", "chersonesos": "כרסונסוס", "tanais": "טנאיס",
    "phanagoria": "פנגוריה", "kuban_maeotians": "מאיוטים",
    "kharkiv": "חרקוב",  # unsure: no ancient name known
    "voronezh": "ורונז'",  # unsure: no ancient name known
    "tsaritsyn": "צאריצין",  # unsure: no ancient name known
    "astrakhan": "אסטרחן",  # unsure: no ancient name known
    "atyrau": "אטיראו",  # unsure: no ancient name known
    "samara": "סמארה",  # unsure: no ancient name known
    "orenburg": "אורנבורג",  # unsure: no ancient name known
    "caucasus_aorsi": "אורסים", "khwarazm": "חורזם",
    "kara_kum": "קרקום",  # unsure: no ancient name known
    "aral": "מסגטים",  # period: Massagetae
    "ustyurt": "דהאי",  # period: Dahae
    "mangyshlak": "קספיים",  # period: Caspii
    "aktobe": "אקטובה",  # unsure: no ancient name known
    # --- Greece (core) and Asia Minor interior ---
    "athens": "אתונה", "sparta": "ספרטה", "rhodes": "רודוס", "ancyra": "אנקירה",
    "pessinus": "פסינוס", "tavium": "טביום", "mazaca": "מזקה", "tyana": "טיאנה",
    "comana_cappadocia": "קומנה", "melitene": "מליטנה", "samosata": "סמוסטה", "zeugma": "זאוגמה",
    "sinope": "סינופה", "amisos": "אמיסוס", "amaseia": "אמסיה", "trapezus": "טרפזוס",
    "zela": "זלה", "phasis": "פסיס", "aea_kutaisi": "איאה", "dioscurias": "דיוסקוריאס",
    "paphlagonia_gangra": "פפלגוניה", "artaxata": "ארטקסטה", "tigranocerta": "טיגרנוקרטה",
    "van": "טושפה",  # period: Tushpa
    "theodosiopolis": "קארין",  # period: Karin (Theodosiopolis founded 5th c. AD)
    "sophene": "סופנה", "nisibis": "נציבין", "armenia_minor": "ארמניה הקטנה",
    "mtskheta": "מצחתה", "samtskhe": "מסכי", "qabala": "קבלקה",
    "baku": "אלבניה",  # period: Caucasian Albania
    "derbent": "שערי הכספי",  # period: Caspian Gates
    "ganja": "גנג'ה",  # unsure: no ancient name known
    "tabriz": "טבריז", "takht_e_soleyman": "גנזק", "ardabil": "ארדביל", "urmia": "אורמיה",
    "gilan": "קדוסים",  # period: Cadusii
    # --- Mesopotamia, Iran ---
    "ctesiphon": "קטסיפון", "babylon": "בבל", "nippur": "ניפור", "nineveh": "נינוה",
    "assur": "אשור", "hatra": "חטרא", "dura_europos": "דורה אירופוס", "hit": "היט",
    "ecbatana": "אקבטנה", "rhagae": "רגאי", "hecatompylos": "הקטומפילוס", "nisa": "ניסה",
    "kerman": "כרמניה",  # period: Carmania
    "yazd": "איסטיכי",  # period: Isatichae
    "gabae": "גבאי", "gorgan_hyrcania": "היורקניה",
    "sari": "זדרקרטה",  # period: Zadrakarta
    "tus": "טוס", "aria_herat": "ארטקואנה", "merv": "מרו", "sarakhs": "סרחס",
    "harmozia": "הרמוזיה", "makran_pura": "פורה", "gedrosia_coast": "גדרוסיה",
    "kermanshah": "קרמנשאה",  # unsure: no ancient name known
    "arbela": "ארבלה", "edessa": "אדסה", "carrhae": "חרן", "persepolis": "פרספוליס",
    "bushehr": "בושהר",  # unsure: no ancient name known
    "susa": "שושן",
    "masjed_soleyman": "עילם",  # period: Elymais
    "charax_spasinou": "חרקס",
    # --- Judea, Arabia ---
    "jerusalem": "ירושלים", "samaria": "שומרון", "sepphoris": "ציפורי", "joppa": "יפו",
    "hebron_idumea": "חברון", "petra": "פטרה", "bostra": "בוסרה", "hegra": "חגרה", "aila": "אילת",
    "elusa_negev": "חלוצה", "hauran": "חורן", "tadmor_palmyra": "תדמור", "dumat_al_jandal": "דומה",
    "tayma": "תימא", "yathrib": "יתריב", "mecca": "מכה", "gerrha": "גרהא", "riyadh_najd": "נג'ד",
    "hail": "חאיל",  # unsure: no ancient name known
    "wadi_dawasir": "ואדי דוואסיר",
    "sohar": "אומנה",  # period: Omana
    "bahrain_dilmun": "דילמון",
    "rutba": "רוטבה",  # unsure: no ancient name known
    "asir": "עסיר", "marib": "מריב", "sanaa": "צנעא", "shabwa": "שבוה", "sumhuram": "סומהורם",
    "najran": "נג'רן", "aden": "עדן",
    # --- Egypt, Nubia ---
    "alexandria": "אלכסנדריה", "memphis": "ממפיס", "pelusium": "פלוסיון", "arsinoe_fayum": "ארסינואה",
    "oxyrhynchus": "אוקסירינכוס", "thebes_egypt": "נא אמון", "syene": "סוונה",
    "berenice_troglodytica": "ברניקי הטרוגלודיטית", "myos_hormos": "מיוס הורמוס", "sinai": "סיני",
    "siwa": "סיוואה", "kharga": "היביס", "tanis": "צען", "naucratis": "נאוקרטיס",
    "paraetonium": "פרטוניום", "napata": "נפטה", "meroe": "מרוה", "qasr_ibrim": "פרימיס",
    "suakin": "סואקין",  # unsure: no ancient name known
    "red_sea_hills": "הרי הים האדום",
    # --- Libya, Sahara, Maghreb ---
    "augila": "אוגילה", "philaenorum": "פילאני",
    "kufra": "קופרה",  # unsure: no ancient name known
    "sirte": "סירטיס",  # period: Syrtis
    "garama": "גרמה", "ghadames": "קידמס",  # period: Cydamus
    "tibesti": "טיבסטי",  # unsure: no ancient name known
    "djanet": "טאסילי",  # period: Tassili (map says Djanet); unsure
    "murzuk_sands": "מורזוק",  # unsure: no ancient name known
    "hoggar": "הוגר",  # unsure: no ancient name known
    "ouargla": "ורגלה",  # unsure: no ancient name known
    "sijilmasa": "סיג'למאסה",  # unsure: founded 8th c. AD, no ancient name known
    "laghouat": "לגואט",  # unsure: no ancient name known
    "zemmour": "זמור",  # unsure: no ancient name known
    "tindouf": "טינדוף",  # unsure: no ancient name known
    "cirta": "קירטה", "hippo_regius": "היפו רגיוס", "zama": "זמה", "tubusuptu": "טובוסופטו",
    "sitifis": "סיטיפיס",
    "biskra": "ויסקרה",  # period: Vescera
    "lambaesis": "למבסיס", "tebessa_highlands": "הרמות הנומידיות",
    "iol_caesarea": "יול קיסריה", "icosium": "איקוסיום", "siga": "סיגה", "tingis": "טינגיס",
    "volubilis": "ווליביליס", "lixus": "ליקסוס", "sala": "סלה", "atlas_marrakesh": "הרי האטלס",
    "mogador": "מוגדור", "pomaria": "פומריה", "rusadir": "רוסדיר",
    # --- Iberia interior ---
    "conimbriga": "קונימבריגה", "salmantica": "סלמנטיקה",
    "viseu": "ויסאו",  # unsure: no ancient name known
    "augustobriga": "אוגוסטוברגה", "norba": "נורבה", "numantia": "נומנטיה",
    "segobriga": "סגוברגה", "segovia": "סגוביה", "pallantia": "פלנטיה", "toletum": "טולטום",
    "cuenca": "ולריה",  # period: Valeria
    "bracara": "ברקרה", "lucus_augusti": "לוקוס אוגוסטי", "asturica": "אסטוריקה", "legio": "לגיו",
    "santander": "פורטוס ויקטוריה",  # period: Portus Victoriae
    "brigantium": "בריגנטיום גלאיקיה",
    "burgos": "בורגוס",  # unsure: no ancient name known
    "portus_cale": "פורטוס קלה", "asturias_oviedo": "אסטוריאס",
    # --- Afghanistan, Central and South Asia ---
    "zaranj": "דרנגיאנה",  # period: Drangiana
    "kandahar": "אראכוסיה",  # period: Arachosia
    "ghazni": "גזקה",  # period: Gazaka
    "farah": "פראה",
    "quetta": "קווטה",  # unsure: no ancient name known
    "pushkalavati": "פושקלווטי", "taxila": "טקסילה",
    "chitral": "צ'יטרל",  # unsure: no ancient name known
    "barbaricum": "ברברקום", "patala": "פטלה", "kutch_rann": "קוץ'",
    "indus_valley_sukkur": "סוכור",  # unsure
    "lower_sindh": "סינד התחתונה", "kabul": "קאבול", "sagala": "סגלה",
    "lahore": "לאהור",  # unsure: no ancient name known
    "jalalabad": "נגרהר",  # period: Nagarahara
    "bactra": "בקטרה",
    "kunduz": "קונדוז",  # unsure: no ancient name known
    "badakhshan": "בדחשאן", "bamiyan": "במיאן", "ghor": "גור", "termez": "תרמז",
    "bukhara": "בוכרה", "samarkand": "מרקנדה",  # period: Maracanda
    "chach_tashkent": "צ'אץ'",  # period: Chach
    "fergana": "דאיואן",  # period: Dayuan
    "talas": "טלאס", "hissar": "חיסאר",
    "turkestan_syr": "יקסרטס",  # period: Jaxartes
    "multan": "מולטן", "dwarka_saurashtra": "דוואראקה", "ujjain": "אוג'יין", "mathura": "מתורה",
    "indraprastha": "אינדרפרסטה",
    "ambala": "קורוקשטרה",  # period: Kurukshetra
    "kangra": "טריגרטה",  # period: Trigarta
    "srinagar": "קשמיר",  # period: Kashmir (Srinagar founded 6th c. AD)
    "pushkar": "פושקר",
    "jaisalmer": "ג'איסלמר",  # unsure: no ancient name known
    "hastinapura": "הסטינאפורה",
    "ahmedabad": "אחמדאבאד",  # unsure: founded 1411, no ancient name known
    "bharuch": "בריגאזה",  # period: Barygaza
    "vidisha": "וידישה",
    "gwalior": "גוואליור",  # unsure: no ancient name known
    "kosambi": "קושמבי",
    "nagpur": "נאגפור",  # unsure: no ancient name known
}


def main() -> int:
    provinces = json.loads(MAP.read_text(encoding="utf-8"))["provinces"]
    ids = [p["id"] for p in provinces]
    missing = [i for i in ids if i not in NAMES]
    extra = [k for k in NAMES if k not in set(ids)]
    if missing or extra:
        print(f"FAIL: missing from dictionary: {missing}; no matching province: {extra}", file=sys.stderr)
        return 1
    out = {i: NAMES[i] for i in ids}  # map order, deterministic
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {len(out)} names to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
