# PROJECT NOTES – Digonto Preview

Updated 17 Dec 2026. Context and rules: [CONTEXT.md](CONTEXT.md).

## Status
- **DigontoOS built-in only (decided 18 Dec 2026):** releases build just the Linux .deb files (amd64 + arm64) for the
  DigontoOS apt repo. No Windows or macOS builds, not in Digonto Studio, not on digonto.dev.
- Version in `digonto-app.json`: **1.0.8**
- Newest published release: **v1.0.8 (2026-12-11)**
- Builds: Linux amd64 + arm64 (.deb), Windows (.exe), macOS Intel + M chip (.dmg).
- Shipped in DigontoOS through the apt repo (digonto-os-update).

## Last changes
- e3adcdf Release 1.0.8: glass rim on windows (4 px, 2 px on small ones), menus and dialogs in our glass
- a058010 Release 1.0.7: no black square around the window, scroll bars 22 px clear of the corners
- b795613 Release 1.0.6: scroll bars clear of the rounded corners
- 45e0408 Release 1.0.5: resize arrow only on the border, blur off by default
- 7171d3d Release 1.0.4

## Open
- **Speed (DigontoOS felt slower since 11 Dec):** `_GlassPopups` in `digonto_frame.py` is an app-wide Qt event filter that looks at every event. Change it to react only to `QEvent.Polish` and then put a small filter on each menu/dialog. Keep the look.
- **Every button must work** – full check of all buttons, menus and dialogs (this is the next job in the apps chat).
- Store screenshots: 1 in `assets/screenshots/` – add up to 4.
- Real menus in the DigontoOS top bar (global menu) for this app, like macOS.

## Next steps
1. Button/menu check and fixes (apps chat), then release with a higher version.
2. Speed fix of the glass event filter (same change in all 16 apps).
3. Keep `digonto_ui.py` / `digonto_frame.py` in step with the other apps.

## Where work happens
Razaur works in 3 chats of the Claude project "Digonto": **DigontoOS and PC**, **apps** (this repo's changes), and one more.
Project docs: `claude/digonto-apps-handoff.md`, `claude/digonto-next-chat-2026-12-16.md`.
