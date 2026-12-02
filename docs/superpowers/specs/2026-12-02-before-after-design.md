# before-after — design (short)

## Why
The owner keeps opening his pages (mainly `projects/level-up/index.html`) to hunt for what Claude changed.
He wants, after **every** change, a picture of the page before and after, so he sees what is new at once.
It must be automatic (not depend on Claude remembering) and must not slow the work much.

## Goals
- At the end of every Claude turn that changed a web page in this repo (`.html`, or `.css`/`.js` next to
  one), the owner gets **before | after** pictures of what changed (see the next point: one per change).
- **One image per change, not one for the whole page.** Each changed area becomes its own picture:
  before | after of just that part (cropped with some margin around it, enlarged so it reads without
  zooming), with a red box on the after side. Three changes at once → three separate images. A change that
  is only an addition shows "(new)" on the before side. No full-page screenshot is sent.
- Changes close to each other (same button group, same card) are merged into one image so one button is not
  cut into four. Very many changes (over 8) → the 8 largest, and a line saying how many were left out.
- "Before" = the page as it was when the owner sent his message (not the last commit), so several turns
  in a row each show only their own change.
- The image reaches the owner in the chat (Claude sends it with SendUserFile), also on the phone.
- Fast: a few seconds per page.

## Non-goals / anti-goals
- No video (slow). No images when nothing visible changed. Never edits or commits anything in the project.
- Must never break or block a session: any failure (no browser, cloud session on the phone, a page that
  does not load) → silently no image.
- No endless loop: once the images are sent, the next stop passes.

## Approaches
1. **Picked:** automatic, with Claude Code hooks in this repo's `.claude/settings.json`: a prompt-submit hook
   records the "before" state; a stop hook renders and compares, then asks Claude to send the images.
2. Instruction only (Claude screenshots by itself in the app's browser): slower, can be forgotten. Rejected
   by the owner.

## Decided by the owner
Automatic, after every change; mainly for level-up's look (buttons etc.).

## Left to the builder (Claude's calls)
- Script: `tools/before-after/before_after.py` (Python, Playwright with the installed Edge, Pillow).
- "Before" snapshot: `git stash create` (a commit of the working tree, no side effects; HEAD if clean),
  stored per session in a temp file.
- Page size: phone width 390 px, full page (the owner works from his phone).
- Changed areas: rows of the two renders are matched with difflib (so content pushed down by an insertion
  is not reported as changed); each inserted/replaced/deleted block, with nearby ones merged, is cropped.
- Output folder: `%USERPROFILE%/.claude/before-after/` (outside the repo, never committed).
- Labels "Before" / "After" in English (Hebrew text in images needs extra RTL work).
