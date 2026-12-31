4.80-4.93 — Hybrid 0.90 Coldboot/Gameboot -> Retail XMB Wave Pack
================================================================

*** WARNING: TESTED ON RPCS3 ONLY — NOT TESTED ON REAL HARDWARE YET ***
This pack has ONLY been tested in RPCS3 and has NOT been verified on a physical
PS3 console. Writing to /dev_flash (/dev_blind) can cause boot freezes or
soft-bricks requiring Recovery Mode. ALWAYS back up your original 5 files
(coldboot.raf, coldboot_stereo.ac3, coldboot_multi.ac3, custom_render_plugin.rco,
qgl/lines.qrc) to USB/PC BEFORE overwriting anything, keep your exact CFW/HFW
.PUP ready for Recovery Mode, and proceed at your own risk.

COMPATIBILITY STATUS
--------------------
- Verified byte-identical stock base + tested in RPCS3:
    * 4.84 OFW — coldboot + glare (fc[2]=12.0) + XMB transition + default gameboot
    * 4.89 OFW — coldboot + glare (fc[2]=12.0) + XMB transition
    * 4.92 OFW — coldboot (crisp 2.80 SCE logo) + glare (fc[2]=12.0) + XMB transition
    * 4.93 OFW — coldboot + glare (fc[2]=8.0 tested; fc[2]=12.0 identical base)
  (All 5 stock resource files are 100% byte-identical across 4.84, 4.89, 4.92, and
  4.93; game_ext_plugin.sprx also matches between 4.92 and 4.93, and
  custom_render_plugin.sprx matches between 4.84 and 4.89.)
- NOT yet checked directly against stock PUPs:
    * 4.80, 4.81, 4.82, 4.83, 4.85-4.88, 4.90, 4.91
  Always back up /dev_flash/vsh/resource/ first and test in RPCS3 before
  flashing real hardware on any untested firmware.

KEEPING THE UNPATCHED game_ext_plugin.sprx
------------------------------------------
This package intentionally contains NO dev_blind/vsh/module/game_ext_plugin.sprx.
Because stock game_ext_plugin.sprx differs across firmware branches:
  - 4.84 stock:      847cbc7c2a0646a53833d5e69fa3ff509f2160fe0848086398d0198a9dc27929
  - 4.89 stock:      5d7273a1db35404024a97b03d46c775652373fb85108ed95b007c66bd0fb9cb4
  - 4.92/4.93 stock: 0b9227f21ab810b9631acbc673f802209aef6ee1481d9633974752e5f13bdcd2

Leaving it out ensures copying dev_blind/ keeps each console's own unpatched
game_ext_plugin.sprx intact (never copy a single .sprx across versions).

To enable the gameboot logo + gameboot_*.ac3 sound on top of your own firmware:
  - Evilnat CFW: use Evilnat's built-in gameboot toggle (or webMAN MOD).
  - Manual / RPCS3: decrypt your own firmware's stock game_ext_plugin.sprx with
    scetool, patch `2F 89 00 00 7B C3 00 20` -> `2F 89 00 00 38 60 00 02` (mysis
    patch), and re-encrypt with `--template=game_ext_plugin.sprx`.
  - (On 4.80-4.84 CFW only, the legacy patched sprx matches that branch.)

CONTENTS
--------
dev_blind/vsh/resource/
  coldboot.raf                34,809 B  Crisp 2.80 SCE logo in 0.90 coldboot.raf
                                        (original 0.90 saved in optional/coldboot-090-orig.raf)
  coldboot_stereo.ac3        647,680 B  0.90 coldboot audio
  coldboot_multi.ac3         647,680 B  0.90 coldboot audio
  gameboot_stereo.ac3        353,280 B  0.90 gameboot audio
  gameboot_multi.ac3         353,280 B  0.90 gameboot audio
  custom_render_plugin.rco    11,804 B  4.84-4.93 RCO (0.90 coldboot + default gameboot)
  qgl/lines.qrc              186,204 B  Hybrid lines.qrc:
                                        - Retail 4.84-4.93 base, month_bg DDS,
                                          PARTICLES.mnu (sparkles on),
                                          day/night/yoake/higure, spline.elf
                                        - 0.90 coldboot1/2 + gameboot1..5 overrides
                                          (gameboot4/LINE1.mnu 401.817] typo fixed,
                                          gameboot5/HDR.mnu glare tweak applied)
                                        - 0.90 GlareSourcePre.fpo + GlareSource.fpo
                                          (offset 0x300 patched 63.75 -> 12.0)

gameboots/  (all keep stock `blur` page, `anim_coldboot`, `anim_otherboot`,
             images, and 0.90 `anim_coldboot2`)
  default/custom_render_plugin.rco      11,804 B  Stock anim_gameboot (dev_blind default) —
                                                  snappy 0.5-1.36 s fade-in/scale, quick
                                                  zoom-out at 1.6 s, finishes at 2.8 s
  0.90-og/custom_render_plugin.rco      11,756 B  0.90 OG — logo snaps in at 0.0 s (0.15 s),
                                                  holds 3.3 s, BG2->BG3 at 2.0 s, quick
                                                  zoom-out at 3.3 s, finishes at 3.45 s
  0.90-normal/custom_render_plugin.rco  11,844 B  0.90 Normal — reversed BG3->BG2 at 0.1 s,
                                                  snaps in at 0.0 s, holds 4.1 s, fades out
                                                  in 0.15 s with 3.0 s slow zoom, ends 4.6 s

optional/  (alternate lines.qrc builds for testing)
  lines-hybrid-090-glare-fc12-no-sparkles.qrc  186,202 B  Same as default, sparkles off (global alpha:0)
  lines-hybrid-090-glare-fc8.qrc               186,203 B  0.90 GlareSource.fpo patched (8.0, softer)
  lines-hybrid-retail-glare.qrc                186,272 B  Retail GlareSource* (no boot glare)
  lines-hybrid-090-glare-raw.qrc               186,211 B  0.90 GlareSource.fpo unpatched (63.75)
  coldboot-090-orig.raf                         43,741 B  Original softer 0.90/1.00 coldboot.raf

INSTALLATION (ALWAYS BACK UP FIRST)
-----------------------------------
1. Prep: put this folder on a FAT32 USB drive (or connect over FTP via
   FileZilla + multiMAN / webMAN MOD).
2. Mount /dev_flash as writable (/dev_blind):
   - CFW (Evilnat / Rebug): enable "Write Access to /dev_flash" in multiMAN
     Settings, or mount /dev_blind via webMAN MOD / CFW Tools.
   - HFW / HEN: enable HEN first, then mount /dev_blind via multiMAN / webMAN MOD.
   - RPCS3: use ~/.config/rpcs3/dev_flash/vsh/resource/ directly.
3. Back up your 5 original /dev_blind/vsh/resource/ files to USB/PC:
     coldboot.raf, coldboot_stereo.ac3, coldboot_multi.ac3,
     custom_render_plugin.rco, qgl/lines.qrc
4. Copy dev_blind/vsh/resource/ into /dev_blind/vsh/resource/ and overwrite.
   Your existing /dev_blind/vsh/module/game_ext_plugin.sprx stays untouched.
5. Optional swaps:
   - Gameboot timing: replace custom_render_plugin.rco with the one from
     gameboots/default/, gameboots/0.90-og/, or gameboots/0.90-normal/.
   - No sparkles: copy optional/lines-hybrid-090-glare-fc12-no-sparkles.qrc
     to qgl/lines.qrc.
   - Classic gameboot logo + audio on Evilnat CFW: enable it via CFW settings
     or webMAN MOD (never copy an older game_ext_plugin.sprx onto 4.85+).
6. Restart the console (or re-run Boot VSH/XMB in RPCS3).

Recovery: if anything ever freezes on boot, restore your 5 backed-up files via
multiMAN/FTP, or enter Recovery Mode and reinstall your same CFW/HFW .PUP
(games and saves remain intact).

CREDITS
-------
- @Naked_Snake1995 (0.90 / 1.00 / 3.00 coldboot & gameboot collection)
- @DeViL303, @Sandungas & @LuanTeles (wave modding / lines.qrc documentation & 0.91 port base)
- Author of "0.90 Wave Port Version 1" (4.89 HFW port base)

SHA-256 CHECKSUMS
-----------------
9f8b188257bd98cfa146f6c5a3b30c6ef8f44c04dc63c4a5c971f1cb8ed7b965  dev_blind/vsh/resource/coldboot.raf
e717af4355d407cc2e276d817d7351fcf3926c1f3f17039e4bcb8045c5871ba1  dev_blind/vsh/resource/coldboot_stereo.ac3
e717af4355d407cc2e276d817d7351fcf3926c1f3f17039e4bcb8045c5871ba1  dev_blind/vsh/resource/coldboot_multi.ac3
aedef0cb1c0ad17e415d9c00a4d15d9ef72eaaf1967e032112bdda73bc0e2107  dev_blind/vsh/resource/gameboot_stereo.ac3
aedef0cb1c0ad17e415d9c00a4d15d9ef72eaaf1967e032112bdda73bc0e2107  dev_blind/vsh/resource/gameboot_multi.ac3
f306e778b6fe0d7f82cd654030a49e14e366d673508b053e287226b78864a080  dev_blind/vsh/resource/custom_render_plugin.rco
c4b074a3426eb11a20d12d1f9fe07e29b2ee7bb0a2c6f7a2d91839a481828f20  dev_blind/vsh/resource/qgl/lines.qrc
f306e778b6fe0d7f82cd654030a49e14e366d673508b053e287226b78864a080  gameboots/default/custom_render_plugin.rco
58c1d28021595a324155cd2e848f9877a7d7cdc664833b866246ef9f9525ed2c  gameboots/0.90-og/custom_render_plugin.rco
5339e31af215d4adb35f33f0d95b6d5561afcfde8f41b81f44a0d4f2a35102f3  gameboots/0.90-normal/custom_render_plugin.rco
5b92d839bb75cf80a90075420bc90a1186b69bff322c3e89028d3a1d24e1d92f  optional/lines-hybrid-090-glare-fc12-no-sparkles.qrc
956ca6dd4f2f35b38470c996eb7060d786bb972558b63754330483d478385157  optional/lines-hybrid-090-glare-fc8.qrc
68f4563f0d590a0a795b81fa228863e3980ee0f6fd230cda49283dc24f3abd69  optional/lines-hybrid-retail-glare.qrc
80a8545f8aed5bae1b128bb152421c25c313ffd67033afc54b7c8404c5c8ac5b  optional/lines-hybrid-090-glare-raw.qrc
96eb553840029289e9b3caf08402df034d87fad2cfe1b7d859d6eddfdfb7912b  optional/coldboot-090-orig.raf
