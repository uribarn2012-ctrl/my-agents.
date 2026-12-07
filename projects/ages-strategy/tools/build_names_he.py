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
    "agrigentum": "אגריגנטום", "catana": "קטניה", "enna": "אנה", "caralis": "קראליס",
    "olbia_sardinia": "אולביה שבסרדיניה", "tharros": "תרוס", "aleria": "אלריה", "calvi": "קורסיקה",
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
    "corseul": "קוריוסוליטי",  # period (map name is modern)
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
    "tara": "טרה", "cashel": "מומאן",  # period: Munster, Cashel is medieval
    "emain_macha": "אמין מחה", "cruachan": "קרוחן",
    "galway": "נגנטאי",  # period: Nagnatai (Ptolemy)
    "cork": "איוורני",  # period: Iverni (Ptolemy)
    "donegal": "ויניקניי",  # period: Venicnii (Ptolemy)
    # --- Germania, Denmark, Baltic ---
    "wurzburg": "מרקומאנים",  # period: Hermunduri
    "noricum_nuremberg": "נוריקום",
    "neckar_stuttgart": "אגרי דקומטס",  # period: Agri Decumates
    "freiburg_black_forest": "היער ההרקיני",  # period: Hercynian forest
    "argentorate": "ארגנטורטה",
    "berlin_semnones": "סמנונים",  # period: Semnones
    "leipzig": "הרמונדורים",  # period (map name is modern)
    "dresden": "סואבים",  # period (map name is modern)
    "elbe_langobardi": "לנגובארדים", "mogontiacum": "מוגונטיאקום",
    "chauci_cuxhaven": "קאוצי",  # period: Chauci
    "hamburg": "הארודים",  # period (map name is modern)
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
    "novgorod": "מלנכלאנים",  # period (map name is modern)
    "yaroslavl": "אנדרופאגים",  # period (map name is modern)
    "nizhny": "איירקאי",  # period (map name is modern)
    "kazan": "ארגיפאיים",  # period (map name is modern)
    "smolensk": "גלונים",  # period (map name is modern)
    "moscow_region": "תיסגטים",  # period (map name is modern)
    "kyiv": "נאורי",  # period: Neuri (Herodotus), map says Kyiv
    "kursk": "סאורומטים",  # period (map name is modern)
    "ufa": "איסדונים",  # period (map name is modern)
    # --- Scandinavia ---
    "skane": "סקנדיה", "gothenburg": "גאוטאר", "stockholm": "סוביונים",
    "oslo": "הילביונים", "stavanger": "רוגלנד", "gotland": "גוטלנד",
    "kalmar": "קאידנוי",  # period (map name is modern)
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
    "maramures": "דאקים החופשיים",  # period (map name is modern)
    "histria": "היסטריה", "tyras": "טיראס",
    "iasi": "קוסטובוקי",  # period: Carpi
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
    "kharkiv": "סקיתים החקלאים",  # period (map name is modern)
    "voronezh": "סאורומטים הצפוניים",  # period (map name is modern)
    "tsaritsyn": "סיראקים",  # period (map name is modern)
    "astrakhan": "אורסים",  # period (map name is modern)
    "atyrau": "סרמטים",  # period (map name is modern)
    "samara": "סרמטים המזרחיים",  # period (map name is modern)
    "orenburg": "יאזיגים",  # period (map name is modern)
    "caucasus_aorsi": "אורסים הקווקזיים", "khwarazm": "חורזם",
    "kara_kum": "אפרנים",  # period (map name is modern)
    "aral": "מסגטים",  # period: Massagetae
    "ustyurt": "דהאי",  # period: Dahae
    "mangyshlak": "קספיים",  # period: Caspii
    "aktobe": "איסדונים המזרחיים",  # period (map name is modern)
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
    "derbent": "שערי אלבניה",  # period: Caspian Gates
    "ganja": "אוטי",  # period (map name is modern)
    "tabriz": "אטרופטנה", "takht_e_soleyman": "גנזק", "ardabil": "קדוסיה", "urmia": "אורמיה",
    "gilan": "קדוסים",  # period: Cadusii
    # --- Mesopotamia, Iran ---
    "ctesiphon": "קטסיפון", "babylon": "בבל", "nippur": "ניפור", "nineveh": "נינוה",
    "assur": "אשור", "hatra": "חטרא", "dura_europos": "דורה אירופוס", "hit": "היט",
    "ecbatana": "אקבטנה", "rhagae": "רגאי", "hecatompylos": "הקטומפילוס", "nisa": "ניסה",
    "kerman": "כרמניה",  # period: Carmania
    "yazd": "מדיה המדברית",  # period: Isatichae
    "gabae": "גבאי", "gorgan_hyrcania": "היורקניה",
    "sari": "זדרקרטה",  # period: Zadrakarta
    "tus": "טוס", "aria_herat": "ארטקואנה", "merv": "מרו", "sarakhs": "סרחס",
    "harmozia": "הרמוזיה", "makran_pura": "פורה", "gedrosia_coast": "גדרוסיה",
    "kermanshah": "בגיסטנה",  # period (map name is modern)
    "arbela": "ארבלה", "edessa": "אדסה", "carrhae": "חרן", "persepolis": "פרספוליס",
    "bushehr": "תאוקה",  # period (map name is modern)
    "susa": "שושן",
    "masjed_soleyman": "עילם",  # period: Elymais
    "charax_spasinou": "חרקס",
    # --- Judea, Arabia ---
    "jerusalem": "ירושלים", "samaria": "שומרון", "sepphoris": "ציפורי", "joppa": "יפו",
    "hebron_idumea": "חברון", "petra": "פטרה", "bostra": "בוסרה", "hegra": "חגרה", "aila": "אילת",
    "elusa_negev": "חלוצה", "hauran": "חורן", "tadmor_palmyra": "תדמור", "dumat_al_jandal": "דומה",
    "tayma": "תימא", "yathrib": "יתריב", "mecca": "מכה", "gerrha": "גרהא", "riyadh_najd": "נג׳ד",
    "hail": "תמוד",  # period (map name is modern)
    "wadi_dawasir": "ואדי דוואסיר",
    "sohar": "מגן",  # period: Omana
    "bahrain_dilmun": "דילמון",
    "rutba": "קדר",  # period (map name is modern)
    "asir": "עסיר", "marib": "מריב", "sanaa": "צנעא", "shabwa": "שבוה", "sumhuram": "סומהורם",
    "najran": "נג׳רן", "aden": "עדן",
    # --- Egypt, Nubia ---
    "alexandria": "אלכסנדריה", "memphis": "ממפיס", "pelusium": "פלוסיון", "arsinoe_fayum": "ארסינואה",
    "oxyrhynchus": "אוקסירינכוס", "thebes_egypt": "נא אמון", "syene": "סוונה",
    "berenice_troglodytica": "ברניקי הטרוגלודיטית", "myos_hormos": "מיוס הורמוס", "sinai": "סיני",
    "siwa": "סיוואה", "kharga": "היביס", "tanis": "צען", "naucratis": "נאוקרטיס",
    "paraetonium": "פרטוניום", "napata": "נפטה", "meroe": "מרוה", "qasr_ibrim": "פרימיס",
    "suakin": "בלמיים",  # period (map name is modern)
    "red_sea_hills": "הרי הים האדום",
    # --- Libya, Sahara, Maghreb ---
    "augila": "אוגילה", "philaenorum": "פילאני",
    "kufra": "גרמנטים המזרחיים",  # period (map name is modern)
    "sirte": "סירטיס",  # period: Syrtis
    "garama": "גרמה", "ghadames": "קידמס",  # period: Cydamus
    "tibesti": "טרוגלודיטים",  # period (map name is modern)
    "djanet": "פזניה הדרומית",  # period (map name is modern)
    "murzuk_sands": "פזניה",  # period (map name is modern)
    "hoggar": "גאטולים",  # period (map name is modern)
    "ouargla": "גאטוליה",  # period (map name is modern)
    "sijilmasa": "גאטוליה המערבית",  # period (map name is modern)
    "laghouat": "נומידיה הדרומית",  # period (map name is modern)
    "zemmour": "גאטולים המערביים",  # period (map name is modern)
    "tindouf": "פארוסי",  # period (map name is modern)
    "cirta": "קירטה", "hippo_regius": "היפו רגיוס", "zama": "זמה", "tubusuptu": "טובוסופטו",
    "sitifis": "סיטיפיס",
    "biskra": "ויסקרה",  # period: Vescera
    "lambaesis": "למבסיס", "tebessa_highlands": "הרמות הנומידיות",
    "iol_caesarea": "יול קיסריה", "icosium": "איקוסיום", "siga": "סיגה", "tingis": "טינגיס",
    "volubilis": "ווליביליס", "lixus": "ליקסוס", "sala": "סלה", "atlas_marrakesh": "הרי האטלס",
    "mogador": "מוגדור", "pomaria": "פומריה", "rusadir": "רוסדיר",
    # --- Iberia interior ---
    "conimbriga": "קונימבריגה", "salmantica": "סלמנטיקה",
    "viseu": "ויסאיום",  # period (map name is modern)
    "augustobriga": "אוגוסטוברגה", "norba": "נורבה", "numantia": "נומנטיה",
    "segobriga": "סגוברגה", "segovia": "סגוביה", "pallantia": "פלנטיה", "toletum": "טולטום",
    "cuenca": "ולריה",  # period: Valeria
    "bracara": "ברקרה", "lucus_augusti": "לוקוס אוגוסטי", "asturica": "אסטוריקה", "legio": "לגיו",
    "santander": "פורטוס ויקטוריה",  # period: Portus Victoriae
    "brigantium": "בריגנטיום גלאיקיה",
    "burgos": "אוטריגונים",  # period (map name is modern)
    "portus_cale": "פורטוס קלה", "asturias_oviedo": "אסטוריאס",
    # --- Afghanistan, Central and South Asia ---
    "zaranj": "דרנגיאנה",  # period: Drangiana
    "kandahar": "אראכוסיה",  # period: Arachosia
    "ghazni": "גזקה",  # period: Gazaka
    "farah": "פראה",
    "quetta": "גדרוסיה הצפונית",  # period (map name is modern)
    "pushkalavati": "פושקלווטי", "taxila": "טקסילה",
    "chitral": "דרדים",  # period (map name is modern)
    "barbaricum": "ברברקום", "patala": "פטלה", "kutch_rann": "קוץ׳",
    "indus_valley_sukkur": "מוסיקנוס",  # period (map name is modern)
    "lower_sindh": "סינד התחתונה", "kabul": "קאבול", "sagala": "סגלה",
    "lahore": "קתאיי",  # period (map name is modern)
    "jalalabad": "נגרהר",  # period: Nagarahara
    "bactra": "בקטרה",
    "kunduz": "בקטריה העליונה",  # period (map name is modern)
    "badakhshan": "בדחשאן", "bamiyan": "במיאן", "ghor": "גור", "termez": "תרמז",
    "bukhara": "בוכרה", "samarkand": "מרקנדה",  # period: Maracanda
    "chach_tashkent": "צ׳אץ׳",  # period: Chach
    "fergana": "דאיואן",  # period: Dayuan
    "talas": "טלאס", "hissar": "חיסאר",
    "turkestan_syr": "יקסרטס",  # period: Jaxartes
    "multan": "מולטן", "dwarka_saurashtra": "דוואראקה", "ujjain": "אוג׳יין", "mathura": "מתורה",
    "indraprastha": "אינדרפרסטה",
    "ambala": "קורוקשטרה",  # period: Kurukshetra
    "kangra": "טריגרטה",  # period: Trigarta
    "srinagar": "קשמיר",  # period: Kashmir (Srinagar founded 6th c. AD)
    "pushkar": "פושקר",
    "jaisalmer": "מארו",  # period (map name is modern)
    "hastinapura": "הסטינאפורה",
    "ahmedabad": "אנרטה",  # period (map name is modern)
    "bharuch": "בריגאזה",  # period: Barygaza
    "vidisha": "וידישה",
    "gwalior": "פדמאוותי",  # period (map name is modern)
    "kosambi": "קושמבי",
    "nagpur": "וידרבהה",  # period (map name is modern)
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
