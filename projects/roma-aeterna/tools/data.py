"""Hand-written data for Roma Aeterna: dates, named characters, names, gods."""

# 52 BC is mapped to game year 865 (game_year = 917 - BC_year).
T = "865.1.25"  # titles change hands a week before the start, so courts exist on day one
D = "865.2.1"   # bookmark start (Feb 52 BC)
R = "865.2.2"   # vanilla world restored (so 867/1066/1178 stay exactly as before)
X = "865.2.3"   # mod characters leave the stage in vanilla bookmarks

# ---------------------------------------------------------------- dynasties
# key -> (name, prefix or None, culture)
DYNASTIES = {
    "iulii": ("Julius", None, "roman"),
    "pompeii": ("Pompeius", None, "roman"),
    "antonii": ("Antonius", None, "roman"),
    "iunii": ("Junius", None, "roman"),
    "cassii": ("Cassius", None, "roman"),
    "tullii": ("Tullius", None, "roman"),
    "octavii": ("Octavius", None, "roman"),
    "calpurnii": ("Calpurnius", None, "roman"),
    "aurelii": ("Aurelius", None, "roman"),
    "cornelii": ("Cornelius", None, "roman"),
    "atii": ("Atius", None, "roman"),
    "porcii": ("Porcius", None, "roman"),
    "caecilii": ("Caecilius", None, "roman"),
    "claudii": ("Claudius", None, "roman"),
    "servilii": ("Servilius", None, "roman"),
    "labieni": ("Labienus", None, "roman"),
    "terentii": ("Terentius", None, "roman"),
    "mucii": ("Mucius", None, "roman"),
    "ptolemies": ("the Ptolemies", "dynnp_of", "macedonian"),
    "arverni": ("the Arverni", "dynnp_of", "gallic"),
    "senones": ("the Senones", "dynnp_of", "gallic"),
}
# key -> (name, dynasty)
HOUSES = {
    "caesar": ("Caesar", "iulii"),
    "brutus": ("Brutus", "iunii"),
    "silanus": ("Silanus", "iunii"),
    "longinus": ("Longinus", "cassii"),
    "cicero": ("Cicero", "tullii"),
    "piso": ("Piso", "calpurnii"),
    "cotta": ("Cotta", "aurelii"),
    "cinna": ("Cinna", "cornelii"),
    "balbus": ("Balbus", "atii"),
    "cato": ("Cato", "porcii"),
    "metellus": ("Metellus", "caecilii"),
    "marcellus": ("Marcellus", "claudii"),
    "caepio": ("Caepio", "servilii"),
}

# Generated nobles draw dynasties from these pools.
ROMAN_GENTES = ["Aemilius", "Valerius", "Fabius", "Sulpicius", "Licinius", "Domitius", "Marcius",
                "Hortensius", "Lucretius", "Manlius", "Quinctius", "Sempronius", "Popillius",
                "Postumius", "Furius", "Scribonius", "Munatius", "Asinius", "Sallustius", "Afranius",
                "Petreius", "Trebonius", "Gabinius", "Annius", "Vibius", "Hirtius", "Plautius",
                "Fulvius", "Acilius", "Minucius", "Pupius", "Vipsanius", "Vatinius", "Sextius",
                "Considius", "Lollius", "Memmius", "Rutilius", "Titius", "Volcatius", "Varius",
                "Caninius", "Fufius", "Hostilius", "Juventius", "Nonius", "Ofellius", "Papirius",
                "Sergius", "Statilius", "Tremellius", "Ummidius", "Vettius", "Visellius"]
GREEK_FAMILIES = ["Alkmaionid", "Philaid", "Eteoboutad", "Kerykid", "Eumolpid", "Bakchiad",
                  "Lykomid", "Kodrid", "Neleid", "Aiakid", "Herakleid", "Antigonid", "Attalid",
                  "Pyrrhid", "Seleukid", "Argead", "Eupatrid", "Gephyraid", "Phytalid", "Salaminid"]
EGYPT_PLACES = ["Memphis", "Thebes", "Sais", "Hermopolis", "Edfu", "Bubastis", "Tanis",
                "Heracleopolis", "Coptos", "Elephantine", "Abydos", "Mendes", "Athribis", "Letopolis"]

# Gallic duchy -> tribe (dynasty name)
GAUL_TRIBES = {
    "d_valois": "Bellovaci", "d_berry": "Bituriges", "d_anjou": "Andecavi", "d_normandy": "Aulerci",
    "d_orleans": "Carnutes", "d_champagne": "Remi", "d_burgundy": "Aedui", "d_flanders": "Atrebates",
    "d_gascogne": "Vivisci", "d_aquitaine": "Santones", "d_armagnac": "Ausci", "d_poitou": "Pictones",
    "d_auvergne": "Arverni", "d_bourbon": "Lemovices", "d_brittany": "Veneti",
    "d_upper_burgundy": "Sequani", "d_transjurania": "Helvetii", "d_luxembourg": "Eburones",
    "d_brabant": "Nervii", "d_upper_lorraine": "Treveri", "d_bar": "Leuci",
}

# ---------------------------------------------------------------- names
PRAENOMINA = ["Gaius", "Lucius", "Marcus", "Publius", "Quintus", "Titus", "Gnaeus", "Aulus",
              "Decimus", "Servius", "Sextus", "Spurius", "Tiberius", "Manius", "Appius", "Numerius"]
GREEK_MALE = ["Alexandros", "Philippos", "Demetrios", "Antigonos", "Lysimachos", "Nikanor",
              "Kleomenes", "Aristeides", "Theodoros", "Dionysios", "Apollonios", "Herakleides",
              "Nikias", "Kallias", "Lykurgos", "Sosibios", "Polemon", "Archelaos", "Agathokles",
              "Menandros", "Isokrates", "Diodotos", "Eumenes", "Attalos", "Pyrrhos", "Kassandros",
              "Leonidas", "Timon", "Xenophon", "Krateros", "Lysandros", "Hipparchos", "Ptolemaios"]
EGYPT_MALE = ["Petosiris", "Harmachis", "Pasherenptah", "Padiusir", "Horemheb", "Nakhthorheb",
              "Psamtik", "Ahmose", "Ankhwennefer", "Hor", "Wennofer", "Djedhor", "Nesmin",
              "Petubastis", "Khaemwaset", "Senusret", "Paser", "Imhotep", "Harsiese", "Padiamun",
              "Nespaherenhat", "Irethorru", "Horsiese", "Pakhom"]
GALLIC_MALE = ["Commius", "Dumnorix", "Diviciacus", "Litaviccus", "Eporedorix", "Viridomarus",
               "Convictolitavis", "Cotus", "Lucterius", "Drappes", "Vercassivellaunus", "Correus",
               "Gutuater", "Critognatus", "Teutomatus", "Indutiomarus", "Cingetorix", "Cavarinus",
               "Moritasgus", "Tasgetius", "Galba", "Iccius", "Andecomborius", "Orgetorix",
               "Casticus", "Divico", "Nammeius", "Verucloetius", "Catuvolcus", "Boduognatus",
               "Sedullus", "Dumnacus", "Surus", "Epasnactus", "Lugotorix", "Togirix", "Segovax",
               "Taximagulus", "Adiatunnus", "Vercobius", "Celtillus", "Gobannitio", "Brennos",
               "Bellovesus", "Segovesus", "Ambigatus", "Camulogenus", "Ollovico", "Vertico",
               "Cativolcus", "Ategnatos", "Vindex", "Bituitos", "Luernios", "Congonnetiacus"]
GALLIC_FEMALE = ["Adiega", "Banona", "Brica", "Cintugena", "Dagomota", "Eppillia", "Matugenta",
                 "Ritomarca", "Senobena", "Tascovana", "Toutissa", "Vercana", "Vindia",
                 "Atepomara", "Onomaris", "Brigantia", "Epona", "Camma", "Andecamulla", "Rosmerta"]

# ---------------------------------------------------------------- named characters
# Every named character: key -> dict. Dates are game dates (917 - BC).
# "titles" are handled in build.py; here only people.
C = {}


def ch(key, **kw):
    kw["id"] = "roma_" + key
    C[key] = kw


# Julii
ch("caesar_elder", name="Gaius", house="caesar", birth="777.1.1", death="832.1.1",
   culture="roman", rite="roman_pagan", spouses=[("815.1.1", "aurelia")])
ch("aurelia", name="Aurelia", female=True, house="cotta", birth="797.1.1", death="863.8.1",
   culture="roman", rite="roman_pagan")
ch("caesar", name="Gaius", house="caesar", birth="817.7.12", culture="roman", rite="roman_pagan",
   father="caesar_elder", mother="aurelia",
   stats=dict(martial=14, diplomacy=12, intrigue=10, stewardship=9, learning=9, prowess=12),
   traits=["education_martial_4", "ambitious", "brave", "forgiving", "lustful", "strategist"],
   spouses=[("858.1.1", "calpurnia")],
   effects=[("865.1.1", "set_relation_rival = { target = character:roma_pompey reason = rival_historical }")])
ch("cornelia_cinna", name="Cornelia", female=True, house="cinna", birth="823.1.1", death="848.1.1",
   culture="roman", rite="roman_pagan", spouses=[("833.1.1", "caesar")])
ch("julia_daughter", name="Julia", female=True, house="caesar", birth="841.1.1", death="863.8.1",
   culture="roman", rite="roman_pagan", father="caesar", mother="cornelia_cinna",
   spouses=[("858.4.1", "pompey")])
ch("julia_minor", name="Julia", female=True, house="caesar", birth="816.1.1", culture="roman",
   rite="roman_pagan", father="caesar_elder", mother="aurelia", employer="caesar",
   spouses=[("834.1.1", "balbus")], traits=["content", "generous", "calm"])
ch("balbus", name="Marcus", house="balbus", birth="812.1.1", culture="roman", rite="roman_pagan",
   employer="caesar", traits=["calm", "content", "humble", "education_stewardship_2"])
ch("atia", name="Atia", female=True, house="balbus", birth="832.1.1", culture="roman",
   rite="roman_pagan", father="balbus", mother="julia_minor", employer="caesar",
   spouses=[("850.1.1", "octavius_elder")], traits=["chaste", "diligent", "just", "education_learning_3"])
ch("octavius_elder", name="Gaius", dyn="octavii", birth="817.1.1", death="858.1.1",
   culture="roman", rite="roman_pagan")
ch("octavia", name="Octavia", female=True, dyn="octavii", birth="848.1.1", culture="roman",
   rite="roman_pagan", father="octavius_elder", mother="atia", employer="marcellus",
   spouses=[("863.1.1", "marcellus")], traits=["compassionate", "patient", "honest", "education_diplomacy_3"])
ch("octavian", name="Gaius", dyn="octavii", birth="854.9.23", culture="roman", rite="roman_pagan",
   father="octavius_elder", mother="atia", employer="caesar",
   stats=dict(martial=4, diplomacy=8, intrigue=9, stewardship=8, learning=7, prowess=2),
   traits=["pensive", "sickly"])
ch("calpurnia", name="Calpurnia", female=True, house="piso", birth="841.1.1", culture="roman",
   rite="roman_pagan", father="piso", employer="caesar",
   stats=dict(diplomacy=9, intrigue=8, learning=9),
   traits=["education_learning_3", "paranoid", "honest", "patient"])
ch("piso", name="Lucius", house="piso", birth="816.1.1", culture="roman", rite="roman_pagan",
   stats=dict(martial=6, diplomacy=9, intrigue=8, stewardship=10, learning=8),
   traits=["education_stewardship_3", "greedy", "gregarious", "cynical"])
# Antony (mother a Julia)
ch("julia_antonia", name="Julia", female=True, house="caesar", birth="812.1.1", culture="roman",
   rite="roman_pagan", employer="antony", traits=["stubborn", "honest", "calm"])
ch("antonius_creticus", name="Marcus", dyn="antonii", birth="808.1.1", death="846.1.1",
   culture="roman", rite="roman_pagan", spouses=[("832.1.1", "julia_antonia")])
ch("antony", name="Marcus", dyn="antonii", birth="834.1.14", culture="roman", rite="roman_pagan",
   father="antonius_creticus", mother="julia_antonia",
   stats=dict(martial=12, diplomacy=9, intrigue=5, stewardship=4, learning=4, prowess=15),
   traits=["education_martial_3", "brave", "lustful", "gregarious", "drunkard"])
# Brutus, Servilia, Junia Tertia, Cassius
ch("brutus_elder", name="Marcus", house="brutus", birth="811.1.1", death="840.1.1",
   culture="roman", rite="roman_pagan", spouses=[("831.1.1", "servilia")])
ch("silanus", name="Decimus", house="silanus", birth="809.1.1", death="857.1.1",
   culture="roman", rite="roman_pagan", spouses=[("841.1.1", "servilia")])
ch("servilia", name="Servilia", female=True, house="caepio", birth="817.1.1", culture="roman",
   rite="roman_pagan", employer="brutus",
   stats=dict(diplomacy=11, intrigue=13), traits=["education_intrigue_4", "ambitious", "deceitful", "lustful"])
ch("brutus", name="Marcus", house="brutus", birth="832.6.1", culture="roman", rite="roman_pagan",
   father="brutus_elder", mother="servilia",
   stats=dict(martial=7, diplomacy=9, intrigue=8, stewardship=8, learning=13, prowess=7),
   traits=["education_learning_3", "honest", "just", "stubborn", "greedy"])
ch("junia_tertia", name="Junia", female=True, house="silanus", birth="843.1.1", culture="roman",
   rite="roman_pagan", father="silanus", mother="servilia", employer="cassius",
   spouses=[("860.1.1", "cassius")], traits=["arrogant", "diligent", "gregarious"])
ch("cassius", name="Gaius", house="longinus", birth="831.1.1", culture="roman", rite="roman_pagan",
   stats=dict(martial=13, diplomacy=6, intrigue=10, stewardship=7, learning=7, prowess=10),
   traits=["education_martial_3", "ambitious", "wrathful", "vengeful"])
# Cicero
ch("cicero", name="Marcus", house="cicero", birth="811.1.3", culture="roman", rite="roman_pagan",
   stats=dict(martial=3, diplomacy=17, intrigue=9, stewardship=10, learning=15, prowess=3),
   traits=["education_diplomacy_4", "arrogant", "fickle", "diligent", "craven"],
   spouses=[("837.1.1", "terentia")])
ch("terentia", name="Terentia", female=True, dyn="terentii", birth="819.1.1", culture="roman",
   rite="roman_pagan", employer="cicero", traits=["greedy", "ambitious", "stubborn", "education_stewardship_3"])
ch("tullia", name="Tullia", female=True, house="cicero", birth="838.8.5", culture="roman",
   rite="roman_pagan", father="cicero", mother="terentia", employer="cicero",
   traits=["compassionate", "honest", "education_learning_2"])
ch("cicero_minor", name="Marcus", house="cicero", birth="852.1.1", culture="roman",
   rite="roman_pagan", father="cicero", mother="terentia", employer="cicero", traits=["rowdy"])
# Pompey and family
ch("strabo", name="Gnaeus", dyn="pompeii", birth="783.1.1", death="830.1.1", culture="roman",
   rite="roman_pagan")
ch("mucia", name="Mucia", female=True, dyn="mucii", birth="819.1.1", death="864.1.1",
   culture="roman", rite="roman_pagan", spouses=[("840.1.1", "pompey")])
ch("pompey", name="Gnaeus", dyn="pompeii", birth="811.9.29", culture="roman", rite="roman_pagan",
   father="strabo", nickname="nick_the_great",
   stats=dict(martial=15, diplomacy=12, intrigue=8, stewardship=11, learning=8, prowess=9),
   traits=["education_martial_4", "ambitious", "arrogant", "patient", "organizer"])
ch("pompey_minor", name="Gnaeus", dyn="pompeii", birth="842.1.1", culture="roman",
   rite="roman_pagan", father="pompey", mother="mucia",
   stats=dict(martial=10, prowess=12), traits=["education_martial_2", "wrathful", "brave", "arrogant"])
ch("sextus", name="Sextus", dyn="pompeii", birth="850.1.1", culture="roman", rite="roman_pagan",
   father="pompey", mother="mucia", employer="pompey",
   traits=["rowdy"])
# Metellus Scipio and his daughter Cornelia
ch("metellus", name="Quintus", house="metellus", birth="822.1.1", culture="roman",
   rite="roman_pagan", stats=dict(martial=9, diplomacy=8, intrigue=9, stewardship=9, learning=7),
   traits=["education_martial_3", "arrogant", "greedy", "zealous"])
ch("cornelia_metella", name="Cornelia", female=True, house="metellus", birth="844.1.1",
   culture="roman", rite="roman_pagan", father="metellus", employer="metellus",
   traits=["education_learning_4", "chaste", "diligent", "humble"])
# Cato, Marcellus, Labienus
ch("cato", name="Marcus", house="cato", birth="822.1.1", culture="roman", rite="roman_pagan",
   stats=dict(martial=8, diplomacy=10, intrigue=4, stewardship=10, learning=12, prowess=8),
   traits=["education_learning_4", "just", "honest", "stubborn", "temperate"])
ch("marcellus", name="Gaius", house="marcellus", birth="829.1.1", culture="roman",
   rite="roman_pagan", traits=["education_diplomacy_2", "content", "calm", "trusting"])
ch("labienus", name="Titus", dyn="labieni", birth="817.1.1", culture="roman", rite="roman_pagan",
   stats=dict(martial=15, prowess=11), traits=["education_martial_4", "brave", "callous", "fickle"])

# Egypt
ch("ptolemy12", name="Ptolemaios", dyn="ptolemies", birth="800.1.1", death="864.12.1",
   culture="macedonian", rite="kemetism")
ch("cleopatra", name="Cleopatra", female=True, dyn="ptolemies", birth="848.1.15",
   culture="macedonian", rite="kemetism", father="ptolemy12",
   stats=dict(martial=6, diplomacy=16, intrigue=14, stewardship=12, learning=13, prowess=4),
   traits=["education_diplomacy_4", "ambitious", "deceitful", "gregarious"],
   effects=[("865.1.1", "set_relation_rival = { target = character:roma_ptolemy13 reason = rival_historical }")])
ch("ptolemy13", name="Ptolemaios", dyn="ptolemies", birth="855.1.1", culture="macedonian",
   rite="kemetism", father="ptolemy12", traits=["bossy"],
   effects=[("865.1.1", "add_pressed_claim = title:k_egypt")])
ch("arsinoe", name="Arsinoe", female=True, dyn="ptolemies", birth="852.1.1", culture="macedonian",
   rite="kemetism", father="ptolemy12", employer="cleopatra",
   traits=["bossy"])
ch("ptolemy14", name="Ptolemaios", dyn="ptolemies", birth="858.1.1", culture="macedonian",
   rite="kemetism", father="ptolemy12", employer="cleopatra", traits=["pensive"])
ch("pothinus", name="Pothinos", birth="825.1.1", culture="macedonian", rite="kemetism",
   employer="ptolemy13", stats=dict(intrigue=15, diplomacy=10),
   traits=["education_intrigue_4", "beardless_eunuch", "deceitful", "ambitious", "callous"])
ch("achillas", name="Achillas", birth="820.1.1", culture="macedonian", rite="kemetism",
   employer="ptolemy13", stats=dict(martial=12, prowess=12),
   traits=["education_martial_3", "arrogant", "brave", "callous"])

# Gaul
ch("celtillus", name="Celtillus", dyn="arverni", birth="805.1.1", death="845.1.1",
   culture="gallic", rite="druidism")
ch("vercingetorix", name="Vercingetorix", dyn="arverni", birth="835.1.1", culture="gallic",
   rite="druidism", father="celtillus",
   stats=dict(martial=15, diplomacy=13, intrigue=7, stewardship=7, learning=8, prowess=14),
   traits=["education_martial_4", "brave", "ambitious", "stubborn", "just"])
ch("gobannitio", name="Gobannitio", dyn="arverni", birth="808.1.1", culture="gallic",
   rite="druidism", traits=["craven", "content", "cynical", "education_stewardship_2"])
ch("vercassivellaunus", name="Vercassivellaunus", dyn="arverni", birth="830.1.1",
   culture="gallic", rite="druidism", traits=["education_martial_3", "brave", "wrathful", "loyal"])
ch("critognatus", name="Critognatus", dyn="arverni", birth="815.1.1", culture="gallic",
   rite="druidism", traits=["education_learning_2", "zealous", "callous", "stubborn"])
ch("drappes", name="Drappes", dyn="senones", birth="824.1.1", culture="gallic", rite="druidism",
   traits=["education_martial_2", "ambitious", "deceitful", "brave"])

# Named Gallic chiefs: duchy -> (key, name, birth, traits)
GAUL_CHIEFS = {
    "d_burgundy": ("convictolitavis", "Convictolitavis", "830.1.1", ["education_diplomacy_3", "ambitious", "fickle", "gregarious"]),
    "d_flanders": ("commius", "Commius", "825.1.1", ["education_intrigue_3", "deceitful", "ambitious", "brave"]),
    "d_luxembourg": ("ambiorix", "Ambiorix", "825.1.1", ["education_martial_3", "brave", "vengeful", "deceitful"]),
    "d_normandy": ("camulogenus", "Camulogenus", "795.1.1", ["education_martial_3", "patient", "brave", "just"]),
    "d_valois": ("correus", "Correus", "820.1.1", ["education_martial_2", "wrathful", "brave", "stubborn"]),
    "d_orleans": ("gutuater", "Gutuater", "815.1.1", ["education_learning_3", "zealous", "wrathful", "ambitious"]),
    "d_upper_lorraine": ("cingetorix", "Cingetorix", "827.1.1", ["education_diplomacy_2", "trusting", "content", "honest"]),
    "d_upper_burgundy": ("casticus", "Casticus", "830.1.1", ["education_stewardship_2", "ambitious", "arrogant", "greedy"]),
    "d_poitou": ("duratius", "Duratius", "820.1.1", ["education_diplomacy_2", "calm", "trusting", "content"]),
    "d_anjou": ("dumnacus", "Dumnacus", "825.1.1", ["education_martial_2", "brave", "stubborn", "vengeful"]),
    "d_bourbon": ("sedullus", "Sedullus", "820.1.1", ["education_martial_2", "brave", "honest", "wrathful"]),
    "d_champagne": ("iccius", "Iccius", "815.1.1", ["education_diplomacy_3", "craven", "trusting", "diligent"]),
}
# Extra named Gallic counts: county -> (key, name, birth, traits, tribe-of-duchy)
GAUL_COUNTS = {
    "c_nevers": ("eporedorix", "Eporedorix", "837.1.1", ["education_martial_2", "ambitious", "brave", "fickle"]),
    "c_macon": ("viridomarus", "Viridomarus", "833.1.1", ["education_diplomacy_2", "ambitious", "gregarious", "deceitful"]),
    "c_auxerre": ("litaviccus", "Litaviccus", "835.1.1", ["education_intrigue_2", "deceitful", "wrathful", "ambitious"]),
}

# ---------------------------------------------------------------- gods
# role -> (name, gender)  gender: m / f / t (they)
ROMAN_GODS = dict(
    HighGod=("Jupiter", "m"), HighGod2=("Jove", "m"), HighGodAlt=("Optimus Maximus", "m"),
    Creator=("Tellus", "f"), HealthGod=("Aesculapius", "m"), FertilityGod=("Ceres", "f"),
    WealthGod=("Juno Moneta", "f"), HouseholdGod=("Vesta", "f"), FateGod=("the Parcae", "t"),
    KnowledgeGod=("Minerva", "f"), WarGod=("Mars", "m"), TricksterGod=("Mercury", "m"),
    NightGod=("Diana", "f"), WaterGod=("Neptune", "m"), Devil=("Orcus", "m"),
    DeathDeity=("Pluto", "m"), WitchGod=("Trivia", "f"),
    good=["Jupiter", "Juno", "Minerva", "Mars", "Venus", "Apollo", "Vesta", "Janus", "Neptune", "Mercury"],
    evil=["Orcus", "Discordia"],
    symbol=["Aquila", "Thunderbolt of Jove", "Lituus"],
    text=["Sibylline Books", "Libri Pontificales", "Fasti"],
    head="Pontifex Maximus", priest=("Flamen", "Flamines"), priestess=("Vestal", "Vestals"),
    bishop=("Pontifex", "Pontifices"),
    realm=["Olympus", "the Heavens", "the Capitoline Heights"],
    afterlife=["the Elysian Fields", "Elysium", "the Isles of the Blessed"],
    neg_afterlife=["Tartarus", "the Underworld", "the Pit"],
)
CELTIC_GODS = dict(
    HighGod=("Taranis", "m"), HighGod2=("the Thunderer", "m"), HighGodAlt=("Lugus", "m"),
    Creator=("Teutates", "m"), HealthGod=("Belenus", "m"), FertilityGod=("Rosmerta", "f"),
    WealthGod=("Cernunnos", "m"), HouseholdGod=("Nantosuelta", "f"), FateGod=("the Matronae", "t"),
    KnowledgeGod=("Ogmios", "m"), WarGod=("Camulos", "m"), TricksterGod=("Lugus", "m"),
    NightGod=("Sirona", "f"), WaterGod=("Sequana", "f"), Devil=("Ankou", "m"),
    DeathDeity=("Dis Pater", "m"), WitchGod=("Arduinna", "f"),
    good=["Taranis", "Lugus", "Teutates", "Esus", "Belenus", "Epona", "Cernunnos", "Ogmios"],
    evil=["Ankou", "the Devouring Dark"],
    symbol=["Torc", "Wheel of Taranis", "Triskele"],
    text=["Druidic Verses", "Oral Lore", "Sacred Songs"],
    head="Arch-Druid", priest=("Druid", "Druids"), priestess=("Druidess", "Druidesses"),
    bishop=("High Druid", "High Druids"),
    realm=["the Otherworld", "the Blessed Isles", "the Land of Youth"],
    afterlife=["the Otherworld", "the Blessed Isles", "the Land of Youth"],
    neg_afterlife=["the Cold Dark", "the Void", "the Mists"],
)
EGYPT_GODS = dict(
    HighGod=("Amun-Ra", "m"), HighGod2=("Ra", "m"), HighGodAlt=("Amun", "m"),
    Creator=("Ptah", "m"), HealthGod=("Sekhmet", "f"), FertilityGod=("Hathor", "f"),
    WealthGod=("Renenutet", "f"), HouseholdGod=("Bes", "m"), FateGod=("Shai", "m"),
    KnowledgeGod=("Thoth", "m"), WarGod=("Montu", "m"), TricksterGod=("Set", "m"),
    NightGod=("Nut", "f"), WaterGod=("Hapi", "m"), Devil=("Apep", "m"),
    DeathDeity=("Osiris", "m"), WitchGod=("Heka", "m"),
    good=["Amun-Ra", "Isis", "Osiris", "Horus", "Ptah", "Thoth", "Hathor", "Bes"],
    evil=["Apep", "Set"],
    symbol=["Ankh", "Eye of Horus", "Scarab"],
    text=["Book of the Dead", "Pyramid Texts", "Coffin Texts"],
    head="First Prophet of Amun", priest=("Priest", "Priests"), priestess=("Priestess", "Priestesses"),
    bishop=("High Priest", "High Priests"),
    realm=["Aaru", "the Field of Reeds", "the Duat"],
    afterlife=["Aaru", "the Field of Reeds", "the Fields of Offerings"],
    neg_afterlife=["the Jaws of Ammit", "the Outer Darkness", "the Lake of Fire"],
)


# ---------------------------------------------------------------- the world around Rome in 52 BC
# Realms outside the Roman world. tag -> settings. Only these duchies change; the rest of the
# world stays as in 867. "top" = the title every duchy of the realm sits under (None = each duchy
# is its own independent realm). "cult" = county culture per duchy (else "culture").
PERSIAN_MALE = ["Mithridates", "Phraates", "Artabanus", "Vologases", "Osroes", "Tiridates", "Gotarzes",
                "Vardanes", "Sinatruces", "Monaeses", "Silaces", "Ornodapates", "Bagadates", "Arsaces"]
ARMENIAN_MALE = ["Artaxias", "Tigranes", "Artavasdes", "Arshak", "Zariadres", "Vahan", "Gnel", "Vardan", "Sanatruk"]
HEBREW_MALE = ["Simon", "Judah", "Eleazar", "Jonathan", "Joseph", "Matthias", "Ananias", "Hezekiah",
               "Aristobulus", "Alexander", "Phasael", "Joazar"]
NABATAEAN_MALE = ["Obodas", "Aretas", "Rabbel", "Syllaeus", "Malichus", "Zaid", "Taim", "Wahb", "Hareth"]
BERBER_MALE = ["Masinissa", "Micipsa", "Gulussa", "Hiempsal", "Adherbal", "Gauda", "Masgaba",
               "Mastanabal", "Oxyntas", "Sosus", "Bogud", "Iarbas", "Tacfarinas"]
GERMAN_MALE = ["Segestes", "Inguiomerus", "Boiorix", "Teutobod", "Nasua", "Adgandestrius", "Catumerus",
               "Mallovendus", "Ucromirus", "Segimundus", "Actumerus", "Gannascus", "Hariomundus", "Theudobald"]
BRITON_MALE = ["Imanuentius", "Mandubracius", "Tasciovanus", "Cingetorix", "Carvilius", "Taximagulus",
               "Segovax", "Dubnovellaunus", "Addedomarus", "Antedios", "Volisios", "Dumnocoveros", "Esuprastus"]
DACIAN_MALE = ["Comosicus", "Scorilo", "Duras", "Cotiso", "Dicomes", "Rholes", "Zyraxes", "Dapyx",
               "Oroles", "Rubobostes", "Dromichaetes", "Zalmodegicus"]
THRACIAN_MALE = ["Cotys", "Sadalas", "Rhescuporis", "Rhoemetalces", "Seuthes", "Teres", "Bithys",
                 "Sitalces", "Amadocus", "Raskos", "Medosades"]
SYRIAN_MALE = ["Abgar", "Sampsiceramus", "Iamblichus", "Azizus", "Manu", "Zenodorus", "Ptolemaeus", "Lysanias"]
SYRIA_PLACES = ["Emesa", "Chalcis", "Arethusa", "Beroea", "Apamea", "Hierapolis"]

_MESO = ["d_samarra", "d_wasit", "d_kufa", "d_basra", "d_baghdad", "d_diyarrabia", "d_diyarmudar", "d_edessa"]
_SYRIA = ["d_antioch", "d_aleppo", "d_homs", "d_damascus", "d_lebanon"]
WORLD = {
    "parthia": dict(culture="persian", rite="mazdayasna", tribal=False, top="e_persia",
                    names=PERSIAN_MALE, fams=["Karen", "Mihran", "Spahbed", "Zik", "Varaz", "Andegan", "Gew"],
                    prefix=None,
                    duchies=["d_isfahan", "d_kirman", "d_yazd", "d_rayy", "d_hamadan", "d_fars", "d_hormuz",
                             "d_khuzestan", "d_kermanshah", "d_diyarbakr", "d_euphrates", "d_kurdistan",
                             "d_daylam", "d_tabaristan", "d_gurgan", "d_azerbaijan",
                             "d_nishapur", "d_merv", "d_herat", "d_nasa", "d_kohestan", "d_sistan"] + _MESO,
                    cult={d: "assyrian" for d in _MESO}),
    "armenia": dict(culture="armenian", rite="urartuism", tribal=False, top="k_armenia",
                    names=ARMENIAN_MALE, fams=["Bagratuni", "Mamikonian", "Artsruni", "Rshtuni", "Kamsarakan", "Siuni"],
                    prefix=None, duchies=["d_mesopotamia", "d_vaspurakan", "d_greater_armenia"]),
    "judea": dict(culture="hebrew", rite="rabbinism", tribal=False, top="k_jerusalem",
                  names=HEBREW_MALE, fams=["Boethus", "Phiabi", "Kamithos", "Hanan", "Bilgah"], prefix=None,
                  duchies=["d_palestine", "d_urdunn"]),
    "nabataea": dict(culture="bedouin", rite="pagan", tribal=False, top=None,
                     names=NABATAEAN_MALE, fams=["Petra", "Hegra", "Bosra", "Dumah", "Dedan"], prefix="dynnp_of",
                     duchies=["d_oultrejourdain", "d_amman", "d_sinai"]),
    "numidia": dict(culture="baranis", rite="north_african_acham_pagan", tribal=False, top="k_tahert",
                    names=BERBER_MALE, fams=["the Massyli", "the Musulamii", "the Gaetuli", "the Numidae"],
                    prefix="dynnp_of", duchies=["d_alger", "d_bejaia", "d_zab", "d_kroumerie"]),
    "mauretania": dict(culture="baranis", rite="north_african_acham_pagan", tribal=False, top="k_maghreb",
                       names=BERBER_MALE, fams=["the Mauri", "the Masaesyli", "the Bavares", "the Baniures"],
                       prefix="dynnp_of", duchies=["d_tlemcen", "d_tahert", "d_fes", "d_rif"]),
    "germania": dict(culture="old_saxon", rite="norse_pagan", tribal=True, top=None, names=GERMAN_MALE,
                     tribes={"d_angria": "Cherusci", "d_westfalen": "Bructeri", "d_ostfalen": "Langobardi",
                             "d_holstein": "Saxones", "d_frisia": "Frisii", "d_hesse": "Chatti",
                             "d_east_franconia": "Marcomanni", "d_thuringia": "Hermunduri",
                             "d_anhalt": "Semnones", "d_swabia": "Suebi"},
                     cult={"d_frisia": "frisian", "d_hesse": "frankish", "d_east_franconia": "suebi",
                           "d_thuringia": "suebi", "d_anhalt": "suebi", "d_swabia": "suebi"}),
    "britannia": dict(culture="welsh", rite="druidism", tribal=True, top=None, names=BRITON_MALE,
                      tribes={"d_bedford": "Catuvellauni", "d_canterbury": "Cantiaci", "d_norfolk": "Iceni",
                              "d_somerset": "Durotriges", "d_gloucester": "Dobunni", "d_cornwall": "Dumnonii",
                              "d_hereford": "Silures", "d_lancaster": "Brigantes", "d_york": "Parisii",
                              "d_northumberland": "Votadini", "d_gwynedd": "Ordovices", "d_powys": "Cornovii",
                              "d_deheubarth": "Demetae"}),
    "dacia": dict(culture="vlach", rite="pagan", tribal=True, top="k_dacia", names=DACIAN_MALE,
                  tribes={"d_transylvanian_alps": "Daci", "d_muntenia": "Getae", "d_oltenia": "Buri",
                          "d_transylvania": "Apuli", "d_moldova": "Carpi", "d_bukovina": "Costoboci"}),
    "thrace": dict(culture="greek", rite="hellenic_pagan", tribal=False, top=None, names=THRACIAN_MALE,
                   fams=["the Odrysae", "the Sapaei", "the Bessi", "the Astae", "the Caeni"], prefix="dynnp_of",
                   duchies=["d_thrace", "d_philippopolis"]),
    "galatia": dict(culture="gallic", rite="druidism", tribal=False, top=None, names=None,
                    fams=["the Tolistobogii", "the Tectosages", "the Trocmi"], prefix="dynnp_of",
                    duchies=["d_bucellaria", "d_anatolia", "d_armeniac"]),
    "pontus": dict(culture="greek", rite="hellenic_pagan", tribal=False, top=None, names=None, fams=None,
                   prefix=None, duchies=["d_chaldia", "d_sebasteia"]),
    "cappadocia": dict(culture="greek", rite="hellenic_pagan", tribal=False, top=None, names=None, fams=None,
                       prefix=None, duchies=["d_cappadocia", "d_charsianon"]),
    # Roman provinces in the East: a Roman governor (duke) under Caesar, local lords below him
    "rome_east": dict(culture="greek", rite="hellenic_pagan", tribal=False, top="e_italy", roman=True,
                      names=None, fams=None, prefix=None,
                      duchies=["d_optimatoi", "d_opsikion", "d_paphlagonia", "d_thracesia", "d_ephese",
                               "d_cilicia", "d_cibyrrhaeot", "d_cyprus"] + _SYRIA,
                      cult={d: "assyrian" for d in _SYRIA}),
}
for _r in WORLD.values():
    if "tribes" in _r:
        _r["duchies"] = list(_r["tribes"])

DYNASTIES.update({
    "arsacids": ("Arsacid", None, "persian"), "suren": ("Suren", None, "persian"),
    "artaxiads": ("Artaxiad", None, "armenian"), "hasmoneans": ("Hasmonean", None, "hebrew"),
    "herodians": ("Herodian", None, "hebrew"), "obodids": ("Obodid", None, "bedouin"),
    "massyli": ("the Massyli", "dynnp_of", "baranis"), "bocchids": ("Bocchid", None, "baranis"),
    "catuvellauni": ("the Catuvellauni", "dynnp_of", "welsh"), "getae": ("the Getae", "dynnp_of", "vlach"),
    "odrysae": ("the Odrysae", "dynnp_of", "greek"), "tolistobogii": ("the Tolistobogii", "dynnp_of", "gallic"),
    "mithridatids": ("Mithridatid", None, "greek"), "ariobarzanids": ("Ariobarzanid", None, "greek"),
    "abgarids": ("Abgarid", None, "assyrian"), "suebi": ("the Suebi", "dynnp_of", "suebi"),
})

# Rulers (dates: 917 - BC; several birth years are estimates)
ch("orodes", name="Orodes", dyn="arsacids", birth="837.1.1", culture="persian", rite="mazdayasna",
   stats=dict(martial=10, diplomacy=12, intrigue=13, stewardship=10, learning=8),
   traits=["education_intrigue_3", "ambitious", "paranoid", "callous"])
ch("pacorus", name="Pacorus", dyn="arsacids", birth="854.1.1", culture="persian", rite="mazdayasna",
   father="orodes", employer="orodes", traits=["education_martial_3", "brave", "ambitious", "just"])
ch("surena", name="Surena", dyn="suren", birth="833.1.1", culture="persian", rite="mazdayasna",
   stats=dict(martial=17, prowess=14), traits=["education_martial_4", "brave", "arrogant", "strategist"])
ch("abgar", name="Abgar", dyn="abgarids", birth="830.1.1", culture="assyrian", rite="mazdayasna",
   traits=["education_diplomacy_2", "deceitful", "greedy", "calm"])
ch("artavasdes", name="Artavasdes", dyn="artaxiads", birth="840.1.1", culture="armenian", rite="urartuism",
   traits=["education_learning_3", "lifestyle_poet", "fickle", "content"])
ch("hyrcanus", name="Hyrcanus", dyn="hasmoneans", birth="807.1.1", culture="hebrew", rite="rabbinism",
   traits=["education_learning_3", "craven", "content", "zealous"])
ch("antipater", name="Antipater", dyn="herodians", birth="817.1.1", culture="hebrew", rite="rabbinism",
   stats=dict(intrigue=14, stewardship=12), traits=["education_intrigue_4", "ambitious", "deceitful", "diligent"])
ch("herod", name="Herod", dyn="herodians", birth="844.1.1", culture="hebrew", rite="rabbinism",
   father="antipater", employer="antipater", traits=["education_martial_3", "ambitious", "paranoid", "wrathful"])
ch("malichus", name="Malichus", dyn="obodids", birth="830.1.1", culture="bedouin", rite="pagan",
   traits=["education_stewardship_3", "greedy", "patient", "deceitful"])
ch("juba", name="Juba", dyn="massyli", birth="832.1.1", culture="baranis", rite="north_african_acham_pagan",
   traits=["education_martial_3", "arrogant", "wrathful", "brave"])
ch("bocchus", name="Bocchus", dyn="bocchids", birth="840.1.1", culture="baranis",
   rite="north_african_acham_pagan", traits=["education_diplomacy_2", "fickle", "ambitious", "greedy"])
ch("cimberius", name="Cimberius", dyn="suebi", birth="830.1.1", culture="suebi", rite="norse_pagan",
   traits=["education_martial_3", "brave", "wrathful", "ambitious"])
ch("cassivellaunus", name="Cassivellaunus", dyn="catuvellauni", birth="830.1.1", culture="welsh",
   rite="druidism", traits=["education_martial_3", "brave", "patient", "stubborn"])
ch("burebista", name="Burebista", dyn="getae", birth="817.1.1", culture="vlach", rite="pagan",
   stats=dict(martial=14, diplomacy=12, stewardship=11),
   traits=["education_martial_4", "ambitious", "temperate", "zealous"])
ch("deceneus", name="Deceneus", dyn="getae", birth="825.1.1", culture="vlach", rite="pagan",
   employer="burebista", traits=["education_learning_4", "zealous", "temperate", "chaste"])
ch("cotys", name="Cotys", dyn="odrysae", birth="830.1.1", culture="greek", rite="hellenic_pagan",
   traits=["education_martial_2", "gluttonous", "brave", "greedy"])
ch("deiotarus", name="Deiotarus", dyn="tolistobogii", birth="812.1.1", culture="gallic", rite="druidism",
   traits=["education_martial_3", "ambitious", "brave", "paranoid"])
ch("pharnaces", name="Pharnaces", dyn="mithridatids", birth="820.1.1", culture="greek", rite="hellenic_pagan",
   traits=["education_martial_3", "ambitious", "deceitful", "vengeful"])
ch("ariobarzanes", name="Ariobarzanes", dyn="ariobarzanids", birth="840.1.1", culture="greek",
   rite="hellenic_pagan", traits=["education_diplomacy_2", "content", "trusting", "honest"])

# top titles: title -> (holder key, liege)
WORLD_TITLES = {
    "e_persia": ("orodes", None), "k_armenia": ("artavasdes", None), "k_jerusalem": ("hyrcanus", None),
    "k_tahert": ("juba", None), "k_maghreb": ("bocchus", None), "k_dacia": ("burebista", None),
}
# named duchies: duchy -> (holder key, liege title, [own counties] or None = its capital)
WORLD_DUCHIES = {
    "d_baghdad": ("orodes", "e_persia", None), "d_hamadan": ("orodes", "e_persia", None),
    "d_sistan": ("surena", "e_persia", None), "d_edessa": ("abgar", "e_persia", None),
    "d_greater_armenia": ("artavasdes", "k_armenia", None),
    "d_palestine": ("hyrcanus", "k_jerusalem", None), "d_urdunn": ("antipater", "k_jerusalem", None),
    "d_oultrejourdain": ("malichus", None, None), "d_amman": ("malichus", None, None),
    "d_sinai": ("malichus", None, None),
    "d_bejaia": ("juba", "k_tahert", None), "d_fes": ("bocchus", "k_maghreb", None),
    "d_swabia": ("cimberius", None, None), "d_bedford": ("cassivellaunus", None, None),
    "d_transylvanian_alps": ("burebista", "k_dacia", None),
    "d_philippopolis": ("cotys", None, None), "d_thrace": ("cotys", None, None),
    "d_bucellaria": ("deiotarus", None, None), "d_anatolia": ("deiotarus", None, None),
    "d_armeniac": ("deiotarus", None, None),
    "d_chaldia": ("pharnaces", None, None), "d_sebasteia": ("pharnaces", None, None),
    "d_cappadocia": ("ariobarzanes", None, None), "d_charsianon": ("ariobarzanes", None, None),
}
# names shown in the 52 BC start
WORLD_NAMES = {
    "e_persia": "Parthia", "k_jerusalem": "Iudaea", "k_tahert": "Numidia", "k_maghreb": "Mauretania",
    "k_dacia": "Dacia", "d_oultrejourdain": "Nabataea", "d_bucellaria": "Galatia", "d_chaldia": "Pontus",
    "d_cappadocia": "Cappadocia", "d_thrace": "Thracia", "d_optimatoi": "Bithynia", "d_ephese": "Asia",
    "d_cilicia": "Cilicia", "d_antioch": "Syria", "c_byzantion": "Byzantium", "c_trebizond": "Trapezus",
}
