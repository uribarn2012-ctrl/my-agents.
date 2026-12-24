import sys, types
sys.argv = ["x"]
import importlib.util, os
spec = importlib.util.spec_from_file_location("d", os.path.join(os.path.dirname(__file__), "dictation.py"))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)

cases = [
    ("אני אני רוצה ללכת הביתה.", "אני רוצה ללכת הביתה."),
    ("אממ, אני חושב שזה, אה, טוב.", "אני חושב שזה, טוב."),
    ("אני רוצה אני רוצה ללכת לים.", "אני רוצה ללכת לים."),
    ("זה ה-meeting meeting של מחר.", "זה ה-meeting meeting של מחר."),
    ("um I think this is uh good.", "I think this is good."),
    ("אם תבוא, אז נלך.", "אם תבוא, אז נלך."),
    ("אה.", ""),
    ("מה אתה רוצה? אמא אמרה.", "מה אתה רוצה? אמא אמרה."),
    ("הממ, מממ טוב.", "טוב."),
    ("תשלח לי את ה file file בבקשה.", "תשלח לי את ה file בבקשה."),
]
bad = 0
for src, want in cases:
    got = d.clean_text(src)
    ok = got == want
    bad += not ok
    print("OK " if ok else "BAD", repr(src), "->", repr(got), "" if ok else f"(want {want!r})")
print("failures:", bad)
