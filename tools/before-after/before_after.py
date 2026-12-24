"""before_after.py — after every Claude turn that changed a web page, make one before|after picture per change.

Hooks (see .claude/settings.json):
  UserPromptSubmit -> `before_after.py snapshot`  remembers the pages as they are now ("before")
  Stop             -> `before_after.py report`    renders before and after, crops every change, asks Claude to send them

It never edits the project and never blocks a session: any failure ends quietly with no output.
"""
import difflib
import hashlib
import json
import os
import shutil
import subprocess
import sys
import traceback

from PIL import Image, ImageDraw, ImageFont

WIDTH = 390  # a phone screen, the owner works from his phone
SCALE = 2  # crisp pictures
MARGIN = 40  # rows of context around a change, in screenshot pixels
GAP = 60  # changes closer than this are one picture
MAX_IMAGES = 8
MAX_CROP = 1400
SKIP_DIRS = {"node_modules", ".git", "graphify-out", "trader", ".superpowers", "__pycache__"}
MAX_FILE = 3_000_000
MAX_TOTAL = 40_000_000
RED = (220, 38, 38)


# ---------------------------------------------------------------- comparing two renders

def row_hashes(img):
    rgb = img.convert("RGB")
    w, h = rgb.size
    raw = rgb.tobytes()
    step = w * 3
    return [hash(raw[y * step:(y + 1) * step]) for y in range(h)]


def _spacing(h, lo, hi):
    if len(set(h[lo:hi])) != 1:
        return False
    near = [h[k] for k in (lo - 1, hi) if 0 <= k < len(h)]
    return h[lo] in near


def changed_blocks(before, after):
    """Blocks of rows that differ, matched row by row so content pushed down by an insertion is not 'changed'.
    Returns (tag, i1, i2, j1, j2): rows i1..i2 of before became rows j1..j2 of after."""
    w = min(before.width, after.width)
    b = before.crop((0, 0, w, before.height))
    a = after.crop((0, 0, w, after.height))
    hb, ha = row_hashes(b), row_hashes(a)
    sm = difflib.SequenceMatcher(None, hb, ha, autojunk=False)
    blocks = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        # Rows added or removed that are the same flat colour as the rows next to them (spacing that shifted)
        # are no visible change. A flat bar in a different colour is a real change.
        if tag == "insert" and _spacing(ha, j1, j2) or tag == "delete" and _spacing(hb, i1, i2):
            continue
        blocks.append((tag, i1, i2, j1, j2))
    return blocks


def merge_blocks(blocks, gap=GAP):
    out = []
    for tag, i1, i2, j1, j2 in sorted(blocks, key=lambda x: x[3]):
        if out and j1 - out[-1][4] <= gap:
            t, a1, a2, b1, b2 = out[-1]
            out[-1] = (t if t == tag == "insert" else "replace", min(a1, i1), max(a2, i2), min(b1, j1), max(b2, j2))
        else:
            out.append((tag, i1, i2, j1, j2))
    return out


def _font(size):
    for name in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def compose(before, after, block, margin=MARGIN, cap=MAX_CROP):
    """One picture: the changed part before | after, the change boxed in red on the after side."""
    tag, i1, i2, j1, j2 = block
    top_a, bot_a = max(0, j1 - margin), min(after.height, j2 + margin)
    if bot_a - top_a > cap:
        bot_a = top_a + cap
        j2 = min(j2, bot_a)
    top_b, bot_b = max(0, i1 - margin), min(before.height, i2 + margin)
    crop_a = after.crop((0, top_a, after.width, bot_a)).convert("RGB")
    if tag == "insert":
        up = before.crop((0, top_b, before.width, i1)).convert("RGB")
        down = before.crop((0, i1, before.width, bot_b)).convert("RGB")
        hole = Image.new("RGB", (before.width, j2 - j1), (235, 235, 235))
        d = ImageDraw.Draw(hole)
        f = _font(max(10, min(28, hole.height // 2)))
        d.text((hole.width // 2, hole.height // 2), "(new)", fill=(120, 120, 120), font=f, anchor="mm")
        crop_b = Image.new("RGB", (before.width, up.height + hole.height + down.height))
        crop_b.paste(up, (0, 0))
        crop_b.paste(hole, (0, up.height))
        crop_b.paste(down, (0, up.height + hole.height))
        box_b = None
    else:
        crop_b = before.crop((0, top_b, before.width, bot_b)).convert("RGB")
        box_b = (i1 - top_b, i2 - top_b) if i2 > i1 else None
    box_a = (j1 - top_a, j2 - top_a) if j2 > j1 else None

    line = max(2, SCALE * 2) if after.width > 100 else 1
    head = 36 if after.width > 100 else 12
    pad = 20 if after.width > 100 else 10
    height = max(crop_a.height, crop_b.height)
    out = Image.new("RGB", (crop_b.width + crop_a.width + pad * 3, height + head + pad), (255, 255, 255))
    d = ImageDraw.Draw(out)
    f = _font(max(10, head - 10))
    xb, xa = pad, crop_b.width + pad * 2
    d.text((xb, 2), "Before", fill=(90, 90, 90), font=f)
    d.text((xa, 2), "After", fill=(90, 90, 90), font=f)
    out.paste(crop_b, (xb, head))
    out.paste(crop_a, (xa, head))
    for x, box, w in ((xb, box_b, crop_b.width), (xa, box_a, crop_a.width)):
        if box:
            d.rectangle((x, head + box[0], x + w - 1, head + box[1] - 1), outline=RED, width=line)
    return out


# ---------------------------------------------------------------- the project and its pages

def home():
    return os.environ.get("BEFORE_AFTER_HOME") or os.environ.get("USERPROFILE") or os.path.expanduser("~")


def work_dir():
    return os.path.join(home(), ".claude", "before-after")


def project_dir(payload):
    return os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()


def git_files(root):
    out = subprocess.run(["git", "ls-files", "-c", "-o", "--exclude-standard", "-z"], cwd=root, capture_output=True, timeout=30).stdout
    names = [n for n in out.decode("utf-8", "replace").split("\0") if n]
    return [n for n in names if not (set(n.split("/")[:-1]) & SKIP_DIRS)]


def pages(root):
    """{page_key: [files that make the page]}: an html file, and for a page inside a folder the folder's files."""
    files = git_files(root)
    found = {}
    for n in files:
        if n.lower().endswith(".html"):
            d = os.path.dirname(n)
            found[n] = [f for f in files if f.startswith(d + "/")] if d else [n]
    return found


def digest(root, names):
    h = hashlib.sha1()
    for n in sorted(names):
        p = os.path.join(root, n)
        try:
            if os.path.getsize(p) > MAX_FILE:
                continue
            with open(p, "rb") as fh:
                h.update(n.encode() + b"\0" + hashlib.sha1(fh.read()).digest())
        except OSError:
            continue
    return h.hexdigest()


def session_dir(payload):
    return os.path.join(work_dir(), str(payload.get("session_id") or "default"))


def snapshot(root, payload):
    sd = session_dir(payload)
    snap = os.path.join(sd, "snap")
    shutil.rmtree(snap, ignore_errors=True)  # only the old 'before'; the pictures in out/ stay
    os.makedirs(snap, exist_ok=True)
    manifest, total, copied = {}, 0, set()
    for key, names in pages(root).items():
        manifest[key] = digest(root, names)
        for n in names:
            if n in copied:
                continue
            src = os.path.join(root, n)
            try:
                size = os.path.getsize(src)
                if size > MAX_FILE or total + size > MAX_TOTAL:
                    continue
                dst = os.path.join(snap, n)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                total += size
                copied.add(n)
            except OSError:
                continue
    with open(os.path.join(sd, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh)


def render(browser, folder, key):
    page = browser.new_page(viewport={"width": WIDTH, "height": 844}, device_scale_factor=SCALE)
    try:
        page.goto("file:///" + os.path.join(folder, key).replace("\\", "/"), wait_until="load", timeout=15000)
        page.add_style_tag(content="*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}")
        page.wait_for_timeout(300)
        path = os.path.join(work_dir(), "_tmp.png")
        page.screenshot(path=path, full_page=True)
        img = Image.open(path)
        img.load()
        return img
    finally:
        page.close()


def report(root, payload):
    if payload.get("stop_hook_active"):
        return None
    sd = session_dir(payload)
    mf = os.path.join(sd, "manifest.json")
    if not os.path.exists(mf):
        return None
    with open(mf, encoding="utf-8") as fh:
        old = json.load(fh)
    now = pages(root)
    changed = [k for k, names in now.items() if k in old and digest(root, names) != old[k]]
    if not changed:
        return None
    from playwright.sync_api import sync_playwright

    out_dir = os.path.join(sd, "out")
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    results, left_out = [], 0
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        try:
            for key in changed:
                before, after = render(browser, os.path.join(sd, "snap"), key), render(browser, root, key)
                half = lambda im: im.resize((im.width // SCALE, max(1, im.height // SCALE)), Image.LANCZOS)
                blocks = [b for b in merge_blocks(changed_blocks(half(before), half(after))) if max(b[2] - b[1], b[4] - b[3]) >= 4]
                blocks = [(t, i1 * SCALE, i2 * SCALE, j1 * SCALE, j2 * SCALE) for t, i1, i2, j1, j2 in blocks]
                if len(blocks) > MAX_IMAGES:
                    left_out += len(blocks) - MAX_IMAGES
                    blocks = sorted(sorted(blocks, key=lambda b: b[4] - b[3], reverse=True)[:MAX_IMAGES], key=lambda b: b[3])
                for n, block in enumerate(blocks, 1):
                    path = os.path.join(out_dir, "%s-%02d.png" % (os.path.basename(os.path.dirname(key)) or "page", n))
                    compose(before, after, block).save(path)
                    results.append(path)
        finally:
            browser.close()
    snapshot(root, payload)  # what was just shown is now the 'before' for the next turn
    if not results:
        return None
    note = " (%d smaller changes were left out)" % left_out if left_out else ""
    return {
        "decision": "block",
        "reason": "Before/after pictures of the page changes are ready" + note + ". Send them to the owner now: one SendUserFile call "
        "with all of these files, status normal, display render, and a caption in Hebrew with one short line per picture saying "
        "what changed in it. Then finish. Do nothing else. Files: " + "; ".join(results),
    }


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        raw = sys.stdin.read() if not sys.stdin.isatty() else ""
        payload = json.loads(raw) if raw.strip() else {}
        root = project_dir(payload)
        if mode == "snapshot":
            snapshot(root, payload)
        elif mode == "report":
            result = report(root, payload)
            if result:
                sys.stdout.write(json.dumps(result, ensure_ascii=False))
    except Exception:
        try:
            os.makedirs(work_dir(), exist_ok=True)
            with open(os.path.join(work_dir(), "error.log"), "a", encoding="utf-8") as fh:
                fh.write(traceback.format_exc() + "\n")
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
