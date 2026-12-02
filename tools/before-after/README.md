# before-after

After every Claude turn that changed a web page in this repo, makes one before|after picture per change
(changed parts only, red box, "(new)" for additions) and asks Claude to send them to the owner.

- Hooks: `.claude/settings.json` (UserPromptSubmit → snapshot, Stop → report).
- Needs on the computer: Python, Playwright (python), Pillow, Microsoft Edge. Without them it stays silent.
- Pictures: `%USERPROFILE%\.claude\before-after\<session>\out\` (outside the repo). Errors: `...\before-after\error.log`.
- Tests: `python -I -m unittest discover -s tools/before-after/tests`
