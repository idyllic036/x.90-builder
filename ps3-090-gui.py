#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""PySide6 GUI frontend for ps3-090-pack.py.

Select firmware inputs, gameboot variant, glare level, sparkles toggle,
coldboot logo, and optional RPCS3 install (with automatic backup) or .zip.
Does not touch game_ext_plugin.sprx.
"""
from __future__ import annotations

import datetime
import hashlib
import importlib.machinery
import importlib.util
import pathlib
import shutil
import subprocess
import sys
import zipfile

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

ROOT = pathlib.Path(__file__).resolve().parent
DOCS = pathlib.Path.home() / "Documents"
PACK_SCRIPT = ROOT / "ps3-090-pack.py"


def _find_default(*candidates: pathlib.Path, fallback: pathlib.Path | None = None) -> pathlib.Path:
    for p in candidates:
        if p.exists():
            return p
    return fallback if fallback is not None else candidates[0]


DEFAULT_BASE_QRC = _find_default(
    ROOT / "lines.qrc",
    ROOT / "stock/lines.qrc",
    ROOT / "inputs/lines.qrc",
    DOCS / "lines.qrc",
    fallback=ROOT / "lines.qrc",
)
DEFAULT_BASE_PUP = _find_default(
    ROOT / "PS3UPDAT.PUP",
    ROOT / "stock/PS3UPDAT.PUP",
    ROOT / "inputs/PS3UPDAT.PUP",
    DOCS / "PS3UPDAT.PUP",
    fallback=ROOT / "PS3UPDAT.PUP",
)
DEFAULT_STOCK_RCO = _find_default(
    ROOT / "custom_render_plugin.rco",
    ROOT / "stock/custom_render_plugin.rco",
    ROOT / "inputs/custom_render_plugin.rco",
    DOCS / "custom_render_plugin.rco",
    fallback=ROOT / "custom_render_plugin.rco",
)
DEFAULT_HFW_7Z = _find_default(
    ROOT / "0.90-hfw-sources",
    ROOT / "0.90 Port to 4.89 HFW.7z",
    DOCS / "0.90 Port to 4.89 HFW.7z",
    fallback=ROOT / "0.90-hfw-sources",
)
DEFAULT_FW090_ZIP = _find_default(
    ROOT / "0.90-media",
    ROOT / "Firmware 0.90.zip",
    ROOT / "inputs/Firmware 0.90.zip",
    DOCS / "Firmware 0.90.zip",
    fallback=ROOT / "0.90-media",
)
DEFAULT_FW280_LOGO = _find_default(
    ROOT / "2.80-sce-logo/fw280_tex_scelogo_1024x64.png",
    DOCS / "fw280_tex_scelogo_1024x64.png",
    fallback=ROOT / "2.80-sce-logo/fw280_tex_scelogo_1024x64.png",
)
PREBUILT_GAMEBOOT_DIR = ROOT / "4.80-4.93/gameboots"
PREBUILT_RCO_MAP = {
    "default-gameboot": PREBUILT_GAMEBOOT_DIR / "default/custom_render_plugin.rco",
    "090-og": PREBUILT_GAMEBOOT_DIR / "0.90-og/custom_render_plugin.rco",
    "090-normal": PREBUILT_GAMEBOOT_DIR / "0.90-normal/custom_render_plugin.rco",
}
DEFAULT_OUT_DIR = ROOT / "ps3-090-pack-out"
DEFAULT_RPCS3_RES = pathlib.Path.home() / ".config/rpcs3/dev_flash/vsh/resource"

BACKUP_REL_FILES = (
    "coldboot.raf",
    "coldboot_stereo.ac3",
    "coldboot_multi.ac3",
    "custom_render_plugin.rco",
    "qgl/lines.qrc",
)


def sha16(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def load_pack_module():
    loader = importlib.machinery.SourceFileLoader("pk", str(PACK_SCRIPT))
    spec = importlib.util.spec_from_loader("pk", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def rpcs3_is_running() -> bool:
    try:
        out = subprocess.check_output(
            ["ps", "-eo", "args"], text=True, stderr=subprocess.DEVNULL
        )
    except Exception:
        return False
    for line in out.splitlines():
        if ("rpcs3-v" in line or "AppRun.wrapped" in line) and "dolphin" not in line and "grep" not in line:
            return True
    return False


class PackWorker(QThread):
    log = Signal(str)
    finished_ok = Signal(str, str)  # out_root, summary
    failed = Signal(str)

    def __init__(self, cfg: dict):
        super().__init__()
        self.cfg = cfg

    def run(self) -> None:
        cfg = self.cfg
        try:
            cmd = [sys.executable, str(PACK_SCRIPT)]
            if cfg["use_pup"]:
                cmd += ["--base-pup", cfg["base_pup"]]
                if cfg["keys"]:
                    cmd += ["--keys", cfg["keys"]]
            else:
                cmd += ["--base-qrc", cfg["base_qrc"]]

            if cfg["stock_rco"] and not cfg["use_prebuilt_rco"]:
                cmd += ["--stock-rco", cfg["stock_rco"]]
            cmd += [
                "--version-label", cfg["label"],
                "--hfw-7z", cfg["hfw_7z"],
                "--fw090-zip", cfg["fw090_zip"],
                "--out-dir", cfg["out_dir"],
            ]
            if cfg["keep_090_logo"]:
                cmd.append("--keep-090-logo")
            else:
                cmd += ["--fw280-logo", cfg["fw280_logo"]]

            # Always build glare variants when any 0.90 glare mode is selected or requested.
            need_glare = cfg["build_all_glare"] or cfg["glare_mode"] != "retail"
            if need_glare:
                cmd.append("--glare-variants")
            if cfg["no_sparkles"] or cfg["build_no_sparkles_variant"]:
                cmd.append("--no-sparkles")
            if cfg["gb5_hdr_tweak"]:
                cmd.append("--gb5-hdr-tweak")

            self.log.emit("Running:\n  " + " ".join(cmd) + "\n")
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.stdout:
                self.log.emit(proc.stdout.rstrip())
            if proc.stderr:
                self.log.emit(proc.stderr.rstrip())
            if proc.returncode != 0:
                self.failed.emit(f"ps3-090-pack.py exited with code {proc.returncode}")
                return

            out_root = pathlib.Path(cfg["out_dir"]) / cfg["label"]
            res_dir = out_root / "dev_blind/vsh/resource"
            var_dir = out_root / "variants"

            # Apply selected glare mode & sparkles choice to dev_blind/vsh/resource/qgl/lines.qrc
            glare_map = {
                "fc12": var_dir / "lines-hybrid-090-glare-fc12.qrc",
                "fc8": var_dir / "lines-hybrid-090-glare-fc8.qrc",
                "raw": var_dir / "lines-hybrid-090-glare-raw.qrc",
                "retail": None,
            }
            if cfg["glare_mode"] == "fc12" and cfg["no_sparkles"]:
                chosen_qrc = var_dir / "lines-hybrid-090-glare-fc12-no-sparkles.qrc"
                shutil.copy2(chosen_qrc, res_dir / "qgl/lines.qrc")
                self.log.emit(f"\nSelected lines.qrc: {chosen_qrc.name}")
            elif cfg["glare_mode"] != "retail":
                src_qrc = glare_map[cfg["glare_mode"]]
                if src_qrc is None or not src_qrc.exists():
                    raise FileNotFoundError(f"Expected variant missing: {src_qrc}")
                if cfg["no_sparkles"]:
                    pk = load_pack_module()
                    zx = pk.load_zx(pk.DEFAULT_ZRN_EXTRACT)
                    qbytes = src_qrc.read_bytes()
                    qfiles = zx.qrc_files(qbytes)
                    reps = {}
                    for name, blob in qfiles.items():
                        if name.endswith("PARTICLES.mnu"):
                            patched, did = pk.patch_no_sparkles(blob)
                            if did:
                                reps[name] = patched
                    ns_qrc, _ = pk.repack_qrc(qbytes, reps)
                    (res_dir / "qgl/lines.qrc").write_bytes(ns_qrc)
                    self.log.emit(f"\nSelected lines.qrc: {src_qrc.name} + sparkles OFF")
                else:
                    shutil.copy2(src_qrc, res_dir / "qgl/lines.qrc")
                    self.log.emit(f"\nSelected lines.qrc: {src_qrc.name}")
            elif cfg["no_sparkles"]:
                pk = load_pack_module()
                zx = pk.load_zx(pk.DEFAULT_ZRN_EXTRACT)
                qbytes = (res_dir / "qgl/lines.qrc").read_bytes()
                qfiles = zx.qrc_files(qbytes)
                reps = {}
                for name, blob in qfiles.items():
                    if name.endswith("PARTICLES.mnu"):
                        patched, did = pk.patch_no_sparkles(blob)
                        if did:
                            reps[name] = patched
                ns_qrc, _ = pk.repack_qrc(qbytes, reps)
                (res_dir / "qgl/lines.qrc").write_bytes(ns_qrc)
                self.log.emit("\nSelected lines.qrc: retail glare + sparkles OFF")
            else:
                self.log.emit("\nSelected lines.qrc: retail glare (sparkles ON)")

            # Apply selected gameboot RCO variant
            if cfg["use_prebuilt_rco"]:
                rco_src = PREBUILT_RCO_MAP.get(cfg["gameboot"])
                if rco_src is None or not rco_src.is_file():
                    raise FileNotFoundError(f"Prebuilt RCO not found: {rco_src}")
                shutil.copy2(rco_src, res_dir / "custom_render_plugin.rco")
                self.log.emit(
                    f"Selected prebuilt RCO: {rco_src.relative_to(ROOT)} (sha256:{sha16(rco_src)})"
                )
            elif cfg["stock_rco"]:
                rco_src = var_dir / "rco" / cfg["gameboot"] / "custom_render_plugin.rco"
                if rco_src.exists():
                    shutil.copy2(rco_src, res_dir / "custom_render_plugin.rco")
                    self.log.emit(f"Selected RCO: {cfg['gameboot']} (sha256:{sha16(rco_src)})")

            self.log.emit(
                f"Active lines.qrc sha256:{sha16(res_dir / 'qgl/lines.qrc')}\n"
                f"Active coldboot.raf sha256:{sha16(res_dir / 'coldboot.raf')}"
            )

            # Optional RPCS3 install with automatic backup
            if cfg["install_rpcs3"]:
                rpcs3_res = pathlib.Path(cfg["rpcs3_res"])
                if not rpcs3_res.exists():
                    raise FileNotFoundError(f"RPCS3 resource dir not found: {rpcs3_res}")
                stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
                bak_dir = out_root / f"rpcs3-backup-{stamp}"
                backed = 0
                for rel in BACKUP_REL_FILES:
                    src = rpcs3_res / rel
                    if src.exists():
                        dst = bak_dir / rel
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(src, dst)
                        backed += 1
                self.log.emit(f"\nBacked up {backed} file(s) from RPCS3 to: {bak_dir}")
                shutil.copytree(res_dir, rpcs3_res, dirs_exist_ok=True)
                self.log.emit(f"Installed into RPCS3: {rpcs3_res}")
                self.log.emit("(game_ext_plugin.sprx left untouched.)")

            # Optional zip archive
            zip_msg = ""
            if cfg["make_zip"]:
                zip_path = pathlib.Path(cfg["out_dir"]) / f"ps3-090-hybrid-{cfg['label']}.zip"
                with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
                    for fp in sorted(out_root.rglob("*")):
                        if fp.is_file() and "stock-backup" not in fp.parts and not any(
                            p.startswith("rpcs3-backup-") for p in fp.parts
                        ):
                            zf.write(fp, fp.relative_to(out_root.parent))
                zip_msg = f"\nZip created: {zip_path} ({zip_path.stat().st_size:,} B)"
                self.log.emit(zip_msg)

            self.finished_ok.emit(str(out_root), f"Build finished: {out_root}{zip_msg}")
        except Exception as exc:
            self.failed.emit(str(exc))


class PackGui(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("0.90 Coldboot / Wave Pack Builder")
        self.resize(940, 940)
        self.worker: PackWorker | None = None
        self.last_out_dir = str(DEFAULT_OUT_DIR)

        outer = QWidget()
        root_lay = QVBoxLayout(outer)
        root_lay.setSpacing(6)
        root_lay.setContentsMargins(10, 8, 10, 10)

        title = QLabel("0.90 Coldboot / Gameboot → Retail XMB Wave")
        tf = title.font()
        tf.setPointSize(14)
        tf.setBold(True)
        title.setFont(tf)
        sub = QLabel(
            "Verified byte-identical on 4.84, 4.89, 4.92 & 4.93 OFW/CFW/HEN  •  "
            "Leaves game_ext_plugin.sprx untouched"
        )
        sub.setStyleSheet("color: #666;")
        root_lay.addWidget(title)
        root_lay.addWidget(sub)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll_body = QWidget()
        lay = QVBoxLayout(scroll_body)
        lay.setSpacing(6)
        lay.setContentsMargins(0, 0, 0, 0)
        scroll.setWidget(scroll_body)
        root_lay.addWidget(scroll, 1)

        # --- Inputs ---
        grp_in = QGroupBox("Inputs")
        form_in = QFormLayout(grp_in)
        form_in.setVerticalSpacing(4)

        src_row = QHBoxLayout()
        self.rb_qrc = QRadioButton("Extracted retail lines.qrc")
        self.rb_pup = QRadioButton("PS3UPDAT.PUP (requires keys)")
        self.rb_qrc.setChecked(True)
        self.rb_qrc.toggled.connect(self._sync_source_mode)
        src_row.addWidget(self.rb_qrc)
        src_row.addWidget(self.rb_pup)
        src_row.addStretch()
        form_in.addRow("Base source:", src_row)

        self.ed_qrc = self._path_row(form_in, "Retail lines.qrc:", str(DEFAULT_BASE_QRC), "QRC files (*.qrc);;All files (*)")
        self.ed_pup = self._path_row(form_in, "PS3UPDAT.PUP:", str(DEFAULT_BASE_PUP), "PUP files (*.PUP *.pup);;All files (*)")
        self.ed_keys = self._path_row(form_in, "Keys file:", "", "All files (*)")
        self.chk_use_prebuilt_rco = QCheckBox("Use prebuilt")
        self.chk_use_prebuilt_rco.setToolTip(
            "Use the bundled 4.84–4.93 custom_render_plugin.rco from 4.80-4.93/gameboots/ (no stock .rco needed)"
        )
        self.chk_use_prebuilt_rco.toggled.connect(self._sync_prebuilt_rco)
        rco_lbl_box = QWidget()
        rco_lbl_lay = QHBoxLayout(rco_lbl_box)
        rco_lbl_lay.setContentsMargins(0, 0, 0, 0)
        rco_lbl_lay.setSpacing(4)
        rco_lbl_lay.addWidget(QLabel("Stock .rco:"))
        rco_info = QLabel("ⓘ")
        rco_info.setToolTip("Affects both coldboot timing (vital) and gameboot type.")
        rco_info.setStyleSheet("color: #4a6fa5; font-weight: bold;")
        rco_info.setCursor(Qt.CursorShape.WhatsThisCursor)
        rco_lbl_lay.addWidget(rco_info)
        rco_lbl_lay.addStretch()

        self.ed_rco = self._path_row(
            form_in,
            rco_lbl_box,
            str(DEFAULT_STOCK_RCO),
            "RCO files (*.rco);;All files (*)",
            extra_widget=self.chk_use_prebuilt_rco,
        )
        self.ed_rco.setToolTip(
            "Target firmware's stock custom_render_plugin.rco (needed for 0.90 coldboot startup timing & gameboots)"
        )
        self.lbl_prebuilt_hint = QLabel(
            "Uses the prebuilt 4.84–4.93 custom_render_plugin.rco for your selected Gameboot variant "
            "(includes 0.90 coldboot timing). It is copied into dev_blind/vsh/resource/custom_render_plugin.rco "
            "for your pack (or installed straight into RPCS3 if checked)."
        )
        self.lbl_prebuilt_hint.setWordWrap(True)
        self.lbl_prebuilt_hint.setStyleSheet("color: #4a6fa5; font-size: 9pt; padding: 2px 0 4px 0;")
        self.lbl_prebuilt_hint.setVisible(False)
        form_in.addRow("", self.lbl_prebuilt_hint)
        self.ed_label = QLineEdit("4.80-4.93")
        form_in.addRow("Version label:", self.ed_label)
        self.ed_out = self._path_row(form_in, "Output folder:", str(DEFAULT_OUT_DIR), "", is_dir=True)
        lay.addWidget(grp_in)

        # --- Options ---
        grp_opt = QGroupBox("Wave, Coldboot && Gameboot Options")
        form_opt = QFormLayout(grp_opt)
        form_opt.setVerticalSpacing(4)

        self.cb_gameboot = QComboBox()
        self.cb_gameboot.addItem("Default — stock 4.84–4.93 (snappy fade-in/zoom, 2.8 s, best looking)", "default-gameboot")
        self.cb_gameboot.addItem("0.90 OG — instant logo, 3.3 s hold, BG2→BG3 at 2.0 s (3.45 s)", "090-og")
        self.cb_gameboot.addItem("0.90 Normal — reversed BG3→BG2, 4.1 s hold, slow zoom (4.6 s)", "090-normal")
        form_opt.addRow("Gameboot variant:", self.cb_gameboot)

        self.cb_glare = QComboBox()
        self.cb_glare.addItem("0.90 glare — fc[2] = 12.0 (recommended)", "fc12")
        self.cb_glare.addItem("0.90 glare — fc[2] = 8.0 (softer)", "fc8")
        self.cb_glare.addItem("0.90 glare — fc[2] = 63.75 (raw, strong)", "raw")
        self.cb_glare.addItem("Retail glare (no boot glare)", "retail")
        form_opt.addRow("Glare mode:", self.cb_glare)

        self.chk_no_sparkles = QCheckBox("Disable XMB sparkles (set global alpha: 0 in all PARTICLES.mnu)")
        self.chk_keep_090_logo = QCheckBox("Keep original softer 0.90 coldboot.raf logo (--keep-090-logo)")
        self.chk_all_glare = QCheckBox("Also export all glare variants into variants/ (--glare-variants)")
        self.chk_all_glare.setChecked(True)
        self.chk_ns_var = QCheckBox("Also export no-sparkles variant into variants/ (--no-sparkles)")
        self.chk_ns_var.setChecked(True)
        self.chk_gb5 = QCheckBox("Apply gameboot5/HDR.mnu tweak to base hybrid (--gb5-hdr-tweak)")

        for w in (
            self.chk_no_sparkles,
            self.chk_keep_090_logo,
            self.chk_all_glare,
            self.chk_ns_var,
            self.chk_gb5,
        ):
            form_opt.addRow("", w)
        lay.addWidget(grp_opt)

        # --- Output / Install ---
        grp_dst = QGroupBox("Output && RPCS3 Install")
        form_dst = QFormLayout(grp_dst)
        form_dst.setVerticalSpacing(4)
        self.chk_rpcs3 = QCheckBox("Install active build directly into RPCS3 dev_flash/vsh/resource/ (backs up first)")
        self.ed_rpcs3 = self._path_row(form_dst, "RPCS3 resource dir:", str(DEFAULT_RPCS3_RES), "", is_dir=True)
        self.chk_zip = QCheckBox("Also create a ready-to-share .zip archive (excludes backups)")
        form_dst.addRow("", self.chk_rpcs3)
        form_dst.addRow("", self.chk_zip)
        lay.addWidget(grp_dst)

        # --- Buttons ---
        btn_row = QHBoxLayout()
        self.btn_build = QPushButton("Build Pack")
        self.btn_build.setDefault(True)
        self.btn_build.setMinimumHeight(34)
        self.btn_build.clicked.connect(self._start_build)
        self.btn_open = QPushButton("Open Output Folder")
        self.btn_open.clicked.connect(self._open_output)
        self.btn_restore = QPushButton("Restore RPCS3 Backup...")
        self.btn_restore.clicked.connect(self._restore_backup)
        btn_row.addWidget(self.btn_build, 2)
        btn_row.addWidget(self.btn_open, 1)
        btn_row.addWidget(self.btn_restore, 1)
        root_lay.addLayout(btn_row)

        # --- Log ---
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMinimumHeight(100)
        self.log_box.setMaximumHeight(140)
        self.log_box.setFont(QFont("monospace", 9))
        self.log_box.setPlaceholderText("Build log will appear here...")
        root_lay.addWidget(self.log_box)

        self.setCentralWidget(outer)
        self._sync_source_mode()
        self._sync_prebuilt_rco(self.chk_use_prebuilt_rco.isChecked())

    def _path_row(
        self,
        form: QFormLayout,
        label: str | QWidget,
        default: str,
        filt: str,
        is_dir: bool = False,
        extra_widget: QWidget | None = None,
    ) -> QLineEdit:
        if not hasattr(self, "_row_btns"):
            self._row_btns = {}
        row = QHBoxLayout()
        ed = QLineEdit(default)
        btn = QPushButton("Browse...")
        btn.clicked.connect(lambda: self._browse(ed, filt, is_dir))
        self._row_btns[ed] = btn
        row.addWidget(ed, 1)
        row.addWidget(btn)
        if extra_widget is not None:
            row.addWidget(extra_widget)
        form.addRow(label, row)
        return ed

    def _browse(self, ed: QLineEdit, filt: str, is_dir: bool) -> None:
        raw = ed.text().strip()
        start = raw if raw and pathlib.Path(raw).exists() else str(ROOT)
        if is_dir:
            picked = QFileDialog.getExistingDirectory(self, "Select folder", start)
        else:
            picked, _ = QFileDialog.getOpenFileName(self, "Select file", start, filt)
        if picked:
            ed.setText(picked)

    def _sync_source_mode(self) -> None:
        pup = self.rb_pup.isChecked()
        for ed, en in ((self.ed_qrc, not pup), (self.ed_pup, pup), (self.ed_keys, pup)):
            ed.setEnabled(en)
            self._row_btns[ed].setEnabled(en)

    def _sync_prebuilt_rco(self, use_prebuilt: bool) -> None:
        self.ed_rco.setEnabled(not use_prebuilt)
        self._row_btns[self.ed_rco].setEnabled(not use_prebuilt)
        self.lbl_prebuilt_hint.setVisible(use_prebuilt)

    def _start_build(self) -> None:
        if self.worker and self.worker.isRunning():
            return
        use_prebuilt = self.chk_use_prebuilt_rco.isChecked()
        stock_rco = self.ed_rco.text().strip()
        if not use_prebuilt and (not stock_rco or not pathlib.Path(stock_rco).is_file()):
            ans = QMessageBox.warning(
                self,
                "Stock custom_render_plugin.rco missing",
                "No valid stock custom_render_plugin.rco was selected.\n\n"
                "Skipping it leaves stock anim_coldboot2 intact, which makes the 0.90 coldboot startup timing off.\n"
                "(Or check 'Use prebuilt' to use the bundled 4.84–4.93 .rco.)\n\n"
                "Continue anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
        if self.chk_rpcs3.isChecked() and rpcs3_is_running():
            ans = QMessageBox.warning(
                self,
                "RPCS3 is running",
                "RPCS3 appears to be running. Close RPCS3 before replacing dev_flash files.\n\nContinue anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
        cfg = {
            "use_pup": self.rb_pup.isChecked(),
            "base_qrc": self.ed_qrc.text().strip(),
            "base_pup": self.ed_pup.text().strip(),
            "keys": self.ed_keys.text().strip(),
            "stock_rco": stock_rco,
            "use_prebuilt_rco": use_prebuilt,
            "hfw_7z": str(DEFAULT_HFW_7Z),
            "fw090_zip": str(DEFAULT_FW090_ZIP),
            "fw280_logo": str(DEFAULT_FW280_LOGO),
            "keep_090_logo": self.chk_keep_090_logo.isChecked(),
            "label": self.ed_label.text().strip() or "custom",
            "out_dir": self.ed_out.text().strip() or str(DEFAULT_OUT_DIR),
            "gameboot": self.cb_gameboot.currentData(),
            "glare_mode": self.cb_glare.currentData(),
            "no_sparkles": self.chk_no_sparkles.isChecked(),
            "build_all_glare": self.chk_all_glare.isChecked(),
            "build_no_sparkles_variant": self.chk_ns_var.isChecked(),
            "gb5_hdr_tweak": self.chk_gb5.isChecked(),
            "install_rpcs3": self.chk_rpcs3.isChecked(),
            "rpcs3_res": self.ed_rpcs3.text().strip() or str(DEFAULT_RPCS3_RES),
            "make_zip": self.chk_zip.isChecked(),
        }
        self.log_box.clear()
        self.btn_build.setEnabled(False)
        self.btn_build.setText("Building...")
        self.worker = PackWorker(cfg)
        self.worker.log.connect(self.log_box.appendPlainText)
        self.worker.finished_ok.connect(self._on_ok)
        self.worker.failed.connect(self._on_err)
        self.worker.start()

    def _on_ok(self, out_root: str, msg: str) -> None:
        self.last_out_dir = out_root
        self.btn_build.setEnabled(True)
        self.btn_build.setText("Build Pack")
        self.log_box.appendPlainText(f"\nDONE — {msg}")
        QMessageBox.information(self, "Build Complete", msg)

    def _on_err(self, err: str) -> None:
        self.btn_build.setEnabled(True)
        self.btn_build.setText("Build Pack")
        self.log_box.appendPlainText(f"\nERROR: {err}")
        QMessageBox.critical(self, "Build Failed", err)

    def _open_output(self) -> None:
        target = pathlib.Path(self.last_out_dir)
        if not target.exists():
            target = pathlib.Path(self.ed_out.text().strip() or str(DEFAULT_OUT_DIR))
        subprocess.Popen(["xdg-open", str(target)])

    def _restore_backup(self) -> None:
        picked = QFileDialog.getExistingDirectory(
            self, "Select backup folder (contains coldboot.raf / qgl/lines.qrc)", self.ed_out.text().strip()
        )
        if not picked:
            return
        bak = pathlib.Path(picked)
        rpcs3_res = pathlib.Path(self.ed_rpcs3.text().strip() or str(DEFAULT_RPCS3_RES))
        restored = 0
        for rel in BACKUP_REL_FILES:
            src = bak / rel
            if src.exists():
                dst = rpcs3_res / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                restored += 1
        if restored == 0:
            QMessageBox.warning(self, "Nothing Restored", f"No backup resource files found in:\n{bak}")
        else:
            self.log_box.appendPlainText(f"Restored {restored} file(s) from {bak} -> {rpcs3_res}")
            QMessageBox.information(self, "Restored", f"Restored {restored} file(s) into:\n{rpcs3_res}")


def main() -> None:
    app = QApplication(sys.argv)
    win = PackGui()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
