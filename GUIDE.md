# 0.90 Coldboot / Gameboot → Retail XMB Wave — Guide

> [!CAUTION]
> **Tested on RPCS3 only — not tested on a physical PS3 yet.** Modifying `/dev_flash` (`/dev_blind`) can cause a freeze or soft-brick requiring Recovery Mode. **Always back up your 5 original files first**, keep your exact CFW/HFW `.PUP` ready, and proceed at your own risk.

> **Never replace `vsh/module/game_ext_plugin.sprx`.** It is left out on purpose so your console keeps its own firmware file intact.

---

## Which download do I need?
- **`ps3-090-hybrid-4.80-4.93.zip`** — ready to install (no Python needed).
- **`x.90-builder-v1.0.1.zip`** — GUI/CLI builder if you want to customize or build for another firmware.

---

## Option A: Use the Prebuilt Pack
Everything inside `4.80-4.93/dev_blind/vsh/resource/` is ready to copy:
- **Coldboot:** `0.90` timeline, crisp FW `2.80` *Sony Computer Entertainment* logo, `0.90` chime
- **Wave / glare:** `0.90` crimson glare (`12`) + retail sparkles **ON**
- **Gameboot:** `Default` (stock `4.84–4.93`, `2.8 s`, best looking) + `0.90` sound

**Want a different version before installing?**
- **Wave / glare (`4.80-4.93/optional/`):** copy your pick over `qgl/lines.qrc` and **rename it to `lines.qrc`**
  - `lines-hybrid-090-glare-fc8.qrc` — glare at 8, sparkles on
  - `lines-hybrid-090-glare-fc12-no-sparkles.qrc` — glare at 12, no sparkles
  - `lines-hybrid-retail-glare.qrc` — no glare (retail)
  - `lines-hybrid-090-glare-raw.qrc` — very strong glare
- **Softer original `0.90` logo:** copy `optional/coldboot-090-orig.raf` and **rename it to `coldboot.raf`**
- **Gameboot (`4.80-4.93/gameboots/`):** copy `default`, `0.90-og`, or `0.90-normal` `custom_render_plugin.rco` *(already named correctly)*

---

## Option B: Build Your Own (GUI)
Install dependencies once:
```bash
pip install pillow numpy PySide6   # add cryptography only for PS3UPDAT.PUP mode
```

1. Grab your target firmware's stock **`lines.qrc`** (and **`custom_render_plugin.rco`** if not using **Use prebuilt**):
   - **RPCS3:** install the `.PUP`, then copy from `dev_flash/vsh/resource/qgl/lines.qrc` and `dev_flash/vsh/resource/custom_render_plugin.rco`.
   - **Physical PS3:** copy those two files from `/dev_flash/vsh/resource/` via multiMAN (USB) or FTP.
   - **Alternative:** switch **Base source** to `PS3UPDAT.PUP` + a keys file (`key_vault.h` or JSON) to extract `lines.qrc` directly.
2. Open the builder (`python3 ps3-090-gui.py` or `PS3-0.90-Pack-Builder.desktop`).
3. Select `lines.qrc` (or `.PUP` + keys) and **`Stock .rco:`** — or check **`Use prebuilt`** on verified `4.84`, `4.89`, `4.92`, or `4.93`.
4. Pick your **Gameboot variant**, **Glare mode**, and checkboxes.
5. *(Optional)* Check **Install active build directly into RPCS3** (close RPCS3 first) and/or **Create a `.zip` archive**.
6. Click **Build Pack**. Output goes to `ps3-090-pack-out/<label>/`.

*(All source archives and `tools/zrn-xmb-extract` are already bundled inside the builder folder.)*

---

## Installing in RPCS3
- **Automatic:** check the RPCS3 install box in the GUI. It backs up your 5 original files to `ps3-090-pack-out/<label>/rpcs3-backup-YYYYMMDD-HHMMSS/`. Click **Restore RPCS3 Backup...** anytime to undo.
- **Manual:** back up the 5 files below from `~/.config/rpcs3/dev_flash/vsh/resource/` *(Windows: `<RPCS3>/dev_flash/vsh/resource/`)*, then copy `dev_blind/vsh/resource/` over them and launch **File → Boot VSH/XMB**.

*(Tip: keep RPCS3 on OFW `.PUP`s. To test gameboots without a game, install a small `.pkg` like `multiMAN MOD`. If it doesn't appear, move `dev_hdd0/mms/db/metadata_db_hdd*` aside and reboot VSH.)*

---

## Installing on a Physical PS3 (`CFW` / `HFW`+`HEN`)
> [!CAUTION]
> **RPCS3-only tested so far.** Do not skip step 3.

1. Put `dev_blind/` (and any spare files) on a **FAT32 (MBR)** USB drive, or connect via FTP (multiMAN / webMAN MOD).
2. Mount `/dev_flash` as writable (`/dev_blind`):
   - **CFW:** enable write access to `/dev_flash` in multiMAN, or mount `/dev_blind` in webMAN MOD / CFW Tools.
   - **HFW / HEN:** enable **HEN** first, then mount `/dev_blind`.
3. **Back up these 5 original files** from `/dev_blind/vsh/resource/` to USB or PC:
   - `coldboot.raf`, `coldboot_stereo.ac3`, `coldboot_multi.ac3`, `custom_render_plugin.rco`, `qgl/lines.qrc`
4. Copy the contents of `dev_blind/vsh/resource/` into `/dev_blind/vsh/resource/` and overwrite. *(If swapping an alternate `.qrc` or `coldboot-090-orig.raf`, remember to rename it to `lines.qrc` or `coldboot.raf`.)*
5. *(Optional, `4.85+` Evilnat CFW)* Enable classic gameboot logo + sound in CFW settings / webMAN MOD instead of touching `game_ext_plugin.sprx`.
6. Restart your PS3.

**If it freezes on boot:** restore your 5 backed-up files via multiMAN/FTP, or enter **Recovery Mode** → **System Update** and reinstall the exact same CFW/HFW `.PUP` *(keeps games and saves)*.

---

## Tested Firmware Versions
| Firmware | Status |
|---|---|
| `4.84`, `4.89`, `4.92`, `4.93` OFW | Stock resource files byte-identical; tested in RPCS3 |
| `4.80–4.83`, `4.85–4.88`, `4.90`, `4.91` | Not checked yet — supply stock `.rco` & test carefully |

---

## Credits
- `@Naked_Snake1995` — 0.90 / 1.00 / 3.00 coldboot & gameboot collection
- `@DeViL303`, `@Sandungas` & `@LuanTeles` — wave modding / `lines.qrc` docs & 0.91 port base
- Author of *0.90 Wave Port Version 1* — 4.89 HFW port base
- `z3r0n3br4instorm/ztXMB` — `zrn-xmb-extract` (GPL-2.0)
