# x.90-builder

Hybrid **PS3 Firmware `0.90` coldboot / gameboot → retail `4.80–4.93` XMB wave** builder and prebuilt pack, keeping monthly colors, optional sparkles, crimson `0.90` boot glare, and FW `2.80`'s sharper *"Sony Computer Entertainment"* logo.

See **[GUIDE.md](GUIDE.md)** for full instructions (prebuilt pack, GUI/CLI builder, RPCS3, and physical PS3 `CFW` / `HFW`/`HEN`).

> **Never replace `vsh/module/game_ext_plugin.sprx`.** It is intentionally excluded so each console keeps its own firmware's unpatched `.sprx` intact.

## What's Inside
- **`ps3-090-hybrid-4.80-4.93.zip`** (`3.0 MB`, 16 files) — ready-to-install prebuilt pack for RPCS3 and real PS3 (`4.84`, `4.89`, `4.92`, and `4.93` verified byte-identical on stock resources)
- **`4.80-4.93/`** — unzipped prebuilt pack (`dev_blind/`, `gameboots/`, `optional/`, `README.txt`)
- **`ps3-090-gui.py`** / **`PS3-0.90-Pack-Builder.desktop`** — PySide6 GUI builder
- **`ps3-090-pack.py`** — unified CLI builder
- **`0.90-hfw-sources/`**, **`0.90-media/`**, **`2.80-sce-logo/`** — bundled builder inputs

> Note: Running the builder scripts directly requires `zrn-xmb-extract` from [`z3r0n3br4instorm/ztXMB`](https://github.com/z3r0n3br4instorm/ztXMB) (GPL-2.0, not bundled here — pass `--zrn-extract` or place it inside this folder / `tools/`). If you just want to install, use **`ps3-090-hybrid-4.80-4.93.zip`** or **`4.80-4.93/`** directly.

## Credits
- `@Naked_Snake1995` (0.90 / 1.00 / 3.00 coldboot & gameboot collection)
- `@DeViL303` & `@Sandungas` (wave modding / `lines.qrc` documentation & 0.91 port base)
- Author of *0.90 Wave Port Version 1* (4.89 HFW port base)
- `z3r0n3br4instorm/ztXMB` (`zrn-xmb-extract` container parser)
- Sony Computer / Interactive Entertainment (original PS3 firmware assets)
