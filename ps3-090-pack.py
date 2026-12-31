#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Build a firmware-safe hybrid 0.90 -> 4.xx boot/wave package.

Starts from a target firmware's retail lines.qrc (either extracted directly or
pulled from a PS3UPDAT.PUP with --keys / ZRN_XMB_KEYS) and replaces ONLY the
0.90 coldboot/gameboot .mnu overrides so the XMB transitions back into the
target firmware's retail wave, monthly colors, sparkles, and shaders.

Does NOT bundle game_ext_plugin.sprx (which is firmware-specific and causes
XMB crashes/soft-bricks if copied across versions).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.machinery
import importlib.util
import pathlib
import struct
import subprocess
import sys
import zipfile
import zlib

NONE = 0xFFFFFFFF
QRC_HEADER_FMT = ">14I"

ROOT = pathlib.Path(__file__).resolve().parent
DOCS = pathlib.Path.home() / "Documents"


def _find_default(*candidates: pathlib.Path, fallback: pathlib.Path | None = None) -> pathlib.Path:
    for p in candidates:
        if p.exists():
            return p
    return fallback if fallback is not None else candidates[0]


DEFAULT_ZRN_EXTRACT = _find_default(
    ROOT / "zrn-xmb-extract",
    ROOT / "tools/zrn-xmb-extract",
    ROOT.parent / "ztXMB/tools/zrn-xmb-extract",
    fallback=ROOT / "zrn-xmb-extract",
)
DEFAULT_BASE_QRC = _find_default(
    ROOT / "lines.qrc",
    ROOT / "stock/lines.qrc",
    ROOT / "inputs/lines.qrc",
    DOCS / "lines.qrc",
    fallback=ROOT / "lines.qrc",
)
DEFAULT_HFW_DIR = ROOT / "0.90-hfw-sources"
DEFAULT_HFW_7Z = _find_default(
    DEFAULT_HFW_DIR,
    ROOT / "0.90 Port to 4.89 HFW.7z",
    DOCS / "0.90 Port to 4.89 HFW.7z",
    fallback=DEFAULT_HFW_DIR,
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

HFW_QRC_MEMBER = "0.90 Port to 4.89 HFW/dev_blind/vsh/resource/qgl/0.90_Port_Music1_lines.qrc"
HFW_QRC_LOCAL = "0.90_Port_Music1_lines.qrc"
HFW_RCO_OG_MEMBER = (
    "0.90 Port to 4.89 HFW/dev_blind/vsh/resource/0.90 OG GAMEBOOT PORT 4.XX/custom_render_plugin.rco"
)
HFW_RCO_OG_LOCAL = "custom_render_plugin_090_og.rco"
HFW_RCO_NORMAL_MEMBER = (
    "0.90 Port to 4.89 HFW/dev_blind/vsh/resource/0.90 NORMAL GAMEBOOT PORT 4.XX/custom_render_plugin.rco"
)
HFW_RCO_NORMAL_LOCAL = "custom_render_plugin_090_normal.rco"
BOOT_OVERRIDE_PREFIXES = (
    "override/coldboot1/",
    "override/coldboot2/",
    "override/gameboot1/",
    "override/gameboot2/",
    "override/gameboot3/",
    "override/gameboot4/",
    "override/gameboot5/",
)
CROSS_VERSION_090_FILES = (
    "dev_blind/vsh/resource/coldboot.raf",
    "dev_blind/vsh/resource/coldboot_stereo.ac3",
    "dev_blind/vsh/resource/coldboot_multi.ac3",
    "dev_blind/vsh/resource/gameboot_stereo.ac3",
    "dev_blind/vsh/resource/gameboot_multi.ac3",
)
GB5_HDR_TWEAKS = {
    b"GLARE LEVEL": b"2.8",
    b"GLARE THRESH": b"0.12",
    b"GAUSSIAN RAD R": b"2.4",
}


def load_zx(path: pathlib.Path):
    loader = importlib.machinery.SourceFileLoader("zx", str(path))
    spec = importlib.util.spec_from_loader("zx", loader)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {path}")
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def sha16(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def align16(n: int) -> int:
    return (n + 15) & ~15


def cstr(buf: bytes, off: int) -> str:
    end = buf.index(b"\0", off)
    return buf[off:end].decode("utf-8", "replace")


def unpack_tree_bytes(data: bytes, outer_magic: bytes, inner_magic: bytes) -> bytearray:
    if data[:4] == outer_magic:
        expected = struct.unpack_from(">I", data, 4)[0]
        raw = zlib.decompress(data[8:])
        if len(raw) != expected:
            raise ValueError(f"{outer_magic!r} size mismatch: got {len(raw)}, expected {expected}")
        return bytearray(raw)
    if data[:4] == inner_magic:
        return bytearray(data)
    raise ValueError(f"Unsupported container magic: {data[:4]!r}")


def repack_tree(
    data: bytes,
    replacements: dict[str, bytes],
    outer_magic: bytes,
    inner_magic: bytes,
) -> tuple[bytes, list[str]]:
    """Replace existing <file id=... src=...> blobs inside a QRCF/QRCC or RAFO/_RAF container.

    Preserves the exact header, element tree, id/name/int/float tables,
    original blob ordering, and 16-byte blob alignment.
    """
    raw = unpack_tree_bytes(data, outer_magic, inner_magic)
    if raw[:4] != inner_magic:
        raise ValueError(f"Expected {inner_magic!r} inner container, got {bytes(raw[:4])!r}")
    h = list(struct.unpack_from(QRC_HEADER_FMT, raw, 8))
    tree_off, ids_off, names_off, blob_off, blob_sz = h[0], h[2], h[4], h[10], h[11]
    old_blob = bytes(raw[blob_off:blob_off + blob_sz])

    refs: list[tuple[int, str | None, int, int]] = []

    def walk(off: int, depth: int = 0) -> None:
        while off != NONE:
            if depth > 32:
                raise ValueError("Container tree depth exceeded")
            _name, n, _, _, nxt, first, _ = struct.unpack_from(">7I", raw, tree_off + off)
            file_id: str | None = None
            blob_attr: tuple[int, int, int] | None = None
            for i in range(n):
                pos = tree_off + off + 28 + 16 * i
                k, t, a, b = struct.unpack_from(">4I", raw, pos)
                key = cstr(raw, names_off + k)
                if key == "id" and t == 3:
                    file_id = raw[names_off + a:names_off + a + b].decode("utf-8", "replace").rstrip("\0")
                elif key == "id" and t in (7, 8, 9):
                    file_id = cstr(raw, ids_off + a + 4)
                elif key == "src" and t == 6:
                    blob_attr = (pos, a, b)
            if blob_attr is not None:
                pos, a, b = blob_attr
                refs.append((pos, file_id, a, b))
            walk(first, depth + 1)
            off = nxt

    walk(0)

    seen_spans: dict[tuple[int, int], str | None] = {}
    for _, fid, a, b in refs:
        span = (a, b)
        if span in seen_spans and fid in replacements:
            raise ValueError(f"Shared blob offset {span} for {fid} and {seen_spans[span]}")
        seen_spans[span] = fid

    new_blob = bytearray()
    changed: list[str] = []
    matched: set[str] = set()
    for pos, fid, a, b in sorted(refs, key=lambda r: r[2]):
        if fid is not None and fid in replacements:
            blob = replacements[fid]
            matched.add(fid)
            if blob != old_blob[a:a + b]:
                changed.append(fid)
        else:
            blob = old_blob[a:a + b]
        new_off = len(new_blob)
        new_blob.extend(blob)
        pad = align16(len(new_blob)) - len(new_blob)
        if pad:
            new_blob.extend(b"\0" * pad)
        struct.pack_into(">II", raw, pos + 8, new_off, len(blob))

    missing = sorted(set(replacements) - matched)
    if missing:
        raise KeyError(f"Replacement id(s) not present in base container: {missing}")

    h[11] = len(new_blob)
    struct.pack_into(QRC_HEADER_FMT, raw, 8, *h)
    rebuilt = bytes(raw[:blob_off]) + bytes(new_blob)
    packed = outer_magic + struct.pack(">I", len(rebuilt)) + zlib.compress(rebuilt, 9)
    return packed, sorted(changed)


def unpack_qrc_bytes(data: bytes) -> bytearray:
    return unpack_tree_bytes(data, b"QRCC", b"QRCF")


def repack_qrc(base_qrc: bytes, replacements: dict[str, bytes]) -> tuple[bytes, list[str]]:
    return repack_tree(base_qrc, replacements, b"QRCC", b"QRCF")


def _alpha_bbox(im, thresh: int = 1) -> tuple[int, int, int, int]:
    import numpy as np
    ys, xs = np.where(np.asarray(im) > thresh)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def _place_logo_alpha(src_alpha, dst_size: tuple[int, int], center: tuple[float, float], target_w: int | None = None):
    from PIL import Image
    x0, y0, x1, y1 = _alpha_bbox(src_alpha, thresh=1)
    crop = src_alpha.crop((x0, y0, x1, y1))
    if target_w is not None and target_w != crop.width:
        nh = max(1, int(round(crop.height * (target_w / crop.width))))
        crop = crop.resize((target_w, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("L", dst_size, 0)
    px = int(round(center[0] - crop.width / 2.0))
    py = int(round(center[1] - crop.height / 2.0))
    canvas.paste(crop, (px, py))
    return canvas


def _pack_linear_gtf_mips(orig_gtf: bytes, lvl0) -> bytes:
    import numpy as np
    from PIL import Image
    off, data_sz, fmt, nmip = struct.unpack_from(">IIBB", orig_gtf, 16)
    w, h = struct.unpack_from(">HH", orig_gtf, 32)
    pitch = struct.unpack_from(">I", orig_gtf, 40)[0]
    assert fmt == 0xA1 and pitch == w and lvl0.size == (w, h) and lvl0.mode == "L"
    heights = [max(1, h >> i) for i in range(nmip)]
    assert sum(heights) * pitch == data_sz, f"Unexpected mip size {sum(heights) * pitch} != {data_sz}"
    buf = bytearray(orig_gtf[:off])
    for i in range(nmip):
        mw, mh = max(1, w >> i), max(1, h >> i)
        mip = lvl0 if i == 0 else lvl0.resize((mw, mh), Image.Resampling.BOX)
        row_buf = np.zeros((mh, pitch), dtype=np.uint8)
        row_buf[:, :mw] = np.asarray(mip, dtype=np.uint8)
        buf.extend(row_buf.tobytes())
    assert len(buf) == off + data_sz
    pad = len(orig_gtf) - len(buf)
    assert pad >= 0
    buf.extend(b"\0" * pad)
    return bytes(buf)


def _soft_blur_alpha(alpha, radius: float):
    import numpy as np
    from PIL import Image, ImageFilter
    arr = np.asarray(alpha.filter(ImageFilter.GaussianBlur(radius=radius)), dtype=np.float32)
    if arr.max() > 0:
        arr = np.clip(arr * (220.0 / arr.max()), 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="L")


def rebuild_coldboot_raf_with_logo(zx, orig_raf: bytes, logo_png: pathlib.Path) -> bytes:
    """Replace 0.90 coldboot.raf's logo textures with a crisper SCE logo PNG (e.g. FW 2.80)."""
    import numpy as np
    from PIL import Image
    rt, rt_ch = repack_tree(orig_raf, {}, b"_RAF", b"RAFO")
    assert not rt_ch and unpack_tree_bytes(rt, b"_RAF", b"RAFO") == unpack_tree_bytes(orig_raf, b"_RAF", b"RAFO")
    files = {a["id"]: a["src"] for a in zx.Tree(orig_raf).find("file") if "id" in a and "src" in a}
    o_hd = Image.frombytes("L", (700, 350), files["new_logo.gtf"][0x80:0x80 + 700 * 350])
    o_sd = Image.frombytes("L", (240, 120), files["new_logo_sd.gtf"][0x80:0x80 + 240 * 120])
    hx0, hy0, hx1, hy1 = _alpha_bbox(o_hd, thresh=8)
    sx0, sy0, sx1, sy1 = _alpha_bbox(o_sd, thresh=8)
    hd_center = ((hx0 + hx1) / 2.0, (hy0 + hy1) / 2.0)
    sd_center = ((sx0 + sx1) / 2.0, (sy0 + sy1) / 2.0)
    o_mip1 = np.frombuffer(
        files["new_logo.gtf"][0x80 + 700 * 350:0x80 + 700 * (350 + 175)], dtype=np.uint8
    ).reshape(175, 700)
    assert o_mip1[:, 350:].max() == 0 and o_mip1[:, :350].max() > 200, "Original RAF mip1 not full-pitch!"
    src_alpha = Image.open(logo_png).convert("RGBA").split()[3]
    hd_alpha = _place_logo_alpha(src_alpha, (700, 350), hd_center, target_w=None)
    hd_blur = _soft_blur_alpha(hd_alpha, 1.5)
    sd_alpha = _place_logo_alpha(src_alpha, (240, 120), sd_center, target_w=(sx1 - sx0))
    sd_blur = _soft_blur_alpha(sd_alpha, 0.9)
    reps = {
        "new_logo.gtf": _pack_linear_gtf_mips(files["new_logo.gtf"], hd_alpha),
        "new_logo_blur.gtf": _pack_linear_gtf_mips(files["new_logo_blur.gtf"], hd_blur),
        "new_logo_sd.gtf": _pack_linear_gtf_mips(files["new_logo_sd.gtf"], sd_alpha),
        "new_logo_sd_blur.gtf": _pack_linear_gtf_mips(files["new_logo_sd_blur.gtf"], sd_blur),
    }
    new_raf, _ = repack_tree(orig_raf, reps, b"_RAF", b"RAFO")
    new_files = {a["id"]: a["src"] for a in zx.Tree(new_raf).find("file") if "id" in a and "src" in a}
    for k, v in files.items():
        assert new_files[k] == (reps[k] if k in reps else v), f"RAF mismatch on {k}"
    return new_raf


def patch_gb4_typo(data: bytes) -> tuple[bytes, bool]:
    fixed = data.replace(b"401.817]", b"401.817")
    return fixed, fixed != data


def patch_gb5_hdr(data: bytes) -> bytes:
    lines = data.splitlines(keepends=True)
    out = []
    for line in lines:
        eol = b"\r\n" if line.endswith(b"\r\n") else (b"\n" if line.endswith(b"\n") else b"")
        body = line[:-len(eol)] if eol else line
        parts = body.split(b":")
        if len(parts) == 3 and parts[0] in GB5_HDR_TWEAKS:
            out.append(parts[0] + b":" + parts[1] + b":" + GB5_HDR_TWEAKS[parts[0]] + eol)
        else:
            out.append(line)
    return b"".join(out)


def extract_7z_member(archive: pathlib.Path, member: str) -> bytes:
    return subprocess.check_output(["7z", "x", "-so", str(archive), member], stderr=subprocess.DEVNULL)


def load_hfw_member(source: pathlib.Path, member: str, local_name: str) -> bytes:
    if source.is_dir():
        return (source / local_name).read_bytes()
    return extract_7z_member(source, member)


def inspect_rco(zx, rco_path: pathlib.Path) -> str:
    rco = zx.RCO(rco_path.read_bytes())
    pages = [r["label"] for r in rco.table("object")]
    anims = [r["label"] for r in rco.table("anim")]
    return f"{rco_path.name}: pages={pages} anims={anims}"


def _read_cstr_at(buf: bytes, off: int) -> str:
    end = buf.index(b"\0", off)
    return buf[off:end].decode("utf-8", "replace")


def _build_rco_event_map(events: bytes) -> dict[str, int]:
    """Return {event_name: offset} for every non-empty string in an RCO events blob."""
    out: dict[str, int] = {}
    o = 0
    while o < len(events):
        if events[o] == 0:
            o += 1
            continue
        end = events.index(b"\0", o)
        out[events[o:end].decode("utf-8", "replace")] = o
        o = end + 1
    return out


def _remap_anim_steps(
    src_rco,
    src_anim_entry: dict,
    obj_off_map: dict[int, int],
    dst_events: bytearray,
    dst_event_offs: dict[str, int],
) -> list[tuple[int, bytes]]:
    """Convert one RCO anim's child entries to target object offsets and events."""
    steps: list[tuple[int, bytes]] = []
    for ch in src_anim_entry["children"]:
        typ = ch["type"]
        words = list(ch.get("words", []))
        if typ in (5, 6) and len(words) >= 2 and words[0] == 0x04090000:
            if words[1] not in obj_off_map:
                raise KeyError(f"Object offset {words[1]:#x} not found in target RCO")
            words[1] = obj_off_map[words[1]]
        elif typ == 8 and len(words) >= 2 and words[0] == 0x04000000:
            ev_name = _read_cstr_at(src_rco.events, words[1])
            if ev_name not in dst_event_offs:
                while len(dst_events) % 4 != 0:
                    dst_events.append(0)
                dst_event_offs[ev_name] = len(dst_events)
                dst_events.extend(ev_name.encode("utf-8") + b"\0")
            words[1] = dst_event_offs[ev_name]
        payload = struct.pack(f">{len(words)}I", *words) if words else b""
        steps.append((typ, payload))
    return steps


def patch_rco_anims(
    zx,
    base_bytes: bytes,
    sources: dict[str, tuple[bytes, str]],
) -> bytes:
    """Replace named animations inside an uncompressed PS3 FRP\\0 RCO container.

    Preserves the stock header, image table, object table (e.g. `blur`), all
    unmodified animations (e.g. `anim_coldboot`, `anim_otherboot`), labels, and
    image payloads verbatim. Updates anim entry linked offsets, the anim lookup
    table (h[30..31]), and post-anim section offsets (h[14], h[16], h[18], h[32]).
    """
    h = list(struct.unpack_from(">41I", base_bytes))
    if base_bytes[:4] != b"FRP\0" or (h[3] >> 4) != 0:
        raise ValueError("Target base RCO must be uncompressed PS3 FRP\\0 (comp=0)")
    base_rco = zx.RCO(base_bytes)

    anim_tbl = next((t for t in base_rco.tree["children"] if t["kind"] == "anim"), None)
    if anim_tbl is None:
        raise ValueError("Target RCO has no anim table")
    anim_off = anim_tbl["off"]
    img_ref_off, img_ref_len = h[22], h[23]
    obj_ref_off, obj_ref_len = h[28], h[29]
    anim_ref_off, anim_ref_len = h[30], h[31]
    plabel, llabel = h[16], h[17]
    pevent, levent = h[18], h[19]
    pimg, limg = h[32], h[33]

    # Validate the contiguous layout we preserve verbatim.
    if not (anim_off < img_ref_off <= obj_ref_off <= anim_ref_off <= plabel <= pevent <= pimg):
        raise ValueError("Unexpected RCO section ordering")
    if img_ref_off + img_ref_len != obj_ref_off or obj_ref_off + obj_ref_len != anim_ref_off:
        raise ValueError("Unexpected gap inside RCO reference tables")
    if anim_ref_off + anim_ref_len != plabel or plabel + llabel != pevent:
        raise ValueError("Unexpected gap before labels/events")
    if pimg + limg != len(base_bytes):
        raise ValueError("Unexpected trailing data after RCO image section")

    dst_objs = {c["label"]: c["off"] for p in base_rco.table("object") for c in p["children"]}
    dst_events = bytearray(base_bytes[pevent:pevent + levent])
    dst_event_offs = _build_rco_event_map(bytes(dst_events))

    # Build replacement anim step lists.
    new_anim_chunks: list[bytes] = []
    new_anim_offs: dict[int, int] = {}
    cursor = anim_off + 40
    prev_size = 0
    anim_children = anim_tbl["children"]
    for idx, ae in enumerate(anim_children):
        name = ae["label"]
        old_off = ae["off"]
        new_anim_offs[old_off] = cursor
        if name in sources:
            src_bytes, src_name = sources[name]
            src_rco = zx.RCO(src_bytes)
            src_objs = {c["off"]: c["label"] for p in src_rco.table("object") for c in p["children"]}
            obj_off_map = {so: dst_objs[lbl] for so, lbl in src_objs.items() if lbl in dst_objs}
            src_ae = next((a for a in src_rco.table("anim") if a["label"] == src_name), None)
            if src_ae is None:
                raise KeyError(f"Animation {src_name!r} missing in source RCO")
            steps = _remap_anim_steps(src_rco, src_ae, obj_off_map, dst_events, dst_event_offs)
        else:
            steps = [(c["type"], struct.pack(f">{len(c.get('words', []))}I", *c.get("words", [])) if c.get("words") else b"")
                     for c in ae["children"]]

        step_blobs: list[bytes] = []
        step_prev = 0
        step_rel = 40
        for sidx, (styp, payload) in enumerate(steps):
            sz = 40 + len(payload)
            nxt = sz if sidx + 1 < len(steps) else 0
            shdr = struct.pack(">HHIIIIIIIII", (9 << 8) | styp, 0, NONE, 40, 0, 0, nxt, step_prev, step_rel, 0, 0)
            step_blobs.append(shdr + payload)
            step_prev = sz
            step_rel += sz

        body = b"".join(step_blobs)
        total = 40 + len(body)
        _, _, lab, unk, esize, _, _, _, _, r0, r1 = struct.unpack_from(">HHIIIIIIIII", base_bytes, old_off)
        nxt = total if idx + 1 < len(anim_children) else 0
        parent_rel = cursor - anim_off
        ahdr = struct.pack(">HHIIIIIIIII", (9 << 8) | ae["type"], 0, lab, unk, esize, len(steps), nxt, prev_size, parent_rel, r0, r1)
        new_anim_chunks.append(ahdr + body)
        prev_size = total
        cursor += total

    # Rewrite anim lookup table entries (h[30..31]).
    anim_refs = bytearray(base_bytes[anim_ref_off:anim_ref_off + anim_ref_len])
    for i in range(0, len(anim_refs), 4):
        val = struct.unpack_from(">I", anim_refs, i)[0]
        if val in new_anim_offs:
            struct.pack_into(">I", anim_refs, i, new_anim_offs[val])

    # Align events length to 4 bytes if extended, and preserve original inter-table gap to pimg.
    if len(dst_events) != levent:
        while len(dst_events) % 4 != 0:
            dst_events.append(0)
    ev_to_img_gap = base_bytes[pevent + levent:pimg]
    anim_tbl_hdr = base_bytes[anim_off:anim_off + 40]
    prefix = bytearray(base_bytes[:anim_off])
    ref_prefix = base_bytes[img_ref_off:anim_ref_off]
    labels = base_bytes[plabel:plabel + llabel]
    imgs = base_bytes[pimg:pimg + limg]

    new_anim_section = anim_tbl_hdr + b"".join(new_anim_chunks)
    new_img_ref_off = anim_off + len(new_anim_section)
    delta_anim = new_img_ref_off - img_ref_off
    new_obj_ref_off = obj_ref_off + delta_anim
    new_anim_ref_off = anim_ref_off + delta_anim
    new_plabel = plabel + delta_anim
    new_pevent = pevent + delta_anim
    new_levent = len(dst_events)
    if sources:
        pad = (8 - ((new_pevent + new_levent + len(ev_to_img_gap)) % 8)) % 8
        if pad:
            ev_to_img_gap = ev_to_img_gap + (b"\0" * pad)
    new_pimg = new_pevent + new_levent + len(ev_to_img_gap)

    h[14] = new_plabel
    h[16] = new_plabel
    h[18] = new_pevent
    h[19] = new_levent
    h[22] = new_img_ref_off
    h[28] = new_obj_ref_off
    h[30] = new_anim_ref_off
    h[32] = new_pimg
    # Note: h[12] (object table) and h[13] (anim table) stay identical because prefix[:anim_off] is unchanged.
    struct.pack_into(">41I", prefix, 0, *h)

    return bytes(prefix) + new_anim_section + ref_prefix + bytes(anim_refs) + labels + bytes(dst_events) + ev_to_img_gap + imgs


def patch_no_sparkles(data: bytes) -> tuple[bytes, bool]:
    """Set `global alpha:float:...` to 0 in a PARTICLES.mnu blob."""
    lines = data.splitlines(keepends=True)
    out = []
    changed = False
    for line in lines:
        eol = b"\r\n" if line.endswith(b"\r\n") else (b"\n" if line.endswith(b"\n") else b"")
        body = line[:-len(eol)] if eol else line
        parts = body.split(b":")
        if len(parts) == 3 and parts[0].strip().lower() == b"global alpha":
            new_line = parts[0] + b":" + parts[1] + b":0" + eol
            if new_line != line:
                changed = True
            out.append(new_line)
        else:
            out.append(line)
    return b"".join(out), changed


def patch_glare_source_fc2(data: bytes, value: float = 12.0) -> bytes:
    """Patch RSX half-swapped constant fc[2].x (63.75 at 0x300) in 0.90 GlareSource.fpo."""
    if len(data) != 1168 or data[0x300:0x304] != b"\x00\x00\x42\x7f":
        raise ValueError(
            f"Unexpected 0.90 GlareSource.fpo layout (len={len(data)}, 0x300={data[0x300:0x304].hex()})"
        )
    bits = struct.unpack(">I", struct.pack(">f", value))[0]
    rsx_word = ((bits & 0xFFFF) << 16) | (bits >> 16)
    out = bytearray(data)
    struct.pack_into(">I", out, 0x300, rsx_word)
    return bytes(out)


def read_base_qrc(args: argparse.Namespace, zx) -> tuple[bytes, str]:
    if args.base_pup:
        if not args.keys:
            sys.exit("error: --base-pup requires --keys (or ZRN_XMB_KEYS env var)")
        files = zx.unpack_pup(str(args.base_pup), zx.load_keys(args.keys), lambda n: n == "vsh/resource/qgl/lines.qrc")
        qrc = files.get("vsh/resource/qgl/lines.qrc")
        if qrc is None:
            sys.exit("error: vsh/resource/qgl/lines.qrc not found in PUP")
        return qrc, str(args.base_pup)
    return args.base_qrc.read_bytes(), str(args.base_qrc)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--base-qrc", type=pathlib.Path, default=DEFAULT_BASE_QRC,
                     help="Retail target firmware lines.qrc (default: extracted 4.92 lines.qrc)")
    src.add_argument("--base-pup", type=pathlib.Path,
                     help="Target firmware PS3UPDAT.PUP (requires --keys)")
    ap.add_argument("--keys", default=None, help="RPCS3 key_vault.h or JSON key file for --base-pup")
    ap.add_argument("--version-label", default="4.93", help="Output folder label (default: 4.93)")
    ap.add_argument("--hfw-7z", type=pathlib.Path, default=DEFAULT_HFW_7Z)
    ap.add_argument("--fw090-zip", type=pathlib.Path, default=DEFAULT_FW090_ZIP)
    ap.add_argument("--zrn-extract", type=pathlib.Path, default=DEFAULT_ZRN_EXTRACT)
    ap.add_argument("--stock-rco", type=pathlib.Path, default=None,
                    help="Optional target-firmware retail custom_render_plugin.rco to inspect")
    ap.add_argument("--glare-variants", action="store_true",
                    help="Also write variants swapping 0.90 GlareSourcePre/GlareSource (fc[2]=12.0, 8.0, and raw 63.75)")
    ap.add_argument("--no-sparkles", action="store_true",
                    help="Also write lines-hybrid-090-glare-fc12-no-sparkles.qrc (global alpha:0 in all PARTICLES.mnu)")
    ap.add_argument("--fw280-logo", type=pathlib.Path, default=DEFAULT_FW280_LOGO,
                    help="Crisp 2.80 tex_scelogo PNG to embed into coldboot.raf (default: 2.80-sce-logo/fw280_tex_scelogo_1024x64.png)")
    ap.add_argument("--keep-090-logo", action="store_true",
                    help="Keep original softer 0.90 coldboot.raf instead of replacing with --fw280-logo")
    ap.add_argument("--gb5-hdr-tweak", action="store_true",
                    help="Apply ztXMB gameboot5/HDR.mnu glare tweak (GLARE LEVEL 2.8, THRESH 0.12, RAD R 2.4)")
    ap.add_argument("-o", "--out-dir", type=pathlib.Path,
                    default=pathlib.Path(__file__).resolve().parent / "ps3-090-pack-out")
    args = ap.parse_args()

    zx = load_zx(args.zrn_extract)
    if args.keys is None:
        import os
        args.keys = os.environ.get("ZRN_XMB_KEYS")

    base_qrc, base_desc = read_base_qrc(args, zx)
    base_files = zx.qrc_files(base_qrc)

    # Round-trip sanity check on unmodified base QRC.
    rt_qrc, rt_changed = repack_qrc(base_qrc, {})
    rt_files = zx.qrc_files(rt_qrc)
    assert not rt_changed and rt_files == base_files, "QRC round-trip verification failed!"
    assert unpack_qrc_bytes(rt_qrc) == unpack_qrc_bytes(base_qrc), "QRCF bytes changed on no-op repack!"

    hfw_qrc = load_hfw_member(args.hfw_7z, HFW_QRC_MEMBER, HFW_QRC_LOCAL)
    hfw_files = zx.qrc_files(hfw_qrc)

    replacements: dict[str, bytes] = {}
    typo_fixed = False
    for name in sorted(base_files):
        if name.startswith(BOOT_OVERRIDE_PREFIXES) and name in hfw_files:
            blob = hfw_files[name]
            if name == "override/gameboot4/LINE1.mnu":
                blob, typo_fixed = patch_gb4_typo(blob)
            if args.gb5_hdr_tweak and name == "override/gameboot5/HDR.mnu":
                blob = patch_gb5_hdr(blob)
            replacements[name] = blob

    hybrid_qrc, changed = repack_qrc(base_qrc, replacements)
    hybrid_files = zx.qrc_files(hybrid_qrc)
    for k, v in base_files.items():
        if k in replacements:
            assert hybrid_files[k] == replacements[k], f"Mismatch on replaced {k}"
        else:
            assert hybrid_files[k] == v, f"Unexpected change on retail entry {k}"

    out_root = args.out_dir / args.version_label
    res_dir = out_root / "dev_blind/vsh/resource"
    qgl_dir = res_dir / "qgl"
    var_dir = out_root / "variants"
    qgl_dir.mkdir(parents=True, exist_ok=True)
    var_dir.mkdir(parents=True, exist_ok=True)

    (qgl_dir / "lines.qrc").write_bytes(hybrid_qrc)

    glare_info = []
    if args.glare_variants:
        gpre = hfw_files["lib/glutils/GlareSourcePre.fpo"]
        graw = hfw_files["lib/glutils/GlareSource.fpo"]
        gfc12 = patch_glare_source_fc2(graw, 12.0)
        gfc8 = patch_glare_source_fc2(graw, 8.0)
        for vname, gsrc in (("lines-hybrid-090-glare-fc12.qrc", gfc12),
                            ("lines-hybrid-090-glare-fc8.qrc", gfc8),
                            ("lines-hybrid-090-glare-raw.qrc", graw)):
            grep = dict(replacements)
            grep["lib/glutils/GlareSourcePre.fpo"] = gpre
            grep["lib/glutils/GlareSource.fpo"] = gsrc
            if "override/gameboot5/HDR.mnu" in grep and not vname.endswith("raw.qrc"):
                grep["override/gameboot5/HDR.mnu"] = patch_gb5_hdr(grep["override/gameboot5/HDR.mnu"])
            g_qrc, g_changed = repack_qrc(base_qrc, grep)
            g_files = zx.qrc_files(g_qrc)
            assert g_files["lib/glutils/GlareSourcePre.fpo"] == gpre
            assert g_files["lib/glutils/GlareSource.fpo"] == gsrc
            (var_dir / vname).write_bytes(g_qrc)
            glare_info.append(f"Wrote variants/{vname} ({len(g_qrc)} B, sha256:{sha16(g_qrc)}, changed={len(g_changed)})")
            if vname == "lines-hybrid-090-glare-fc12.qrc":
                (qgl_dir / "lines.qrc").write_bytes(g_qrc)

    if args.no_sparkles:
        ns_rep = dict(replacements)
        ns_rep["lib/glutils/GlareSourcePre.fpo"] = hfw_files["lib/glutils/GlareSourcePre.fpo"]
        ns_rep["lib/glutils/GlareSource.fpo"] = patch_glare_source_fc2(hfw_files["lib/glutils/GlareSource.fpo"], 12.0)
        if "override/gameboot5/HDR.mnu" in ns_rep:
            ns_rep["override/gameboot5/HDR.mnu"] = patch_gb5_hdr(ns_rep["override/gameboot5/HDR.mnu"])
        p_patched = 0
        for name in sorted(base_files):
            if name.endswith("PARTICLES.mnu"):
                src_blob = ns_rep.get(name, base_files[name])
                patched, did = patch_no_sparkles(src_blob)
                if did:
                    ns_rep[name] = patched
                    p_patched += 1
        ns_qrc, ns_changed = repack_qrc(base_qrc, ns_rep)
        ns_files = zx.qrc_files(ns_qrc)
        for name, blob in ns_files.items():
            if name.endswith("PARTICLES.mnu"):
                for ln in blob.decode("utf-8", "replace").splitlines():
                    if ln.lower().startswith("global alpha:"):
                        val = float(ln.split(":", 2)[2])
                        assert val == 0.0, f"Sparkle alpha still non-zero in {name}: {ln}"
        vname = "lines-hybrid-090-glare-fc12-no-sparkles.qrc"
        (var_dir / vname).write_bytes(ns_qrc)
        glare_info.append(
            f"Wrote variants/{vname} ({len(ns_qrc)} B, sha256:{sha16(ns_qrc)}, "
            f"particles_zeroed={p_patched}, changed={len(ns_changed)})"
        )

    # Copy cross-version 0.90 coldboot/gameboot media (NO game_ext_plugin.sprx!).
    # Rebuild coldboot.raf with the crisp 2.80 SCE logo unless --keep-090-logo is set.
    copied_media = []
    if args.fw090_zip.is_dir():
        for member in CROSS_VERSION_090_FILES:
            blob = (args.fw090_zip / pathlib.Path(member).name).read_bytes()
            if member.endswith("coldboot.raf") and not args.keep_090_logo and args.fw280_logo.exists():
                (var_dir / "coldboot-090-orig.raf").write_bytes(blob)
                blob = rebuild_coldboot_raf_with_logo(zx, blob, args.fw280_logo)
            dest = out_root / member
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(blob)
            copied_media.append((pathlib.Path(member).name, len(blob), sha16(blob)))
    else:
        with zipfile.ZipFile(args.fw090_zip) as z:
            for member in CROSS_VERSION_090_FILES:
                blob = z.read(member)
                if member.endswith("coldboot.raf") and not args.keep_090_logo and args.fw280_logo.exists():
                    (var_dir / "coldboot-090-orig.raf").write_bytes(blob)
                    blob = rebuild_coldboot_raf_with_logo(zx, blob, args.fw280_logo)
                dest = out_root / member
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(blob)
                copied_media.append((pathlib.Path(member).name, len(blob), sha16(blob)))

    rco_note = "not supplied (extract target-firmware custom_render_plugin.rco to patch AnimTree safely)"
    rco_summary_lines = []
    if args.stock_rco:
        stock_rco_bytes = args.stock_rco.read_bytes()
        rco_note = inspect_rco(zx, args.stock_rco)
        # Verify byte-identical no-op round-trip on stock RCO.
        rt_rco = patch_rco_anims(zx, stock_rco_bytes, {})
        assert rt_rco == stock_rco_bytes, "RCO no-op round-trip mismatch!"
        og_src = load_hfw_member(args.hfw_7z, HFW_RCO_OG_MEMBER, HFW_RCO_OG_LOCAL)
        norm_src = load_hfw_member(args.hfw_7z, HFW_RCO_NORMAL_MEMBER, HFW_RCO_NORMAL_LOCAL)
        rco_variants = {
            "default-gameboot": patch_rco_anims(zx, stock_rco_bytes, {
                "anim_coldboot2": (og_src, "anim_coldboot2"),
            }),
            "090-og": patch_rco_anims(zx, stock_rco_bytes, {
                "anim_coldboot2": (og_src, "anim_coldboot2"),
                "anim_gameboot": (og_src, "anim_gameboot"),
            }),
            "090-normal": patch_rco_anims(zx, stock_rco_bytes, {
                "anim_coldboot2": (norm_src, "anim_coldboot2"),
                "anim_gameboot": (norm_src, "anim_gameboot"),
            }),
        }
        rco_out_dir = var_dir / "rco"
        for vname, vbytes in rco_variants.items():
            # Verify parsed structure preserves all stock pages/anims/images.
            parsed_stock = zx.RCO(stock_rco_bytes)
            parsed_new = zx.RCO(vbytes)
            assert [p["label"] for p in parsed_new.table("object")] == [p["label"] for p in parsed_stock.table("object")]
            assert [a["label"] for a in parsed_new.table("anim")] == [a["label"] for a in parsed_stock.table("anim")]
            assert [i["label"] for i in parsed_new.table("image")] == [i["label"] for i in parsed_stock.table("image")]
            vdir = rco_out_dir / vname
            vdir.mkdir(parents=True, exist_ok=True)
            (vdir / "custom_render_plugin.rco").write_bytes(vbytes)
            rco_summary_lines.append(
                f"  - variants/rco/{vname}/custom_render_plugin.rco  {len(vbytes):>6} B  sha256:{sha16(vbytes)}"
            )
        # Put default-gameboot as the default in dev_blind/vsh/resource/
        (res_dir / "custom_render_plugin.rco").write_bytes(rco_variants["default-gameboot"])

    readme = [
        f"Hybrid 0.90 -> {args.version_label} PS3 Boot/Wave Package",
        "=" * 56,
        "",
        f"Base lines.qrc : {base_desc}",
        f"Base size/hash : {len(base_qrc)} B, sha256:{sha16(base_qrc)}",
        f"Output lines   : dev_blind/vsh/resource/qgl/lines.qrc ({len(hybrid_qrc)} B, sha256:{sha16(hybrid_qrc)})",
        f"Entries changed: {len(changed)} (boot/gameboot overrides only; gameboot4 401.817] fixed: {typo_fixed})",
        f"gb5 HDR tweak  : {args.gb5_hdr_tweak}",
        f"stock RCO      : {rco_note}",
        "",
        "Changed entries in lines.qrc:",
        *[f"  - {k}" for k in changed],
        "",
        "Kept untouched from retail lines.qrc:",
        "  - All shaders (lib/glutils/*, lib/moyou/*)",
        "  - All 24 month_bg DDS gradients (fixes solid-black monthly colors)",
        "  - Base BACKGROUND.mnu, PARTICLES.mnu (global alpha: 1 sparkles), HDR.mnu, LINE1.mnu",
        "  - override/{day,night,yoake,higure,black,bright,initial_setting,music_1,welcome_1,welcome_2}/*",
        "  - spurs/moyou/spline/spline.elf",
        "",
        "Cross-version 0.90 media copied:",
        *[f"  - {name:24s} {sz:>7} B  sha256:{h}" for name, sz, h in copied_media],
        "",
        *(["Firmware-matched custom_render_plugin.rco variants (stock pages/blur/anim_coldboot preserved):",
           *rco_summary_lines,
           "  (dev_blind/vsh/resource/custom_render_plugin.rco defaults to default-gameboot)",
           ""] if rco_summary_lines else []),
        "IMPORTANT — intentionally NOT bundled:",
        "  - game_ext_plugin.sprx: Firmware 0.90.zip contains a 4.80-4.84 CFW build.",
        "    Do NOT install it on 4.85-4.92 CFW or HFW/HEN (causes crashes/soft-bricks).",
        "    Use a firmware-matched patched game_ext_plugin.sprx (or CFW/Cobra option).",
        "  - custom_render_plugin.rco: 0.90 Port to 4.89 HFW removes `blur` and `anim_coldboot`",
        "    which are present on 4.92. Decompile your target firmware's own stock",
        "    custom_render_plugin.rco with RCOMage and patch ONLY anim_coldboot2 / anim_gameboot",
        "    (default, 0.90 OG, or 0.90 Normal) instead of swapping the entire .rco.",
        "",
        "Always back up /dev_flash/vsh/resource/ before copying, and test in RPCS3",
        "Boot VSH/XMB first before touching real PS3 hardware.",
        "",
    ]
    (out_root / "README.txt").write_text("\n".join(readme), encoding="utf-8")

    print(f"OK: {out_root}")
    print(f"  base lines.qrc : {len(base_qrc)} B  sha256:{sha16(base_qrc)}")
    print(f"  hybrid lines   : {len(hybrid_qrc)} B  sha256:{sha16(hybrid_qrc)}  ({len(changed)} entries changed, typo_fixed={typo_fixed})")
    for ln in glare_info:
        print(" ", ln)
    if rco_summary_lines:
        print("  rco variants   : 3 built (no-op round-trip byte-identical, all stock pages/anims/images preserved)")
        for ln in rco_summary_lines:
            print("  " + ln)
    print(f"  media copied   : {len(copied_media)} files (no game_ext_plugin.sprx)")
    print(f"  verified       : QRCF no-op round-trip byte-identical; all {len(base_files) - len(replacements)} retail entries untouched")


if __name__ == "__main__":
    main()
