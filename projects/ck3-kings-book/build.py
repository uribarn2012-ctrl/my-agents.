# Builds the King's Book mod (Hebrew) - run: python build.py
# CK3 can't do right-to-left text, so every Hebrew line is stored reversed
# ("visual order") and wrapped by hand, so the game never wraps it itself.
import re, os, sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kings_book')
W = 46  # max characters per line
BS = chr(92) + 'n'  # the two characters \n that CK3 reads as a new line

def vis(t):
    # bidi: Latin runs keep their order, everything else is right-to-left
    toks = re.findall(r"[A-Za-z0-9](?:[A-Za-z0-9 .'+-]*[A-Za-z0-9])?|.", t)
    mirror = str.maketrans('()[]', ')(][')
    out = [x if re.match(r'[A-Za-z0-9]', x) else x.translate(mirror) for x in toks]
    return ''.join(reversed(out))

def wrap(t, width=None):
    width = width or W
    lines, cur = [], ''
    # never break a line inside an English name like "Crown Authority"
    for w in re.split(r"(?<![A-Za-z0-9(]) | (?![A-Za-z0-9(])", t):
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur: lines.append(cur)
    return lines

def para(t, fmt=None, width=None):
    """one paragraph -> visual lines joined with \\n; fmt e.g. 'N' (red) 'P' (green) 'bold'"""
    ls = [vis(l) for l in wrap(t, width)]
    if fmt:
        ls = ['#' + fmt + ' ' + l + '#!' for l in ls]
    return BS.join(ls)

def text(*paras):
    out = []
    for p in paras:
        if isinstance(p, tuple): out.append(para(p[1], p[0]))
        else: out.append(para(p))
    return (BS + BS).join(out)

LOC = {}
def L(k, v): LOC[k] = v

# ---------- decision ----------
L('kings_book_open_decision', vis('פתח את ספר המלך'))
# the decision panel is narrow, so these two wrap shorter
L('kings_book_open_decision_desc', para('מדריך שבודק את הממלכה שלך עכשיו ואומר לך מה לתקן.', width=30))
L('kings_book_open_decision_tooltip', para('פותח את הספר. לא עולה כלום ולא משנה כלום.', width=30))
L('kings_book_open_decision_confirm', vis('פתח'))
L('kings_book.close', vis('סגור את הספר'))
L('kings_book.back', vis('חזרה לתוכן העניינים'))

# ---------- contents ----------
L('kings_book.1.t', vis('ספר המלך'))
L('kings_book.1.desc', text(
    'כל מלך גדול היה צריך מורה. הספר הזה בודק את הממלכה שלך כמו שהיא עכשיו, ומראה לך מה לא בסדר, איפה ללחוץ ולמה.',
    'בחר פרק. אדום = צריך לתקן. ירוק = הכול טוב.'))
for k, t in [('a', 'איך משיגים יותר זהב?'), ('b', 'איך הופכים לממלכה הכי חזקה?'), ('c', 'איך בונים צבא חזק?'),
             ('d', 'נישואים ושושלת'), ('e', 'איך שומרים על נאמנות הווסלים?'), ('f', 'איך מחזקים את הדמות שלי?')]:
    L('kings_book.1.' + k, vis(t))

# ---------- live checks: (key, trigger, red text, green text or None) ----------
GOLD = [
 ('debt', 'gold < 0',
  'יש לך חוב! כשאתה בחוב הווסלים והחצר פחות אוהבים אותך, ויש לך פחות חיילים. אל תבנה ואל תוציא כסף עד שתצא מהחוב.', None),
 ('income', 'monthly_character_income < monthly_character_expenses',
  'אתה מפסיד זהב כל חודש! העבר את העכבר על מספר הזהב למעלה במסך - המשחק מראה בדיוק על מה הולך הכסף.',
  'ההכנסה שלך גדולה מההוצאות. טוב.'),
 ('maa', 'monthly_character_income < monthly_character_expenses is_at_war = no any_maa_regiment = { always = yes }',
  'יש לך Men-at-Arms, והם עולים כסף כל חודש גם כשהצבא לא מגויס. אין לך מלחמה עכשיו - לחץ על קיצור הדרך ל-Military ומחק יחידה אחת.', None),
 ('merc', 'is_at_war = no any_hired_mercenary = { always = yes }',
  'שכרת שכירי חרב (Mercenaries) ואין לך מלחמה. הם יקרים מאוד - פתח את Military ופטר אותם.', None),
 ('army', 'is_at_war = no any_army = { always = yes }',
  'יש לך צבא מגויס בזמן שלום! צבא מגויס עולה הרבה כסף כל חודש. פתח את Military ופזר אותו.', None),
 ('steward', 'exists = cp:councillor_steward cp:councillor_steward = { NOT = { is_performing_council_task = task_collect_taxes } NOT = { is_performing_council_task = task_develop_county } }',
  'ה-Steward שלך לא אוסף מסים. הכפתור למטה מתקן את זה.',
  'ה-Steward שלך עובד. טוב.'),
 ('nosteward', 'NOT = { exists = cp:councillor_steward }',
  'אין לך Steward ב-Council! בלעדיו אתה מפסיד מסים. לחץ על קיצור הדרך ל-Council, לחץ על המקום הריק ומנה מישהו עם Stewardship גבוה.', None),
 ('domain', 'domain_limit_available < 0',
  'אתה מחזיק בעצמך יותר אחוזות ממה שמותר לך (Domain Limit). זה מוריד את ההכנסה שלך. תן אחוזה לאחד מאנשי החצר שלך: קליק ימני עליו ואז Grant Title - הוא יהפוך לווסל וישלם לך מס.',
  'מספר האחוזות שאתה מחזיק בעצמך בסדר.'),
 ('build', 'gold >= 150 exists = capital_county capital_county.title_province = { free_building_slots > 0 }',
  'יש מקום ריק לבניין בבירה ויש לך מספיק זהב. לחץ על הבירה במפה ובחר בניין. בניינים מחזירים את עצמם עם הזמן.', None),
 ('build2', 'gold < 150 exists = capital_county capital_county.title_province = { free_building_slots > 0 }',
  'יש מקום ריק לבניין בבירה, אבל עדיין אין לך מספיק זהב. חסוך, ובנה כשיהיה לך.', None),
]
REALM = [
 ('claim', 'exists = cp:councillor_court_chaplain cp:councillor_court_chaplain = { NOT = { is_performing_council_task = task_fabricate_claim } }',
  'הכומר שלך (Court Chaplain) לא מייצר תביעות. בלי תביעה אין סיבה למלחמה. הכפתור למטה מתקן את זה.',
  'הכומר מייצר תביעה. כשהיא מוכנה - הכרז מלחמה.'),
 ('nochaplain', 'NOT = { exists = cp:councillor_court_chaplain }',
  'אין לך כומר (Court Chaplain) ב-Council! בלעדיו אי אפשר לייצר תביעות. לחץ על קיצור הדרך ל-Council, לחץ על המקום הריק ומנה מישהו עם Learning גבוה.', None),
 ('partition', 'OR = { has_realm_law = partition_succession_law has_realm_law = high_partition_succession_law }',
  'חוק הירושה שלך מחלק את הממלכה בין הבנים כשאתה מת. לחץ על קיצור הדרך ל-Realm. אם הכפתור לשינוי אפור - העבר עליו את העכבר, והמשחק יכתוב מה חסר לך.', None),
 ('crown', 'has_realm_law = crown_authority_0',
  'השליטה שלך בווסלים חלשה מאוד (Crown Authority). לחץ על קיצור הדרך ל-Realm. אם הכפתור אפור - העבר עליו את העכבר, והמשחק יכתוב מה חסר לך.', None),
 ('allies', 'NOT = { any_ally = { always = yes } } any_close_family_member = { is_adult = yes is_married = no }',
  'אין לך אף בעל ברית, ויש לך בן משפחה בוגר שלא נשוי. קליק ימני עליו, Arrange Marriage עם משפחה של שליט - ואז בקש ממנו ברית.',
  'יש לך בעלי ברית. טוב.'),
 ('allies2', 'NOT = { any_ally = { always = yes } } NOT = { any_close_family_member = { is_adult = yes is_married = no } }',
  'אין לך בעלי ברית, ואין לך כרגע בן משפחה פנוי לחתן. כשהילדים שלך יגדלו - חתן אותם עם משפחות של שליטים.', None),
 ('heir', 'NOT = { exists = player_heir } is_married = no',
  'אין לך יורש, ואתה לא נשוי! אם תמות בלי יורש - המשחק נגמר. קליק ימני על עצמך ואז Find Spouse.', None),
 ('heir2', 'NOT = { exists = player_heir } is_married = yes',
  'אין לך יורש! אתה נשוי - ילדים יגיעו עם הזמן. שמור על הבריאות שלך בינתיים.', None),
 ('domain2', 'domain_limit_available > 1',
  'יש לך מקום לעוד אחוזות משלך (Domain Limit). כשתכבוש אדמה חדשה - שמור אותה לעצמך.', None),
]
VASSALS = [
 ('angry', 'gold >= medium_gold_value any_vassal = { opinion = { target = root value < 0 } }',
  'יש ווסלים שלא אוהבים אותך. הכפתור למטה שולח מתנה לאחד מהם.',
  'כל הווסלים שלך מרוצים. טוב.'),
 ('angry2', 'gold < medium_gold_value any_vassal = { opinion = { target = root value < 0 } }',
  'יש ווסלים שלא אוהבים אותך, ואין לך מספיק זהב למתנה. מה אפשר: לחץ על קיצור הדרך ל-Council ומנה ווסל כועס ליועץ - זה משפר את הדעה שלו בחינם.', None),
 ('faction', 'any_targeting_faction = { always = yes }',
  'יש פלג (Faction) נגדך! לחץ על קיצור הדרך ל-Factions ותראה מי בפלג. מי שמרוצה ממך עוזב את הפלג - השתמש בכפתור המתנה או במקום ב-Council.',
  'אין פלגים נגדך. טוב.'),
 ('nospy', 'NOT = { exists = cp:councillor_spymaster }',
  'אין לך מרגל (Spymaster) ב-Council! לחץ על קיצור הדרך ל-Council, לחץ על המקום הריק ומנה מישהו עם Intrigue גבוה.', None),
 ('spy', 'exists = cp:councillor_spymaster cp:councillor_spymaster = { NOT = { is_performing_council_task = task_find_secrets } }',
  'המרגל שלך לא מחפש סודות. סוד על ווסל נותן לך כוח עליו. הכפתור למטה מתקן את זה.', None),
]
CHAR = [
 ('nolife', 'NOT = { has_lifestyle = diplomacy_lifestyle } NOT = { has_lifestyle = martial_lifestyle } NOT = { has_lifestyle = stewardship_lifestyle } NOT = { has_lifestyle = intrigue_lifestyle } NOT = { has_lifestyle = learning_lifestyle } NOT = { has_lifestyle = wanderer_lifestyle }',
  'לא בחרת סגנון חיים (Lifestyle)! פתח את חלון Lifestyle ובחר אחד. בלי זה אתה מפסיד בונוסים לכל החיים.',
  'יש לך סגנון חיים. טוב.'),
 ('stress', 'stress >= 100',
  'הלחץ (Stress) שלך גבוה! עוד לחץ ישבור את הדמות. בחר אפשרויות שמתאימות לתכונות שלך.',
  'הלחץ שלך בשליטה. טוב.'),
]

OK = {  # "all good" conditions that need more than NAND of the bad one
 'steward': 'exists = cp:councillor_steward cp:councillor_steward = { OR = { is_performing_council_task = task_collect_taxes is_performing_council_task = task_develop_county } }',
 'claim': 'exists = cp:councillor_court_chaplain cp:councillor_court_chaplain = { is_performing_council_task = task_fabricate_claim }',
 'angry': 'NOT = { any_vassal = { opinion = { target = root value < 0 } } }',
 'allies': 'any_ally = { always = yes }',
}

def checks(prefix, items):
    blocks = []
    for k, trig, red, green in items:
        L(f'{prefix}.{k}.bad', para(red, 'N') + BS + BS)
        blocks.append(f'\t\ttriggered_desc = {{ trigger = {{ {trig} }} desc = {prefix}.{k}.bad }}')
        if green:
            L(f'{prefix}.{k}.ok', para(green, 'P') + BS + BS)
            okt = OK.get(k, f'NAND = {{ {trig} }}')
            blocks.append(f'\t\ttriggered_desc = {{ trigger = {{ {okt} }} desc = {prefix}.{k}.ok }}')
    return '\n'.join(blocks)

CH = [
 (10, 'stewardship', 'market', 'פרק 1: זהב', GOLD, [
   'הזהב מגיע מהמחוזות שאתה מחזיק בעצמך ומהמסים של הווסלים.',
   'עוד דרכים: שבויים במלחמה - בקש עליהם כופר. סגנון החיים Stewardship עם Wealth נותן יותר כסף לכל החיים.']),
 (20, 'realm', 'throne_room', 'פרק 2: הממלכה החזקה', REALM, [
   'ממלכה חזקה צריכה שלושה דברים: עוד אדמות, חוק ירושה שלא מפרק אותה כשאתה מת, ושליט חזק.',
   'כשיותר מחצי מהמחוזות של דוכסות או ממלכה נמצאים בממלכה שלך (שלך או של הווסלים שלך), אפשר ליצור אותה: לחץ על התואר ואז Create Title. דוכסות עולה 250 זהב, ממלכה 500.',
   'לפני מלחמה תסתכל במסך המלחמה: הוא מראה את הצבא שלך מול שלהם.']),
 (30, 'martial', 'armory', 'פרק 3: צבא חזק', [], [
   'לצבא יש שלושה חלקים: איכרים (Levies) - זולים וחלשים. חיילים מקצועיים (Men-at-Arms) - הם מנצחים קרבות. אבירים (Knights) - הלוחמים הכי טובים שלך.',
   'גייס Men-at-Arms במסך Military. כל סוג חזק נגד סוגים מסוימים וחלש נגד אחרים - קרא את ההסבר לפני שאתה בוחר.',
   'בחר מפקד עם Martial גבוה. הזמן לחצר שלך לוחמים עם Prowess גבוה - הם יהיו האבירים שלך.',
   'אל תתקוף דרך נהר או מהים - זה חיסרון גדול. הרים ויערות עוזרים למגן.',
   'אסוף את כל הצבא למקום אחד ותילחם עם הצבא הגדול. הרבה צבאות קטנים מפסידים אחד אחד.',
   'יש לך Marshal ב-Council? תן לו Train Commanders או Organize Army. אין לך? מנה מישהו עם Martial גבוה במקום הריק.']),
 (40, 'diplomacy', 'council_chamber', 'פרק 4: נישואים ושושלת', [], [
   'נישואים הם הכלי הכי חזק לשלום. כשבן משפחה שלך מתחתן עם משפחה של שליט אחר, אפשר לבקש ממנו ברית.',
   'בחר בן או בת זוג עם כישורים ותכונות טובים - חלק מהתכונות עוברות לילדים.',
   'קליק ימני על דמות ואז Arrange Marriage, או Find Spouse במסך המשפחה. בן זוג בדרגה גבוהה נותן יוקרה, אבל המשפחה שלו יכולה לסרב אם אתה חלש.',
   'חנך את היורש: קליק ימני על הילד ואז Educate Child, ובחר מורה עם כישור גבוה.',
   'תמיד תדאג שיהיה לפחות יורש אחד מהשושלת, ועדיף שניים.']),
 (50, 'intrigue', 'council_chamber', 'פרק 5: ווסלים נאמנים', VASSALS, [
   'ווסלים הם האצילים שמתחתיך. הם נותנים לך מסים וחיילים. ווסלים כועסים מצטרפים לפלגים ומורדים.',
   'פחד (Dread) וצבא חזק גורמים לווסלים לחשוב פעמיים לפני מרד.']),
 (60, 'learning', 'study', 'פרק 6: הדמות שלך', CHAR, [
   'יוקרה (Prestige) היא כבוד. מקבלים אותה מניצחונות, תארים גדולים וחגיגות.',
   'אדיקות (Piety) היא המעמד שלך מול הדת. מקבלים אותה ממעשים דתיים ועלייה לרגל.',
   'כמעט לכל מילה במשחק יש הסבר. העבר את העכבר עליה וחכה.']),
]


# ---------- quick-fix buttons: chapter -> (key, trigger, effect, label) ----------
FIX = {
 10: [('steward', 'exists = cp:councillor_steward cp:councillor_steward = { NOT = { is_performing_council_task = task_collect_taxes } NOT = { is_performing_council_task = task_develop_county } }',
       'cp:councillor_steward = { set_council_task = { task_type = task_collect_taxes target = root } }',
       'תקן: ה-Steward יאסוף מסים')],
 20: [('claim', 'exists = cp:councillor_court_chaplain cp:councillor_court_chaplain = { NOT = { is_performing_council_task = task_fabricate_claim } } exists = capital_county capital_county = { any_neighboring_county = { NOT = { holder.top_liege = root.top_liege } NOT = { root = { has_claim_on = prev } } } }',
       'capital_county = { random_neighboring_county = { limit = { NOT = { holder.top_liege = root.top_liege } NOT = { root = { has_claim_on = prev } } } save_scope_as = kb_claim_target } } cp:councillor_court_chaplain = { set_council_task = { task_type = task_fabricate_claim target = scope:kb_claim_target.title_province } }',
       'תקן: הכומר ייצר תביעה על מחוז שכן')],
 50: [('gift', 'gold >= medium_gold_value any_vassal = { opinion = { target = root value < 0 } NOT = { has_opinion_modifier = { target = root modifier = gift_opinion } } }',
       'random_vassal = { limit = { opinion = { target = root value < 0 } NOT = { has_opinion_modifier = { target = root modifier = gift_opinion } } } save_scope_as = kb_v } pay_short_term_gold = { target = scope:kb_v gold = medium_gold_value } scope:kb_v = { add_opinion = { target = root modifier = gift_opinion } }',
       'תקן: שלח מתנה לווסל כועס'),
      ('spy', 'exists = cp:councillor_spymaster cp:councillor_spymaster = { NOT = { is_performing_council_task = task_find_secrets } }',
       'cp:councillor_spymaster = { set_council_task = { task_type = task_find_secrets target = root } }',
       'תקן: המרגל יחפש סודות')],
}

# ---------- shortcut buttons: open the right game window + Hebrew advice popup ----------
VIEWS = {
 'military': ('Military', [
   'כאן רואים את הצבא שלך.',
   'Men-at-Arms הם החיילים המקצועיים. הם עולים כסף כל חודש, גם כשהצבא לא מגויס.',
   'לגייס: לחץ על מקום ריק ליחידה, בחר סוג, ולחץ לגייס.',
   'לחסוך כסף: לחץ על יחידה שלא צריך ומחק אותה (Disband).',
   'שים לב: כל סוג חזק נגד סוגים מסוימים. העבר עכבר על הסוג כדי לקרוא.']),
 'council_window': ('Council', [
   'כאן היועצים שלך. יש 5 מקומות.',
   'מקום ריק? לחץ עליו ובחר מהרשימה את מי שיש לו את הכישור הכי גבוה. זה בחינם ומיד עוזר.',
   'יש יועץ? לחץ עליו כדי לבחור לו משימה:',
   'Steward: בחר Collect Taxes - יותר זהב.',
   'Court Chaplain: בחר Fabricate Claim on County ואז מחוז שכן - תביעה למלחמה.',
   'Spymaster: בחר Find Secrets - סודות על הווסלים.',
   'Marshal: בחר Organize Army או Train Commanders.']),
 'my_realm': ('Realm', [
   'כאן החוקים של הממלכה.',
   'Crown Authority: כמה שליטה יש לך על הווסלים. ככל שגבוה יותר - יותר מסים ופחות מרידות.',
   'Succession: מי יורש אותך כשאתה מת.',
   'אם כפתור אפור, העבר עליו את העכבר - המשחק יכתוב מה חסר לך.']),
 'factions_window': ('Factions', [
   'כאן כל הפלגים נגדך. לחץ על פלג כדי לראות מי בו.',
   'המספר הגדול הוא הכוח שלו. כשהוא מגיע לסף - הם שולחים לך דרישה.',
   'תן לחברים מתנה, מושב ב-Council או תואר - מי שמרוצה עוזב את הפלג.',
   'אפשר גם להגדיל את הצבא שלך: פלג נגד צבא חזק נחלש.']),
 'lifestyle': ('Lifestyle', [
   'כאן בוחרים סגנון חיים.',
   'בחר סגנון שמתאים לכישור הכי גבוה שלך.',
   'אחר כך בחר מוקד (Focus) ועץ. כל כמה זמן תקבל נקודה, ותבחר בעץ יכולת חדשה.']),
}
SHORT = {10: ['military', 'council_window'], 20: ['council_window', 'my_realm'], 30: ['military', 'council_window'],
         50: ['factions_window', 'council_window'], 60: ['lifestyle']}
for v, (name, steps) in VIEWS.items():
    L(f'kings_book.go.{v}', vis(f'קיצור דרך: פתח את {name}'))
    L(f'kings_book.adv.{v}.t', vis(f'עצה: {name}'))
    L(f'kings_book.adv.{v}', (BS + BS).join(para(x) for x in steps))
ADV_ID = {v: 100 + i for i, v in enumerate(VIEWS)}
def go(v):
    # open the game window, then show the advice as a normal (big, readable) event window on top
    return (f'\toption = {{ name = kings_book.go.{v} open_view = {{ view = {v} player = root }} '
            f'trigger_event = kings_book.{ADV_ID[v]} }}')

MSG = """kings_book_advice = {
	icon = "generic_neutral_effect"
	title = event_message_title
	desc = event_message_text
	style = neutral
	display = popup
	message_filter_type = event_outcome
}
"""

ev = ['namespace = kings_book', '',
      'kings_book.1 = {', '\ttype = character_event', '\ttitle = kings_book.1.t', '\tdesc = kings_book.1.desc',
      '\ttheme = learning', '\toverride_background = { reference = study }', '\tleft_portrait = root']
for i, k in enumerate('abcdef'):
    ev.append(f'\toption = {{ name = kings_book.1.{k} trigger_event = kings_book.{(i+1)*10} }}')
ev += ['\toption = { name = kings_book.close }', '}', '']
for n, theme, bg, title, chk, tips in CH:
    pre = f'kings_book.{n}'
    L(pre + '.t', vis(title))
    if chk:
        L(pre + '.now', para('מה המצב שלך עכשיו:', 'bold') + BS + BS)
        L(pre + '.tips', para('עוד עצות:', 'bold') + BS + BS + text(*tips))
        desc = f'\tdesc = {{\n\t\tdesc = {pre}.now\n{checks(pre, chk)}\n\t\tdesc = {pre}.tips\n\t}}'
    else:
        L(pre + '.desc', text(*tips))
        desc = f'\tdesc = {pre}.desc'
    for k, _, _, lab in FIX.get(n, []): L(f'{pre}.fix.{k}', vis(lab))
    ev += [f'{pre} = {{', '\ttype = character_event', f'\ttitle = {pre}.t', desc, f'\ttheme = {theme}',
           f'\toverride_background = {{ reference = {bg} }}', '\tleft_portrait = root',
           *[f'\toption = {{ name = {pre}.fix.{k} trigger = {{ {t} }} {e} trigger_event = {pre} }}' for k, t, e, _ in FIX.get(n, [])],
           *[go(v) for v in SHORT.get(n, [])],
           '\toption = { name = kings_book.back trigger_event = kings_book.1 }',
           '\toption = { name = kings_book.close }', '}', '']
L('kings_book.ok', vis('הבנתי'))
for v, n in ADV_ID.items():
    ev += [f'kings_book.{n} = {{', '\ttype = character_event', f'\ttitle = kings_book.adv.{v}.t', f'\tdesc = kings_book.adv.{v}',
           '\ttheme = learning', '\toverride_background = { reference = study }', '\tleft_portrait = root',
           '\toption = { name = kings_book.ok }', '}', '']

def w(rel, s):
    p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8-sig', newline='\n').write(s)
w('common/messages/kings_book_messages.txt', MSG)
w('events/kings_book_events.txt', '\n'.join(ev))
w('localization/english/kings_book_l_english.yml',
  'l_english:\n' + ''.join(f' {k}:0 "{v}"\n' for k, v in LOC.items()))
assert '"' not in ''.join(LOC.values())
print('built', len(LOC), 'texts')
