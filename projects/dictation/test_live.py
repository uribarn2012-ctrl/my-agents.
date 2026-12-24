"""End-to-end, silent. The app must run with DICTATION_TEST_WAV set.
Opens its own text window, presses Alt+S, waits, then prints what landed in the window."""
import ctypes, sys, time
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication, QTextEdit

user32 = ctypes.windll.user32
shots = sys.argv[1]
app = QApplication([])
box = QTextEdit()
box.setWindowTitle("dictation test target")
box.resize(700, 300)
box.move(200, 300)
box.setStyleSheet("font-size: 18px;")
box.show()
box.raise_()
box.activateWindow()


def key(vk, up):
    user32.keybd_event(vk, 0, 2 if up else 0, 0)


def press():
    hwnd = int(box.winId())
    fg = user32.GetForegroundWindow()
    a, b = user32.GetWindowThreadProcessId(fg, None), ctypes.windll.kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(b, a, True)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    user32.AttachThreadInput(b, a, False)
    ok = user32.GetForegroundWindow() == hwnd
    print("target is foreground:", ok)
    if not ok:  # never press Alt+S over someone else's window: the text would land there
        print("ABORT: test window is not in front, Alt+S not pressed")
        return
    box.setFocus()
    key(0x12, False); key(0x53, False); key(0x53, True); key(0x12, True)  # Alt+S


def snap(name):
    app.primaryScreen().grabWindow(0).save(f"{shots}_{name}.png")


QTimer.singleShot(1200, press)
QTimer.singleShot(6000, lambda: snap("during"))
QTimer.singleShot(17000, lambda: snap("after"))
QTimer.singleShot(17500, lambda: (print("TEXT IN WINDOW:", box.toPlainText()), app.quit()))
app.exec()
