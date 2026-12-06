# Digonto Preview

A fast, light picture viewer - the image viewer of Digonto OS.

Part of the **Digonto** programs - [digonto.dev](https://digonto.dev). Works completely offline: no account, no internet, no tracking.

## Download

Get the newest version from the **[Releases page](https://github.com/digontodev/digonto-preview/releases/latest)**:

| System | File |
|---|---|
| Windows 10 / 11 (64-bit) | `Digonto-Preview-<version>-Windows-Setup.exe` |
| macOS, Apple chip (M1 and newer) | `digonto-preview-macos.dmg` |
| macOS, Intel | `digonto-preview-macos-intel.dmg` |
| Ubuntu 24.04+ / Debian 13+ (64-bit) | `digonto-preview_<version>_amd64.deb` |

- **Windows:** run the setup file. Windows may show "Windows protected your PC": click *More info* > *Run anyway* (the program is not signed yet).
- **macOS:** open the .dmg and drag the program into Applications, then open it. The first time, macOS says it cannot verify the program (it is not signed with an Apple developer account yet): open **System Settings > Privacy & Security**, scroll down and click **Open Anyway**, then open the program again. This is needed only once.
- **Ubuntu / Debian:** `sudo apt install ./digonto-preview_<version>_amd64.deb`

## Build it yourself

The installers are made by GitHub Actions (`.github/workflows/release.yml`) on Linux, macOS and Windows.
To build on your own computer: install the libraries in `requirements.txt` and PyInstaller, then run
`python packaging/build.py --root .. --apps digonto-preview`.

To run from source: `pip install --require-hashes -r requirements.txt` then `python digonto_preview.py`.

## Licence

GNU Affero General Public License v3.0 or later - see [LICENSE](LICENSE). Copyright (C) Digonto.

## Contributing

Bug reports, ideas and pull requests are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md); every commit needs a DCO sign-off (`git commit -s`).
