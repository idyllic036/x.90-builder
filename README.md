# x.90-builder

Hybrid **Firmware `0.90` coldboot / gameboot → retail `4.80–4.93` XMB wave** builder and prebuilt pack, keeping monthly colors, optional sparkles, crimson `0.90` boot glare, and FW `2.80`'s sharper *"Sony Computer Entertainment"* logo.

See **[GUIDE.md](GUIDE.md)** for full instructions (prebuilt pack, GUI/CLI builder, RPCS3, and physical PS3 `CFW` / `HFW`/`HEN`).

> [!CAUTION]
> **Untested on real hardware — RPCS3 only.** This pack and builder have **only been tested in RPCS3** so far and have **not** been verified on a physical PS3 console. Modifying `/dev_flash` (`/dev_blind`) can cause boot freezes or soft-bricks requiring Recovery Mode. **Back up your original 5 files** (`coldboot.raf`, `coldboot_stereo.ac3`, `coldboot_multi.ac3`, `custom_render_plugin.rco`, `qgl/lines.qrc`) to USB/PC **before** overwriting anything, keep your exact CFW/HFW `.PUP` ready for Recovery Mode, and proceed at your own risk.

> **Never replace `vsh/module/game_ext_plugin.sprx`.** It is intentionally excluded so each console keeps its own firmware's unpatched `.sprx` intact.

## Downloads (Releases)
- **`ps3-090-hybrid-4.80-4.93.zip`** — ready-to-install prebuilt pack for RPCS3 and physical PS3 *(no Python needed; `4.84`, `4.89`, `4.92`, and `4.93` verified on stock resources)*
- **`x.90-builder-v1.0.1.zip`** — full runnable GUI/CLI builder with all bundled inputs and `tools/zrn-xmb-extract`

## What's Inside
- **`ps3-090-hybrid-4.80-4.93.zip`** — ready-to-install prebuilt pack (`3.0 MB`, includes `GUIDE.md`)
- **`4.80-4.93/`** — unzipped prebuilt pack (`dev_blind/`, `gameboots/`, `optional/`, `README.txt`)
- **`ps3-090-gui.py`** / **`PS3-0.90-Pack-Builder.desktop`** — PySide6 GUI builder
- **`ps3-090-pack.py`** — unified CLI builder
- **`0.90-hfw-sources/`**, **`0.90-media/`**, **`2.80-sce-logo/`**, **`tools/zrn-xmb-extract`** — bundled builder inputs & container parser

## Requirements (Builder Only)
Not needed if you just install the prebuilt zip. To run the GUI/CLI builder:
```bash
pip install pillow numpy PySide6   # add cryptography only for PS3UPDAT.PUP mode
```
## Visuals
Coldboot (replaced with PS3 logo)


https://github.com/user-attachments/assets/2fa0f4e1-03d5-4642-b639-fa1740db8cec


Default Gameboot (Retail) (best looking)


https://github.com/user-attachments/assets/a4cd96f9-dec7-4166-b5bc-aa0773ec5232


OG Gameboot


https://github.com/user-attachments/assets/0b2e1fb0-6d5c-4e43-b2e4-4843d5fb3eaa


OG Gameboot (Normal)


https://github.com/user-attachments/assets/a2e4e19f-371a-4bda-a238-335551131af4


## License & Credits
The builder scripts (`ps3-090-pack.py`, `ps3-090-gui.py`) and bundled `tools/zrn-xmb-extract` are distributed under **GPL-2.0** (see [LICENSE](LICENSE)). `tools/zrn-xmb-extract` is bundled unmodified from [`z3r0n3br4instorm/ztXMB`](https://github.com/z3r0n3br4instorm/ztXMB).

- `@Naked_Snake1995` (0.90 / 1.00 / 3.00 coldboot & gameboot collection)
- `@DeViL303`, `@Sandungas` & `@LuanTeles` (wave modding / `lines.qrc` documentation & 0.91 port base)
- Author of *0.90 Wave Port Version 1* (4.89 HFW port base)
- `z3r0n3br4instorm/ztXMB` (`zrn-xmb-extract` container parser, GPL-2.0)
