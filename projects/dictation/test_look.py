"""Draws the window in each state and saves PNGs (no mic, no model)."""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("d", os.path.join(os.path.dirname(__file__), "dictation.py"))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)
from PySide6.QtGui import QColor, QImage, QPainter

out = sys.argv[1]
app = d.QApplication(sys.argv)
eng = d.Engine()
ov = d.Overlay(eng)
states = [
    ("1_listening_empty", True, "listening", "מקשיב…", "", 0.15),
    ("2_listening_text", True, "listening", "מקשיב…", "שלום, קוראים לי אורי ואני רוצה לבדוק אם ההכתבה עובדת טוב", 0.8),
    ("3_working", False, "working", "כותב…", "שלום, קוראים לי אורי ואני רוצה לבדוק אם ההכתבה עובדת טוב", 0.12),
    ("4_done", False, "done", "הועתק והודבק ✓", "שלום, קוראים לי אורי ואני רוצה לבדוק אם ההכתבה עובדת טוב. מחר בבוקר אני נוסע לתל אביב עם החברים שלי, ואני צריך לשלוח את הקובץ לפני הפגישה.", 0.0),
]
imgs = []
for name, rec, mode, status, text, lvl in states:
    eng.recording = rec
    ov.mode, ov.status, ov.text, ov.shown_level, ov.phase = mode, status, text, lvl, 2.0
    img = QImage(ov.size(), QImage.Format_ARGB32)
    img.fill(QColor(235, 238, 245))
    ov.render(img)
    imgs.append(img)
sheet = QImage(ov.width() + 40, (ov.height() + 20) * len(imgs) + 20, QImage.Format_ARGB32)
sheet.fill(QColor(235, 238, 245))
p = QPainter(sheet)
for i, img in enumerate(imgs):
    p.drawImage(20, 20 + i * (ov.height() + 20), img)
p.end()
sheet.save(out)
print("saved", out)
