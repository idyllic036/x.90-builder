# 0.90 Coldboot / Gameboot → Retail XMB Wave — Guide

This guide covers using the prebuilt pack, building custom builds with the GUI/CLI, installing in **RPCS3** or on a **physical PS3** (`CFW` / `HFW`/`HEN`), and sharing.

> [!CAUTION]
> **Untested on real hardware — RPCS3 only.** This pack and builder have **only been tested in RPCS3** so far and have **not** been verified on a physical PS3 console. Modifying `/dev_flash` (`/dev_blind`) can cause boot freezes or soft-bricks requiring Recovery Mode. **Back up your original 5 files** (`coldboot.raf`, `coldboot_stereo.ac3`, `coldboot_multi.ac3`, `custom_render_plugin.rco`, `qgl/lines.qrc`) to USB/PC **before** overwriting anything, keep your exact CFW/HFW `.PUP` ready for Recovery Mode, and proceed at your own risk.

> **Never touch `vsh/module/game_ext_plugin.sprx`.** Both the prebuilt pack and the builder leave it out on purpose so every console keeps its own firmware's unpatched `.sprx` intact.

---

## 1. Just Want to Install? (Prebuilt Pack)

If you already have **`ps3-090-hybrid-4.80-4.93.zip`** (or the **`4.80-4.93/`** folder), skip straight to **Section 3 (RPCS3)** or **Section 4 (Physical PS3)**. You do **not** need Python, `zrn-xmb-extract`, stock `.rco`/`.qrc` files, or any source archives.

### Default settings baked into the prebuilt pack
- **Coldboot elements**
  - **Animation:** `0.90` timeline (`anim_coldboot2`, transplanted onto stock `4.84–4.93` `custom_render_plugin.rco`)
  - **Logo:** crisp FW `2.80` *"Sony Computer Entertainment"* logo (`coldboot.raf`)
  - **Audio:** `0.90` startup chime (`coldboot_stereo.ac3`, `coldboot_multi.ac3`)
- **Default coldboot types** *(in `4.80-4.93/optional/`)*
  - Coldboot with glare at 8 and sparkles (`lines-hybrid-090-glare-fc8.qrc`)
  - Coldboot with glare at 12, no sparkles (`lines-hybrid-090-glare-fc12-no-sparkles.qrc`)
  - Coldboot with no glare (Retail) (`lines-hybrid-retail-glare.qrc`)
  - Coldboot with very strong glare (`lines-hybrid-090-glare-raw.qrc`)
- **Gameboots** *(in `4.80-4.93/gameboots/`)*
  - Default gameboot (`default/custom_render_plugin.rco`) - stock 4.84-4.93 timing (2.8 s), smooth fade-in and quick zoom-out (best looking).
  - 0.90 OG gameboot (`0.90-og/custom_render_plugin.rco`) - logo appears instantly and holds longer (3.45 s) with a quick zoom-out, closest to the 0.90 coldboot.
  - 0.90 Normal gameboot (`0.90-normal/custom_render_plugin.rco`) - reversed wave, longest hold (4.6 s), and a slow zoom-out.

---

## 2. Building Your Own Pack (GUI)

### What's already bundled (no extra fields or setup needed)
The GUI hides these because they are auto-loaded from beside the scripts:
- **`0.90-hfw-sources/`** — `0.90_Port_Music1_lines.qrc`, `custom_render_plugin_090_og.rco`, `custom_render_plugin_090_normal.rco`
- **`0.90-media/`** — `coldboot.raf`, `coldboot_stereo.ac3`, `coldboot_multi.ac3`, `gameboot_stereo.ac3`, `gameboot_multi.ac3`
- **`2.80-sce-logo/`** — `fw280_tex_scelogo_1024x64.png`

### What you supply (and where to get them)
Drop these inside this package folder (or `stock/` / `inputs/` — defaults check here first, then fall back to `~/Documents/`):
- **`lines.qrc`** *(unless using a `.PUP`)* — target firmware's stock `qgl/lines.qrc`:
  - **RPCS3:** install the target `.PUP` (**File → Install Firmware**), then copy from `~/.config/rpcs3/dev_flash/vsh/resource/qgl/lines.qrc` *(Windows: `<RPCS3 folder>/dev_flash/vsh/resource/qgl/lines.qrc`)*.
  - **Physical PS3 (`CFW` / `HFW`/`HEN`):** copy `/dev_flash/vsh/resource/qgl/lines.qrc` to a FAT32 USB drive (`dev_usb000/`) with multiMAN, or pull it over FTP (no `/dev_blind` write access needed just to read it).
- **`custom_render_plugin.rco`** *(required for proper `0.90` startup timing & gameboots — hover the **`ⓘ`** icon beside **`Stock .rco:`**)* — grab `vsh/resource/custom_render_plugin.rco` the same way as above. Used as the base so stock `blur`, `anim_coldboot`, `anim_otherboot`, headers, and images stay intact while transplanting `0.90`'s 17-step `anim_coldboot2` and chosen `anim_gameboot`.
  - **On verified `4.84`, `4.89`, `4.92`, or `4.93`:** you can check **`Use prebuilt`** next to **`Stock .rco:`** instead — the builder copies the matching prebuilt `.rco` from `4.80-4.93/gameboots/` for whichever **Gameboot variant** you select.
  - **On untested/future firmwares (`4.80–4.83`, `4.85–4.88`, `4.90–4.91`, `4.94+`):** supply that firmware's own stock `.rco` for safety.
- **`PS3UPDAT.PUP` + keys** *(alternative to `lines.qrc`)* — get the `.PUP` from Sony's official update page (latest `4.93`), a PS3 firmware archive (e.g., Darthsternie's Firmware Archive for older OFWs), or PSX-Place (Evilnat CFW / PS3Xploit HFW), and pair it with RPCS3's `rpcs3/Crypto/key_vault.h` or a JSON file `{"erk": "<64 hex>", "riv": "<32 hex>"}`. This only extracts `lines.qrc`, not `custom_render_plugin.rco`.

*(Container parser **`tools/zrn-xmb-extract`** is already bundled unmodified from `z3r0n3br4instorm/ztXMB` under GPL-2.0 — see `LICENSE`.)*

### Steps
1. Launch **`PS3-0.90-Pack-Builder.desktop`** (or run `python3 ps3-090-gui.py` inside this folder).
2. Confirm **`Retail lines.qrc`** (or **`PS3UPDAT.PUP`** + keys) and **`Stock .rco`** *(or check **`Use prebuilt`** next to it on `4.84` / `4.89` / `4.92` / `4.93`)*.
3. Choose your options:
   - **Gameboot variant:** `Default` *(best looking)*, `0.90 OG`, or `0.90 Normal`
   - **Glare mode:** `0.90 glare — fc[2] = 12.0` *(recommended)*
   - **Disable XMB sparkles:** unchecked keeps retail sparkles ON; checked sets `global alpha: 0` in all `PARTICLES.mnu`
   - **Keep original softer 0.90 coldboot.raf logo:** unchecked embeds the sharper FW `2.80` *"Sony Computer Entertainment"* logo
4. *(Optional)* Under **`Output & RPCS3 Install`**:
   - Check **`Install active build directly into RPCS3 dev_flash/vsh/resource/ (backs up first)`** to install automatically after building.
   - Check **`Also create a ready-to-share .zip archive (excludes backups)`** to export a zip.
5. Click **`Build Pack`**. Output is written to `ps3-090-pack-out/<Version label>/` (with **`dev_blind/vsh/resource/`** and **`variants/`**).

---

## 3. RPCS3 Way

### Automatic (from the GUI)
1. Close RPCS3 first (the GUI warns you if it detects a running instance).
2. In the builder, check **`Install active build directly into RPCS3 dev_flash/vsh/resource/ (backs up first)`** in the bottom **`Output & RPCS3 Install`** box and click **`Build Pack`**.
   - Before overwriting, the GUI backs up your 5 original files to `<Output folder>/<Version label>/rpcs3-backup-YYYYMMDD-HHMMSS/` *(default: `ps3-090-pack-out/4.80-4.93/rpcs3-backup-YYYYMMDD-HHMMSS/` — automatically excluded from `.zip` exports)*.
3. Open RPCS3 and run **File → Boot VSH/XMB** to test.
4. To roll back anytime, click **`Restore RPCS3 Backup...`** and select that `rpcs3-backup-YYYYMMDD-HHMMSS/` folder.

### Manual
1. Back up these 5 files from `~/.config/rpcs3/dev_flash/vsh/resource/` *(Windows: `<RPCS3 folder>/dev_flash/vsh/resource/`)*:
   - `coldboot.raf`, `coldboot_stereo.ac3`, `coldboot_multi.ac3`, `custom_render_plugin.rco`, `qgl/lines.qrc`
2. Copy everything from `dev_blind/vsh/resource/` into RPCS3's `dev_flash/vsh/resource/` and overwrite.
   - Optional swaps from `variants/` (or `optional/`): copy your chosen `.qrc` and **rename it to `lines.qrc`** when replacing `qgl/lines.qrc`, copy `coldboot-090-orig.raf` and **rename it to `coldboot.raf`**, or copy another `custom_render_plugin.rco` from `variants/rco/<variant>/` (or `gameboots/<variant>/`, already named `custom_render_plugin.rco`).
3. Launch **File → Boot VSH/XMB**.

### RPCS3 Tips
- Keep RPCS3 on **OFW `.PUP`s**, not CFW.
- **Triggering gameboots without a game:** install a small homebrew `.pkg` (e.g. `multiMAN MOD`). If it doesn't show under **Game**, close RPCS3, move `~/.config/rpcs3/dev_hdd0/mms/db/metadata_db_hdd*` to a backup folder, then reboot VSH/XMB so the database rebuilds.
- **Gameboot logo/sound on `4.84+`:** stock `game_ext_plugin.sprx` hides the logo/sound. Only `4.80–4.84` matches the legacy patched `.sprx`; `4.85+` needs its own `mysis`-patched `.sprx` (`2F 89 00 00 7B C3 00 20` → `2F 89 00 00 38 60 00 02`).
- **If RPCS3 refuses to start after a crash:** check for leftover `AppRun.wrapped` processes and stale `/tmp/.mount_*` FUSE mounts.

---

## 4. Physical PS3 Way (`CFW` or `HFW`/`HEN`)

> [!CAUTION]
> **This has only been tested in RPCS3 — NOT on a physical PS3 yet.** Do not skip step 3 (backing up your 5 original files). Have your exact CFW/HFW `.PUP` on hand for Recovery Mode before writing to `/dev_blind`, and proceed at your own risk.

1. Copy **`dev_blind/`** (plus `variants/` — or `gameboots/` and `optional/` from the prebuilt pack — if you want spares) onto a **FAT32 (MBR)** USB drive, or transfer over FTP (FileZilla + multiMAN / webMAN MOD).
2. Mount `/dev_flash` as writable (`/dev_blind`):
   - **CFW (Evilnat / Rebug):** enable **Write Access to `/dev_flash`** in multiMAN Settings (or mount `/dev_blind` via webMAN MOD / CFW Tools).
   - **HFW / HEN:** enable **HEN** first, then mount `/dev_blind` via multiMAN or webMAN MOD.
3. **Back up these 5 original files** from `/dev_blind/vsh/resource/` to your USB drive or PC:
   - `coldboot.raf`
   - `coldboot_stereo.ac3`
   - `coldboot_multi.ac3`
   - `custom_render_plugin.rco`
   - `qgl/lines.qrc`
4. Copy the contents of **`dev_blind/vsh/resource/`** into **`/dev_blind/vsh/resource/`** on the PS3 and overwrite.
   - Leave `/dev_blind/vsh/module/game_ext_plugin.sprx` untouched.
   - Optional swaps: when using an alternate `.qrc` from `optional/` (or `variants/`), **rename it to `lines.qrc`** when replacing `/dev_blind/vsh/resource/qgl/lines.qrc`. Likewise, rename `coldboot-090-orig.raf` to **`coldboot.raf`** if you swap it in. *(Files inside `gameboots/<variant>/` are already named `custom_render_plugin.rco`.)*
5. *(Optional)* To enable the `"PS3"` gameboot logo + audio on `4.85+` **Evilnat CFW**, toggle it on in Evilnat's CFW settings / webMAN MOD — no `.sprx` swap needed.
6. Restart the PS3.

**Recovery:** if anything freezes on boot, restore your 5 backed-up files via multiMAN/FTP, or enter **Recovery Mode** and reinstall the same CFW/HFW `.PUP` (games and saves stay intact).

---

## 5. Firmware Compatibility

All **5 stock resource files** (`coldboot.raf`, `coldboot_stereo.ac3`, `coldboot_multi.ac3`, `custom_render_plugin.rco`, `qgl/lines.qrc`) are **100% byte-identical** across every tested firmware:

| Firmware | Stock Resource Base | `game_ext_plugin.sprx` SHA-256 | RPCS3 Test Status |
|---|---|---|---|
| **4.84 OFW** | Identical | `847cbc7c2a0646a5...` | Coldboot + `fc12` glare + XMB + `default` gameboot |
| **4.89 OFW** | Identical | `5d7273a1db354040...` | Coldboot + `fc12` glare + XMB + no-sparkles toggle |
| **4.92 OFW** | Identical | `0b9227f21ab810b9...` | Coldboot (crisp `2.80` logo) + `fc12` glare + XMB |
| **4.93 OFW** | Identical | `0b9227f21ab810b9...` | Coldboot + glare (`fc8` tested; identical base to `4.92`) |
| `4.80–4.83`, `4.85–4.88`, `4.90`, `4.91` | *Not yet checked* | *Differs by branch* | Back up first & test in RPCS3 before flashing |

---

## 6. Options & Gameboot Variants Reference

| Option | CLI Flag | What it does |
|---|---|---|
| **Extracted retail `lines.qrc`** | `--base-qrc` | Target firmware's stock `qgl/lines.qrc` |
| **`PS3UPDAT.PUP` + keys** | `--base-pup`, `--keys` | Extracts `lines.qrc` directly from a `.PUP` (needs `key_vault.h` or JSON keys) |
| **Stock `.rco` / `Use prebuilt`** | `--stock-rco` | Patches only `anim_coldboot2` / `anim_gameboot` inside stock `custom_render_plugin.rco` (GUI **`Use prebuilt`** copies from `4.80-4.93/gameboots/` for your selected gameboot variant) |
| **Glare `fc[2]=12.0` / `8.0` / `63.75`** | `--glare-variants` | Swaps in `0.90` `GlareSourcePre.fpo` + `GlareSource.fpo` (`12.0` recommended, `8.0` softer, `63.75` raw strong) |
| **Retail glare** | *(default without flag)* | Keeps stock `4.xx` glare shaders (no `0.90` crimson boot bloom) |
| **Disable XMB sparkles** | `--no-sparkles` | Sets `global alpha:float:0` in all 13 `PARTICLES.mnu` entries |
| **Keep `0.90` logo** | `--keep-090-logo` | Keeps the softer original `0.90` `coldboot.raf` instead of FW `2.80`'s crisp SCE logo |
| **`gameboot5/HDR.mnu` tweak** | `--gb5-hdr-tweak` | Applies `GLARE LEVEL 2.8`, `GLARE THRESH 0.12`, `GAUSSIAN RAD R 2.4` to the base hybrid `lines.qrc` |

### Gameboot Variants

| Variant | Wave Order | Timing & Feel | Total |
|---|---|---|---|
| **Default** *(stock `4.84–4.93`, best looking)* | `BG2` (`0.0 s`) → `BG3` (`0.5 s`) | Smooth fade-in (`0.5–1.36 s`), snappy fade/zoom-out at `1.6 s` over `0.174 s`. Balanced pace. | `2.8 s` |
| **`0.90 OG`** | `BG2` (`0.0 s`) → `BG3` (`2.0 s`) | Snaps in at `0.0 s` (`0.15 s`), holds `3.3 s`, quick `0.15 s` zoom-out. Closest to `0.90` coldboot. | `3.45 s` |
| **`0.90 Normal`** | `BG3` (`0.0 s`) → `BG2` (`0.1 s`) *(reversed)* | Snaps in at `0.0 s` (`0.15 s`), holds `4.1 s`, fades out over `0.15 s` with a slow `3.0 s` zoom. | `4.6 s` |

*Note: the startup SCE logo shown on boot comes from **`coldboot.raf`**, not `custom_render_plugin.rco` (`anim_coldboot2` keeps the built-in `scelogo` at `0.0` opacity).*

**CLI example:**
```bash
python3 ps3-090-pack.py \
  --base-qrc path/to/stock/lines.qrc \
  --stock-rco path/to/stock/custom_render_plugin.rco \
  --glare-variants --no-sparkles
```

---

## 7. Folder Layout & Sharing

- `ps3-090-gui.py` / `PS3-0.90-Pack-Builder.desktop` — GUI builder & launcher
- `ps3-090-pack.py` — single CLI builder (`lines.qrc`, `coldboot.raf`, `custom_render_plugin.rco`)
- `0.90-hfw-sources/`, `0.90-media/`, `2.80-sce-logo/`, `tools/zrn-xmb-extract` — bundled builder inputs & GPL-2.0 parser (`LICENSE`)
- `4.80-4.93/` — ready-to-copy universal package (verified on `4.84`, `4.89`, `4.92`, `4.93`)
- `ps3-090-hybrid-4.80-4.93.zip` — zipped prebuilt `4.80-4.93/` pack (ready to install, no Python or `game_ext_plugin.sprx`)
- `x.90-builder-v1.0.1.zip` *(on GitHub Releases)* — full runnable builder bundle (GUI, CLI, `tools/zrn-xmb-extract`, `0.90-hfw-sources/`, `0.90-media/`, `2.80-sce-logo/`, full `4.80-4.93/`, `GUIDE.md`, `LICENSE`)
- `ps3-090-pack-out/` — created when you run a build (holds build outputs and timestamped `rpcs3-backup-*` folders)

### Sharing
- **Prebuilt pack (PSX-Place / MediaFire / Mega / Discord):** upload **`ps3-090-hybrid-4.80-4.93.zip`** with credits to `@Naked_Snake1995`, `@DeViL303`, `@Sandungas`, `@LuanTeles`, and the author of *0.90 Wave Port Version 1*.
- **Zero-Sony-assets GitHub repo:** share only the builder scripts and docs — omit `0.90-hfw-sources/`, `0.90-media/`, `2.80-sce-logo/`, `4.80-4.93/`, and the `.zip` (and note `zrn-xmb-extract` is GPL-2.0 from `z3r0n3br4instorm/ztXMB`).
