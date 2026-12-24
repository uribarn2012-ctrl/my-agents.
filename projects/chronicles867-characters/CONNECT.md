# חיבור מערכת הדמויות ל־867

**המערכת מחוברת למשחק מ־24.12.2026.** החיבור הוא סקריפט אחד שמוסיף 14 שינויים קטנים ומעתיק את התוסף ואת הפורטרטים. הוא מדלג על מה שכבר קיים, ועוצר לפני כל כתיבה אם אחת השורות שהוא מחפש השתנתה:
```
python pipeline/connect.py <תיקיית המשחק>
```
**אסטרה, אם החלפת אחד מהקבצים האלה, מריצים שוב את הסקריפט ובונים מחדש:** `interface.gd`, `settlements.gd`, `main.gd`, `battle.gd`, `society.gd`, `export_presets.cfg`. כל תוספת היא שורה שקוראת ל־`addons/figures867/bridge.gd`.

| איפה במשחק | קריאה |
|---|---|
| מסך ראשי, "יצירת דמות" | `Bridge.create(self,menu,choose)` |
| פתיחת מסע, "עיצוב הדמות" | `Bridge.create(self,founding,founding)` |
| לחיצה על הפורטרט במפה | `Bridge.face_button`: כרטיס השחקן, או העורך אם עוד אין דמות |
| מועצת היישוב | `Bridge.local` |
| משא ומתן, "כרטיס השליט" | `Bridge.ruler` |
| מפגש, "מי מפקד שם?" | `Bridge.enemy` |
| ספר העולם | `Bridge.historical` |
| קרב בגוף ראשון, הידיים | `Bridge.arms(user,arm,fore)` |
| `audience()` ב־`society.gd` | `Bridge.contact`. מוכן, ויופיע כש־`main.gd` יירש מ־`society.gd` |

שאר המסמך מסביר את החלקים, למי שרוצה לחבר ידנית או להרחיב.

## שלב 1: פורטרטים בלבד (בלי שינוי קוד)
כשהמשחק סגור, מעתיקים את **תוכן** `portraits/` אל `Windows/portraits/`, ואת `set.json` אחרון. `likeness.gd` יטען אותם לבד.
- `000`–`043` לפי סדר השורות ב־`people.txt`. `044`–`049` הם פורטרטים כלליים לשחקן.

## שלב 2: כרטיסי הדמות
1. מעתיקים את `godot/addons/figures867` אל `game/addons/figures867`, כולל `mesh/`. פותחים פעם אחת את העורך של Godot כדי לייבא. אין צורך להפעיל תוסף בהגדרות.
2. ב־`export_presets.cfg` מוסיפים למסנן:
   `include_filter="data/*.txt,data/*.json,addons/figures867/*.json"`
   הקובץ הבנוי יגדל לכ־510MB.
3. **דמות היסטורית.** ב־`settlements.gd`, שורה ראשונה בתוך `person_card(id)`:
   ```gdscript
    return preload("res://addons/figures867/bridge.gd").historical(self,id)
   ```
   הכרטיס מציג יחס, מפגשים, תשורה (12 כסף, אותם כללים), מקום במפה ודיפלומטיה. "סגירה" חוזרת ל־`book()`.
4. **שליט, אציל או מפקד.** ב־`society.gd`, בתוך `audience()`, אחרי השורה `header(...)`:
   ```gdscript
    btn("כרטיס הדמות",310,78,170,func():preload("res://addons/figures867/bridge.gd").contact(self,key,site,title,owner))
   ```
   בבדיקה `main.gd` עוד ירש מ־`planning.gd`, כך ש־`society.gd` לא היה פעיל. בעותק הוחלף ל־`extends "res://society.gd"`.

### מזהים
| מי | מזהה | מקור |
|---|---|---|
| היסטורי | `0`–`43` | השורה ב־`people.txt` |
| אציל או ראש כפר | `office/<site>/<owner>` | המפתח של `audience()` |
| מפקד | `leader/<company.id>` | אותו מפתח |
| שליט | `court/<owner>` | אותו מפתח. אם לחצר יש `person` מוצגת הדמות ההיסטורית |
| דמות השחקן | `state.identity.id` | נוצר בעורך |

אותו מפתח נותן תמיד אותן פנים, אותו שם ואותם בגדים, ולכן **אין מה לשמור בשמירות**. מפתח חדש מקבל דמות אקראית שמתאימה לתרבות.

## שלב 3: הדמות שהשחקן יצר
הכפתור "העברת הדמות למסע חדש" כותב לתיקיית הנתונים של המשחק:
- `incoming_character.json`, במבנה ש־`Identity.normalize` כבר קורא.
- `characters/<id>/` עם `portrait_512.png`, `character.json` ו־`battle.glb`. ה־`id` נשמר ב־`state.identity`, ולכן הפנים נשארות גם בשמירות ישנות.

ב־`interface.gd`, בתוך `portrait(id,x,y,sz)`, אחרי `var external=...`:
```gdscript
 if id>=44:
  var own=preload("res://addons/figures867/bridge.gd").player_face(self)
  if own:external=own
```
כרטיס השחקן: `Bridge.player(self)`. מחזיר `null` אם השחקן לא השתמש בעורך.

## שלב 4: הדמות בקרב
`Bridge.player_parts(self)` מחזיר מילון חלקים עם השמות והצירים של `forge.glb`, כבר מסובבים לכיוון של `field.gd`:
`Torso0`, `Head0`, `Thigh0`, `Shin0`, `Arm0`, וגם `Arm0L` ו־`Arm0R`.
- משתמשים בהם **רק ללוחם של השחקן**. מיזוג לתוך `models` ישנה את כל החיילים.
- גלימה או שמלה ארוכה נחתכת בקרב בגובה הברך, כדי שהרגליים יוכלו לזוז.
- היד סגורה בנקודה שבה הקרב תולה נשק: `(0,-.46,-.3)`.
- עדיף `Arm0L` כש־`s<0` ו־`Arm0R` כש־`s>0`. `Arm0` מתאים לשני הצדדים אבל פחות יפה מקרוב.
- כ־0.7 עד 1.5MB לדמות. זה מתאים לשחקן ולכמה גיבורים, לא לצבא שלם.

לדמות אחרת אפשר לייצא `battle.glb` ולקרוא ל־`Bridge.battle_parts(path)`.

## שימוש ישיר בכרטיס
```gdscript
var c=preload("res://addons/figures867/ui/person_card.gd").new()
add_child(c)
c.open(People.card("office/12/x",{"culture":2,"title":"ברון","realm":"בולגריה","place":"פליסקה"}),
 {"relation":12,"facts":[["אמון אישי","3"]],"actions":[["הענקת תשורה",gift,false]]})
```
- `People.card(key,info)`: ב־`info` אפשר גם `name`, `age`, `sex` (`m`/`f`), `role`, `family`, `ties`.
- אותות: `closed`, `person_chosen(key)`. `extra_for` היא פונקציה שמביאה נתונים כשעוברים לבן משפחה.
- תרבויות 0–10 באותו סדר של `CULT`.

## קובצי הייצוא
| קובץ | שימוש |
|---|---|
| `portrait_512.png` | פורטרט על רקע המשחק |
| `portrait_clear_1024.png`, `full_clear.png` | בלי רקע |
| `character.json` | זהות, סיפור ומראה (`look`) |
| `figure.glb` | מודל מלא עם שלד, למבט קרוב. 13–23MB |
| `battle.glb` | חלקים קלים לקרב |

## מגבלות
- `figure.glb` ו־`battle.glb` הם צילום מצב. שינוי בעורך דורש ייצוא חדש.
- אין תנועות מוכנות (הליכה, מכה). הקרב הקיים מניע את החלקים בעצמו.
- ב־`gl_compatibility` הכרטיס מצויר בלי צללים מוטלים, כי שם כל אור עם צל מלבין את השיער.
