#!/usr/bin/env python3
"""Memento — Duel Links Overlay v1.9.

Overlay combo guide Yu-Gi-Oh! Duel Links (Steam, mode Windowed) untuk deck
Memento. Jendela kecil always-on-top yang mengambang di atas game.

Bukan inject / bukan pembaca state game: user memilih kartu tangan/GY
secara manual lewat gambar kartu, dan mengikuti combo langkah demi langkah.
GY + tangan yang ditampilkan mengikuti state langkah combo itu (dari
simulator.py — combo_states.json), ditambah kartu yang dibuang pakai Skill
dan tanda manual. Hotkey F8 / Esc hanya bekerja saat overlay sedang fokus
(tanpa global hook, supaya tidak memicu antivirus). Lihat README.md untuk
keterbatasan lengkap.
"""

import json
import os
import sys

from adaptive_combo import (
    build_realtime_combo,
    build_realtime_disruption,
    calculate_hand_combos,
)

from PySide6.QtCore import Qt, QEvent, QPoint, QSize
from PySide6.QtGui import QAction, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPlainTextEdit,
    QPushButton, QScrollArea, QSizePolicy, QSlider, QSystemTrayIcon,
    QTabWidget, QTextEdit, QToolButton, QVBoxLayout, QWidget, QLineEdit,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
COMBOS_FILE = os.path.join(BASE_DIR, "combos_memento.json")
DECKLIST_FILE = os.path.join(BASE_DIR, "decklist_memento.txt")
SETTINGS_FILE = os.path.join(BASE_DIR, "overlay_settings.json")
STATES_FILE = os.path.join(BASE_DIR, "combo_states.json")
DISRUPTIONS_FILE = os.path.join(BASE_DIR, "disruptions.json")

# Palet Senja — konsisten dengan selera user (oranye hangat di atas charcoal).
CLR_BG = "#141210"
CLR_SURFACE = "#1E1A16"
CLR_SURFACE2 = "#27211B"
CLR_BORDER = "#332A21"
CLR_TEXT = "#F5EFE8"
CLR_MUTED = "#B8AFA3"
CLR_ACCENT = "#FF8A3D"
CLR_ACCENT_HOVER = "#FF9A58"
CLR_ACCENT_INK = "#2A1503"
CLR_GREEN = "#3DDC84"
CLR_RED = "#FF6B5E"
CLR_YELLOW = "#FFD166"   # kuning (seksi "Kurang 1 Kartu", v1.9.1)

# Warna badge aksi di strip kartu langkah (v1.5).
ACTION_COLORS = {
    "buang": "#FF6B5E",      # merah
    "summon": "#3DDC84",     # hijau
    "hancurkan": "#FF8A3D",  # oranye
    "cari": "#4C8DFF",       # biru
    "kirim": "#FFD166",      # kuning
    "aktifkan": "#B388FF",   # ungu
    "set": "#8A8178",        # abu-abu
    "revive": "#2EC4B6",     # teal
    "banish": "#F78FB3",     # pink
    "draw": "#9ECBFF",       # biru muda
}
ACTION_COLOR_DEFAULT = "#8A8178"
# Lebar thumbnail kartu langkah (px); tinggi mengikuti rasio kartu 420:613.
CARD_THUMB_W = 76


def _badge_colors(aksi):
    """Warna (background, teks) badge aksi. Teks gelap untuk badge terang."""
    bg = ACTION_COLORS.get(aksi, ACTION_COLOR_DEFAULT)
    fg = "#2A1503" if aksi in ("summon", "kirim", "draw", "revive") else "#FFFFFF"
    return bg, fg

# ---------- Pemilih kartu bergambar (v1.8) ----------
# Daftar kartu yang bisa ditandai (dulu chip teks Quick-Pick, dari daftar
# templates — semua ada gambarnya di card_templates/).
PICK_CARD_NAMES = [
    "Mementotlan Angwitch", "Mementotlan Tatsunootoshigo",
    "Mementotlan Dark Blade", "Mementotlan Goblin", "Mementotlan Mace",
    "Mementotlan Shleepy", "Mementotlan Ghattic", "Mementotlan Akihiron",
    "Mementotlan Fusion", "Mementomictlan", "Mementotlan Bone Party",
    "Lightning Storm", "Forbidden Droplet", "Mementotlan Cranium Burst",
    "Droll & Lock Bird", "Kumongous, the Sticky String Kaiju",
    "Spiritualism", "Book of Eclipse",
    "Mementomictlan Tecuhtlica - Creation King",
    "Mementoal Tecuhtlica - Combined Creation", "Mementotlan Twin Dragon",
    "Mementotlan-Horned Dragon", "I:P Masquerena", "S:P Little Knight",
    "Knightmare Phoenix", "Knightmare Unicorn", "Cosmic Cyclone",
    "Chain Close", "Santa Claws",
]
PICK_THUMB_W = 48      # lebar thumbnail pemilih (px) — kecil saja (v1.8)
PICK_COLS = 4
CLR_GY = "#B388FF"     # highlight kartu yang ditandai di GY (ungu)
CLR_GY_INK = "#241A33"
RECOVERY_ID = "kalau-combo-diganggu-recovery"
SKILL_MAX_PER_DUEL = 2
# Spell/Trap "Memento" (untuk efek GY Mementomictlan: Set 1 S/T dari GY).
MEMENTO_ST_NAMES = {
    "Mementotlan Fusion", "Mementotlan Bone Party", "Mementomictlan",
    "Mementotlan Cranium Burst",
}


def is_memento_name(name):
    """Apakah kartu ini kartu 'Memento' (nama mengandung 'Memento')."""
    return "memento" in name.lower()


def recovery_plays(hand_names, gy_names):
    """Hitung play recovery dari tangan + GY gabungan (fungsi murni, bisa
    di-unit-test tanpa Qt).

    Syarat memakai teks efek yang sudah terverifikasi. Kalau suatu syarat
    bergantung pada RIWAYAT duel (bukan cuma state tangan+GY), play itu
    berstatus "cek" — syaratnya ditulis jujur, JANGAN diasumsikan terpenuhi.

    Return (counts, plays):
      counts = {"gy_memento": int, "combined_memento": int}
      plays = [{"name": str, "status": "bisa"|"belum"|"cek", "detail": str}]
    """
    hand = list(hand_names)
    gy = list(gy_names)
    gy_memento = sorted({n for n in gy if is_memento_name(n)})
    combined_memento = sorted({n for n in hand + gy if is_memento_name(n)})
    counts = {"gy_memento": len(gy_memento),
              "combined_memento": len(combined_memento)}
    plays = []
    cc = "Mementoal Tecuhtlica - Combined Creation"
    if cc in hand or cc in gy:
        others = [n for n in combined_memento if n != cc]
        if len(others) >= 5:
            plays.append({
                "name": "Combined Creation — SS dari tangan/GY",
                "status": "bisa",
                "detail": "Shuffle 5 nama beda (%s) ke Deck, "
                          "SS Combined Creation 5000/5000."
                          % ", ".join(others[:5])})
        else:
            plays.append({
                "name": "Combined Creation — SS dari tangan/GY",
                "status": "belum",
                "detail": "Kurang %d nama (punya %d/5 nama beda "
                          "di tangan+GY)." % (5 - len(others), len(others))})
    horned = "Mementotlan-Horned Dragon"
    if horned in hand:
        if len(gy_memento) >= 3:
            plays.append({
                "name": "Horned Dragon — SS dari tangan",
                "status": "bisa",
                "detail": "GY berisi %d nama Memento (syarat: 3+)."
                          % len(gy_memento)})
        else:
            plays.append({
                "name": "Horned Dragon — SS dari tangan",
                "status": "belum",
                "detail": "Kurang %d nama di GY (punya %d/3)."
                          % (3 - len(gy_memento), len(gy_memento))})
    if "Mementotlan Fusion" in gy:
        plays.append({
            "name": "Mementotlan Fusion (di GY) — efek GY",
            "status": "bisa",
            "detail": "Banish Fusion dari GY, hancurkan 1 monster sendiri "
                      "di field, add 1 Spell/Trap Memento dari Deck. "
                      "(Butuh 1 monster di field.)"})
    if "Mementomictlan" in gy:
        targets = [n for n in gy
                   if n in MEMENTO_ST_NAMES and n != "Mementomictlan"]
        if targets:
            plays.append({
                "name": "Mementomictlan (di GY) — End Phase Set",
                "status": "bisa",
                "detail": "End Phase: Set %s dari GY."
                          % ", ".join(sorted(set(targets)))})
        else:
            plays.append({
                "name": "Mementomictlan (di GY) — End Phase Set",
                "status": "belum",
                "detail": "Butuh Spell/Trap Memento di GY untuk di-Set."})
    if "Mementotlan Ghattic" in gy:
        plays.append({
            "name": "Ghattic (di GY) — revive sendiri",
            "status": "cek",
            "detail": "HANYA kalau tadi terkirim ke GY oleh efek MONSTER "
                      "Memento (bukan efek Spell seperti Fusion). Overlay "
                      "tidak tahu riwayatnya — cek sendiri."})
    if "Mementotlan Shleepy" in hand:
        plays.append({
            "name": "Shleepy (di tangan) — SS dari tangan",
            "status": "cek",
            "detail": "HANYA kalau ada monster sendiri yang hancur oleh "
                      "efek kartu turn ini."})
    if "Mementotlan Bone Party" in hand:
        monsters = [n for n in hand
                    if is_memento_name(n) and n not in MEMENTO_ST_NAMES]
        if monsters:
            plays.append({
                "name": "Bone Party (di tangan)",
                "status": "bisa",
                "detail": "Hancurkan %s (di tangan), ambil monster "
                          "Memento nama beda dari Deck ke tangan, atau "
                          "SS dalam Defense Position."
                          % ", ".join(sorted(set(monsters)))})
        else:
            plays.append({
                "name": "Bone Party (di tangan)",
                "status": "belum",
                "detail": "Butuh 1 monster Memento di tangan/field untuk "
                          "dihancurkan. (Field tidak terlacak — kalau ada "
                          "monster Memento di field, tetap bisa.)"})
    if "Mementotlan Akihiron" in gy:
        plays.append({
            "name": "Akihiron (di GY) — SS sendiri",
            "status": "cek",
            "detail": "HANYA kalau ada monster Memento di tangan/field "
                      "yang hancur saat Akihiron di GY."})
    return counts, plays


# ---------- Evaluator "Bisa Jalan" (v1.9.1) ----------
# Syarat tiap combo ada di field `butuh` combos_memento.json — diturunkan
# dari starting hand simulator.py (SETUPS), BUKAN dari teks `starter`
# (teks itu deskripsi bebas, mis. OTK menyebut "Kaiju" yang tidak ada di
# line sim). Kartu yang dicari dari Deck di tengah line (mis. Fusion
# dicari Mace) BUKAN syarat. Combo situasional (Disruption, Recovery)
# dilewati — keduanya bukan combo tangan.
# Skor endboard = jumlah piece kunci di state akhir sim
# (monster di field + Field Spell + set Spell/Trap), dihitung dari
# combo_states.json kalau ada, kalau tidak pakai field `skor_endboard`.
ENDBOARD_SHORT = {
    "Mementomictlan Tecuhtlica - Creation King": "King",
    "S:P Little Knight": "S:P",
    "Mementoal Tecuhtlica - Combined Creation": "CC",
    "Lyrilusc - Ensemblue Robin": "Robin",
    "Number 60: Dugares the Timeless": "Dugares",
    "Mementotlan Akihiron": "Akihiron",
}
OTK_ID = "otk-going-second-combined-creation"


def skor_endboard(combo, states=None):
    """Jumlah piece kunci endboard: monster field + Field Spell + set S/T."""
    if states:
        steps = states.get(combo["id"])
        if steps:
            final = steps[-1]
            return (len(final.get("field", []))
                    + (1 if final.get("field_spell") else 0)
                    + len(final.get("field_st", [])))
    return int(combo.get("skor_endboard", 0))


def ringkasan_endboard(combo, states=None):
    """Ringkasan endboard dari state akhir sim, mis.
    'King + S:P + CC + Mementomictlan + 3 set'."""
    if states:
        steps = states.get(combo["id"])
        if steps:
            final = steps[-1]
            parts = [ENDBOARD_SHORT.get(m, m)
                     for m in final.get("field", [])]
            if final.get("field_spell"):
                parts.append("Mementomictlan")
            nset = len(final.get("field_st", []))
            if nset:
                parts.append("%d set" % nset)
            return " + ".join(parts) if parts else "-"
    return combo.get("end_board", "-")


def evaluasi_tangan(hand_names, combos, states=None):
    """Evaluasi tangan yang ditandai terhadap semua combo tangan.

    Return list dict {combo, status, missing, skor, ringkasan}, terurut:
    BISA dulu (skor endboard tertinggi, lalu langkah paling sedikit),
    lalu KURANG 1, lalu TIDAK BISA. Status:
      BISA      = semua syarat `butuh` ada di tangan
      KURANG 1  = tepat 1 syarat kurang (namanya disebut di `missing`)
      TIDAK BISA = 2+ syarat kurang
    `butuh_any` (kalau ada) berarti "salah satu dari" — terpenuhi kalau
    minimal 1 di antaranya ada di tangan; kalau tidak ada satupun, itu
    dihitung 1 syarat kurang. Saat ini tidak ada combo yang memakai
    butuh_any: varian alternatif di teks `starter` (mis. enabler Robin
    "Angwitch / Dark Blade / Bone Party") TIDAK terverifikasi simulator
    — line yang terverifikasi hanya memakai Angwitch.
    """
    hand = set(hand_names)
    hasil = []
    for combo in combos:
        if combo.get("situasional"):
            continue
        missing = [c for c in combo.get("butuh", []) if c not in hand]
        any_opts = list(combo.get("butuh_any") or [])
        if any_opts and not any(o in hand for o in any_opts):
            missing.append("salah satu dari: " + " / ".join(any_opts))
        if not missing:
            status = "BISA"
        elif len(missing) == 1:
            status = "KURANG 1"
        else:
            status = "TIDAK BISA"
        hasil.append({
            "combo": combo,
            "status": status,
            "missing": missing,
            "skor": skor_endboard(combo, states),
            "ringkasan": ringkasan_endboard(combo, states),
        })
    urutan = {"BISA": 0, "KURANG 1": 1, "TIDAK BISA": 2}
    hasil.sort(key=lambda r: (urutan[r["status"]], -r["skor"],
                              len(r["missing"]),
                              len(r["combo"]["steps"]),
                              r["combo"]["nama"]))
    return hasil


def load_combo_states():
    """Muat combo_states.json (state per langkah dari simulator.py).

    Kalau file tidak ada / rusak, kembalikan {} — overlay tetap jalan
    dengan tanda manual saja (jangan crash).
    """
    try:
        with open(STATES_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001 - fallback ke tanda manual
        return {}


def load_disruptions():
    """Muat disruptions.json (respons gangguan per langkah, v1.9).

    Return dict {(combo_id, step_index): [entri, ...]}. File memakai
    bentuk {"entries": [...]}; bentuk list polos juga diterima.
    Kalau file tidak ada / rusak, kembalikan {} — panel gangguan
    tidak pernah muncul, overlay tetap jalan seperti v1.8.
    """
    try:
        with open(DISRUPTIONS_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:  # noqa: BLE001 - panel gangguan tidak muncul
        return {}
    entries = data.get("entries") if isinstance(data, dict) else data
    if not isinstance(entries, list):
        return {}
    out = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        combo_id = entry.get("combo_id")
        step_index = entry.get("step_index")
        if not isinstance(combo_id, str) or not isinstance(step_index, int):
            continue
        out.setdefault((combo_id, step_index), []).append(entry)
    return out

THEME_QSS = """
QMainWindow, QWidget { background: %s; color: %s; }
QTabWidget::pane { border: 1px solid %s; border-radius: 8px;
    background: %s; }
QTabBar::tab { background: %s; color: %s; padding: 6px 12px;
    border: 1px solid %s; border-bottom: none;
    border-top-left-radius: 6px; border-top-right-radius: 6px; }
QTabBar::tab:selected { background: %s; color: %s; }
QPushButton { background: %s; color: %s; border: 1px solid %s;
    border-radius: 6px; padding: 5px 10px; }
QPushButton:hover { background: %s; }
QPushButton:checked { background: %s; color: %s; }
QPushButton:disabled { color: %s; }
QLineEdit { background: %s; color: %s; border: 1px solid %s;
    border-radius: 6px; padding: 6px 8px; }
QListWidget { background: %s; border: 1px solid %s; border-radius: 6px;
    outline: none; }
QListWidget::item { padding: 6px 8px; border-radius: 4px; }
QListWidget::item:selected { background: %s; color: %s; }
QTextEdit, QPlainTextEdit { background: %s; border: 1px solid %s;
    border-radius: 6px; color: %s; }
QSlider::groove:horizontal { background: %s; height: 4px; border-radius: 2px; }
QSlider::handle:horizontal { background: %s; width: 14px; height: 14px;
    margin: -5px 0; border-radius: 7px; }
QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: %s; border-radius: 5px; }
QScrollBar:horizontal { height: 0px; }
""" % (
    CLR_BG, CLR_TEXT,
    CLR_BORDER, CLR_SURFACE,
    CLR_SURFACE2, CLR_MUTED, CLR_BORDER,
    CLR_SURFACE, CLR_ACCENT,
    CLR_SURFACE2, CLR_TEXT, CLR_BORDER,
    CLR_BORDER,
    CLR_ACCENT, CLR_ACCENT_INK,
    CLR_MUTED,
    CLR_SURFACE, CLR_TEXT, CLR_BORDER,
    CLR_SURFACE, CLR_BORDER,
    CLR_ACCENT, CLR_ACCENT_INK,
    CLR_SURFACE, CLR_BORDER, CLR_TEXT,
    CLR_BORDER,
    CLR_ACCENT,
    CLR_BORDER,
)

# Glosarium peran tiap kartu Memento (1-2 kalimat per kartu).
CARDS = {
    "Mementotlan Angwitch": "Starter terbaik. Mencari 1 kartu Memento saat di-summon dan me-recycle nama-nama Memento — alur utama selalu mulai dari sini kalau ada di tangan.",
    "Mementotlan Dark Blade": "Starter 1 kartu. Simpan efeknya sampai akhir combo — efeknya netral body (hancurkan 1, SS 1); body tambahannya datang dari trigger monster yang dihancurkan. Kombinasikan dengan Tatsunootoshigo / Bone Party untuk I:P.",
    "Mementotlan Goblin": "Starter 1 kartu. Hancurkan 1 monster Memento yang kamu kontrol, lalu kirim sampai 2 kartu Memento nama beda dari Deck ke GY — mis. Mementotlan Fusion supaya efek GY-nya bisa dipakai. Bukan starter bagus kalau Ghattic sudah di tangan.",
    "Mementotlan Tatsunootoshigo": "Extender utama. Mengirim kartu-kartu Memento dari Deck ke GY — pilih kiriman Ghattic+Shleepy (Ghattic langsung revive, tapi dia tetap DARK jadi tidak sepenuhnya aman dari Bystial) atau Mace+Goblin+Ghattic (maksimal). Total Level kiriman tidak boleh melebihi Level monster yang dihancurkan.",
    "Mementotlan Mace": "Starter 1 kartu terlemah kalau sendirian, lebih bagus sebagai combo 2 kartu. Mencari 1 kartu 'Memento' apa saja dari Deck (biasanya Fusion / field spell).",
    "Mementotlan Shleepy": "Extension dan material fusi. Difusi dengan Ghattic menjadi Twin Dragon (2 material). Efek Fusion Summon-nya saat di-summon adalah jalan pintas Fusion yang benar.",
    "Mementotlan Ghattic": "Mengambil 1 kartu Memento dari GY saat di-summon, dan bisa revive sendiri kalau dikirim ke GY oleh efek monster 'Memento'. Dia DARK — tidak aman dari Bystial.",
    "Mementotlan Akihiron": "Recovery GY + direct attack. Efeknya (hanya di turn dia di-Normal/Special Summon) membuat monster Memento Level 9+ bisa direct attack — kunci finisher OTK Combined Creation. Dia TIDAK punya efek banish dari GY.",
    "Mementotlan Horned Dragon": "Monster efek Main Deck (DARK Level 8, 2850/2350), BUKAN Extra Deck. Kalau GY ada 3+ monster Memento nama beda, bisa di-SS dari tangan sebagai body besar. Dia TIDAK punya efek Fusion Summon — efek keduanya: kalau dia di field dihancurkan oleh efek kartu, hancurkan 3 kartu face-up di field (termasuk 1 kartu 'Memento' yang kamu kontrol).",
    "Mementotlan Bone Party": "Extender kunci. Menambah body di field dan membantu menghindari targeted disruption lawan.",
    "Mementotlan Fusion": "Fusion Spell. Kalau ada monster milikmu yang hancur oleh efek kartu turn ini, bisa memakai monster 'Memento' dari GY sebagai material (material GY di-shuffle ke Deck). Efek GY: banish diri + hancurkan 1 monster apa saja yang kamu kontrol untuk add Spell/Trap Memento.",
    "Mementomictlan": "Field Spell. Saat monster Memento hancur, memanggil Memento level lebih rendah dari tangan/GY; efek Battle Phase membantu OTK; me-recycle Spell/Trap.",
    "Mementotlan Cranium Burst": "Trap (1x) bareng Chain Close 3x. Di-set sebagai disruption / follow-up dari combo going-first.",
    "Number 60: Dugares the Timeless": "Xyz Rank 4 dari 2 Dark Blade (Level 4). Detach 2 material, pilih 1 dari 3 efek: (1) skip Draw Phase berikut + draw 2 + discard 1; (2) skip Main Phase 1 turn berikut + SS 1 monster dari GY dalam Defense; (3) skip Battle Phase turn berikut + gandakan ATK 1 monster. Line Dugares → Robin (combo #8) pakai efek ke-2 untuk SS Goblin dari GY.",
    "Santa Claws": "Kaiju going-second (1x). Special Summon ke field lawan dengan mengorbankan 1 monster mereka; lawan draw 1 kartu di End Phase — pakai saat keuntungannya lebih besar dari draw itu.",
    "Cosmic Cyclone": "Quick-Play Spell (2x). Bayar 1000 LP, banish 1 Spell/Trap lawan — bersihkan backrow sebelum combo jalan.",
    "Chain Close": "Normal Trap (3x, menurut DLM). Aktif hanya saat ada kartu hancur dan terkirim dari field ke GY — turn itu, lawan tidak bisa mengaktifkan Spell/Trap, dan tidak ada yang bisa di-chain ke aktivasinya.",
    "Lyrilusc - Ensemblue Robin": "Xyz WIND Rank 1 dari Goblin + Mace (keduanya Level 1). Saat lawan Special Summon, detach 1 material untuk bounce monster itu ke tangan.",
    "Mementomictlan Tecuhtlica - Creation King": "Boss Fusion utama. Menghancurkan monster Memento sendiri untuk memicu efek berantai — urutan penghancuran menentukan hasil combo.",
    "Mementoal Tecuhtlica - Combined Creation": "Monster efek Main Deck (EARTH Level 11, 5000/5000), BUKAN Extra Deck. Di-SS dari tangan/GY dengan shuffle 5 monster 'Memento' LAIN nama beda dari tangan dan/atau GY ke Deck/Extra Deck. Di tangan dia soft garnet sampai GY terisi 5 nama; dengan Akihiron bisa direct attack untuk OTK.",
    "I:P Masquerena": "Link penutup going-first. Di giliran lawan naik ke S:P Little Knight untuk banish 1 kartu.",
    "S:P Little Knight": "Link disruption giliran lawan (dari I:P). Banish 1 kartu lawan di momen yang tepat.",
}


def load_combos():
    with open(COMBOS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    combos = data.get("combos", [])
    for c in combos:
        for key in ("id", "nama", "tag", "starter", "steps", "end_board", "notes"):
            if key not in c:
                raise ValueError("Combo %s kehilangan field %r" % (c.get("id"), key))
        if len(c["steps"]) < 5:
            raise ValueError("Combo %s langkahnya kurang dari 5" % c.get("id"))
    return combos


def load_decklist():
    try:
        with open(DECKLIST_FILE, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return "(decklist_memento.txt tidak ditemukan di folder overlay.)"


def load_settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(data):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except OSError:
        pass


def make_tray_icon():
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setBrush(Qt.GlobalColor.transparent)
    painter.setPen(Qt.NoPen)
    from PySide6.QtGui import QColor
    painter.setBrush(QColor(CLR_ACCENT))
    painter.drawRoundedRect(4, 4, 56, 56, 12, 12)
    painter.setPen(QColor(CLR_ACCENT_INK))
    font = QFont("Segoe UI", 32)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pix.rect(), Qt.AlignCenter, "M")
    painter.end()
    return QIcon(pix)


def label(text, size=10.5, bold=False, color=None, wrap=True):
    lab = QLabel(text)
    font = QFont("Segoe UI")
    font.setPointSizeF(float(size))
    font.setBold(bold)
    lab.setFont(font)
    if color:
        lab.setStyleSheet("color: %s;" % color)
    lab.setWordWrap(wrap)
    return lab


class OverlayWindow(QMainWindow):
    """Jendela overlay frameless, always-on-top, bisa di-drag dari header."""

    OPACITY_STEPS = (100, 90, 80, 70, 60)

    def __init__(self, combos, decklist_text):
        super().__init__()
        self.combos = combos
        self.decklist_text = decklist_text
        self.by_id = {c["id"]: c for c in combos}
        self.current = combos[0] if combos else None
        self.step_idx = 0
        self.hand_names = []       # kartu yang ditandai di tangan (manual)
        self.hand_picked = set()   # Quick-Pick manual (nama kartu)
        self.gy_picked = set()     # kartu yang ditandai di GY (manual)
        self.hand_source = None    # "quick-pick" / None
        self.settings = load_settings()
        self.click_through = bool(self.settings.get("click_through", False))
        self.pinned = bool(self.settings.get("pinned", True))
        self._drag_pos = None
        self._tray_shown_notice = False
        # v1.8: state per langkah combo (dari simulator.py) + Skill discard.
        self.combo_states = load_combo_states()
        # v1.9: respons gangguan per langkah (disruptions.json).
        self.disruptions = load_disruptions()
        self._disruption_key = None  # (combo_id, step_index) yang tampil
        self._disruption_sel = 0     # gangguan terpilih di langkah itu
        self.skill_discards = list(self.settings.get("skill_discards", []))
        self.skill_used = int(self.settings.get("skill_used", 0))
        self.pick_mode = "tangan"  # mode tandai: "tangan" / "gy"
        last_id = self.settings.get("last_combo_id")
        last_step = self.settings.get("last_step_idx", 0)
        self.last_played = (last_id, int(last_step)
                            if isinstance(last_step, int) else 0)
        # v1.5: peta nama kartu -> file template + cache pixmap thumbnail.
        self.template_files = self._build_template_map()
        self._pixmap_cache = {}

        self.setWindowTitle("Memento - Duel Links Overlay")
        flags = Qt.FramelessWindowHint
        if self.pinned:
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setMinimumSize(360, 520)
        self.resize(440, 760)
        self.setAttribute(Qt.WA_TranslucentBackground, False)

        self._build_ui()
        self._build_tray()
        self._refresh_pick_buttons()  # v1.8: tampilkan Skill discard lama
        self._refresh_bisa_panel([])  # v1.9.1: petunjuk awal panel
        self._apply_settings()
        self._refresh_list()
        last_id = self.settings.get("last_combo_id")
        if last_id in self.by_id:
            self._select_combo(self.by_id[last_id])
            # v1.8: pulihkan juga langkah terakhir yang diikuti.
            last_step = self.settings.get("last_step_idx", 0)
            if isinstance(last_step, int) and self.current:
                self.step_idx = max(
                    0, min(last_step, len(self.current["steps"]) - 1))
                self._update_detail()
        elif self.current:
            self._select_combo(self.current)

    # ---------- UI ----------

    def _build_ui(self):
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        # Header custom (area drag) + tombol-tombol.
        self.header = QFrame()
        self.header.setStyleSheet(
            "background: %s; border: 1px solid %s; border-radius: 8px;"
            % (CLR_SURFACE2, CLR_BORDER))
        header_lay = QHBoxLayout(self.header)
        header_lay.setContentsMargins(8, 4, 8, 4)
        header_lay.setSpacing(4)
        self.title_lbl = label("Memento Overlay", size=10.5,
                               bold=True, color=CLR_ACCENT, wrap=False)
        self.title_lbl.setSizePolicy(QSizePolicy.Ignored,
                                     QSizePolicy.Preferred)
        header_lay.addWidget(self.title_lbl, 1)
        _hbtn_qss = "QPushButton { padding: 4px 7px; font-size: 9pt; }"
        self.pin_btn = QPushButton("Pin")
        self.pin_btn.setStyleSheet(_hbtn_qss)
        self.pin_btn.setCheckable(True)
        self.pin_btn.setChecked(self.pinned)
        self.pin_btn.setToolTip("Always-on-top on/off")
        self.pin_btn.clicked.connect(self._toggle_pin)
        header_lay.addWidget(self.pin_btn)
        self.opacity_btn = QPushButton("Opacity")
        self.opacity_btn.setStyleSheet(_hbtn_qss)
        self.opacity_btn.setToolTip("Putar opacity: 100 / 90 / 80 / 70 / 60%")
        self.opacity_btn.clicked.connect(self._cycle_opacity)
        header_lay.addWidget(self.opacity_btn)
        self.click_btn = QPushButton("Tembus")
        self.click_btn.setStyleSheet(_hbtn_qss)
        self.click_btn.setCheckable(True)
        self.click_btn.setChecked(self.click_through)
        self.click_btn.setToolTip(
            "Tembus klik: klik menembus overlay ke game. "
            "Matikan lagi lewat menu tray (klik kanan ikon tray).")
        self.click_btn.clicked.connect(self._toggle_click_through)
        header_lay.addWidget(self.click_btn)
        min_btn = QPushButton("_")
        min_btn.setStyleSheet(_hbtn_qss)
        min_btn.setToolTip("Minimize")
        min_btn.clicked.connect(self.showMinimized)
        header_lay.addWidget(min_btn)
        hide_btn = QPushButton("Hide")
        hide_btn.setStyleSheet(_hbtn_qss)
        hide_btn.setToolTip("Sembunyikan ke tray (F8 untuk memunculkan lagi)")
        hide_btn.clicked.connect(self._hide_to_tray)
        header_lay.addWidget(hide_btn)
        root.addWidget(self.header)

        # Bar opacity (slider) — sinkron dengan tombol Opacity.
        op_lay = QHBoxLayout()
        op_lay.addWidget(label("Opacity", size=9.5, color=CLR_MUTED))
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(60, 100)
        self.opacity_slider.setValue(int(self.settings.get("opacity", 100)))
        self.opacity_slider.valueChanged.connect(self._on_opacity_slider)
        op_lay.addWidget(self.opacity_slider, 1)
        self.opacity_lbl = label("100%", size=9.5, color=CLR_MUTED, wrap=False)
        op_lay.addWidget(self.opacity_lbl)
        root.addLayout(op_lay)

        # Tabs: Combo / Decklist / Kartu.
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.North)
        root.addWidget(self.tabs, 1)
        self._build_combo_tab()
        self._build_decklist_tab()
        self._build_cards_tab()

        # Bar bawah: hint hotkey.
        hint = label("F8 tampil/sembunyi  |  Esc sembunyi ke tray  |  "
                     "klik kanan ikon tray untuk menu",
                     size=9, color=CLR_MUTED)
        hint.setAlignment(Qt.AlignCenter)
        root.addWidget(hint)

    def _build_combo_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Cari combo / kartu starter... "
                                       "(mis. Angwitch, OTK, Going First)")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._refresh_list)
        lay.addWidget(self.search)

        # Status kartu yang ditandai (tangan + GY) — v1.8: tanpa baca
        # tangan, semua ditandai manual lewat gambar kartu di bawah.
        self.hand_status = label(
            "Pilih kartu di tanganmu di bawah — tap gambarnya. "
            "Saran combo muncul otomatis.",
            size=9.5, color=CLR_MUTED, wrap=True)
        lay.addWidget(self.hand_status)

        # v1.9.1: panel "Bisa Jalan" — dibungkus scroll area agar tidak
        # mendorong jendela melebar atau menjepit area detail di bawah.
        self.bisa_scroll = QScrollArea()
        self.bisa_scroll.setWidgetResizable(True)
        self.bisa_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.bisa_scroll.setMinimumHeight(80)
        self.bisa_scroll.setMaximumHeight(130)
        self.bisa_scroll.setFrameShape(QFrame.NoFrame)
        self.bisa_panel = QFrame()
        self.bisa_panel.setStyleSheet(
            "background: %s; border: 1px solid %s; border-radius: 8px;"
            % (CLR_SURFACE2, CLR_BORDER))
        bisa_lay = QVBoxLayout(self.bisa_panel)
        bisa_lay.setContentsMargins(6, 6, 6, 6)
        bisa_lay.setSpacing(4)
        self.bisa_rows_lay = QVBoxLayout()
        self.bisa_rows_lay.setContentsMargins(0, 0, 0, 0)
        self.bisa_rows_lay.setSpacing(4)
        bisa_lay.addLayout(self.bisa_rows_lay)
        self.bisa_scroll.setWidget(self.bisa_panel)
        lay.addWidget(self.bisa_scroll)
        self.bisa_rows = []        # widget baris (dibersihkan tiap refresh)
        self.bisa_tidak_toggle = None
        self.bisa_tidak_body = None
        self.bisa_tidak_show = False  # seksi "Tidak bisa" default terlipat

        # Pemilih kartu bergambar (v1.8): tap gambar untuk menandai kartu
        # di tangan / GY. Panelnya dilipat, dibuka dengan tombol ini.
        self.quick_toggle = QPushButton("Pilih Kartu di Tangan / GY")
        self.quick_toggle.setCheckable(True)
        self.quick_toggle.clicked.connect(self._toggle_quick_pick)
        lay.addWidget(self.quick_toggle)
        self.quick_panel = QWidget()
        self.quick_panel.setMinimumHeight(285)
        quick_lay = QVBoxLayout(self.quick_panel)
        quick_lay.setContentsMargins(0, 0, 0, 0)
        quick_lay.setSpacing(4)
        # Sakelar mode tandai: Tangan / GY.
        mode_row = QHBoxLayout()
        mode_row.addWidget(label("Tandai sebagai:", size=9.5,
                                 color=CLR_MUTED, wrap=False))
        self.mode_hand_btn = QPushButton("Tangan")
        self.mode_hand_btn.setCheckable(True)
        self.mode_hand_btn.setChecked(True)
        self.mode_hand_btn.clicked.connect(
            lambda: self._set_pick_mode("tangan"))
        mode_row.addWidget(self.mode_hand_btn)
        self.mode_gy_btn = QPushButton("GY")
        self.mode_gy_btn.setCheckable(True)
        self.mode_gy_btn.clicked.connect(
            lambda: self._set_pick_mode("gy"))
        mode_row.addWidget(self.mode_gy_btn)
        mode_row.addStretch(1)
        quick_lay.addLayout(mode_row)
        # Skill Precious Cards of the Dark: dibagi 2 baris agar muat rapi.
        skill_row1 = QHBoxLayout()
        skill_row1.addWidget(label("Skill:", size=9.5, color=CLR_MUTED,
                                   wrap=False))
        self.skill_combo = QComboBox()
        self.skill_combo.setSizePolicy(QSizePolicy.Ignored,
                                       QSizePolicy.Fixed)
        self.skill_combo.setToolTip(
            "Kartu di tangan saat ini — pilih 1 untuk dibuang ke GY "
            "pakai Skill Precious Cards of the Dark (draw 2).")
        skill_row1.addWidget(self.skill_combo, 1)
        self.skill_lbl = label("Skill: 0/2", size=9.5, color=CLR_MUTED,
                               wrap=False)
        skill_row1.addWidget(self.skill_lbl)
        quick_lay.addLayout(skill_row1)

        skill_row2 = QHBoxLayout()
        self.skill_btn = QPushButton("Buang pakai Skill")
        self.skill_btn.setToolTip(
            "Kirim kartu yang dipilih ke GY (Skill: maks 2x/Duel, "
            "1x/turn). Kartunya ikut masuk hitungan GY Recovery.")
        self.skill_btn.clicked.connect(self._on_skill_discard)
        skill_row2.addWidget(self.skill_btn, 1)
        self.skill_reset_btn = QPushButton("Duel baru")
        self.skill_reset_btn.setToolTip(
            "Reset counter Skill (0/2) + hapus kartu yang dibuang pakai "
            "Skill. Tanda manual tangan/GY tidak ikut dihapus.")
        self.skill_reset_btn.clicked.connect(self._on_skill_reset)
        skill_row2.addWidget(self.skill_reset_btn)
        quick_lay.addLayout(skill_row2)
        self.quick_scroll = QScrollArea()
        self.quick_scroll.setWidgetResizable(True)
        self.quick_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.quick_scroll.setMinimumHeight(215)
        self.quick_scroll.setMaximumHeight(260)
        self.quick_scroll.setFrameShape(QFrame.NoFrame)
        quick_inner = QWidget()
        self.quick_grid = QGridLayout(quick_inner)
        self.quick_grid.setContentsMargins(2, 2, 2, 2)
        self.quick_grid.setSpacing(4)
        self.quick_btns = {}
        for name in PICK_CARD_NAMES:
            btn = self._make_pick_button(name)
            self.quick_btns[name] = btn
        for i, name in enumerate(PICK_CARD_NAMES):
            self.quick_grid.addWidget(self.quick_btns[name],
                                      i // PICK_COLS, i % PICK_COLS)
        self.quick_scroll.setWidget(quick_inner)
        quick_lay.addWidget(self.quick_scroll)
        self.quick_panel.setVisible(False)
        lay.addWidget(self.quick_panel)

        self.combo_list = QListWidget()
        self.combo_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.combo_list.itemClicked.connect(self._on_list_clicked)
        self.combo_list.setSizePolicy(QSizePolicy.Expanding,
                                      QSizePolicy.Preferred)
        # ~2 baris + scroll — beri ruang lebih ke quick_panel & detail.
        self.combo_list.setMaximumHeight(64)
        lay.addWidget(self.combo_list)

        # Detail combo — scrollable supaya muat di jendela kecil.
        self.detail_scroll = QScrollArea()
        self.detail_scroll.setMinimumHeight(150)
        self.detail_scroll.setWidgetResizable(True)
        self.detail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.detail_scroll.setFrameShape(QFrame.NoFrame)
        detail = QWidget()
        dlay = QVBoxLayout(detail)
        dlay.setContentsMargins(2, 2, 2, 2)
        dlay.setSpacing(6)

        self.combo_title = label("", size=12, bold=True, color=CLR_ACCENT)
        dlay.addWidget(self.combo_title)
        self.combo_meta = label("", size=9.5, color=CLR_MUTED)
        dlay.addWidget(self.combo_meta)
        self.combo_starter = label("", size=10, color=CLR_TEXT)
        dlay.addWidget(self.combo_starter)

        self.adaptive_summary_lbl = label("", size=9.5, bold=True,
                                          color=CLR_YELLOW)
        self.adaptive_summary_lbl.setStyleSheet(
            "background: %s; border: 1px solid %s; border-radius: 6px; "
            "padding: 4px 6px;" % (CLR_SURFACE2, CLR_YELLOW))
        self.adaptive_summary_lbl.setVisible(False)
        dlay.addWidget(self.adaptive_summary_lbl)

        # v1.5: strip kartu langkah aktif — thumbnail + badge aksi,
        # supaya langkah kebaca sekilas tanpa baca paragraf panjang
        # (timer PvP itu pool bersama — 180 detik + 20 detik/turn —
        # jadi tiap detik berharga).
        # v1.5.1: strip dipindah ke ATAS tombol nav supaya langsung
        # kelihatan tanpa scroll — sebelumnya strip kepotong di bawah
        # karena viewport detail cuma ~230px di jendela 380x640.
        self.step_cards = QWidget()
        self.step_cards_lay = QGridLayout(self.step_cards)
        self.step_cards_lay.setContentsMargins(0, 0, 0, 0)
        self.step_cards_lay.setSpacing(6)
        self.step_cards_lay.setAlignment(Qt.AlignLeft)
        dlay.addWidget(self.step_cards)

        nav = QHBoxLayout()
        self.prev_btn = QPushButton("< Sebelumnya")
        self.prev_btn.setMinimumHeight(40)
        self.prev_btn.clicked.connect(self._prev_step)
        nav.addWidget(self.prev_btn)
        self.progress_lbl = label("Langkah 1/1", size=11, bold=True,
                                  color=CLR_TEXT, wrap=False)
        self.progress_lbl.setAlignment(Qt.AlignCenter)
        nav.addWidget(self.progress_lbl, 1)
        self.next_btn = QPushButton("Berikutnya >")
        self.next_btn.setMinimumHeight(40)
        self.next_btn.clicked.connect(self._next_step)
        nav.addWidget(self.next_btn)
        dlay.addLayout(nav)

        # Judul + penjelasan langkah tetap ada sebagai caption pendukung,
        # tapi lebih kecil dari sebelumnya (fokus utama di strip kartu).
        self.step_title = label("", size=12, bold=True, color=CLR_ACCENT)
        dlay.addWidget(self.step_title)
        self.step_body = label("", size=11, color=CLR_TEXT)
        dlay.addWidget(self.step_body)
        self.adaptive_step_lbl = label("", size=10, bold=True, color=CLR_YELLOW)
        self.adaptive_step_lbl.setStyleSheet(
            "background: %s; border: 1px solid %s; border-radius: 6px; "
            "padding: 5px 7px;" % (CLR_SURFACE2, CLR_ACCENT))
        self.adaptive_step_lbl.setVisible(False)
        dlay.addWidget(self.adaptive_step_lbl)

        # v1.9: panel "Kalau diganggu di sini" — HANYA muncul di langkah
        # yang punya data di disruptions.json (diisi _update_detail via
        # _update_disruption_panel). Collapsible supaya detail tidak
        # makin sempit; isi body dirender ulang per langkah terpilih.
        self.disruption_panel = QFrame()
        self.disruption_panel.setStyleSheet(
            "background: %s; border: 1px solid %s; border-radius: 8px;"
            % (CLR_SURFACE2, CLR_RED))
        _dplay = QVBoxLayout(self.disruption_panel)
        _dplay.setContentsMargins(6, 6, 6, 6)
        _dplay.setSpacing(4)
        self.disruption_toggle = QToolButton()
        self.disruption_toggle.setCheckable(True)
        self.disruption_toggle.setChecked(True)
        self.disruption_toggle.setText("Kalau diganggu di sini")
        self.disruption_toggle.clicked.connect(
            self._on_disruption_toggle)
        _dplay.addWidget(self.disruption_toggle)
        self.disruption_btn_row = QGridLayout()
        self.disruption_btn_row.setContentsMargins(0, 0, 0, 0)
        self.disruption_btn_row.setSpacing(4)
        _dplay.addLayout(self.disruption_btn_row)
        self.disruption_body = QWidget()
        _db_lay = QVBoxLayout(self.disruption_body)
        _db_lay.setContentsMargins(0, 0, 0, 0)
        _db_lay.setSpacing(4)
        self.disruption_adaptive_lbl = label("", size=10, bold=True,
                                             color=CLR_GREEN)
        self.disruption_adaptive_lbl.setStyleSheet(
            "background: %s; border: 1px solid %s; border-radius: 6px; "
            "padding: 5px 7px;" % (CLR_SURFACE, CLR_GREEN))
        self.disruption_adaptive_lbl.setVisible(False)
        _db_lay.addWidget(self.disruption_adaptive_lbl)
        self.disruption_effect_lbl = label("", size=10, color=CLR_RED)
        _db_lay.addWidget(self.disruption_effect_lbl)
        self.disruption_title_lbl = label("", size=11, bold=True,
                                          color=CLR_ACCENT)
        _db_lay.addWidget(self.disruption_title_lbl)
        self.disruption_steps_widget = QWidget()
        self.disruption_steps_lay = QVBoxLayout(
            self.disruption_steps_widget)
        self.disruption_steps_lay.setContentsMargins(0, 0, 0, 0)
        self.disruption_steps_lay.setSpacing(4)
        _db_lay.addWidget(self.disruption_steps_widget)
        self.disruption_end_lbl = label("", size=10, color=CLR_GREEN)
        _db_lay.addWidget(self.disruption_end_lbl)
        self.disruption_note_lbl = label("", size=9.5, color=CLR_MUTED)
        _db_lay.addWidget(self.disruption_note_lbl)
        _dplay.addWidget(self.disruption_body)
        self.disruption_panel.setVisible(False)
        self.disruption_buttons = []
        dlay.addWidget(self.disruption_panel)

        # v1.8: state permainan saat ini (tangan + GY) di langkah ini —
        # dari combo_states.json + Skill discard + tanda manual.
        self.state_lbl = label("", size=9.5, color=CLR_MUTED)
        dlay.addWidget(self.state_lbl)

        reset_btn = QPushButton("Reset ke Langkah 1")
        reset_btn.clicked.connect(self._reset_step)
        dlay.addWidget(reset_btn)

        dlay.addWidget(label("End Board", size=10, bold=True,
                             color=CLR_GREEN))
        self.end_board_lbl = label("", size=10, color=CLR_TEXT)
        dlay.addWidget(self.end_board_lbl)
        dlay.addWidget(label("Catatan / Tips", size=10, bold=True,
                             color=CLR_ACCENT))
        self.notes_lbl = label("", size=10, color=CLR_TEXT)
        dlay.addWidget(self.notes_lbl)
        # v1.8: hitungan Recovery live — hanya tampil di combo Recovery.
        self.recovery_lbl = label("", size=10, color=CLR_TEXT)
        self.recovery_lbl.setVisible(False)
        dlay.addWidget(self.recovery_lbl)
        # v1.5: chip bernomor — tap nomor untuk lompat ke langkah itu.
        dlay.addWidget(label("Semua langkah (tap nomor untuk lompat)",
                             size=10, bold=True, color=CLR_MUTED))
        self.step_chips_widget = QWidget()
        self.step_chips_lay = QGridLayout(self.step_chips_widget)
        self.step_chips_lay.setContentsMargins(2, 2, 2, 2)
        self.step_chips_lay.setSpacing(4)
        self.step_chips = []
        dlay.addWidget(self.step_chips_widget)

        self.detail_scroll.setWidget(detail)
        lay.addWidget(self.detail_scroll, 1)
        self.tabs.addTab(page, "Combo")

    def _build_decklist_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)
        self.decklist_view = QPlainTextEdit()
        self.decklist_view.setReadOnly(True)
        self.decklist_view.setPlainText(self.decklist_text)
        font = QFont("Consolas")
        font.setPointSizeF(9.5)
        self.decklist_view.setFont(font)
        lay.addWidget(self.decklist_view, 1)
        copy_btn = QPushButton("Salin Decklist")
        copy_btn.clicked.connect(self._copy_decklist)
        lay.addWidget(copy_btn)
        self.tabs.addTab(page, "Decklist")

    def _build_cards_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)
        self.cards_view = QTextEdit()
        self.cards_view.setReadOnly(True)
        lines = []
        for name, desc in CARDS.items():
            lines.append("<b>%s</b><br>%s<br>" % (name, desc))
        self.cards_view.setHtml("<br>".join(lines))
        lay.addWidget(self.cards_view, 1)
        self.tabs.addTab(page, "Kartu")

    def _build_tray(self):
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(make_tray_icon())
        self.tray.setToolTip("Memento - Duel Links Overlay")
        menu = QMenu()
        self.tray_show_act = QAction("Tampilkan", self)
        self.tray_show_act.triggered.connect(self._toggle_visible)
        menu.addAction(self.tray_show_act)
        self.tray_click_act = QAction("Tembus Klik", self)
        self.tray_click_act.setCheckable(True)
        self.tray_click_act.setChecked(self.click_through)
        self.tray_click_act.triggered.connect(self._toggle_click_through_menu)
        menu.addAction(self.tray_click_act)
        menu.addSeparator()
        quit_act = QAction("Keluar", self)
        quit_act.triggered.connect(self._quit_app)
        menu.addAction(quit_act)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    # ---------- Logika combo ----------

    def _refresh_list(self):
        query = self.search.text().strip().lower() if hasattr(self, "search") else ""
        self.combo_list.clear()
        for combo in self.combos:
            hay = " ".join([combo["nama"], combo["tag"],
                            " ".join(combo["starter"])]).lower()
            if query and query not in hay:
                continue
            item = QListWidgetItem(
                "%s  [%s]" % (combo["nama"], combo["tag"]))
            item.setData(Qt.UserRole, combo["id"])
            item.setToolTip(combo["nama"])
            self.combo_list.addItem(item)
        if self.current:
            for i in range(self.combo_list.count()):
                if self.combo_list.item(i).data(Qt.UserRole) == self.current["id"]:
                    self.combo_list.setCurrentRow(i)
                    break

    def _on_list_clicked(self, item):
        combo = self.by_id.get(item.data(Qt.UserRole))
        if combo:
            self._select_combo(combo)

    def _select_combo(self, combo):
        self.current = combo
        self.step_idx = 0
        self._rebuild_step_chips()
        self._update_detail()
        self._save_current_state()

    def _update_detail(self):
        combo = self.current
        if not combo:
            return
        gy_all = list(dict.fromkeys(list(self.skill_discards) + sorted(self.gy_picked)))
        rt = build_realtime_combo(
            combo, self.hand_names, gy_all, len(self.skill_discards))
        steps = rt["steps"]
        self.step_idx = max(0, min(self.step_idx, len(steps) - 1))
        step = steps[self.step_idx]
        self.combo_title.setText(rt["nama"])
        self.combo_meta.setText("%s  |  Kesulitan: %s"
                                % (rt["tag"],
                                   rt.get("difficulty", "-")))
        self.combo_starter.setText("Starter: " + ", ".join(rt["starter"]))
        if rt.get("realtime_summary"):
            self.adaptive_summary_lbl.setText(
                "⚡ Line Realtime: " + rt["realtime_summary"])
            self.adaptive_summary_lbl.setVisible(True)
        else:
            self.adaptive_summary_lbl.setVisible(False)
        self.progress_lbl.setText("Langkah %d/%d"
                                  % (self.step_idx + 1, len(steps)))
        badge = rt["step_badges"].get(self.step_idx)
        title_suffix = "  [%s]" % badge if badge else ""
        self.step_title.setText(
            "%d. %s%s" % (self.step_idx + 1, step["judul"], title_suffix))
        self.step_body.setText(step["penjelasan"])
        step_note = rt["step_notes"].get(self.step_idx)
        if step_note:
            self.adaptive_step_lbl.setText("⚡ " + step_note)
            self.adaptive_step_lbl.setVisible(True)
        else:
            self.adaptive_step_lbl.setVisible(False)
        self.prev_btn.setEnabled(self.step_idx > 0)
        self.next_btn.setEnabled(self.step_idx < len(steps) - 1)
        self._rebuild_step_cards(step)
        self._update_disruption_panel()
        self._highlight_step_chip()
        self.end_board_lbl.setText(rt["end_board"])
        self.notes_lbl.setText(combo["notes"])
        # v1.8: ingat combo+langkah terakhir yang diikuti (bukan Recovery)
        # — GY Recovery memakai state dari posisi ini.
        if combo["id"] != RECOVERY_ID:
            self.last_played = (combo["id"], self.step_idx)
        self._refresh_state_label()
        self._refresh_recovery_label()

    # ---------- Panel gangguan per langkah (v1.9) ----------

    def _on_disruption_toggle(self):
        checked = self.disruption_toggle.isChecked()
        self.disruption_body.setVisible(checked)
        prefix = "▼ " if checked else "▶ "
        base = self.disruption_toggle.text().lstrip("▼▶ ")
        self.disruption_toggle.setText(prefix + base)

    def _on_disruption_selected(self):
        btn = self.sender()
        if btn is None:
            return
        idx = btn.property("disruption_index")
        if isinstance(idx, int):
            self._disruption_sel = idx
            self._update_disruption_panel()

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
            sub = item.layout()
            if sub is not None:
                self._clear_layout(sub)

    def _make_small_card_thumb(self, name):
        """Thumbnail kecil (48px) kartu respons, fallback chip teks."""
        path = self._template_path(name)
        if path:
            pix = self._cached_pixmap(path, 48)
            img = QLabel()
            img.setPixmap(pix)
            img.setAlignment(Qt.AlignCenter)
            return img
        chip = QLabel(self._short_card_name(name))
        chip.setWordWrap(True)
        chip.setAlignment(Qt.AlignCenter)
        chip.setFixedSize(48, 70)
        chip.setStyleSheet(
            "background: %s; color: %s; border: 1px solid %s; "
            "border-radius: 4px; font-size: 8pt;"
            % (CLR_SURFACE2, CLR_TEXT, CLR_BORDER))
        return chip

    def _update_disruption_panel(self):
        """Tampilkan panel gangguan hanya di langkah yang punya data.

        Tanpa data -> panel disembunyikan total. Satu langkah bisa
        punya >1 gangguan -> tombol kecil per kartu gangguan, tap
        untuk ganti respons yang ditampilkan.
        """
        if not self.current:
            self.disruption_panel.setVisible(False)
            return
        key = (self.current["id"], self.step_idx)
        entries = self.disruptions.get(key, [])
        if not entries:
            self._disruption_key = None
            self.disruption_panel.setVisible(False)
            return
        if key != self._disruption_key:
            self._disruption_key = key
            self._disruption_sel = 0
        self._disruption_sel = max(
            0, min(self._disruption_sel, len(entries) - 1))
        entry = entries[self._disruption_sel]
        self.disruption_panel.setVisible(True)
        # Header collapsible + tombol pilih gangguan.
        prefix = "▼ " if self.disruption_toggle.isChecked() else "▶ "
        self.disruption_toggle.setText(
            "%sKalau diganggu di sini (%d)" % (prefix, len(entries)))
        self._clear_layout(self.disruption_btn_row)
        self.disruption_buttons = []
        for i, ent in enumerate(entries):
            card = (ent.get("disruption") or {}).get("card", "?")
            btn = QPushButton(self._short_card_name(card))
            btn.setCheckable(True)
            btn.setChecked(i == self._disruption_sel)
            btn.setProperty("disruption_index", i)
            btn.clicked.connect(self._on_disruption_selected)
            self.disruption_buttons.append(btn)
            self.disruption_btn_row.addWidget(btn, i // 3, i % 3)
        # Isi respons terpilih — dihitung real-time sesuai tangan saat ini.
        gy_all = list(dict.fromkeys(list(self.skill_discards) + sorted(self.gy_picked)))
        rt_entry = build_realtime_disruption(
            entry, self.hand_names, gy_all, len(self.skill_discards))
        disruption = rt_entry.get("disruption") or {}
        response = rt_entry.get("response") or {}
        if rt_entry.get("is_realtime"):
            self.disruption_adaptive_lbl.setText(
                "⚡ Respons Realtime (dihitung dari kartu di tangan)")
            self.disruption_adaptive_lbl.setVisible(True)
        else:
            self.disruption_adaptive_lbl.setVisible(False)
        self.disruption_effect_lbl.setText(
            "⚠ %s: %s" % (disruption.get("card", "?"),
                          disruption.get("effect", "")))
        self.disruption_title_lbl.setText(
            "Respons: %s" % response.get("title", ""))
        self._clear_layout(self.disruption_steps_lay)
        for j, rstep in enumerate(response.get("steps", [])):
            row = QFrame()
            row_lay = QHBoxLayout(row)
            row_lay.setContentsMargins(0, 0, 0, 0)
            row_lay.setSpacing(4)
            thumbs = QVBoxLayout()
            thumbs.setContentsMargins(0, 0, 0, 0)
            thumbs.setSpacing(2)
            for name in rstep.get("kartu", [])[:2]:
                thumbs.addWidget(self._make_small_card_thumb(name))
            thumbs.addStretch(1)
            row_lay.addLayout(thumbs)
            txt = label("%d. %s — %s" % (j + 1, rstep.get("judul", ""),
                                         rstep.get("penjelasan", "")),
                        size=10, color=CLR_TEXT)
            row_lay.addWidget(txt, 1)
            self.disruption_steps_lay.addWidget(row)
        self.disruption_end_lbl.setText(
            "End board respons: %s" % response.get("end_board", ""))
        note = response.get("note", "")
        self.disruption_note_lbl.setText("Catatan: %s" % note if note else "")
        self.disruption_note_lbl.setVisible(bool(note))
        self.disruption_body.setVisible(self.disruption_toggle.isChecked())

    def _next_step(self):
        if self.current and self.step_idx < len(self.current["steps"]) - 1:
            self.step_idx += 1
            self._update_detail()

    def _prev_step(self):
        if self.current and self.step_idx > 0:
            self.step_idx -= 1
            self._update_detail()

    def _reset_step(self):
        self.step_idx = 0
        self._update_detail()

    # ---------- Strip kartu langkah (v1.5) ----------

    def _build_template_map(self):
        """Daftar file gambar di card_templates/ (v1.8: scan direktori —
        hand_config.json sudah dihapus, jadi tidak ada lagi sumber lain).

        Return set nama file PNG yang tersedia.
        """
        try:
            files = os.listdir(os.path.join(BASE_DIR, "card_templates"))
        except OSError:
            return set()
        return {f for f in files if f.lower().endswith(".png")}

    @staticmethod
    def _normalize_template_name(name):
        return (name.replace(":", "").replace(",", "").replace("&", "")
                .replace("'", "").replace(" ", "_").replace("-", "_")
                + ".png")

    @staticmethod
    def _collapse_underscores(filename):
        out = []
        prev = False
        for ch in filename:
            if ch == "_":
                if not prev:
                    out.append(ch)
                prev = True
            else:
                out.append(ch)
                prev = False
        return "".join(out)

    def _template_path(self, name):
        """Cari file gambar kartu dari namanya.

        Kandidat 1: normalisasi langsung (mis. 'Mementoal Tecuhtlica -
        Combined Creation' -> 'Mementoal_Tecuhtlica___Combined_Creation.png').
        Kandidat 2: sama, tapi underscore beruntun diciutkan jadi satu
        (mis. 'Droll & Lock Bird' -> 'Droll_Lock_Bird.png').
        """
        cands = [self._normalize_template_name(name)]
        collapsed = self._collapse_underscores(cands[0])
        if collapsed != cands[0]:
            cands.append(collapsed)
        for cand in cands:
            if cand in self.template_files:
                return os.path.join(BASE_DIR, "card_templates", cand)
        return None

    def _cached_pixmap(self, path, width):
        """QPixmap dari file, di-scale ke `width` (cache per lebar)."""
        key = (path, width)
        pix = self._pixmap_cache.get(key)
        if pix is None:
            pix = QPixmap(path).scaledToWidth(width, Qt.SmoothTransformation)
            self._pixmap_cache[key] = pix
        return pix

    @staticmethod
    def _short_card_name(name):
        """Nama pendek untuk label di bawah thumbnail pemilih."""
        short = name
        for prefix in ("Mementotlan ", "Mementotlan-",
                       "Mementomictlan Tecuhtlica - ",
                       "Mementoal Tecuhtlica - ", "Mementomictlan "):
            if short.startswith(prefix):
                short = short[len(prefix):]
                break
        if short.startswith("Kumongous"):
            short = "Kumongous"
        return short

    def _make_pick_button(self, name):
        """Satu tombol pemilih kartu bergambar (v1.8): thumbnail kecil
        (~48px) + nama pendek di bawahnya. Dipakai di panel Quick-Pick."""
        btn = QToolButton()
        btn.setCheckable(True)
        btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        btn.setProperty("card_name", name)
        btn.setToolTip(name)
        btn.setText(self._short_card_name(name))
        font = QFont("Segoe UI")
        font.setPointSizeF(8)
        btn.setFont(font)
        path = self._template_path(name)
        if path:
            pix = self._cached_pixmap(path, 54)
            btn.setIcon(QIcon(pix))
            btn.setIconSize(QSize(54, int(54 * 613 / 420)))
        btn.setFixedSize(84, 108)
        btn.clicked.connect(self._on_pick_clicked)
        return btn

    def _make_step_card(self, entry):
        """Satu kartu di strip langkah: thumbnail + badge aksi.

        Kalau file template tidak ketemu (mis. Dugares / Robin yang
        memang belum ada gambarnya), tampilkan chip teks berisi nama
        kartu + badge aksi — jangan crash.
        """
        name = entry.get("nama", "?")
        aksi = entry.get("aksi", "")
        box = QFrame()
        box.setFixedWidth(CARD_THUMB_W + 4)
        vlay = QVBoxLayout(box)
        vlay.setContentsMargins(2, 2, 2, 2)
        vlay.setSpacing(2)
        path = self._template_path(name)
        if path:
            pix = self._cached_pixmap(path, CARD_THUMB_W)
            img = QLabel()
            img.setPixmap(pix)
            img.setAlignment(Qt.AlignCenter)
        else:
            img = QLabel(name)
            img.setWordWrap(True)
            img.setAlignment(Qt.AlignCenter)
            img.setFixedSize(CARD_THUMB_W,
                             int(CARD_THUMB_W * 613 / 420))
            img.setStyleSheet(
                "background: %s; color: %s; border: 1px solid %s; "
                "border-radius: 4px; font-size: 9pt;"
                % (CLR_SURFACE2, CLR_TEXT, CLR_BORDER))
        vlay.addWidget(img)
        bg, fg = _badge_colors(aksi)
        badge = QLabel(aksi.upper() if aksi else "-")
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(
            "background: %s; color: %s; border-radius: 3px; "
            "font-size: 8.5pt; font-weight: bold; padding: 1px 2px;"
            % (bg, fg))
        vlay.addWidget(badge)
        return box

    def _rebuild_step_cards(self, step):
        while self.step_cards_lay.count():
            item = self.step_cards_lay.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        for i, entry in enumerate(step.get("kartu", [])):
            self.step_cards_lay.addWidget(
                self._make_step_card(entry), i // 4, i % 4)

    def _rebuild_step_chips(self):
        while self.step_chips_lay.count():
            item = self.step_chips_lay.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.step_chips = []
        if not self.current:
            return
        for i in range(len(self.current["steps"])):
            btn = QPushButton(str(i + 1))
            btn.setFixedSize(32, 28)
            btn.setProperty("step_index", i)
            btn.clicked.connect(self._on_step_chip_clicked)
            self.step_chips.append(btn)
            self.step_chips_lay.addWidget(btn, i // 8, i % 8)
        self._highlight_step_chip()

    def _on_step_chip_clicked(self):
        btn = self.sender()
        if btn is None:
            return
        idx = btn.property("step_index")
        if isinstance(idx, int) and self.current:
            self.step_idx = max(0, min(idx, len(self.current["steps"]) - 1))
            self._update_detail()

    def _highlight_step_chip(self):
        for i, btn in enumerate(getattr(self, "step_chips", [])):
            if i == self.step_idx:
                btn.setStyleSheet(
                    "background: %s; color: %s; font-weight: bold;"
                    % (CLR_ACCENT, CLR_ACCENT_INK))
            else:
                btn.setStyleSheet("")

    def _copy_decklist(self):
        QApplication.clipboard().setText(self.decklist_text)
        QMessageBox.information(self, "Disalin",
                                "Decklist sudah disalin ke clipboard.")

    # ---------- Pemilih kartu bergambar + state tangan/GY (v1.8) ----------

    def _set_pick_mode(self, mode):
        """Sakelar mode tandai: "tangan" / "gy"."""
        self.pick_mode = mode
        self.mode_hand_btn.setChecked(mode == "tangan")
        self.mode_gy_btn.setChecked(mode == "gy")

    def _refresh_pick_buttons(self):
        """Samakan tampilan tombol pemilih dengan state: oranye = di tangan,
        ungu = di GY (termasuk yang dibuang pakai Skill)."""
        for name, btn in self.quick_btns.items():
            if name in self.skill_discards or name in self.gy_picked:
                btn.setChecked(True)
                btn.setStyleSheet(
                    "QToolButton { background: %s; color: %s; "
                    "border: 1px solid %s; border-radius: 6px; "
                    "font-weight: bold; }" % (CLR_GY, CLR_GY_INK, CLR_BORDER))
            elif name in self.hand_picked:
                btn.setChecked(True)
                btn.setStyleSheet(
                    "QToolButton { background: %s; color: %s; "
                    "border: 1px solid %s; border-radius: 6px; "
                    "font-weight: bold; }"
                    % (CLR_ACCENT, CLR_ACCENT_INK, CLR_BORDER))
            else:
                btn.setChecked(False)
                btn.setStyleSheet(
                    "QToolButton { background: %s; color: %s; "
                    "border: 1px solid %s; border-radius: 6px; }"
                    % (CLR_SURFACE2, CLR_TEXT, CLR_BORDER))

    def _on_pick_clicked(self):
        """Tap gambar kartu: tandai sesuai mode aktif (Tangan/GY).
        Satu kartu tidak boleh di dua tempat — pindah mode = pindah state."""
        btn = self.sender()
        name = btn.property("card_name") if btn else None
        if not name:
            return
        if self.pick_mode == "gy":
            if name in self.gy_picked:
                self.gy_picked.discard(name)
            else:
                self.gy_picked.add(name)
                self.hand_picked.discard(name)
                if name in self.skill_discards:
                    self.skill_discards.remove(name)
        else:
            if name in self.hand_picked:
                self.hand_picked.discard(name)
            else:
                self.hand_picked.add(name)
                self.gy_picked.discard(name)
                if name in self.skill_discards:
                    self.skill_discards.remove(name)
        self._save_skill_state()
        self._refresh_pick_buttons()
        self._update_picks()

    def _auto_state(self):
        """State (tangan, GY) dari langkah combo terakhir yang diikuti.
        Kalau combo_states.json tidak ada, kembalikan ([], [])."""
        cid, idx = self.last_played
        states = self.combo_states.get(cid) if cid else None
        if not states or idx < 0 or idx >= len(states):
            return [], []
        st = states[idx]
        return list(st.get("hand", [])), list(st.get("gy", []))

    def _combined_hand(self):
        """Tangan saat ini: auto (langkah combo) + tanda manual,
        dikurangi yang sudah di GY (Skill discard / tanda GY)."""
        auto_hand, _ = self._auto_state()
        hand = list(dict.fromkeys(list(auto_hand) + sorted(self.hand_picked)))
        gone = set(self.skill_discards) | set(self.gy_picked)
        return [n for n in hand if n not in gone]

    def _combined_gy(self):
        """GY saat ini: auto (langkah combo) + Skill discard + tanda manual,
        dikurangi yang ditandai di tangan."""
        _, auto_gy = self._auto_state()
        gy = list(dict.fromkeys(list(auto_gy) + list(self.skill_discards)
                                + sorted(self.gy_picked)))
        return [n for n in gy if n not in self.hand_picked]

    def _refresh_state_label(self):
        """Baris state di area detail: tangan + GY di langkah ini."""
        hand = self._combined_hand()
        gy = self._combined_gy()
        gy_memento = sorted({n for n in gy if is_memento_name(n)})
        hand_txt = " • ".join(hand) if hand else "—"
        gy_txt = " • ".join(sorted(set(gy))) if gy else "—"
        self.state_lbl.setText(
            "Tangan: %s\nGY: %s (%d nama Memento)"
            % (hand_txt, gy_txt, len(gy_memento)))

    def _refresh_recovery_label(self):
        """Hitungan Recovery live — hanya di combo Recovery."""
        if not self.current or self.current["id"] != RECOVERY_ID:
            self.recovery_lbl.setVisible(False)
            return
        self.recovery_lbl.setVisible(True)
        hand = self._combined_hand()
        gy = self._combined_gy()
        counts, plays = recovery_plays(hand, gy)
        lines = ["Hitungan live — dari langkah combo + Skill + tanda manual:",
                 "Nama Memento di GY: %d/5 (kurang %d buat Combined Creation)"
                 % (counts["gy_memento"],
                    max(0, 5 - counts["gy_memento"])),
                 "Nama Memento tangan+GY: %d"
                 % counts["combined_memento"],
                 "Skill terpakai: %d/%d"
                 % (self.skill_used, SKILL_MAX_PER_DUEL)]
        for title, status in (("BISA", "bisa"), ("CEK SYARAT", "cek"),
                              ("BELUM BISA", "belum")):
            group = [p for p in plays if p["status"] == status]
            if not group:
                continue
            lines.append("")
            lines.append(title + ":")
            for p in group:
                lines.append("• %s — %s" % (p["name"], p["detail"]))
        if not plays:
            lines.append("")
            lines.append("Belum ada kartu yang bisa dihitung — ikuti combo "
                         "atau tandai kartu di panel atas.")
        self.recovery_lbl.setText("\n".join(lines))

    def _refresh_skill_combo(self):
        """Isi ulang dropdown Skill dengan kartu di tangan saat ini."""
        current = self.skill_combo.currentText()
        hand = self._combined_hand()
        self.skill_combo.blockSignals(True)
        self.skill_combo.clear()
        self.skill_combo.addItems(hand)
        if current in hand:
            self.skill_combo.setCurrentText(current)
        self.skill_combo.blockSignals(False)
        self.skill_lbl.setText("Skill: %d/%d"
                               % (self.skill_used, SKILL_MAX_PER_DUEL))
        self.skill_btn.setEnabled(self.skill_used < SKILL_MAX_PER_DUEL
                                  and bool(hand))

    def _save_skill_state(self):
        data = dict(self.settings)
        data["skill_used"] = int(self.skill_used)
        data["skill_discards"] = list(self.skill_discards)
        self.settings = data
        save_settings(data)

    def _on_skill_discard(self):
        """Buang 1 kartu tangan ke GY pakai Skill Precious Cards of the Dark
        (maks 2x/Duel, 1x/turn — giliran tidak terlacak otomatis, jadi
        counter hanya dibatasi 2x/Duel dan bisa di-reset lewat Duel baru)."""
        name = self.skill_combo.currentText()
        if not name:
            return
        if self.skill_used >= SKILL_MAX_PER_DUEL:
            QMessageBox.information(
                self, "Skill sudah 2x",
                "Precious Cards of the Dark sudah terpakai 2x duel ini.\n"
                "Tekan 'Duel baru' kalau duel sudah selesai.")
            return
        if name not in self._combined_hand():
            return
        self.skill_discards.append(name)
        self.skill_used += 1
        self.hand_picked.discard(name)
        self.gy_picked.discard(name)
        self._save_skill_state()
        self._refresh_pick_buttons()
        self._update_picks()

    def _on_skill_reset(self):
        """Duel baru: reset counter Skill + hapus kartu buangan Skill.
        Tanda manual tangan/GY tidak ikut dihapus."""
        self.skill_used = 0
        self.skill_discards = []
        self._save_skill_state()
        self._refresh_pick_buttons()
        self._update_picks()

    def _toggle_quick_pick(self):
        show = self.quick_toggle.isChecked()
        self.quick_panel.setVisible(show)
        if show and not self.hand_picked and not self.gy_picked:
            self.hand_status.setText(
                "Tap gambar kartu yang ada di tanganmu (mode Tangan) atau "
                "yang sudah di GY (mode GY). Setelah 1 kartu dipilih, saran "
                "combo langsung muncul.")

    def _make_wrap_button(self, teks, border_color=None, bold=False):
        """QPushButton dengan teks word-wrap agar tidak melebarkan jendela."""
        btn = QPushButton("")
        btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        btn.setMinimumHeight(40)
        if border_color:
            btn.setStyleSheet(
                "QPushButton { border: 2px solid %s; text-align: left; }"
                % border_color)
        lay = QVBoxLayout(btn)
        lay.setContentsMargins(8, 6, 8, 6)
        lay.setSpacing(0)
        lbl = label(teks, size=9.5, bold=bold, color=CLR_TEXT, wrap=True)
        lbl.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        lay.addWidget(lbl)
        return btn

    def _bisa_add_header(self, teks, warna):
        """Judul seksi di panel 'Bisa Jalan'."""
        lbl = label(teks, size=10, bold=True, color=warna)
        self.bisa_rows_lay.addWidget(lbl)
        self.bisa_rows.append(lbl)

    def _refresh_bisa_panel(self, hand_names):
        """Bangun ulang panel 'Bisa Jalan' dari evaluasi tangan.

        Return hasil evaluasi (list dict dari evaluasi_tangan) supaya
        _update_picks bisa auto-buka combo terbaik.
        """
        for w in getattr(self, "bisa_rows", []):
            w.setParent(None)
            w.deleteLater()
        self.bisa_rows = []
        self.bisa_tidak_toggle = None
        self.bisa_tidak_body = None
        hasil = evaluasi_tangan(hand_names, self.combos,
                                self.combo_states)
        gy_all = list(dict.fromkeys(list(self.skill_discards) + sorted(self.gy_picked)))
        dyn_list = calculate_hand_combos(
            hand_names, gy_all, self.combos, len(self.skill_discards))
        for d in dyn_list:
            c = d["combo"]
            self.by_id[c["id"]] = c
            hasil.append({
                "combo": c,
                "status": "BISA",
                "missing": [],
                "skor": d["skor"],
                "ringkasan": d["ringkasan"],
            })
        urutan = {"BISA": 0, "KURANG 1": 1, "TIDAK BISA": 2}
        hasil.sort(key=lambda r: (urutan[r["status"]], -r["skor"],
                                  len(r["missing"]),
                                  len(r["combo"]["steps"]),
                                  r["combo"]["nama"]))
        if not hand_names:
            lbl = label("Tandai kartumu di atas untuk melihat combo "
                        "yang bisa jalan.", size=10, color=CLR_MUTED)
            self.bisa_rows_lay.addWidget(lbl)
            self.bisa_rows.append(lbl)
            return hasil
        bisa = [r for r in hasil if r["status"] == "BISA"]
        kurang = [r for r in hasil if r["status"] == "KURANG 1"]
        tidak = [r for r in hasil if r["status"] == "TIDAK BISA"]
        if bisa:
            self._bisa_add_header("BISA JALAN", CLR_GREEN)
            for i, r in enumerate(bisa):
                combo = r["combo"]
                ringkasan = r["ringkasan"]
                if combo["id"] == OTK_ID:
                    ringkasan += "  •  OTK 8000 damage"
                if i == 0:
                    teks = ("★ PALING MAKSIMAL — %s\n%s"
                            % (combo["nama"], ringkasan))
                    btn = self._make_wrap_button(
                        teks, border_color=CLR_ACCENT, bold=True)
                else:
                    teks = "%s\n%s" % (combo["nama"], ringkasan)
                    btn = self._make_wrap_button(teks)
                btn.setProperty("combo_id", combo["id"])
                btn.clicked.connect(self._on_bisa_clicked)
                self.bisa_rows_lay.addWidget(btn)
                self.bisa_rows.append(btn)
        if kurang:
            self._bisa_add_header("KURANG 1 KARTU", CLR_YELLOW)
            for r in kurang:
                combo = r["combo"]
                btn = self._make_wrap_button(
                    "%s\nkurang: %s" % (combo["nama"], r["missing"][0]))
                btn.setProperty("combo_id", combo["id"])
                btn.clicked.connect(self._on_bisa_clicked)
                self.bisa_rows_lay.addWidget(btn)
                self.bisa_rows.append(btn)
        if tidak:
            self.bisa_tidak_toggle = QToolButton()
            self.bisa_tidak_toggle.setCheckable(True)
            self.bisa_tidak_toggle.setChecked(self.bisa_tidak_show)
            self.bisa_tidak_toggle.setText(
                "Tidak bisa (%d) %s"
                % (len(tidak), "▾" if self.bisa_tidak_show else "▸"))
            self.bisa_tidak_toggle.clicked.connect(
                self._on_bisa_tidak_toggle)
            self.bisa_rows_lay.addWidget(self.bisa_tidak_toggle)
            self.bisa_rows.append(self.bisa_tidak_toggle)
            self.bisa_tidak_body = QWidget()
            body_lay = QVBoxLayout(self.bisa_tidak_body)
            body_lay.setContentsMargins(0, 0, 0, 0)
            body_lay.setSpacing(2)
            for r in tidak:
                body_lay.addWidget(label(
                    "%s — kurang %d kartu: %s"
                    % (r["combo"]["nama"], len(r["missing"]),
                       ", ".join(r["missing"])),
                    size=9.5, color=CLR_MUTED))
            self.bisa_tidak_body.setVisible(self.bisa_tidak_show)
            self.bisa_rows_lay.addWidget(self.bisa_tidak_body)
            self.bisa_rows.append(self.bisa_tidak_body)
        return hasil

    def _on_bisa_clicked(self):
        btn = self.sender()
        combo_id = btn.property("combo_id") if btn else None
        combo = self.by_id.get(combo_id) if combo_id else None
        if combo:
            self._select_combo(combo)

    def _on_bisa_tidak_toggle(self):
        self.bisa_tidak_show = bool(
            self.bisa_tidak_toggle.isChecked()
            if self.bisa_tidak_toggle else False)
        if self.bisa_tidak_body is not None:
            self.bisa_tidak_body.setVisible(self.bisa_tidak_show)
        if self.bisa_tidak_toggle is not None:
            n = self.bisa_tidak_toggle.text().split("(")[-1].split(")")[0]
            self.bisa_tidak_toggle.setText(
                "Tidak bisa (%s) %s"
                % (n, "▾" if self.bisa_tidak_show else "▸"))

    def _update_picks(self):
        """Terapkan kartu yang ditandai: status + panel Bisa Jalan +
        Recovery live."""
        hand = sorted(self.hand_picked)
        self.hand_names = hand
        self.hand_source = "quick-pick" if hand else None
        parts = []
        if hand:
            parts.append("Tangan: %s (%d)" % (" • ".join(hand), len(hand)))
        if self.gy_picked:
            parts.append("GY: %s (%d nama)"
                         % (" • ".join(sorted(self.gy_picked)),
                            len(self.gy_picked)))
        self.hand_status.setText(
            "  |  ".join(parts) if parts else
            "Belum ada kartu ditandai — tap gambar kartu di bawah "
            "(mode Tangan/GY).")
        hasil = self._refresh_bisa_panel(hand)
        bisa = [r for r in hasil if r["status"] == "BISA"]
        if bisa and (not self.current
                     or self.current["id"] != RECOVERY_ID):
            # Otomatis buka combo terbaik (endboard paling maksimal)
            # dan tampilkan Langkah 1, atau refresh adaptasi jika combo
            # yang sama sudah aktif.
            if self.current and self.current["id"] == bisa[0]["combo"]["id"]:
                self._update_detail()
            else:
                self._select_combo(bisa[0]["combo"])
        elif not bisa and hand:
            # v1.2: tangan tanpa starter (mis. hanya Fusion/Bone Party +
            # board breaker) bukan bug — memang tidak bisa full combo.
            # Beri tahu user apa adanya, jangan diam-diam tanpa saran.
            hint = ""
            low = " | ".join(hand).lower()
            if "fusion" in low or "bone party" in low:
                hint = ("  Tangan ini tidak ada starter monster "
                        "(Angwitch/Dark Blade/Goblin/Tatsunootoshigo), "
                        "jadi tidak bisa full combo. Paling aman: set "
                        "board breaker / pass dan tunggu draw berikutnya.")
            self.hand_status.setText(
                self.hand_status.text()
                + " — tidak ada combo yang bisa jalan dari tangan ini."
                + hint)
            self._update_detail()
        else:
            self._update_detail()
        self._refresh_skill_combo()
        self._refresh_state_label()
        self._refresh_recovery_label()

    # ---------- Pin / opacity / tembus klik ----------

    def _toggle_pin(self):
        self.pinned = self.pin_btn.isChecked()
        self.setWindowFlag(Qt.WindowStaysOnTopHint, self.pinned)
        self.show()
        self._save_current_state()

    def _on_opacity_slider(self, value):
        self.setWindowOpacity(value / 100.0)
        self.opacity_lbl.setText("%d%%" % value)
        self._save_current_state()

    def _cycle_opacity(self):
        current = self.opacity_slider.value()
        nxt = 100
        for step in self.OPACITY_STEPS:
            if step < current:
                nxt = step
                break
        self.opacity_slider.setValue(nxt)

    def _set_click_through(self, on):
        self.click_through = on
        self.setAttribute(Qt.WA_TransparentForMouseEvents, on)
        self.click_btn.setChecked(on)
        self.tray_click_act.setChecked(on)
        if on and self.tray.isVisible():
            self.tray.showMessage(
                "Tembus Klik aktif",
                "Klik sekarang menembus overlay ke game. "
                "Klik kanan ikon tray untuk mematikan Tembus Klik.",
                QSystemTrayIcon.Information, 3000)
        self._save_current_state()

    def _toggle_click_through(self):
        self._set_click_through(self.click_btn.isChecked())

    def _toggle_click_through_menu(self):
        self._set_click_through(self.tray_click_act.isChecked())

    # ---------- Tray / visibilitas / hotkey ----------

    def _hide_to_tray(self):
        self.hide()
        self.tray_show_act.setText("Tampilkan")
        if not self._tray_shown_notice:
            self._tray_shown_notice = True
            self.tray.showMessage(
                "Overlay disembunyikan",
                "Memento Overlay jalan di tray. Klik ikon tray atau "
                "tekan F8 saat overlay fokus untuk menampilkan lagi.",
                QSystemTrayIcon.Information, 3000)

    def _toggle_visible(self):
        if self.isVisible():
            self._hide_to_tray()
        else:
            self.show()
            self.raise_()
            self.activateWindow()
            self.tray_show_act.setText("Sembunyikan")

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self._toggle_visible()

    def _quit_app(self):
        self._save_current_state()
        self.tray.hide()
        QApplication.quit()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_F8:
            self._toggle_visible()
            event.accept()
            return
        if event.key() == Qt.Key_Escape:
            self._hide_to_tray()
            event.accept()
            return
        super().keyPressEvent(event)

    # ---------- Drag header (jendela frameless) ----------

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    # ---------- Settings ----------

    def _apply_settings(self):
        opacity = int(self.settings.get("opacity", 100))
        opacity = max(60, min(100, opacity))
        self.opacity_slider.setValue(opacity)
        self.setWindowOpacity(opacity / 100.0)
        self.opacity_lbl.setText("%d%%" % opacity)
        x = self.settings.get("x")
        y = self.settings.get("y")
        w = self.settings.get("w")
        h = self.settings.get("h")
        if isinstance(x, int) and isinstance(y, int):
            self.move(x, y)
        if isinstance(w, int) and isinstance(h, int):
            # v1.5.1: layout baru butuh tinggi lebih — jendela lama
            # (380x640 dari settings) digedein ke minimal 400x720
            # saat startup, supaya strip kartu + tombol nav muat penuh.
            self.resize(max(440, w), max(760, h))
        if self.click_through:
            self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def _save_current_state(self):
        data = dict(self.settings)
        pos = self.pos()
        data.update({
            "x": int(pos.x()), "y": int(pos.y()),
            "w": int(self.width()), "h": int(self.height()),
            "opacity": int(self.opacity_slider.value()),
            "pinned": bool(self.pinned),
            "click_through": bool(self.click_through),
            "last_combo_id": self.current["id"] if self.current else None,
            "last_step_idx": int(self.step_idx),
        })
        self.settings = data
        save_settings(data)

    def closeEvent(self, event):
        # Tutup jendela (Alt+F4 / X) = sembunyi ke tray, bukan keluar.
        # Keluar beneran lewat menu tray > Keluar.
        event.ignore()
        self._save_current_state()
        self._hide_to_tray()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Memento Duel Links Overlay")
    app.setStyleSheet(THEME_QSS)
    app.setQuitOnLastWindowClosed(False)
    try:
        combos = load_combos()
    except (OSError, ValueError) as exc:
        QMessageBox.critical(
            None, "Gagal memuat combo",
            "combos_memento.json bermasalah:\n%s\n\nPerbaiki file itu "
            "lalu jalankan ulang overlay." % exc)
        return 1
    decklist_text = load_decklist()
    win = OverlayWindow(combos, decklist_text)
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
