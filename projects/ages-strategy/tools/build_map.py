"""Build data/map_52bc.json: whole known world in 52 BC as ~450 provinces.

Pipeline: Natural Earth 50m land (public domain) -> crop to a hand-drawn
"known world" mask -> Voronoi cells seeded at real ancient city locations
(hand-written list below, with the 52 BC owner of each) -> cells clipped to
land -> land adjacency from shared edges, sea adjacency from short water gaps.

Run:  tools/.venv/Scripts/python tools/build_map.py
"""
import json
import math
import re
import sys
import urllib.request
from pathlib import Path

import shapely
from shapely.geometry import MultiPoint, Point, Polygon, box, shape
from shapely.ops import nearest_points, unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "tools" / "cache"
LAND_URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
            "master/geojson/ne_50m_land.geojson")
LAND_FILE = CACHE / "ne_50m_land.geojson"

W, H = 4000, 2500
LON0, LON1, LAT0, LAT1 = -12.0, 80.0, 8.0, 60.0
SEA_GAP = 90.0          # max water gap (map px, ~200 km) that links two provinces by sea
LAND_EDGE_MIN = 1.5     # min shared-edge length (px) to count as land neighbours
SIMPLIFY = 1.2


def proj(lon, lat):
    return ((lon - LON0) / (LON1 - LON0) * W, (LAT1 - lat) / (LAT1 - LAT0) * H)


# The "known world" in 52 BC, as lon/lat polygon: land outside is not in the game.
MASK_LONLAT = [(-12, 60), (62, 60), (62, 46), (72, 45), (75, 42), (75, 36), (78, 33), (80, 30),
               (80, 20), (70, 20), (64, 17), (60, 12.5), (43, 12.5), (40, 16.5), (33, 16.5),
               (30, 18), (10, 21), (-12, 21)]

# ---------------------------------------------------------------------------
# Hand-written seeds: real ancient cities / tribal centres.
# "== owner_id" sets the 52 BC owner of the following lines.
# "Name | lon | lat | terrain" ; terrain p plains h hills m mountains f forest
# d desert c coast (islands are detected automatically).
# ---------------------------------------------------------------------------
SEEDS = """
== rome
Roma|12.5|41.9|p
Capua|14.25|41.1|p
Neapolis|14.25|40.85|c
Tarentum|17.2|40.45|c
Brundisium|17.95|40.63|c
Rhegium|15.65|38.1|c
Croton|17.13|39.08|c
Paestum|15.0|40.42|h
Beneventum|14.78|41.13|h
Luceria|15.33|41.46|p
Canusium|16.07|41.22|p
Corfinium|13.85|42.1|m
Ancona|13.5|43.6|c
Ariminum|12.57|44.06|c
Ravenna|12.2|44.42|c
Bononia|11.35|44.5|p
Mutina|10.93|44.65|p
Placentia|9.7|45.05|p
Mediolanum|9.19|45.46|p
Verona|10.99|45.44|p
Patavium|11.88|45.4|p
Aquileia|13.37|45.77|c
Augusta Taurinorum|7.68|45.07|p
Genua|8.93|44.41|c
Arretium|11.88|43.46|h
Pisae|10.4|43.72|c
Perusia|12.39|43.11|h
Tarquinii|11.75|42.25|c
Volsinii|11.95|42.65|h
Augusta Praetoria|7.32|45.74|m
Tridentum|11.12|46.07|m
Pola|13.85|44.87|c
Syracusae|15.29|37.07|c
Messana|15.55|38.19|c
Lilybaeum|12.43|37.8|c
Panormus|13.36|38.12|c
Agrigentum|13.58|37.31|c
Catana|15.09|37.5|c
Enna|14.28|37.57|h
Caralis|9.11|39.22|c
Olbia Sardinia|9.5|40.92|c
Tharros|8.58|39.87|c
Aleria|9.5|42.1|c
Calvi|8.76|42.57|m
Narbo|3.0|43.18|c
Tolosa|1.44|43.6|p
Nemausus|4.36|43.84|h
Aquae Sextiae|5.45|43.53|h
Vienna Allobrogum|4.87|45.52|h
Genava|6.15|46.2|h
Valentia Gallia|4.89|44.93|p
Forum Iulii|6.73|43.43|c
Cularo|5.72|45.19|m
Carcaso|2.35|43.21|h
Cemenelum|7.28|43.7|c
Vapincum|6.08|44.56|m
Brigantio Alpina|6.64|44.9|m
Macedonia Thessalonica|22.94|40.64|c
Amphipolis|23.84|40.8|c
Lychnidos|20.8|41.1|m
Apollonia Illyria|19.47|40.72|c
Dyrrhachium|19.45|41.32|c
Ambracia|20.98|39.07|c
Dodona|20.79|39.55|m
Corcyra|19.92|39.62|c
Corinth|22.88|37.9|c
Thebes Boeotia|23.32|38.32|p
Larissa|22.42|39.64|p
Delphi|22.5|38.48|m
Patrae|21.73|38.25|c
Messene|21.92|37.18|h
Olympia|21.63|37.64|h
Argos|22.7|37.63|p
Gortyn|24.95|35.06|c
Cydonia|24.02|35.52|c
Itanos|26.2|35.2|c
Lesbos Mytilene|26.5|39.25|c
Chios|26.1|38.4|c
Samos|26.8|37.7|c
Naxos|25.4|37.1|c
Euboea Chalcis|23.6|38.5|c
Thasos|24.7|40.7|c
Salamis Cyprus|33.9|35.18|c
Paphos|32.42|34.76|c
Soli Cyprus|32.85|35.1|c
Salona|16.48|43.54|c
Narona|17.6|43.05|c
Iader|15.22|44.12|c
Byzantion|28.98|41.0|c
Pergamon|27.18|39.13|h
Ephesus|27.34|37.94|c
Smyrna|27.14|38.42|c
Sardis|28.04|38.49|h
Aphrodisias|28.72|37.7|h
Cyzicus|27.88|40.38|c
Nicaea|29.72|40.43|h
Nicomedia|29.92|40.77|c
Prusa|29.07|40.18|h
Heraclea Pontica|31.4|41.28|c
Halicarnassus|27.43|37.04|c
Xanthos|29.3|36.35|m
Termessos|30.5|37.0|m
Perge|30.85|36.95|c
Antiochia Pisidiae|31.2|38.3|h
Iconium|32.5|37.87|p
Tarsus|34.9|36.9|p
Alexandretta|36.2|36.6|c
Anazarbus|35.9|37.25|p
Seleucia Calycadnus|33.95|36.38|m
Antiochia Syria|36.15|36.2|p
Laodicea Syria|35.78|35.52|c
Apamea Syria|36.4|35.42|h
Damascus|36.3|33.5|p
Emesa|36.72|34.73|p
Berytus|35.5|33.9|c
Tyrus|35.2|33.27|c
Ptolemais Akko|35.07|32.93|c
Gaza|34.47|31.5|c
Philadelphia Decapolis|35.93|31.95|h
Gerasa|35.9|32.4|h
Cyrene|21.85|32.8|h
Berenice Cyrenaica|20.07|32.1|c
Leptis Magna|14.3|32.64|c
Oea|13.2|32.9|c
Carthago|10.3|36.85|c
Hadrumetum|10.6|35.8|c
Thapsus|11.0|35.2|c
Sufetula|9.1|35.2|h
Theveste|8.1|35.4|h
Gafsa|8.78|34.4|d
Tarraco|1.25|41.12|c
Barcino|2.17|41.39|c
Emporion|3.12|42.13|c
Saguntum|-0.27|39.68|c
Carthago Nova|-0.98|37.6|c
Castulo|-3.6|38.04|h
Corduba|-4.78|37.88|p
Hispalis|-5.98|37.39|p
Gades|-6.3|36.53|c
Malaca|-4.42|36.72|c
Acci|-3.13|37.3|m
Emerita Region|-6.97|38.88|p
Olisipo|-9.14|38.72|c
Ilerda|0.62|41.62|h
Salduba|-0.88|41.65|p
Osca|-0.4|42.14|h
Calagurris|-1.97|42.3|p
Pompaelo|-1.64|42.82|h
Palma Balearica|2.65|39.57|c
Ebusus|1.43|38.91|c
Mago|4.25|39.88|c
Ebora|-7.9|38.57|p

== massalia
Massilia|5.37|43.3|c

== arverni
Gergovia|3.1|45.7|h
Alesia Arvernorum|4.5|47.54|h
Ruessio|3.88|45.04|m
Avaricum|2.4|47.08|p
Lemonum Lemovices|1.26|45.83|h
Divona|1.44|44.45|h
Segodunum|2.57|44.35|h
Limonum|0.34|46.58|p
Mediolanum Santonum|0.63|45.74|p

== aedui
Bibracte|4.04|46.93|h
Cabillonum|4.85|46.78|p
Noviodunum Aeduorum|3.16|47.0|p
Lugdunum Segusiavi|4.83|45.76|h

== sequani
Vesontio|6.02|47.24|h

== helvetii
Aventicum|7.04|46.88|p
Augusta Raurica|7.72|47.53|p
Turicum|8.54|47.37|h

== belgae
Samarobriva|2.3|49.9|p
Bratuspantium|2.08|49.43|p
Bagacum|3.94|50.28|p
Atuatuca|5.57|50.5|h
Ganda Menapii|3.72|51.05|c
Gesoriacum|1.6|50.73|c
Rotomagus|1.09|49.44|p
Noviomagus Batavorum|5.87|51.84|p
Frisia|5.6|53.2|c

== pro_roman_gauls
Durocortorum|4.03|49.25|p
Andematunnum|5.33|47.86|h
Tullum Leucorum|5.9|48.68|h

== treveri
Augusta Treverorum|6.64|49.75|h
Divodurum|6.17|49.12|p

== veneti
Darioritum|2.76|47.66|c
Condate Redonum|1.68|48.11|p
Portus Namnetum|1.55|47.22|c
Corseul|2.15|48.48|c
Vorgium|3.6|48.2|h
Iuliomagus|-0.55|47.47|p
Caesarodunum|0.69|47.39|p
Vindinum Cenomani|0.2|48.0|p
Noviomagus Lexoviorum|0.23|49.15|p
Bajocasses|-0.7|49.3|c

== carnutes
Cenabum|1.9|47.9|p
Agedincum|3.57|48.2|p
Lutetia|2.35|48.85|p
Augustobona|4.08|48.3|p

== aquitani
Burdigala|-0.57|44.84|c
Elusa|0.1|43.87|p
Lugdunum Convenarum|0.58|43.0|m
Aquae Tarbellicae|-1.1|43.7|c

== catuvellauni
Londinium|-0.1|51.5|p
Verulamium|-0.35|51.75|p
== trinovantes
Camulodunum|0.9|51.89|p
== cantiaci
Durovernum|1.08|51.28|c
== atrebates
Calleva|-1.07|51.35|h
Noviomagus Regnorum|-0.78|50.84|c
== dumnonii
Durnovaria|-2.44|50.71|c
Isca Dumnoniorum|-3.53|50.72|h
== dobunni
Corinium|-1.97|51.72|h
Aquae Sulis|-2.36|51.38|h
== silures
Venta Silurum|-2.78|51.62|h
Segontium|-4.27|53.14|m
Moridunum|-4.3|51.86|h
Viroconium|-2.64|52.68|p
== iceni
Venta Icenorum|1.22|52.62|p
== corieltauvi
Ratae|-1.13|52.63|p
Lindum|-0.54|53.23|p
== brigantes
Eboracum|-1.08|53.96|p
Cataractonium|-1.64|54.38|h
Luguvalium|-2.93|54.89|h
Mancunium|-2.24|53.48|h
== caledonii
Trimontium|-2.7|55.5|h
Alauna|-3.94|56.1|h
Inverness|-4.2|57.48|m
Orcades|-3.0|59.0|c
== hibernia
Tara|-6.6|53.58|p
Cashel|-7.89|52.52|h
Emain Macha|-6.7|54.35|h
Cruachan|-8.3|53.8|p
Galway|-9.05|53.27|c
Cork|-8.47|51.9|c
Donegal|-8.0|54.9|m

== suebi
Wurzburg|9.93|49.79|h
Noricum Nuremberg|11.08|49.45|h
Neckar Stuttgart|9.18|48.78|h
Freiburg Black Forest|7.85|48.0|f
Argentorate|7.75|48.58|p
Berlin Semnones|13.4|52.5|f
Leipzig|12.37|51.34|p
Dresden|13.74|51.05|h
Elbe Langobardi|10.5|53.2|p
Mogontiacum|8.27|50.0|h
== cherusci
Chauci Cuxhaven|8.7|53.9|c
Hamburg|9.99|53.55|p
Weser|9.3|52.3|f
Teutoburg|8.8|51.9|f
Osnabruck|8.04|52.28|f
== chatti
Fulda|9.68|50.55|f
Kassel|9.5|51.3|h
== ubii
Colonia Agrippina|6.96|50.94|p
== cimbri
Aalborg|9.9|57.0|p
Ribe|8.76|55.33|p
Zealand|11.9|55.5|p
Fyn|10.4|55.4|p
Lubeck|10.7|53.87|c
== boii
Boiohaemum|14.4|50.0|h
Brno|16.6|49.2|p
== lugii
Wroclaw|17.0|51.1|p
Krakow|19.94|50.06|p
Warsaw|21.0|52.2|f
== gutones
Gdansk|18.65|54.35|c
Stettin|14.55|53.4|c
== baltic_tribes
Vilnius|25.3|54.7|f
Riga|24.1|56.95|c
Kaunas|23.9|54.9|f
Minsk|27.55|53.9|f
== finnic_tribes
Tallinn|24.75|59.4|c
Tartu|26.7|58.4|f
Novgorod|31.3|58.5|f
Yaroslavl|39.9|57.6|f
Nizhny|44.0|56.3|f
Kazan|49.1|55.8|f
== forest_tribes
Smolensk|32.05|54.78|f
Moscow Region|37.6|55.75|f
Kyiv|30.5|50.45|p
Kursk|36.2|51.7|p
Ufa|56.0|54.7|f
== scandinavians
Skane|13.2|55.7|p
Gothenburg|11.97|57.7|c
Stockholm|18.07|59.33|c
Oslo|10.7|59.9|m
Stavanger|5.7|59.0|m
Gotland|18.5|57.5|c
Kalmar|16.4|56.7|c

== raeti
Brigantium Raetorum|9.75|47.5|m
Curia|9.53|46.85|m
Veldidena|11.4|47.27|m
Augusta Vindelicorum|10.9|48.37|p
Munich|11.58|48.14|p
Castra Regina|12.1|49.0|p
== noricum
Virunum|14.35|46.7|m
Iuvavum|13.05|47.8|h
Celeia|15.27|46.23|h
Emona|14.5|46.05|h

== pannonians
Siscia|16.37|45.5|p
Sirmium|19.6|44.97|p
Aquincum|19.04|47.55|p
Savaria|16.6|47.23|p
Sopianae|18.23|46.07|p
== illyrians
Scodra|19.5|42.05|h
Sarajevo|18.4|43.85|m
Doclea|19.27|42.43|m
Delminium|17.0|43.7|m
== scordisci
Singidunum|20.46|44.82|p
Naissus|21.9|43.32|h
Ratiaria|22.9|43.8|p
Scupi|21.43|42.0|h
== thrace
Serdica|23.32|42.7|h
Philippopolis|24.75|42.15|p
Odessos|27.9|43.2|c
Adrianople|26.55|41.67|p
Seuthopolis|25.4|42.6|m
Novae|25.8|43.2|p
Apollonia Pontica|27.5|42.5|c

== dacia
Sarmizegetusa|23.3|45.6|m
Apulum|23.57|46.07|h
Napoca|23.6|46.77|h
Maramures|24.0|47.7|m
Histria|28.77|44.55|c
Tyras|30.3|46.2|c
Iasi|27.6|47.16|h
Bucharest Region|26.1|44.43|p
Oltenia|23.8|44.3|p
Banat Tibiscum|21.2|45.75|p
Tisza Plain|20.15|46.25|p

== scythians
Olbia|31.0|46.7|c
Borysthenes|32.0|46.6|c
Crimea Scythian Neapolis|34.1|45.0|h
Perekop|34.0|46.0|p
Dnipro|35.0|48.5|p
== bosporan_kingdom
Panticapaeum|36.5|45.35|c
Chersonesos|33.5|44.6|c
Tanais|39.2|47.2|c
Phanagoria|37.4|45.3|c
Kuban Maeotians|39.0|45.0|p
== sarmatians
Kharkiv|36.2|50.0|p
Voronezh|39.2|51.67|p
Tsaritsyn|44.5|48.7|p
Astrakhan|48.0|46.35|p
Atyrau|51.9|47.1|p
Samara|50.1|53.2|p
Orenburg|55.1|51.8|p
Caucasus Aorsi|43.0|44.0|m
== dahae_massagetae
Khwarazm|60.5|41.3|d
Kara-Kum|58.0|40.0|d
Aral|61.0|46.8|d
Ustyurt|56.0|43.5|d
Mangyshlak|51.0|43.7|d
Aktobe|57.2|50.3|p

== greek_free_cities
Athens|23.73|37.98|c
Sparta|22.43|37.07|h
== rhodes
Rhodes|28.2|36.15|c

== galatia
Ancyra|32.86|39.93|h
Pessinus|31.6|39.2|h
Tavium|34.5|39.7|h
== cappadocia
Mazaca|35.5|38.7|h
Tyana|34.6|37.8|h
Comana Cappadocia|36.3|38.0|m
Melitene|38.3|38.35|h
== commagene
Samosata|38.5|37.5|h
Zeugma|37.85|37.05|p
== pontus
Sinope|35.15|42.03|c
Amisos|35.83|41.28|c
Amaseia|35.83|40.65|m
Trapezus|39.72|41.0|c
Zela|36.1|40.3|h
Phasis|41.65|42.15|c
Aea Kutaisi|42.7|42.25|h
Dioscurias|41.0|43.0|c
Paphlagonia Gangra|33.6|40.6|h
== armenia
Artaxata|44.57|39.95|p
Tigranocerta|41.0|38.14|h
Van|43.4|38.5|m
Theodosiopolis|41.28|39.9|m
Sophene|39.25|38.7|m
Nisibis|41.2|37.07|p
Armenia Minor|37.8|40.3|m
== iberia_kartli
Mtskheta|44.7|41.85|m
Samtskhe|43.5|41.5|m
== caucasian_albania
Qabala|47.8|41.2|h
Baku|49.8|40.4|c
Derbent|48.3|42.05|c
Ganja|46.4|40.7|h
== atropatene
Tabriz|46.3|38.1|h
Takht-e Soleyman|47.2|36.6|m
Ardabil|48.3|38.25|m
Urmia|45.07|37.55|h
Gilan|49.6|37.3|f
== parthia
Ctesiphon|44.58|33.09|p
Babylon|44.42|32.54|p
Nippur|45.65|31.32|p
Nineveh|43.15|36.36|p
Assur|43.26|35.46|p
Hatra|42.72|35.58|d
Dura Europos|40.73|34.75|d
Hit|42.8|33.64|d
Ecbatana|48.52|34.8|m
Rhagae|51.4|35.6|p
Hecatompylos|54.0|36.1|p
Nisa|58.2|37.95|h
Kerman|57.1|30.3|d
Yazd|54.4|31.9|d
Gabae|51.7|32.65|m
Gorgan Hyrcania|54.4|36.84|f
Sari|53.0|36.55|f
Tus|59.5|36.3|m
Aria Herat|62.2|34.35|p
Merv|62.2|37.6|d
Sarakhs|61.2|36.5|d
Harmozia|56.3|27.2|c
Makran Pura|60.5|27.2|d
Gedrosia Coast|62.0|25.3|d
Kermanshah|47.0|34.3|m
== adiabene
Arbela|44.0|36.19|p
== osrhoene
Edessa|38.8|37.15|h
Carrhae|39.5|36.5|p
== persis
Persepolis|52.9|29.9|m
Bushehr|50.8|28.9|c
== elymais
Susa|48.25|32.19|p
Masjed Soleyman|49.3|31.97|m
== characene
Charax Spasinou|47.8|30.4|c

== judea
Jerusalem|35.22|31.77|h
Samaria|35.2|32.2|h
Sepphoris|35.28|32.75|h
Joppa|34.75|32.05|c
Hebron Idumea|35.0|31.5|h
== nabataea
Petra|35.44|30.33|m
Bostra|36.48|32.52|p
Hegra|37.95|26.8|d
Aila|35.0|29.5|c
Elusa Negev|34.7|31.1|d
Hauran|36.9|32.9|d
== arab_tribes
Tadmor Palmyra|38.27|34.55|d
Dumat al-Jandal|39.9|29.8|d
Tayma|38.5|27.6|d
Yathrib|39.6|24.5|d
Mecca|39.8|21.4|d
Gerrha|49.7|26.3|c
Riyadh Najd|46.7|24.6|d
Hail|41.7|27.5|d
Wadi Dawasir|44.5|20.5|d
Sohar|56.7|24.4|c
Bahrain Dilmun|50.55|26.1|c
Rutba|40.3|33.0|d
Asir|42.5|18.5|m
== saba
Marib|45.35|15.43|d
Sanaa|44.2|15.35|m
Shabwa|47.0|14.5|d
Sumhuram|54.4|17.0|c
Najran|44.1|17.5|d
Aden|45.0|13.0|c

== ptolemaic_egypt
Alexandria|29.92|31.2|c
Memphis|31.25|29.85|p
Pelusium|32.55|31.0|c
Arsinoe Fayum|30.9|29.3|p
Oxyrhynchus|30.65|28.5|p
Thebes Egypt|32.65|25.7|d
Syene|32.9|24.1|d
Berenice Troglodytica|35.5|23.9|d
Myos Hormos|33.8|27.2|c
Sinai|33.95|28.55|m
Siwa|25.5|29.2|d
Kharga|30.55|25.45|d
Tanis|31.9|30.97|p
Naucratis|30.6|30.9|p
Paraetonium|27.0|31.35|c
== kush
Napata|31.8|18.5|d
Meroe|33.7|16.93|d
Qasr Ibrim|31.98|22.65|d
Suakin|37.3|19.1|c
Red Sea Hills|35.0|20.0|m

== libyan_tribes
Augila|21.3|29.1|d
Philaenorum|19.0|30.5|d
Kufra|23.3|24.2|d
Sirte|17.0|31.0|d
== garamantes
Garama|13.0|26.5|d
Ghadames|9.5|30.1|d
Tibesti|17.5|21.0|m
Djanet|9.5|24.5|d
Murzuk Sands|14.5|24.0|d
== gaetuli
Hoggar|5.5|22.8|m
Ouargla|5.3|32.0|d
Sijilmasa|-4.3|31.3|d
Laghouat|2.9|33.8|d
Zemmour|-10.5|25.0|d
Tindouf|-8.1|27.7|d
== numidia
Cirta|6.6|36.35|h
Hippo Regius|7.75|36.9|c
Zama|9.4|36.0|h
Tubusuptu|5.05|36.75|c
Sitifis|5.4|36.2|h
Biskra|5.7|34.85|h
Lambaesis|6.3|35.5|h
Tebessa Highlands|8.0|34.9|h
== mauretania
Iol Caesarea|2.2|36.6|c
Icosium|3.05|36.77|c
Siga|-1.3|35.3|c
Tingis|-5.8|35.78|c
Volubilis|-5.55|34.07|h
Lixus|-6.1|35.2|c
Sala|-6.8|34.0|c
Atlas Marrakesh|-8.0|31.6|m
Mogador|-9.77|31.5|c
Pomaria|-1.3|34.9|h
Rusadir|-2.95|35.2|c

== lusitani
Conimbriga|-8.5|40.2|h
Salmantica|-5.66|40.97|p
Viseu|-7.9|40.66|m
Augustobriga|-5.7|39.96|p
Norba|-6.37|39.47|h
== celtiberi
Numantia|-2.45|41.8|h
Segobriga|-2.8|39.9|h
Segovia|-4.12|40.95|h
Pallantia|-4.53|42.0|p
Toletum|-4.02|39.86|h
Cuenca|-1.9|40.3|m
== cantabri
Bracara|-8.42|41.55|h
Lucus Augusti|-7.55|43.0|h
Asturica|-6.05|42.46|h
Legio|-5.57|42.6|m
Santander|-3.8|43.46|c
Brigantium|-8.4|43.37|c
Burgos|-3.7|42.34|h
Portus Cale|-8.6|41.15|c
Asturias Oviedo|-5.85|43.36|m

== saka_sistan
Zaranj|61.9|31.1|d
Kandahar|65.7|31.6|d
Ghazni|68.4|33.55|h
Farah|62.1|32.4|d
Quetta|67.0|30.2|m
== indo_scythians
Pushkalavati|71.8|34.2|p
Taxila|72.8|33.75|h
Chitral|71.8|35.85|m
Barbaricum|67.0|24.9|c
Patala|68.4|25.4|p
Kutch Rann|69.7|23.25|d
Indus Valley Sukkur|68.9|27.7|d
Lower Sindh|68.0|26.4|d
== indo_greek
Kabul|69.17|34.52|m
Sagala|74.5|32.5|p
Lahore|74.35|31.55|p
Jalalabad|70.4|34.4|h
== yuezhi
Bactra|66.9|36.75|p
Kunduz|68.9|37.1|p
Badakhshan|70.6|37.1|m
Bamiyan|67.8|34.8|m
Ghor|64.0|34.0|m
Termez|67.3|37.9|p
== kangju
Bukhara|64.4|39.77|p
Samarkand|66.97|39.65|p
Chach Tashkent|69.3|41.3|p
Fergana|70.9|40.5|p
Talas|72.2|42.5|m
Hissar|68.8|38.6|m
Turkestan Syr|66.0|43.0|p
== indian_republics
Multan|71.5|30.2|d
Dwarka Saurashtra|69.0|22.2|c
Ujjain|75.78|23.18|p
Mathura|77.67|27.5|p
Indraprastha|77.2|28.6|p
Ambala|76.8|30.4|p
Kangra|76.3|32.1|m
Srinagar|74.8|34.1|m
Pushkar|74.55|26.5|d
Jaisalmer|70.9|26.9|d
Hastinapura|78.0|29.5|p
Ahmedabad|72.6|23.0|p
Bharuch|72.8|21.7|c
== kanva
Vidisha|77.8|23.5|p
Gwalior|78.2|26.2|p
Kosambi|79.3|25.4|p
== satavahana
Nagpur|79.1|21.1|p
"""

MAIN_COMPONENT_MIN_AREA = 2_000_000  # px^2: anything smaller is an island


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return s


def parse_seeds():
    owner, out, seen = None, [], set()
    for line in SEEDS.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("=="):
            owner = line[2:].strip() or owner
            continue
        name, lon, lat, terr = [p.strip() for p in line.split("|")]
        pid = slug(name)
        assert pid not in seen, f"duplicate seed id {pid}"
        seen.add(pid)
        out.append(dict(id=pid, name=name, lon=float(lon), lat=float(lat), terr=terr, owner=owner))
    return out


def load_land():
    CACHE.mkdir(parents=True, exist_ok=True)
    if not LAND_FILE.exists():
        print("downloading Natural Earth 50m land ...")
        urllib.request.urlretrieve(LAND_URL, LAND_FILE)
    gj = json.loads(LAND_FILE.read_text(encoding="utf8"))
    geoms = [shape(f["geometry"]) for f in gj["features"]]
    return unary_union(geoms)


def project_geom(g):
    return shapely.transform(g, lambda c: [[(x - LON0) / (LON1 - LON0) * W, (LAT1 - y) / (LAT1 - LAT0) * H] for x, y in c])


def polys_of(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [p for p in g.geoms if p.geom_type == "Polygon"]


def main():
    seeds = parse_seeds()
    print("seeds:", len(seeds))

    land_ll = load_land()
    mask_ll = Polygon(MASK_LONLAT)
    crop = box(LON0 - 1, LAT0 - 1, LON1 + 1, LAT1 + 1)
    land_ll = land_ll.intersection(crop).intersection(mask_ll).buffer(0)
    land = project_geom(land_ll).buffer(0)
    comps = [c for c in polys_of(land) if c.area > 30]  # drop specks
    # main = biggest component(s); small ones are islands
    main_ids = {i for i, c in enumerate(comps) if c.area >= MAIN_COMPONENT_MIN_AREA}
    print("land components:", len(comps), "mainland-sized:", len(main_ids))
    comp_tree = STRtree(comps)

    # place each seed on a land component (snap to nearest if it fell in the sea)
    dropped, snapped = [], 0
    for s in seeds:
        p = Point(*proj(s["lon"], s["lat"]))
        idx = [i for i in comp_tree.query(p) if comps[i].contains(p)]
        if idx:
            s["comp"], s["pt"] = idx[0], p
            continue
        j = comp_tree.nearest(p)
        q = nearest_points(comps[j], p)[0]
        if q.distance(p) <= 60:  # px ~ 1.4 deg lon
            s["comp"], s["pt"] = int(j), q
            snapped += 1
        else:
            dropped.append(s["name"])
    seeds = [s for s in seeds if "comp" in s]
    print(f"snapped {snapped} seeds to coast; dropped (no land nearby): {dropped}")

    # Voronoi per land component, clipped to that component
    cells = {}
    by_comp = {}
    for s in seeds:
        by_comp.setdefault(s["comp"], []).append(s)
    world = box(0, 0, W, H)
    for ci, group in by_comp.items():
        comp = comps[ci]
        if len(group) == 1:
            cells[group[0]["id"]] = comp
            continue
        pts = MultiPoint([(g["pt"].x, g["pt"].y) for g in group])
        vor = shapely.voronoi_polygons(pts, extend_to=world)
        for cell in vor.geoms:
            owner_seed = min(group, key=lambda g: g["pt"].distance(cell.representative_point()))
            # robust: the seed contained in the cell
            for g in group:
                if cell.contains(g["pt"]):
                    owner_seed = g
                    break
            cells[owner_seed["id"]] = cell.intersection(comp)

    provinces = []
    lost = 0.0
    for s in seeds:
        g = cells.get(s["id"])
        if g is None or g.is_empty:
            print("empty cell:", s["id"])
            continue
        parts = sorted(polys_of(g), key=lambda p: -p.area)
        if not parts:
            continue
        main_poly = parts[0]
        lost += sum(p.area for p in parts[1:])
        provinces.append(dict(seed=s, poly=main_poly.buffer(0)))
    print("provinces:", len(provinces), "area dropped as detached fragments: %.0f px^2" % lost)

    # land adjacency from shared edges (computed on kept polygons)
    polys = [p["poly"] for p in provinces]
    tree = STRtree(polys)
    land_nb = [set() for _ in provinces]
    for i, a in enumerate(polys):
        for j in tree.query(a.buffer(0.5)):
            if j <= i:
                continue
            inter = a.intersection(polys[j])
            if inter.length >= LAND_EDGE_MIN and not inter.is_empty:
                land_nb[i].add(j)
                land_nb[j].add(i)

    # sea adjacency: nearest points across a short water gap; midpoint must be water
    land_prep = prep(land)
    sea_nb = [set() for _ in provinces]
    for i, a in enumerate(polys):
        for j in tree.query(a.buffer(SEA_GAP)):
            if j <= i or j in land_nb[i]:
                continue
            d = a.distance(polys[j])
            if d > SEA_GAP:
                continue
            p1, p2 = nearest_points(a, polys[j])
            mid = Point((p1.x + p2.x) / 2, (p1.y + p2.y) / 2)
            if d < 0.5 or not land_prep.contains(mid):
                sea_nb[i].add(j)
                sea_nb[j].add(i)

    # connectivity safeguard: join stray components by their closest pair
    def components():
        seen, comps_ = set(), []
        for i in range(len(provinces)):
            if i in seen:
                continue
            stack, comp = [i], {i}
            seen.add(i)
            while stack:
                k = stack.pop()
                for n in land_nb[k] | sea_nb[k]:
                    if n not in seen:
                        seen.add(n)
                        comp.add(n)
                        stack.append(n)
            comps_.append(comp)
        return comps_

    forced = []
    cs = components()
    while len(cs) > 1:
        cs.sort(key=len)
        small = cs[0]
        best = None
        for i in small:
            for j in range(len(provinces)):
                if j in small:
                    continue
                d = polys[i].distance(polys[j])
                if best is None or d < best[0]:
                    best = (d, i, j)
        d, i, j = best
        sea_nb[i].add(j)
        sea_nb[j].add(i)
        forced.append((provinces[i]["seed"]["name"], provinces[j]["seed"]["name"], round(d)))
        cs = components()
    if forced:
        print("forced sea links (gap beyond SEA_GAP):", forced)

    # emit
    out = []
    for idx, pv in enumerate(provinces):
        s = pv["seed"]
        poly = pv["poly"].simplify(SIMPLIFY, preserve_topology=True)
        if poly.is_empty or poly.geom_type != "Polygon":
            poly = pv["poly"]
        ring = [[round(x, 1), round(y, 1)] for x, y in list(poly.exterior.coords)[:-1]]
        if len(ring) < 3:
            ring = [[round(x, 1), round(y, 1)] for x, y in list(pv["poly"].exterior.coords)[:-1]]
        rp = poly.representative_point()
        c = poly.centroid
        ctr = c if poly.contains(c) else rp
        terrain = {"p": "plains", "h": "hills", "m": "mountains", "f": "forest", "d": "desert", "c": "coast"}[s["terr"]]
        if s["comp"] not in main_ids:
            terrain = "island"
        out.append(dict(
            id=s["id"], name=s["name"], x=round(ctr.x, 1), y=round(ctr.y, 1), polygon=ring,
            terrain=terrain,
            landNeighbours=sorted(provinces[n]["seed"]["id"] for n in land_nb[idx]),
            seaNeighbours=sorted(provinces[n]["seed"]["id"] for n in sea_nb[idx]),
            owner=s["owner"],
        ))

    states = json.loads((ROOT / "data" / "states_52bc.json").read_text(encoding="utf8"))
    ids = {s["id"] for s in states}
    bad = sorted({p["owner"] for p in out if p["owner"] not in ids})
    if bad:
        sys.exit(f"owners missing from states_52bc.json: {bad}")

    (ROOT / "data" / "map_52bc.json").write_text(
        json.dumps({"provinces": out}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print("wrote", len(out), "provinces;", len({p["owner"] for p in out}), "owners;",
          "land links", sum(len(p["landNeighbours"]) for p in out) // 2,
          "sea links", sum(len(p["seaNeighbours"]) for p in out) // 2)

    make_preview(out, states)


def make_preview(provs, states):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly

    color = {s["id"]: s["color"] for s in states}
    fig, ax = plt.subplots(figsize=(16, 10), dpi=60)
    ax.set_facecolor("#cfe8f5")
    for p in provs:
        ax.add_patch(MPoly(p["polygon"], closed=True, facecolor=color[p["owner"]], edgecolor="#222", linewidth=0.3))
    byid = {p["id"]: p for p in provs}
    for p in provs:
        for n in p["seaNeighbours"]:
            if p["id"] < n:
                q = byid[n]
                ax.plot([p["x"], q["x"]], [p["y"], q["y"]], color="#1565c0", linewidth=0.4, alpha=0.6)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(ROOT / "tools" / "preview.png")
    print("wrote tools/preview.png")


if __name__ == "__main__":
    main()
