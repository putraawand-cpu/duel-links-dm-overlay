#!/usr/bin/env python3
"""Dark Magician — Duel Links Overlay v1.0.

Overlay combo guide Yu-Gi-Oh! Duel Links (Steam, mode Windowed) untuk deck
Dark Magician (sumber: Coolsy101 Guide Dec 2026). Jendela kecil always-on-top
yang mengambang di atas game.
"""

import json
import os
import re
import sys

from PySide6.QtCore import Qt, QEvent, QPoint, QSize
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QSizePolicy, QSlider, QSystemTrayIcon, QTabWidget,
    QVBoxLayout, QWidget,
)

from adaptive_combo import evaluate_dm_combos, suggest_skill_picks
from simulator_dm import simulate_combo_states

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
COMBOS_FILE = os.path.join(BASE_DIR, "combos_dm.json")
DISRUPTIONS_FILE = os.path.join(BASE_DIR, "disruptions_dm.json")
DECKLIST_FILE = os.path.join(BASE_DIR, "decklist_dm.txt")
SETTINGS_FILE = os.path.join(BASE_DIR, "overlay_settings.json")
TEMPLATES_DIR = os.path.join(BASE_DIR, "card_templates")

# Palet Senja — konsisten dengan overlay Memento.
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
CLR_YELLOW = "#FFD166"
CLR_GY = "#B388FF"

ACTION_COLORS = {
    "skill": "#FFB703",
    "buang": "#FF6B5E",
    "summon": "#3DDC84",
    "hancurkan": "#FF8A3D",
    "cari": "#4C8DFF",
    "kirim": "#FFD166",
    "aktifkan": "#B388FF",
    "set": "#8A8178",
    "revive": "#2EC4B6",
    "banish": "#F78FB3",
    "draw": "#9ECBFF",
}
ACTION_COLOR_DEFAULT = "#8A8178"
CARD_THUMB_W = 68
PICK_THUMB_W = 46
PICK_COLS = 4

PICK_CARD_NAMES = [
    "Dark Magician",
    "Dark Magician Girl",
    "Magician's Rod",
    "Magicians' Souls",
    "Illusion of Chaos",
    "Timaeus the United Dragon",
    "Dark Magic Curtain",
    "Soul Servant",
    "Magician's Salvation",
    "Dark Magical Circle",
    "The Gaze of Timaeus",
    "The Eye of Timaeus",
    "Preparation of Rites",
    "Magicians' Combination",
    "WANTED: Seeker of Sinful Spoils",
    "Diabellstar the Black Witch",
    "Dark Magician Girl the Magician's Apprentice",
    "Shining Sarcophagus",
    "Dark Magician the Magician of Black Magic",
    "Gandora-G the Dragon of Destruction",
    "Lava Golem",
    "The Winged Dragon of Ra - Sphere Mode",
    "Tyrant's Tirade",
    "Dark Magic Attack",
    "Forbidden Droplet",
    "Droll & Lock Bird",
]

SKILL_OPTIONS = [
    "!tachi (Cloudy City #81)",
    "Semua Skill",
    "Master of the Dark & Chaos",
    "The Eye of the United Dragon",
]

TURN_OPTIONS = [
    "Semua",
    "Going 1st",
    "Going 2nd",
]

ACTUAL_SKILL_MAP = {
    "!tachi (Cloudy City #81)": (
        "The Eye of the United Dragon",
        "Efek 2: kembalikan 1 kartu -> play Timaeus & add 2 | Efek 3: Set DMG & add Eye of Timaeus",
    ),
    "The Eye of the United Dragon": (
        "The Eye of the United Dragon",
        "Efek 2: kembalikan 1 kartu -> play Timaeus & add 2 | Efek 3: Set DMG & add Eye of Timaeus",
    ),
    "Master of the Dark & Chaos": (
        "Master of the Dark & Chaos",
        "Efek 1: reveal DARK Spellcaster, kembalikan 1 kartu, kirim DMG ke GY -> add 2 kartu DM",
    ),
}


def _badge_colors(aksi):
    bg = ACTION_COLORS.get(aksi, ACTION_COLOR_DEFAULT)
    fg = "#2A1503" if aksi in ("skill", "summon", "kirim", "draw", "revive") else "#FFFFFF"
    return bg, fg


def card_slug_filename(name):
    return re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_") + ".png"


def load_combos():
    with open(COMBOS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    combos = data.get("combos", [])
    for c in combos:
        for key in ("id", "nama", "skill", "starter", "steps", "end_board", "notes"):
            if key not in c:
                raise ValueError(f"Combo {c.get('id')} kehilangan field {key!r}")
    return combos


def load_disruptions():
    try:
        with open(DISRUPTIONS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def load_decklist():
    try:
        with open(DECKLIST_FILE, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return "(decklist_dm.txt tidak ditemukan.)"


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
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(CLR_ACCENT))
    painter.drawRoundedRect(4, 4, 56, 56, 12, 12)
    painter.setPen(QColor(CLR_ACCENT_INK))
    font = QFont("Segoe UI", 24)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pix.rect(), Qt.AlignCenter, "DM")
    painter.end()
    return QIcon(pix)


def mk_label(text, size=10.0, bold=False, color=None, wrap=True):
    lab = QLabel(text)
    font = QFont("Segoe UI")
    font.setPointSizeF(float(size))
    font.setBold(bold)
    lab.setFont(font)
    if color:
        lab.setStyleSheet(f"color: {color};")
    lab.setWordWrap(wrap)
    if wrap:
        lab.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        lab.setMinimumWidth(0)
    return lab


class WrappedButton(QPushButton):
    """QPushButton dengan QLabel word-wrap agar teks panjang tidak terpotong."""

    def __init__(self, text, border_color, text_color, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.setMinimumWidth(0)
        self.setStyleSheet(
            f"QPushButton {{ text-align: left; border: 1px solid {border_color}; "
            f"background-color: {CLR_SURFACE2}; border-radius: 6px; padding: 6px 8px; }}"
            f"QPushButton:hover {{ border-color: {CLR_ACCENT}; }}"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 5, 6, 5)
        lbl = mk_label(text, 9.0, True, text_color, wrap=True)
        lbl.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        lay.addWidget(lbl)


class OverlayWindow(QMainWindow):
    OPACITY_STEPS = (100, 90, 80, 70, 60)

    def __init__(self, combos, decklist_text, disruptions=None):
        super().__init__()
        self.combos = combos
        self.decklist_text = decklist_text
        self.disruptions = disruptions if disruptions is not None else load_disruptions()
        self.disruption_idx = 0
        self.disruption_open = True
        self._sim_states = []
        self.by_id = {c["id"]: c for c in combos}
        self.current = combos[0] if combos else None
        self.step_idx = 0
        self.hand_picked = set()
        self.gy_picked = set()
        self._pix_cache = {}
        self._drag_pos = None
        self.settings = load_settings()
        self.compact_mode = bool(self.settings.get("compact_mode", False))
        self.skill_filter = self.settings.get("skill_filter", "!tachi (Cloudy City #81)")
        if self.skill_filter not in SKILL_OPTIONS:
            self.skill_filter = "!tachi (Cloudy City #81)"
        self.turn_filter = self.settings.get("turn_filter", "Semua")
        if self.turn_filter not in TURN_OPTIONS:
            self.turn_filter = "Semua"

        self.setWindowTitle("Dark Magician — Duel Links Overlay")
        self.setWindowFlags(
            Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setMinimumSize(340, 520)

        w = int(self.settings.get("w", 410))
        h = int(self.settings.get("h", 720))
        self.resize(max(340, w), max(520, h))
        if "x" in self.settings and "y" in self.settings:
            self.move(int(self.settings["x"]), int(self.settings["y"]))

        opacity = int(self.settings.get("opacity", 95))
        self.setWindowOpacity(max(0.4, min(1.0, opacity / 100.0)))

        self._apply_stylesheet()
        self._build_ui()
        self._setup_tray()

        last_id = self.settings.get("combo_id")
        if last_id in self.by_id:
            self.select_combo(last_id, int(self.settings.get("step_idx", 0)))
        else:
            self._refresh_combo_dropdown()
            self._render_step()

    def _apply_stylesheet(self):
        self.setStyleSheet(f"""
            QMainWindow, QWidget {{
                background-color: {CLR_BG};
                color: {CLR_TEXT};
                font-family: "Segoe UI";
            }}
            QFrame#card {{
                background-color: {CLR_SURFACE};
                border: 1px solid {CLR_BORDER};
                border-radius: 8px;
            }}
            QPushButton {{
                background-color: {CLR_SURFACE2};
                color: {CLR_TEXT};
                border: 1px solid {CLR_BORDER};
                border-radius: 6px;
                padding: 5px 10px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                border-color: {CLR_ACCENT};
            }}
            QPushButton#accent {{
                background-color: {CLR_ACCENT};
                color: {CLR_ACCENT_INK};
                border: none;
            }}
            QPushButton#accent:hover {{
                background-color: {CLR_ACCENT_HOVER};
            }}
            QComboBox {{
                background-color: {CLR_SURFACE2};
                color: {CLR_TEXT};
                border: 1px solid {CLR_BORDER};
                border-radius: 6px;
                padding: 5px 8px;
            }}
            QTabWidget::pane {{
                border: 1px solid {CLR_BORDER};
                border-radius: 6px;
                background: {CLR_BG};
            }}
            QTabBar::tab {{
                background: {CLR_SURFACE};
                color: {CLR_MUTED};
                padding: 6px 12px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }}
            QTabBar::tab:selected {{
                background: {CLR_SURFACE2};
                color: {CLR_ACCENT};
                font-weight: bold;
            }}
        """)

    def _get_pixmap(self, card_name, width):
        key = (card_name, width)
        if key in self._pix_cache:
            return self._pix_cache[key]
        path = os.path.join(TEMPLATES_DIR, card_slug_filename(card_name))
        if os.path.exists(path):
            pix = QPixmap(path).scaledToWidth(width, Qt.SmoothTransformation)
        else:
            pix = QPixmap(width, int(width * 1.45))
            pix.fill(QColor(CLR_SURFACE2))
        self._pix_cache[key] = pix
        return pix

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        lay = QVBoxLayout(root)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)

        # Header (draggable)
        hdr = QFrame()
        hdr.setObjectName("card")
        hdr.installEventFilter(self)
        self.header_widget = hdr
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(10, 6, 8, 6)
        hl.addWidget(mk_label("DARK MAGICIAN OVERLAY", 10.5, True, CLR_ACCENT, False))
        hl.addStretch()

        self.op_slider = QSlider(Qt.Horizontal)
        self.op_slider.setRange(55, 100)
        self.op_slider.setValue(int(self.windowOpacity() * 100))
        self.op_slider.setFixedWidth(65)
        self.op_slider.setToolTip("Transparansi jendela")
        self.op_slider.valueChanged.connect(self._on_opacity_change)
        hl.addWidget(self.op_slider)

        self.btn_compact = QPushButton("Ringkas")
        self.btn_compact.setCheckable(True)
        self.btn_compact.setChecked(self.compact_mode)
        self.btn_compact.setToolTip("Mode ringkas (sembunyikan banner Skill & catatan)")
        self.btn_compact.clicked.connect(self._toggle_compact_mode)
        hl.addWidget(self.btn_compact)

        btn_min = QPushButton("—")
        btn_min.setFixedSize(26, 24)
        btn_min.clicked.connect(self.showMinimized)
        hl.addWidget(btn_min)

        btn_close = QPushButton("✕")
        btn_close.setFixedSize(26, 24)
        btn_close.clicked.connect(self.close)
        hl.addWidget(btn_close)
        lay.addWidget(hdr)

        # Tabs
        self.tabs = QTabWidget()
        lay.addWidget(self.tabs, 1)

        # Tab 1: Combo & Hand Picker
        tab_combo = QWidget()
        tc_lay = QVBoxLayout(tab_combo)
        tc_lay.setContentsMargins(4, 6, 4, 4)
        tc_lay.setSpacing(6)

        # Skill filter + Turn filter
        row_skill = QHBoxLayout()
        row_skill.addWidget(mk_label("Skill:", 9.0, True, CLR_MUTED, False))
        self.skill_box = QComboBox()
        self.skill_box.addItems(SKILL_OPTIONS)
        self.skill_box.setCurrentText(self.skill_filter)
        self.skill_box.setMinimumWidth(0)
        self.skill_box.currentTextChanged.connect(self._on_skill_changed)
        row_skill.addWidget(self.skill_box, 2)

        self.turn_box = QComboBox()
        self.turn_box.addItems(TURN_OPTIONS)
        self.turn_box.setCurrentText(self.turn_filter)
        self.turn_box.setMinimumWidth(0)
        self.turn_box.currentTextChanged.connect(self._on_turn_changed)
        row_skill.addWidget(self.turn_box, 1)
        tc_lay.addLayout(row_skill)

        self.combo_box = QComboBox()
        self.combo_box.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.combo_box.setMinimumContentsLength(12)
        self.combo_box.setMinimumWidth(0)
        self.combo_box.currentIndexChanged.connect(self._on_combo_selected)
        tc_lay.addWidget(self.combo_box)

        # Banner Skill yang dipakai combo aktif + rekomendasi kartu yang diambil
        self.skill_banner = QFrame()
        self.skill_banner.setObjectName("card")
        sb_lay = QVBoxLayout(self.skill_banner)
        sb_lay.setContentsMargins(8, 5, 8, 5)
        sb_lay.setSpacing(2)
        self.lbl_actual_skill = mk_label("Skill: The Eye of the United Dragon", 9.0, True, CLR_ACCENT)
        self.lbl_skill_desc = mk_label("", 8.2, False, CLR_MUTED)
        self.lbl_skill_picks = mk_label("", 8.6, True, CLR_GREEN)
        sb_lay.addWidget(self.lbl_actual_skill)
        sb_lay.addWidget(self.lbl_skill_desc)
        sb_lay.addWidget(self.lbl_skill_picks)
        tc_lay.addWidget(self.skill_banner)

        # Scrollable body for Bisa Jalan + Step Detail
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        body.setMinimumWidth(0)
        self.body_lay = QVBoxLayout(body)
        self.body_lay.setContentsMargins(2, 2, 4, 2)
        self.body_lay.setSpacing(8)
        scroll.setWidget(body)
        tc_lay.addWidget(scroll, 1)

        # Hand picker toggle & grid
        pick_hdr = QHBoxLayout()
        self.btn_toggle_pick = QPushButton("Tandai Kartu Tangan (0)")
        self.btn_toggle_pick.clicked.connect(self._toggle_picker)
        pick_hdr.addWidget(self.btn_toggle_pick, 1)
        btn_reset = QPushButton("Reset")
        btn_reset.clicked.connect(self._reset_hand)
        pick_hdr.addWidget(btn_reset)
        self.body_lay.addLayout(pick_hdr)

        self.pick_frame = QFrame()
        self.pick_frame.setObjectName("card")
        pf_lay = QVBoxLayout(self.pick_frame)
        pf_lay.setContentsMargins(6, 6, 6, 6)
        pf_lay.addWidget(mk_label("Klik kiri = Tangan (oranye) | Klik kanan = GY (ungu)", 8.5, False, CLR_MUTED))
        grid = QGridLayout()
        grid.setSpacing(4)
        self.pick_buttons = {}
        for idx, cname in enumerate(PICK_CARD_NAMES):
            btn = QPushButton()
            btn.setFixedSize(PICK_THUMB_W + 8, int(PICK_THUMB_W * 1.45) + 8)
            btn.setIcon(QIcon(self._get_pixmap(cname, PICK_THUMB_W)))
            btn.setIconSize(QSize(PICK_THUMB_W, int(PICK_THUMB_W * 1.45)))
            btn.setToolTip(cname)
            btn.clicked.connect(lambda _=False, n=cname: self._toggle_hand_card(n))
            btn.setContextMenuPolicy(Qt.CustomContextMenu)
            btn.customContextMenuRequested.connect(lambda _pos, n=cname: self._toggle_gy_card(n))
            self.pick_buttons[cname] = btn
            grid.addWidget(btn, idx // PICK_COLS, idx % PICK_COLS)
        pf_lay.addLayout(grid)
        self.pick_frame.setVisible(False)
        self.body_lay.addWidget(self.pick_frame)

        # Panel Bisa Jalan
        self.bisa_frame = QFrame()
        self.bisa_frame.setObjectName("card")
        self.bisa_lay = QVBoxLayout(self.bisa_frame)
        self.bisa_lay.setContentsMargins(8, 6, 8, 6)
        self.bisa_frame.setVisible(False)
        self.body_lay.addWidget(self.bisa_frame)

        # Step viewer card
        self.step_frame = QFrame()
        self.step_frame.setObjectName("card")
        sf_lay = QVBoxLayout(self.step_frame)
        sf_lay.setContentsMargins(10, 8, 10, 8)
        sf_lay.setSpacing(6)

        self.lbl_step_counter = mk_label("Langkah 1 / 1", 9.0, True, CLR_ACCENT)
        sf_lay.addWidget(self.lbl_step_counter)

        self.lbl_step_title = mk_label("", 11.0, True, CLR_TEXT)
        sf_lay.addWidget(self.lbl_step_title)

        self.cards_strip_widget = QWidget()
        self.cards_strip_lay = QGridLayout(self.cards_strip_widget)
        self.cards_strip_lay.setContentsMargins(0, 2, 0, 2)
        self.cards_strip_lay.setSpacing(6)
        sf_lay.addWidget(self.cards_strip_widget)

        self.lbl_step_desc = mk_label("", 9.5, False, CLR_TEXT)
        sf_lay.addWidget(self.lbl_step_desc)

        self.body_lay.addWidget(self.step_frame)

        # Panel Simulasi State Duel (Field / GY / Banished / Sudah Aktif)
        self.state_frame = QFrame()
        self.state_frame.setObjectName("card")
        st_lay = QVBoxLayout(self.state_frame)
        st_lay.setContentsMargins(8, 6, 8, 6)
        st_lay.setSpacing(3)
        st_lay.addWidget(mk_label("SIMULASI STATE DUEL (LIVE)", 8.5, True, CLR_ACCENT))
        self.lbl_state_field = mk_label("Field: -", 8.4, False, CLR_GREEN)
        self.lbl_state_gy = mk_label("GY: -", 8.4, False, CLR_GY)
        self.lbl_state_banish = mk_label("Banish: -", 8.4, False, "#F78FB3")
        self.lbl_state_act = mk_label("Sudah Aktif: -", 8.2, False, CLR_YELLOW)
        st_lay.addWidget(self.lbl_state_field)
        st_lay.addWidget(self.lbl_state_gy)
        st_lay.addWidget(self.lbl_state_banish)
        st_lay.addWidget(self.lbl_state_act)
        self.body_lay.addWidget(self.state_frame)

        # Panel "Kalau diganggu di sini" (disruption per langkah)
        self.disrupt_frame = QFrame()
        self.disrupt_frame.setObjectName("card")
        df_lay = QVBoxLayout(self.disrupt_frame)
        df_lay.setContentsMargins(8, 6, 8, 6)
        df_lay.setSpacing(6)
        self.btn_disrupt_toggle = QPushButton("Kalau diganggu di sini (0)")
        self.btn_disrupt_toggle.setStyleSheet(
            f"text-align: left; color: {CLR_RED}; border-color: {CLR_RED};"
        )
        self.btn_disrupt_toggle.clicked.connect(self._toggle_disruption_panel)
        df_lay.addWidget(self.btn_disrupt_toggle)

        self.disrupt_body = QWidget()
        self.disrupt_body_lay = QVBoxLayout(self.disrupt_body)
        self.disrupt_body_lay.setContentsMargins(0, 2, 0, 0)
        self.disrupt_body_lay.setSpacing(5)
        df_lay.addWidget(self.disrupt_body)
        self.disrupt_frame.setVisible(False)
        self.body_lay.addWidget(self.disrupt_frame)

        # Endboard & Notes card
        self.info_frame = QFrame()
        self.info_frame.setObjectName("card")
        inf_lay = QVBoxLayout(self.info_frame)
        inf_lay.setContentsMargins(10, 8, 10, 8)
        inf_lay.setSpacing(4)
        inf_lay.addWidget(mk_label("END BOARD", 8.5, True, CLR_GREEN))
        self.lbl_endboard = mk_label("", 9.0, False, CLR_TEXT)
        inf_lay.addWidget(self.lbl_endboard)
        inf_lay.addWidget(mk_label("CATATAN", 8.5, True, CLR_YELLOW))
        self.lbl_notes = mk_label("", 8.8, False, CLR_MUTED)
        inf_lay.addWidget(self.lbl_notes)
        self.body_lay.addWidget(self.info_frame)
        self.body_lay.addStretch()

        # Navigation buttons
        nav = QHBoxLayout()
        self.btn_prev = QPushButton("◀ Sebelumnya")
        self.btn_prev.clicked.connect(self._prev_step)
        nav.addWidget(self.btn_prev, 1)

        self.btn_next = QPushButton("Berikutnya ▶")
        self.btn_next.setObjectName("accent")
        self.btn_next.clicked.connect(self._next_step)
        nav.addWidget(self.btn_next, 1)
        tc_lay.addLayout(nav)

        self.tabs.addTab(tab_combo, "Combo & Tangan")

        # Tab 2: Decklist
        tab_deck = QWidget()
        td_lay = QVBoxLayout(tab_deck)
        td_lay.setContentsMargins(6, 6, 6, 6)
        txt = QPlainTextEdit(self.decklist_text)
        txt.setReadOnly(True)
        txt.setFont(QFont("Consolas", 9))
        txt.setStyleSheet(f"background: {CLR_SURFACE}; color: {CLR_TEXT}; border: 1px solid {CLR_BORDER};")
        td_lay.addWidget(txt)
        self.tabs.addTab(tab_deck, "Decklist & Skill")

    def _setup_tray(self):
        self.tray = QSystemTrayIcon(make_tray_icon(), self)
        menu = QMenu()
        act_show = QAction("Tampilkan / Sembunyikan", self)
        act_show.triggered.connect(lambda: self.setVisible(not self.isVisible()))
        act_quit = QAction("Keluar", self)
        act_quit.triggered.connect(QApplication.quit)
        menu.addAction(act_show)
        menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.show()

    def _filtered_combos(self):
        out = []
        for c in self.combos:
            if self.skill_filter != "Semua Skill" and c.get("skill") != self.skill_filter:
                continue
            turn = c.get("turn", "first")
            if self.turn_filter == "Going 1st" and turn != "first":
                continue
            if self.turn_filter == "Going 2nd" and turn != "second":
                continue
            out.append(c)
        return out

    def _refresh_combo_dropdown(self):
        self.combo_box.blockSignals(True)
        self.combo_box.clear()
        for c in self._filtered_combos():
            self.combo_box.addItem(c["nama"], c["id"])
        if self.current:
            idx = self.combo_box.findData(self.current["id"])
            if idx >= 0:
                self.combo_box.setCurrentIndex(idx)
            elif self.combo_box.count() > 0:
                self.combo_box.setCurrentIndex(0)
                self.current = self.by_id[self.combo_box.currentData()]
                self.step_idx = 0
        self.combo_box.blockSignals(False)

    def _on_skill_changed(self, text):
        self.skill_filter = text
        self._refresh_combo_dropdown()
        self._render_bisa_jalan()
        self._render_step()

    def _on_turn_changed(self, text):
        self.turn_filter = text
        self._refresh_combo_dropdown()
        self._render_bisa_jalan()
        self._render_step()

    def _toggle_compact_mode(self):
        self.compact_mode = self.btn_compact.isChecked()
        self.skill_banner.setVisible(not self.compact_mode)
        self.info_frame.setVisible(not self.compact_mode)

    def _on_combo_selected(self, idx):
        cid = self.combo_box.itemData(idx)
        if cid and cid in self.by_id:
            self.current = self.by_id[cid]
            self.step_idx = 0
            self._render_step()

    def select_combo(self, combo_id, step_idx=0):
        if combo_id not in self.by_id:
            return
        self.current = self.by_id[combo_id]
        self.step_idx = max(0, min(step_idx, len(self.current["steps"]) - 1))
        self._refresh_combo_dropdown()
        self._render_step()

    def _toggle_picker(self):
        vis = not self.pick_frame.isVisible()
        self.pick_frame.setVisible(vis)

    def _toggle_hand_card(self, name):
        if name in self.hand_picked:
            self.hand_picked.remove(name)
        else:
            self.hand_picked.add(name)
            self.gy_picked.discard(name)
        self._refresh_picker_styles()
        self._render_bisa_jalan()
        self._render_step()

    def _toggle_gy_card(self, name):
        if name in self.gy_picked:
            self.gy_picked.remove(name)
        else:
            self.gy_picked.add(name)
            self.hand_picked.discard(name)
        self._refresh_picker_styles()
        self._render_step()

    def _reset_hand(self):
        self.hand_picked.clear()
        self.gy_picked.clear()
        self._refresh_picker_styles()
        self._render_bisa_jalan()
        self._render_step()

    def _refresh_picker_styles(self):
        self.btn_toggle_pick.setText(f"Tandai Kartu Tangan ({len(self.hand_picked)})")
        for cname, btn in self.pick_buttons.items():
            if cname in self.hand_picked:
                btn.setStyleSheet(f"border: 2px solid {CLR_ACCENT}; background: {CLR_SURFACE2};")
            elif cname in self.gy_picked:
                btn.setStyleSheet(f"border: 2px solid {CLR_GY}; background: #241A33;")
            else:
                btn.setStyleSheet("")

    def _render_bisa_jalan(self):
        while self.bisa_lay.count():
            item = self.bisa_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self.hand_picked:
            self.bisa_frame.setVisible(False)
            return

        res = evaluate_dm_combos(
            self.combos, self.hand_picked, self.skill_filter, self.turn_filter
        )
        self.bisa_frame.setVisible(True)
        self.bisa_lay.addWidget(mk_label("ANALISIS TANGAN (BISA JALAN)", 9.0, True, CLR_ACCENT))

        if res["bisa"]:
            for i, entry in enumerate(res["bisa"]):
                c = entry["combo"]
                prefix = "★ PALING MAKSIMAL — " if i == 0 else "✓ "
                btn = WrappedButton(
                    f"{prefix}{c['nama']} (Skor {entry['skor']})",
                    CLR_GREEN,
                    CLR_GREEN,
                )
                btn.clicked.connect(lambda _=False, cid=c["id"]: self.select_combo(cid, 0))
                self.bisa_lay.addWidget(btn)
            top_id = res["bisa"][0]["combo"]["id"]
            if not self.current or self.current["id"] != top_id:
                self.select_combo(top_id, 0)
        else:
            self.bisa_lay.addWidget(mk_label("Belum ada combo penuh yang cocok.", 8.8, False, CLR_MUTED))

        for entry in res["kurang1"][:4]:
            c = entry["combo"]
            miss = entry["missing"][0]
            btn = WrappedButton(
                f"△ Kurang {miss} → {c['nama']}",
                CLR_YELLOW,
                CLR_YELLOW,
            )
            btn.clicked.connect(lambda _=False, cid=c["id"]: self.select_combo(cid, 0))
            self.bisa_lay.addWidget(btn)

    def _render_step(self):
        if not self.current:
            return
        steps = self.current["steps"]
        self.step_idx = max(0, min(self.step_idx, len(steps) - 1))
        st = steps[self.step_idx]

        self._sim_states = simulate_combo_states(
            self.current, extra_hand=self.hand_picked, extra_gy=self.gy_picked
        )
        cur_state = self._sim_states[self.step_idx] if self.step_idx < len(self._sim_states) else {
            "field": [], "gy": list(self.gy_picked), "banished": [], "activated": []
        }

        skill_key = self.current.get("skill", "")
        rec = suggest_skill_picks(
            skill_key,
            self.hand_picked,
            gy_names=cur_state["gy"],
            field_names=cur_state["field"],
            banished_names=cur_state["banished"],
        )
        self.lbl_actual_skill.setText(f"Skill: {rec['skill_name']}")
        self.lbl_skill_desc.setText(rec["cost"])
        picks_txt = " + ".join(rec["picks"]) if rec["picks"] else "(semua target sudah di tangan/GY/field)"
        extra_txt = f" | {rec['extra']}" if rec["extra"] else ""
        self.lbl_skill_picks.setText(f"Ambil dari Skill: {picks_txt}{extra_txt}")

        has_disrupt = bool(self.disruptions.get(self.current["id"], {}).get(str(self.step_idx)))
        warn_txt = "  ⚠ Rawan Gangguan" if has_disrupt else ""
        self.lbl_step_counter.setText(
            f"[{skill_key}]  Langkah {self.step_idx + 1} / {len(steps)}{warn_txt}"
        )
        self.lbl_step_title.setText(st["judul"])
        self.lbl_step_desc.setText(st["penjelasan"])
        self.lbl_endboard.setText(self.current["end_board"])
        self.lbl_notes.setText(self.current["notes"])

        self.lbl_state_field.setText("Field: " + (", ".join(cur_state["field"]) or "-"))
        self.lbl_state_gy.setText("GY: " + (", ".join(cur_state["gy"]) or "-"))
        self.lbl_state_banish.setText("Banish: " + (", ".join(cur_state["banished"]) or "-"))
        self.lbl_state_act.setText("Sudah Aktif: " + (", ".join(cur_state["activated"]) or "-"))

        self.skill_banner.setVisible(not self.compact_mode)
        self.info_frame.setVisible(not self.compact_mode)

        while self.cards_strip_lay.count():
            item = self.cards_strip_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for idx, k in enumerate(st.get("kartu", [])):
            cname = k.get("nama", "")
            aksi = k.get("aksi", "")
            box = QWidget()
            bl = QVBoxLayout(box)
            bl.setContentsMargins(0, 0, 0, 0)
            bl.setSpacing(2)
            img = QLabel()
            img.setPixmap(self._get_pixmap(cname, CARD_THUMB_W))
            img.setToolTip(cname)
            img.setAlignment(Qt.AlignCenter)
            bl.addWidget(img)

            bg, fg = _badge_colors(aksi)
            badge = QLabel(aksi.upper())
            badge.setAlignment(Qt.AlignCenter)
            badge.setStyleSheet(
                f"background:{bg}; color:{fg}; font-size:8pt; font-weight:bold; border-radius:3px; padding:1px 3px;"
            )
            bl.addWidget(badge)
            self.cards_strip_lay.addWidget(box, idx // 4, idx % 4)
        self.cards_strip_lay.setColumnStretch(4, 1)

        self.btn_prev.setEnabled(self.step_idx > 0)
        self.btn_next.setEnabled(self.step_idx < len(steps) - 1)
        self.disruption_idx = 0
        self._render_disruptions()

    def _toggle_disruption_panel(self):
        self.disruption_open = not self.disruption_open
        self.disrupt_body.setVisible(self.disruption_open)

    def _select_disruption(self, idx):
        self.disruption_idx = idx
        self._render_disruptions()

    def _render_disruptions(self):
        while self.disrupt_body_lay.count():
            item = self.disrupt_body_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                while item.layout().count():
                    sub = item.layout().takeAt(0)
                    if sub.widget():
                        sub.widget().deleteLater()

        if not self.current:
            self.disrupt_frame.setVisible(False)
            return

        items = self.disruptions.get(self.current["id"], {}).get(str(self.step_idx), [])
        if not items:
            self.disrupt_frame.setVisible(False)
            return

        self.disrupt_frame.setVisible(True)
        self.btn_disrupt_toggle.setText(f"Kalau diganggu di sini ({len(items)})")
        self.disrupt_body.setVisible(self.disruption_open)

        self.disruption_idx = max(0, min(self.disruption_idx, len(items) - 1))
        btn_grid = QGridLayout()
        btn_grid.setSpacing(4)
        for i, entry in enumerate(items):
            b = QPushButton(entry["kartu"])
            b.setMinimumWidth(0)
            if i == self.disruption_idx:
                b.setStyleSheet(
                    f"background: {CLR_RED}; color: #FFFFFF; border: none; font-size: 8.5pt; padding: 4px 6px;"
                )
            else:
                b.setStyleSheet(
                    f"background: {CLR_SURFACE2}; color: {CLR_MUTED}; border: 1px solid {CLR_BORDER}; font-size: 8.5pt; padding: 4px 6px;"
                )
            b.clicked.connect(lambda _=False, idx=i: self._select_disruption(idx))
            btn_grid.addWidget(b, i // 2, i % 2)
        self.disrupt_body_lay.addLayout(btn_grid)

        cur = items[self.disruption_idx]
        self.disrupt_body_lay.addWidget(mk_label("Apa yang terjadi:", 8.4, True, CLR_RED))
        self.disrupt_body_lay.addWidget(mk_label(cur["terjadi"], 8.8, False, CLR_TEXT))
        self.disrupt_body_lay.addWidget(mk_label(cur["judul"], 8.8, True, CLR_ACCENT))

        for s_idx, st in enumerate(cur.get("steps", [])):
            step_box = QFrame()
            step_box.setStyleSheet(
                f"background-color: {CLR_SURFACE2}; border: 1px solid {CLR_BORDER}; border-radius: 6px;"
            )
            sl = QVBoxLayout(step_box)
            sl.setContentsMargins(7, 5, 7, 5)
            sl.setSpacing(4)
            sl.addWidget(mk_label(st.get("judul", f"Langkah {s_idx + 1}"), 8.6, True, CLR_TEXT))

            kartu_list = st.get("kartu", [])
            if kartu_list:
                strip = QWidget()
                sgrid = QGridLayout(strip)
                sgrid.setContentsMargins(0, 1, 0, 1)
                sgrid.setSpacing(5)
                for k_idx, k in enumerate(kartu_list):
                    cname = k.get("nama", "")
                    aksi = k.get("aksi", "")
                    kbox = QWidget()
                    kl = QVBoxLayout(kbox)
                    kl.setContentsMargins(0, 0, 0, 0)
                    kl.setSpacing(2)
                    img = QLabel()
                    img.setPixmap(self._get_pixmap(cname, 52))
                    img.setToolTip(cname)
                    img.setAlignment(Qt.AlignCenter)
                    kl.addWidget(img)
                    bg, fg = _badge_colors(aksi)
                    badge = QLabel(aksi.upper())
                    badge.setAlignment(Qt.AlignCenter)
                    badge.setStyleSheet(
                        f"background:{bg}; color:{fg}; font-size:7.5pt; font-weight:bold; border-radius:3px; padding:1px 2px;"
                    )
                    kl.addWidget(badge)
                    sgrid.addWidget(kbox, k_idx // 4, k_idx % 4)
                sgrid.setColumnStretch(4, 1)
                sl.addWidget(strip)

            sl.addWidget(mk_label(st.get("penjelasan", ""), 8.5, False, CLR_MUTED))
            self.disrupt_body_lay.addWidget(step_box)

        self.disrupt_body_lay.addWidget(mk_label(f"End Board: {cur['end_board']}", 8.6, True, CLR_GREEN))

    def _prev_step(self):
        if self.step_idx > 0:
            self.step_idx -= 1
            self._render_step()

    def _next_step(self):
        if self.current and self.step_idx < len(self.current["steps"]) - 1:
            self.step_idx += 1
            self._render_step()

    def _on_opacity_change(self, val):
        self.setWindowOpacity(val / 100.0)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_F8:
            self.showMinimized() if not self.isMinimized() else self.showNormal()
        elif event.key() == Qt.Key_Right:
            self._next_step()
        elif event.key() == Qt.Key_Left:
            self._prev_step()
        super().keyPressEvent(event)

    def eventFilter(self, obj, event):
        if obj is self.header_widget:
            if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                return True
            elif event.type() == QEvent.MouseMove and self._drag_pos is not None:
                self.move(event.globalPosition().toPoint() - self._drag_pos)
                return True
            elif event.type() == QEvent.MouseButtonRelease:
                self._drag_pos = None
                return True
        return super().eventFilter(obj, event)

    def closeEvent(self, event):
        save_settings({
            "x": self.x(),
            "y": self.y(),
            "w": self.width(),
            "h": self.height(),
            "opacity": int(self.windowOpacity() * 100),
            "skill_filter": self.skill_filter,
            "turn_filter": self.turn_filter,
            "compact_mode": self.compact_mode,
            "combo_id": self.current["id"] if self.current else "",
            "step_idx": self.step_idx,
        })
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    try:
        combos = load_combos()
    except Exception as exc:
        QMessageBox.critical(None, "Error", f"Gagal memuat combos_dm.json:\n{exc}")
        return 1
    win = OverlayWindow(combos, load_decklist())
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
