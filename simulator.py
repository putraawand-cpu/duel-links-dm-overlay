#!/usr/bin/env python3
"""Simulator / verifier line combo Memento (Duel Links).

Tujuan: membuktikan apakah tiap langkah combo di combos_memento.json
LEGAL di dalam state game (tangan / field / GY / Deck / zona) atau tidak.

Aturan main simulator:
- Setiap aksi memvalidasi precondition-nya; kalau ilegal, raise SimError
  dengan alasan yang jelas. Simulator TIDAK PERNAH diam-diam memperbaiki
  atau mengarang kartu yang tidak ada di state.
- Langkah JSON yang tidak spesifik (narasi, "lanjutkan seperti biasa",
  cabang "kalau X", varian alternatif) -> raise VagueError; runner
  mencatatnya sebagai VAGUE dan melanjutkan dengan asumsi paling
  menguntungkan (asumsi dicatat di laporan).
- Zona Duel Links: 3 zona monster, 3 zona Spell/Trap (field spell
  memakai 1 zona S/T).

Jalankan:  python3 simulator.py
  - Menjalankan ke-9 combo dari starter masing-masing.
  - Mencetak ringkasan + menyimpan laporan lengkap ke SIMULASI-v1.7.txt.
  - Exit code 0 = simulasi selesai jalan (bukan berarti semua LOLOS).
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COMBOS_PATH = os.path.join(HERE, "combos_memento.json")
REPORT_PATH = os.path.join(HERE, "SIMULASI-v1.7.txt")
STATES_PATH = os.path.join(HERE, "combo_states.json")


class SimError(Exception):
    """Langkah ILEGAL: aksi yang diklaim tidak bisa dilakukan di state ini."""


class VagueError(Exception):
    """Langkah VAGUE: JSON tidak cukup spesifik untuk disimulasikan."""


# ---------------------------------------------------------------- data kartu
# level: None untuk Spell/Trap/Link. kind: monster/spell/trap/field/fusion/xyz/link
CARDS = {
    "Mementotlan Angwitch": dict(level=3, kind="monster", memento=True),
    "Mementotlan Tatsunootoshigo": dict(level=5, kind="monster", memento=True),
    "Mementotlan Dark Blade": dict(level=4, kind="monster", memento=True),
    "Mementotlan Goblin": dict(level=1, kind="monster", memento=True),
    "Mementotlan Mace": dict(level=1, kind="monster", memento=True),
    "Mementotlan Ghattic": dict(level=2, kind="monster", memento=True),
    "Mementotlan Shleepy": dict(level=3, kind="monster", memento=True),
    "Mementotlan Akihiron": dict(level=5, kind="monster", memento=True),
    "Mementotlan-Horned Dragon": dict(level=8, kind="monster", memento=True),
    "Mementoal Tecuhtlica - Combined Creation": dict(level=11, kind="monster", memento=True),
    "Mementotlan Fusion": dict(level=None, kind="spell", memento=True),
    "Mementotlan Bone Party": dict(level=None, kind="spell", memento=True),
    "Mementomictlan": dict(level=None, kind="field", memento=True),
    "Mementotlan Cranium Burst": dict(level=None, kind="trap", memento=True),
    "Forbidden Droplet": dict(level=None, kind="spell", memento=False),
    "Cosmic Cyclone": dict(level=None, kind="spell", memento=False),
    "Chain Close": dict(level=None, kind="trap", memento=False),
    "Kumongous, the Sticky String Kaiju": dict(level=7, kind="monster", memento=False),
    "Santa Claws": dict(level=6, kind="monster", memento=False),
    "Mementotlan Twin Dragon": dict(level=7, kind="fusion", memento=True),
    "Mementomictlan Tecuhtlica - Creation King": dict(level=9, kind="fusion", memento=True),
    "Number 60: Dugares the Timeless": dict(level=4, kind="xyz", memento=False),
    "Lyrilusc - Ensemblue Robin": dict(level=1, kind="xyz", memento=False),
    "I:P Masquerena": dict(level=None, kind="link", memento=False),
    "S:P Little Knight": dict(level=None, kind="link", memento=False),
    "Knightmare Phoenix": dict(level=None, kind="link", memento=False),
}

# Deck Mizar v1.4 (Meta Weekly #451) — Main 30
MAIN_DECK = {
    "Mementotlan Angwitch": 2,
    "Kumongous, the Sticky String Kaiju": 1,
    "Santa Claws": 1,
    "Mementotlan Tatsunootoshigo": 2,
    "Mementoal Tecuhtlica - Combined Creation": 1,
    "Mementotlan Dark Blade": 2,
    "Mementotlan Shleepy": 1,
    "Mementotlan-Horned Dragon": 1,
    "Mementotlan Akihiron": 1,
    "Mementotlan Ghattic": 1,
    "Mementotlan Goblin": 1,
    "Mementotlan Mace": 1,
    "Forbidden Droplet": 2,
    "Cosmic Cyclone": 2,
    "Mementotlan Bone Party": 3,
    "Mementotlan Fusion": 3,
    "Mementomictlan": 1,
    "Chain Close": 3,
    "Mementotlan Cranium Burst": 1,
}

# Extra 9
EXTRA_DECK = {
    "Mementomictlan Tecuhtlica - Creation King": 3,
    "Mementotlan Twin Dragon": 1,
    "Number 60: Dugares the Timeless": 1,
    "Lyrilusc - Ensemblue Robin": 1,
    "S:P Little Knight": 1,
    "I:P Masquerena": 1,
    "Knightmare Phoenix": 1,
}

MONSTER_ZONE = 3  # Duel Links: 3 zona monster
ST_ZONE = 3       # Duel Links: 3 zona Spell/Trap (field spell memakai 1)


def is_memento(name):
    return CARDS[name]["memento"]


def level_of(name):
    return CARDS[name]["level"]


# ---------------------------------------------------------------- state
class Sim:
    def __init__(self):
        self.hand = []        # list nama kartu
        self.field_mon = []   # list dict {"name":, "materials": [...], "defense": bool}
        self.field_st = []    # list dict {"name":, "face_up": bool}
        # Field Spell punya zona SENDIRI di Duel Links / Speed Duel (3 monster +
        # 3 S/T + 1 Field Zone) — TIDAK memakai zona S/T. (Koreksi v1.7: v1.6
        # menaruh Field Spell di field_st sehingga endboard DLM yang sah
        # — Mementomictlan + 3 set S/T — akan ditolak sebagai "zona penuh".)
        self.field_spell = None  # nama Field Spell aktif, atau None
        self.gy = []          # list nama kartu
        self.deck = dict(MAIN_DECK)
        self.banished = []    # list nama kartu
        self.extra = dict(EXTRA_DECK)
        self.ns_used = False
        self.hopt = set()     # efek HOPT yang sudah dipakai turn ini
        self.destroyed_by_effect = False  # ada monster sendiri hancur oleh efek kartu turn ini
        self.akihiron_ready = False  # Akihiron di GY + ada Memento tangan/field hancur
        self.gy_via_monster = set()  # nama di GY yang tiba via efek MONSTER Memento
        self.sp_banished = []  # S:P yang ter-banish sementara (kembali End Phase)
        self.log = []         # jejak aksi (untuk laporan)

    # -- util ------------------------------------------------------------
    def _note(self, msg):
        self.log.append(msg)

    def _check_monster_zone(self):
        if len(self.field_mon) >= MONSTER_ZONE:
            raise SimError("zona monster penuh (3/3) — tidak ada ruang untuk monster baru")

    def _check_st_zone(self):
        if len(self.field_st) >= ST_ZONE:
            raise SimError("zona Spell/Trap penuh (3/3) — tidak ada ruang")

    def _in_hand(self, name):
        if name not in self.hand:
            raise SimError("%s tidak ada di tangan (tangan: %s)"
                           % (name, ", ".join(self.hand) if self.hand else "kosong"))

    def _on_field(self, name):
        if not any(m["name"] == name for m in self.field_mon):
            raise SimError("%s tidak ada di field monster (field: %s)"
                           % (name, ", ".join(m["name"] for m in self.field_mon) or "kosong"))

    def _in_gy(self, name):
        if name not in self.gy:
            raise SimError("%s tidak ada di GY (GY: %s)"
                           % (name, ", ".join(sorted(set(self.gy))) or "kosong"))

    def _in_deck(self, name):
        if self.deck.get(name, 0) <= 0:
            raise SimError("%s tidak ada lagi di Deck (sisa 0)" % name)

    def _in_extra(self, name):
        if self.extra.get(name, 0) <= 0:
            raise SimError("%s tidak ada lagi di Extra Deck (sisa 0)" % name)

    def _take_hand(self, name):
        self._in_hand(name)
        self.hand.remove(name)

    def _take_field_mon(self, name):
        self._on_field(name)
        for i, m in enumerate(self.field_mon):
            if m["name"] == name:
                return self.field_mon.pop(i)
        raise AssertionError("unreachable")

    def _take_gy(self, name):
        self._in_gy(name)
        self.gy.remove(name)
        self.gy_via_monster.discard(name)

    def _take_deck(self, name):
        self._in_deck(name)
        self.deck[name] -= 1

    def _take_extra(self, name):
        self._in_extra(name)
        self.extra[name] -= 1

    def _put_field_mon(self, name, materials=None, defense=False):
        self._check_monster_zone()
        self.field_mon.append({"name": name, "materials": list(materials or []),
                               "defense": defense})

    def _use_hopt(self, key, desc):
        if key in self.hopt:
            raise SimError("efek %s sudah dipakai turn ini (HOPT)" % desc)
        self.hopt.add(key)

    def _field_mon_names(self):
        return [m["name"] for m in self.field_mon]

    def gy_distinct_names(self):
        return sorted(set(self.gy))

    # -- setup -----------------------------------------------------------
    def setup_hand(self, names, note=""):
        """Tangan awal = HANYA kartu starter yang tertera di JSON."""
        for n in names:
            if n not in CARDS:
                raise VagueError("starter '%s' bukan nama kartu konkret "
                                 "(placeholder) — %s" % (n, note))
            self._take_deck(n)
            self.hand.append(n)
        self._note("Tangan awal: %s" % ", ".join(names))

    # -- aksi dasar ------------------------------------------------------
    def normal_summon(self, name):
        self._in_hand(name)
        if CARDS[name]["kind"] not in ("monster",):
            raise SimError("%s bukan monster — tidak bisa Normal Summon" % name)
        if self.ns_used:
            raise SimError("Normal Summon sudah dipakai turn ini")
        if level_of(name) is not None and level_of(name) >= 5:
            raise SimError("Normal Summon %s (Level %d) butuh tribute — "
                           "tidak ada tribute di line ini" % (name, level_of(name)))
        if level_of(name) is None:
            raise SimError("%s tidak punya Level — bukan monster normal" % name)
        self._take_hand(name)
        self.ns_used = True
        self._put_field_mon(name)
        self._note("Normal Summon %s" % name)

    def destroy_monster(self, name, by_effect=True, by_memento_monster=False):
        """Hancurkan monster di field -> GY. by_effect=True = oleh efek kartu."""
        mon = self._take_field_mon(name)
        self.gy.append(name)
        if by_effect:
            self.destroyed_by_effect = True
            if by_memento_monster:
                self.gy_via_monster.add(name)
        # Trigger Akihiron: Memento di field hancur saat Akihiron di GY.
        if ("Mementotlan Akihiron" in self.gy and is_memento(name)
                and name != "Mementotlan Akihiron"):
            self.akihiron_ready = True
        self._note("Hancurkan %s di field%s -> GY"
                   % (name, " (oleh efek kartu)" if by_effect else ""))

    def destroy_from_hand(self, name, by_effect=True):
        """Hancurkan kartu di tangan (mis. efek Twin Dragon)."""
        self._take_hand(name)
        self.gy.append(name)
        if by_effect:
            self.destroyed_by_effect = True
        if ("Mementotlan Akihiron" in self.gy and is_memento(name)):
            self.akihiron_ready = True
        self._note("Hancurkan %s di tangan (oleh efek kartu) -> GY" % name)

    def send_deck_to_gy(self, names, by_monster_effect=False):
        """Kirim kartu dari Deck ke GY. Nama harus beda-beda."""
        if len(set(names)) != len(names):
            raise SimError("kiriman ke GY harus nama beda-beda: %s" % ", ".join(names))
        for n in names:
            self._in_deck(n)
            if not is_memento(n):
                raise SimError("%s bukan kartu Memento — tidak bisa dikirim "
                               "oleh efek Memento" % n)
        for n in names:
            self._take_deck(n)
            self.gy.append(n)
            if by_monster_effect:
                self.gy_via_monster.add(n)
        self._note("Kirim dari Deck ke GY: %s" % ", ".join(names))

    def search_deck(self, name):
        """Add 1 kartu dari Deck ke tangan."""
        self._take_deck(name)
        self.hand.append(name)
        self._note("Search dari Deck -> tangan: %s" % name)

    def add_gy_to_hand(self, name):
        self._take_gy(name)
        self.hand.append(name)
        self._note("Ambil dari GY -> tangan: %s" % name)

    def banish_from_gy(self, name):
        self._take_gy(name)
        self.banished.append(name)
        self._note("Banish dari GY: %s" % name)

    def set_card(self, name):
        self._in_hand(name)
        if CARDS[name]["kind"] not in ("spell", "trap", "field"):
            raise SimError("%s bukan Spell/Trap — tidak bisa di-set" % name)
        self._take_hand(name)
        self._check_st_zone()
        self.field_st.append({"name": name, "face_up": False})
        self._note("Set %s" % name)

    def activate_field_spell(self, name):
        self._in_hand(name)
        if CARDS[name]["kind"] != "field":
            raise SimError("%s bukan Field Spell" % name)
        self._take_hand(name)
        if self.field_spell is not None:
            self.gy.append(self.field_spell)
            self._note("Field Spell lama %s diganti -> GY" % self.field_spell)
        self.field_spell = name
        self._note("Aktifkan Field Spell %s (zona Field sendiri, bukan zona S/T)"
                   % name)

    def flip_trap(self, name):
        for st in self.field_st:
            if st["name"] == name and not st["face_up"]:
                st["face_up"] = True
                self._note("Balik (aktifkan) %s" % name)
                return
        raise SimError("%s tidak ada yang set di field — tidak bisa diaktifkan" % name)

    # -- ringkasan state -------------------------------------------------
    def state_summary(self):
        return {
            "field_mon": self._field_mon_names(),
            "field_spell": self.field_spell or "-",
            "field_st": ["%s%s" % (s["name"], "" if s["face_up"] else " (set)")
                         for s in self.field_st],
            "hand": list(self.hand),
            "gy": sorted(set(self.gy)),
            "gy_count": len(self.gy),
            "gy_distinct": len(set(self.gy)),
            "banished": list(self.banished),
            "deck_left": sum(self.deck.values()),
            "extra_left": sum(self.extra.values()),
        }


# ---------------------------------------------------------------- efek kartu
# Teks efek yang dipakai = yang sudah terverifikasi (lihat brief). Setiap
# metode memvalidasi precondition dan raise SimError kalau ilegal.
class Effects(Sim):
    # -- Angwitch ------------------------------------------------------
    def angwitch_search(self, target="Mementotlan Tatsunootoshigo"):
        """Efek 1 Angwitch (saat Normal/SS): add 1 monster Memento dari Deck."""
        self._on_field("Mementotlan Angwitch")
        self._use_hopt("angwitch:search", "Angwitch (search)")
        if target == "Mementotlan Angwitch":
            raise SimError("Angwitch tidak bisa mencari dirinya sendiri")
        if CARDS[target]["kind"] not in ("monster", "fusion"):
            raise SimError("Angwitch hanya bisa mencari MONSTER Memento, "
                           "bukan %s" % target)
        self.search_deck(target)
        self._note("Angwitch efek 1: search %s" % target)

    def angwitch_eff2(self, target, destroy_target):
        """Efek 2 Angwitch: target Memento Lv<=2 di GY; hancurkan 1 Memento
        yang kamu kontrol, SS target itu. HOPT."""
        self._on_field("Mementotlan Angwitch")
        self._use_hopt("angwitch:eff2", "Angwitch efek ke-2")
        self._in_gy(target)
        if not is_memento(target):
            raise SimError("Angwitch efek 2 hanya bisa target monster Memento")
        if level_of(target) is None or level_of(target) > 2:
            raise SimError("Angwitch efek 2 hanya bisa target monster Memento "
                           "Level 2 atau lebih rendah — %s Level %s"
                           % (target, level_of(target)))
        self._on_field(destroy_target)
        if not is_memento(destroy_target):
            raise SimError("Angwitch efek 2 harus menghancurkan monster Memento")
        self.destroy_monster(destroy_target, by_effect=True, by_memento_monster=True)
        self._take_gy(target)
        self._put_field_mon(target)
        self._note("Angwitch efek 2: hancurkan %s, SS %s dari GY"
                   % (destroy_target, target))

    # -- Tatsunootoshigo -------------------------------------------------
    def ss_tatsu(self):
        """SS Tatsu dari tangan: tidak boleh ada monster face-up non-Memento."""
        self._in_hand("Mementotlan Tatsunootoshigo")
        for m in self.field_mon:
            if not is_memento(m["name"]):
                raise SimError("Tatsunootoshigo tidak bisa di-SS: ada monster "
                               "non-Memento di field (%s)" % m["name"])
        self._take_hand("Mementotlan Tatsunootoshigo")
        self._put_field_mon("Mementotlan Tatsunootoshigo")
        self._note("SS Tatsunootoshigo dari tangan")

    def tatsu_effect(self, destroy_target, sends):
        """Efek Tatsu: hancurkan 1 Memento yang kamu kontrol, kirim Memento
        nama-beda dari Deck ke GY yang TOTAL Level-nya <= Level asli monster
        yang dihancurkan. HOPT."""
        self._on_field("Mementotlan Tatsunootoshigo")
        self._use_hopt("tatsu:send", "Tatsunootoshigo (kirim)")
        self._on_field(destroy_target)
        if not is_memento(destroy_target):
            raise SimError("Tatsunootoshigo harus menghancurkan monster Memento")
        cap = level_of(destroy_target)
        total = 0
        for n in sends:
            if CARDS[n]["kind"] not in ("monster", "fusion"):
                raise SimError("Tatsunootoshigo hanya mengirim MONSTER Memento, "
                               "bukan %s" % n)
            total += level_of(n)
        if total > cap:
            raise SimError(
                "Tatsunootoshigo ILEGAL: total Level kiriman %d (%s) melebihi "
                "Level monster yang dihancurkan (%s, Level %d)"
                % (total, " + ".join("%s %d" % (n, level_of(n)) for n in sends),
                   destroy_target, cap))
        self.destroy_monster(destroy_target, by_effect=True, by_memento_monster=True)
        self.send_deck_to_gy(sends, by_monster_effect=True)
        self._note("Tatsunootoshigo efek: hancurkan %s (Lv%d), kirim %s "
                   "(total Lv%d <= %d)" % (destroy_target, cap, ", ".join(sends), total, cap))

    # -- Dark Blade ------------------------------------------------------
    def dark_blade_eff2(self, target):
        """Efek 2 Dark Blade: hancurkan 1 Memento yang kamu kontrol, SS 1
        Memento Lv<=3 dari Deck. HOPT. Body-netral (hancurkan 1, SS 1)."""
        self._on_field("Mementotlan Dark Blade")
        self._use_hopt("darkblade:eff2", "Dark Blade efek ke-2")
        self._in_deck(target)
        if not is_memento(target):
            raise SimError("Dark Blade efek 2 hanya SS monster Memento")
        if level_of(target) is None or level_of(target) > 3:
            raise SimError("Dark Blade efek 2 hanya SS monster Memento Level 3 "
                           "atau lebih rendah — %s Level %s"
                           % (target, level_of(target)))
        self.destroy_monster("Mementotlan Dark Blade", by_effect=True,
                             by_memento_monster=True)
        self._take_deck(target)
        self._put_field_mon(target)
        self._note("Dark Blade efek 2: hancurkan dirinya, SS %s dari Deck" % target)

    # -- Goblin ----------------------------------------------------------
    def goblin_effect(self, destroy_target, sends):
        """Efek Goblin (FIELD, HOPT): hancurkan 1 Memento yang kamu kontrol,
        kirim maks 2 kartu Memento nama-beda dari DECK SAJA ke GY."""
        self._on_field("Mementotlan Goblin")
        self._use_hopt("goblin:send", "Goblin (kirim)")
        self._on_field(destroy_target)
        if not is_memento(destroy_target):
            raise SimError("Goblin harus menghancurkan monster Memento")
        if len(sends) > 2:
            raise SimError("Goblin hanya bisa mengirim maks 2 kartu (diminta %d)"
                           % len(sends))
        self.destroy_monster(destroy_target, by_effect=True, by_memento_monster=True)
        self.send_deck_to_gy(sends, by_monster_effect=True)
        self._note("Goblin efek: hancurkan %s, kirim %s dari Deck ke GY"
                   % (destroy_target, ", ".join(sends)))

    # -- Mace ------------------------------------------------------------
    def mace_effect(self, destroy_target, search_name):
        """Efek Mace (FIELD, HOPT): hancurkan 1 Memento yang kamu kontrol,
        add 1 kartu Memento APA SAJA dari Deck ke tangan."""
        self._on_field("Mementotlan Mace")
        self._use_hopt("mace:search", "Mace (search)")
        self._on_field(destroy_target)
        if not is_memento(destroy_target):
            raise SimError("Mace harus menghancurkan monster Memento")
        if search_name == "Mementotlan Mace":
            raise SimError("Mace tidak bisa mencari dirinya sendiri")
        if not is_memento(search_name):
            raise SimError("Mace hanya bisa mencari kartu Memento, bukan %s"
                           % search_name)
        self.destroy_monster(destroy_target, by_effect=True, by_memento_monster=True)
        self.search_deck(search_name)
        self._note("Mace efek: hancurkan %s, search %s" % (destroy_target, search_name))

    # -- Ghattic ---------------------------------------------------------
    def ghattic_revive(self):
        """Ghattic: kalau dikirim ke GY oleh efek MONSTER Memento, SS dirinya."""
        if "Mementotlan Ghattic" not in self.gy:
            raise SimError("Ghattic tidak ada di GY — tidak bisa revive")
        if "Mementotlan Ghattic" not in self.gy_via_monster:
            raise SimError("Ghattic di GY TIDAK dikirim oleh efek monster "
                           "Memento (mis. dikirim efek Spell) — tidak bisa revive")
        self._take_gy("Mementotlan Ghattic")
        self._put_field_mon("Mementotlan Ghattic")
        self._note("Ghattic revive sendiri dari GY")

    def ghattic_add(self, name):
        """Ghattic saat Normal/SS: add 1 kartu Memento dari GY ke tangan."""
        self._on_field("Mementotlan Ghattic")
        if name == "Mementotlan Ghattic":
            raise SimError("Ghattic tidak bisa mengambil dirinya sendiri")
        self.add_gy_to_hand(name)
        self._note("Ghattic efek: ambil %s dari GY ke tangan" % name)

    # -- Shleepy ---------------------------------------------------------
    def shleepy_ss_from_hand(self):
        """Quick Effect Shleepy: SS dari tangan di turn ada monster yang kamu
        kontrol hancur oleh efek kartu."""
        self._in_hand("Mementotlan Shleepy")
        if not self.destroyed_by_effect:
            raise SimError("Shleepy tidak bisa SS: belum ada monster kamu yang "
                           "hancur oleh efek kartu turn ini")
        self._use_hopt("shleepy:ss", "Shleepy (SS dari tangan)")
        self._take_hand("Mementotlan Shleepy")
        self._put_field_mon("Mementotlan Shleepy")
        self._note("Shleepy SS sendiri dari tangan")

    def shleepy_fusion(self, result, materials):
        """Shleepy saat Normal/SS: Fusion Summon 1 Fusion Memento pakai
        material tangan/field."""
        self._on_field("Mementotlan Shleepy")
        if result not in ("Mementotlan Twin Dragon",
                          "Mementomictlan Tecuhtlica - Creation King"):
            raise SimError("Shleepy hanya bisa Fusion Summon monster Fusion "
                           "Memento, bukan %s" % result)
        need = 2 if result == "Mementotlan Twin Dragon" else 3
        if len(materials) != need:
            raise SimError("%s butuh %d material, diberi %d"
                           % (result, need, len(materials)))
        self._fusion_summon(result, [(n, loc) for n, loc in materials],
                            via_shleepy=True)

    # -- Akihiron --------------------------------------------------------
    def akihiron_self_ss(self):
        """Akihiron di GY: SS dirinya saat ada Memento di tangan/field yang
        hancur. (Spesifikasi efek di brief tidak mencatat batas HOPT
        untuk efek ini — lihat catatan di laporan bila dipakai 2x/turn.)"""
        if "Mementotlan Akihiron" not in self.gy:
            raise SimError("Akihiron tidak ada di GY — tidak bisa SS sendiri")
        if not self.akihiron_ready:
            raise SimError("Akihiron tidak bisa SS: belum ada monster Memento "
                           "di tangan/field yang hancur selagi dia di GY")
        self._take_gy("Mementotlan Akihiron")
        self.akihiron_ready = False
        self._put_field_mon("Mementotlan Akihiron")
        self._note("Akihiron SS sendiri dari GY")

    def akihiron_destroy_add(self, name):
        """Akihiron hancur oleh efek kartu: add 1 kartu Memento lain yang
        banished/di GY ke tangan."""
        if name == "Mementotlan Akihiron":
            raise SimError("Akihiron tidak bisa mengambil dirinya sendiri")
        if name in self.banished:
            self.banished.remove(name)
            self.hand.append(name)
            self._note("Akihiron efek: ambil %s yang ter-banish ke tangan" % name)
        elif name in self.gy:
            self._take_gy(name)
            self.hand.append(name)
            self._note("Akihiron efek: ambil %s dari GY ke tangan" % name)
        else:
            raise SimError("Akihiron: %s tidak ada di banished maupun GY" % name)

    # -- Horned Dragon ---------------------------------------------------
    def horned_ss(self):
        """Horned Dragon: SS dari tangan kalau GY ada 3+ nama Memento beda."""
        self._in_hand("Mementotlan-Horned Dragon")
        names = [n for n in set(self.gy) if is_memento(n)]
        if len(names) < 3:
            raise SimError("Horned Dragon tidak bisa SS: GY baru %d nama "
                           "Memento beda (butuh 3+)" % len(names))
        self._take_hand("Mementotlan-Horned Dragon")
        self._put_field_mon("Mementotlan-Horned Dragon")
        self._note("Horned Dragon SS dari tangan (GY %d nama beda)" % len(names))

    # -- Fusion / Twin / Creation King -----------------------------------
    def _fusion_summon(self, result, materials, via_shleepy=False):
        """Inti Fusion Summon. materials = list (nama, lokasi) dengan lokasi
        'hand'/'field'/'gy'. Material GY hanya boleh kalau ada monster
        sendiri yang hancur oleh efek kartu turn ini; material GY di-SHUFFLE
        kembali ke Deck (bukan ke GY)."""
        self._in_extra(result)
        need = 2 if result == "Mementotlan Twin Dragon" else 3
        if len(materials) != need:
            raise SimError("%s butuh %d material 'Memento', diberi %d"
                           % (result, need, len(materials)))
        for name, loc in materials:
            if not is_memento(name):
                raise SimError("material Fusion harus monster Memento, bukan %s" % name)
            if loc == "hand":
                self._in_hand(name)
            elif loc == "field":
                self._on_field(name)
            elif loc == "gy":
                self._in_gy(name)
                if not via_shleepy and not self.destroyed_by_effect:
                    raise SimError("material GY (%s) tidak boleh: belum ada "
                                   "monster kamu yang hancur oleh efek kartu "
                                   "turn ini" % name)
            else:
                raise SimError("lokasi material tidak dikenal: %s" % loc)
        for name, loc in materials:
            if loc == "hand":
                self._take_hand(name)
                self.gy.append(name)
            elif loc == "field":
                self._take_field_mon(name)
                self.gy.append(name)
            else:  # gy -> shuffle kembali ke Deck
                self._take_gy(name)
                self.deck[name] = self.deck.get(name, 0) + 1
                self._note("Material GY %s di-shuffle kembali ke Deck" % name)
        self._take_extra(result)
        self._put_field_mon(result)
        self._note("Fusion Summon %s (material: %s)"
                   % (result, ", ".join("%s[%s]" % (n, l) for n, l in materials)))

    def fusion_spell(self, result, materials):
        """Mementotlan Fusion (Quick-Play Spell) dari tangan."""
        self._in_hand("Mementotlan Fusion")
        self._take_hand("Mementotlan Fusion")
        self._fusion_summon(result, materials)
        self.gy.append("Mementotlan Fusion")
        self._note("Mementotlan Fusion dipakai -> GY")

    def twin_effect(self, destroy_name, destroy_loc, adds):
        """Twin Dragon saat Fusion Summon: hancurkan 1 Memento di tangan/
        field face-up, add maks 2 Memento nama-beda dari Deck."""
        self._on_field("Mementotlan Twin Dragon")
        if len(adds) > 2:
            raise SimError("Twin Dragon hanya add maks 2 monster (diminta %d)"
                           % len(adds))
        if len(set(adds)) != len(adds):
            raise SimError("Twin Dragon: kartu yang di-add harus nama beda")
        if destroy_loc == "hand":
            self.destroy_from_hand(destroy_name, by_effect=True)
        elif destroy_loc == "field":
            if not is_memento(destroy_name):
                raise SimError("Twin Dragon hanya menghancurkan monster Memento")
            self.destroy_monster(destroy_name, by_effect=True, by_memento_monster=True)
        else:
            raise SimError("lokasi hancur Twin Dragon tidak dikenal: %s" % destroy_loc)
        for n in adds:
            if not is_memento(n):
                raise SimError("Twin Dragon hanya add monster Memento, bukan %s" % n)
            self.search_deck(n)
        self._note("Twin Dragon efek: hancurkan %s[%s], add %s"
                   % (destroy_name, destroy_loc, ", ".join(adds) or "-"))

    def creation_king_send(self, sends):
        """Creation King saat Fusion Summon: kirim 3 kartu Memento dari
        Deck dan/atau Extra Deck ke GY. sends = list (nama, 'deck'/'extra')."""
        self._on_field("Mementomictlan Tecuhtlica - Creation King")
        if len(sends) != 3:
            raise SimError("Creation King harus mengirim tepat 3 kartu (diberi %d)"
                           % len(sends))
        for name, loc in sends:
            if not is_memento(name):
                raise SimError("Creation King hanya mengirim kartu Memento, "
                               "bukan %s" % name)
            if loc == "deck":
                self._in_deck(name)
            elif loc == "extra":
                self._in_extra(name)
            else:
                raise SimError("lokasi kirim Creation King tidak dikenal: %s" % loc)
        for name, loc in sends:
            if loc == "deck":
                self._take_deck(name)
            else:
                self._take_extra(name)
            self.gy.append(name)
            # Dikirim oleh efek monster Memento -> Ghattic yang terkirim bisa revive.
            self.gy_via_monster.add(name)
        self._note("Creation King efek: kirim ke GY: %s"
                   % ", ".join("%s[%s]" % (n, l) for n, l in sends))

    def creation_king_gy_effect(self):
        """Creation King di GY: banish -> add Mementomictlan dari Deck."""
        self._in_gy("Mementomictlan Tecuhtlica - Creation King")
        self._use_hopt("king:gy", "Creation King (efek GY)")
        self.banish_from_gy("Mementomictlan Tecuhtlica - Creation King")
        self.search_deck("Mementomictlan")
        self._note("Creation King efek GY: banish, add Mementomictlan")

    def fusion_gy_effect(self, destroy_target, add_name):
        """Mementotlan Fusion di GY: banish dirinya, hancurkan 1 monster yang
        kamu kontrol, add 1 Spell/Trap Memento dari Deck."""
        self._in_gy("Mementotlan Fusion")
        self._use_hopt("fusion:gy", "Mementotlan Fusion (efek GY)")
        if not self.field_mon:
            raise SimError("efek GY Fusion butuh 1 monster di field untuk "
                           "dihancurkan — field kosong")
        self._on_field(destroy_target)
        if CARDS[add_name]["kind"] not in ("spell", "trap", "field"):
            raise SimError("efek GY Fusion hanya add Spell/Trap Memento, "
                           "bukan %s" % add_name)
        if not is_memento(add_name):
            raise SimError("efek GY Fusion hanya add kartu Memento, bukan %s"
                           % add_name)
        self.banish_from_gy("Mementotlan Fusion")
        # Hancurkan oleh efek Spell -> BUKAN efek monster (Ghattic tidak revive
        # dari sini, Akihiron tetap bisa SS karena monster di field hancur).
        self.destroy_monster(destroy_target, by_effect=True, by_memento_monster=False)
        self.search_deck(add_name)
        self._note("Fusion efek GY: banish, hancurkan %s, add %s"
                   % (destroy_target, add_name))

    # -- Bone Party ------------------------------------------------------
    def bone_party(self, destroy_name, destroy_loc, mode, target_name):
        """Bone Party: hancurkan 1 Memento di tangan/field face-up, ambil 1
        Memento dari Deck dengan nama BEDA — add ke tangan ATAU SS Defense.
        mode 'ss' atau 'add'."""
        self._in_hand("Mementotlan Bone Party")
        if not is_memento(destroy_name):
            raise SimError("Bone Party hanya menghancurkan monster Memento")
        if target_name == destroy_name:
            raise SimError("Bone Party: monster pengganti harus nama BEDA dari "
                           "yang dihancurkan (%s)" % destroy_name)
        if destroy_loc == "hand":
            self.destroy_from_hand(destroy_name, by_effect=True)
        elif destroy_loc == "field":
            self.destroy_monster(destroy_name, by_effect=True, by_memento_monster=True)
        else:
            raise SimError("lokasi hancur Bone Party tidak dikenal: %s" % destroy_loc)
        self._take_hand("Mementotlan Bone Party")
        self.gy.append("Mementotlan Bone Party")
        if mode == "ss":
            self._take_deck(target_name)
            self._put_field_mon(target_name, defense=True)
            self._note("Bone Party: hancurkan %s[%s], SS %s dari Deck (Defense)"
                       % (destroy_name, destroy_loc, target_name))
        elif mode == "add":
            self.search_deck(target_name)
            self._note("Bone Party: hancurkan %s[%s], add %s dari Deck ke tangan"
                       % (destroy_name, destroy_loc, target_name))
        else:
            raise SimError("mode Bone Party tidak dikenal: %s" % mode)

    # -- Mementomictlan --------------------------------------------------
    def mementomictlan_trigger(self, ss_name, destroyed_level):
        """Field spell: saat monster kamu hancur, SS 1 Memento Level LEBIH
        RENDAH dari tangan/GY. Efek ini 1x per turn."""
        if self.field_spell != "Mementomictlan":
            raise SimError("Mementomictlan tidak aktif di Field Zone")
        self._use_hopt("mementomictlan:ss",
                       "Mementomictlan (SS saat monster hancur)")
        if level_of(ss_name) is None or level_of(ss_name) >= destroyed_level:
            raise SimError("Mementomictlan hanya SS Memento Level LEBIH RENDAH "
                           "dari %d — %s Level %s"
                           % (destroyed_level, ss_name, level_of(ss_name)))
        if ss_name in self.hand:
            self._take_hand(ss_name)
        elif ss_name in self.gy:
            self._take_gy(ss_name)
        else:
            raise SimError("Mementomictlan: %s tidak ada di tangan maupun GY"
                           % ss_name)
        self._put_field_mon(ss_name)
        self._note("Mementomictlan efek: SS %s (Lv%d < Lv%d)"
                   % (ss_name, level_of(ss_name), destroyed_level))

    def mementomictlan_end_phase(self, set_name):
        """End Phase (1x/turn): Set 1 Spell/Trap Memento dari GY."""
        if self.field_spell != "Mementomictlan":
            raise SimError("Mementomictlan tidak aktif di Field Zone")
        self._use_hopt("mementomictlan:end", "Mementomictlan (End Phase)")
        self._in_gy(set_name)
        if CARDS[set_name]["kind"] not in ("spell", "trap", "field"):
            raise SimError("Mementomictlan End Phase hanya Set Spell/Trap, "
                           "bukan %s" % set_name)
        if not is_memento(set_name):
            raise SimError("Mementomictlan End Phase hanya Set kartu Memento")
        self._take_gy(set_name)
        self._check_st_zone()
        self.field_st.append({"name": set_name, "face_up": False})
        self._note("Mementomictlan End Phase: Set %s dari GY" % set_name)

    # -- Combined Creation -----------------------------------------------
    def combined_creation_ss(self, names5):
        """SS Combined Creation (tangan/GY): shuffle 5 monster Memento NAMA
        BEDA (selain dirinya) dari tangan dan/atau GY ke Deck."""
        problems = []
        if ("Mementoal Tecuhtlica - Combined Creation" not in self.hand
                and "Mementoal Tecuhtlica - Combined Creation" not in self.gy):
            problems.append("Combined Creation tidak ada di tangan maupun GY "
                            "(masih di Deck)")
        if len(names5) != 5 or len(set(names5)) != 5:
            problems.append("Combined Creation butuh tepat 5 nama beda (diberi %d)"
                            % len(names5))
        avail = sorted({n for n in list(self.hand) + list(self.gy)
                        if n != "Mementoal Tecuhtlica - Combined Creation"
                        and CARDS[n]["kind"] in ("monster", "fusion", "xyz")
                        and is_memento(n)})
        missing = [n for n in names5 if n not in self.hand and n not in self.gy]
        if missing:
            problems.append("nama shuffle tidak ada di tangan/GY: %s "
                            "(hanya %d nama tersedia: %s — butuh 5)"
                            % (", ".join(missing), len(avail),
                               ", ".join(avail) or "-"))
        if problems:
            raise SimError("SS Combined Creation ILEGAL: " + "; ".join(problems))
        for n in names5:
            if n == "Mementoal Tecuhtlica - Combined Creation":
                raise SimError("5 nama shuffle TIDAK boleh termasuk Combined "
                               "Creation sendiri")
            if CARDS[n]["kind"] not in ("monster", "fusion", "xyz"):
                raise SimError("shuffle Combined Creation hanya monster, bukan %s" % n)
            if not is_memento(n):
                raise SimError("shuffle Combined Creation hanya monster Memento, "
                               "bukan %s" % n)
        for n in names5:
            if n in self.hand:
                self.hand.remove(n)
            else:
                self._take_gy(n)
            self.deck[n] = self.deck.get(n, 0) + 1
        if "Mementoal Tecuhtlica - Combined Creation" in self.hand:
            self._take_hand("Mementoal Tecuhtlica - Combined Creation")
        else:
            self._take_gy("Mementoal Tecuhtlica - Combined Creation")
        self._put_field_mon("Mementoal Tecuhtlica - Combined Creation")
        self._note("SS Combined Creation (shuffle 5 nama: %s)"
                   % ", ".join(names5))

    # -- Xyz / Link ------------------------------------------------------
    def xyz_summon(self, result, materials):
        """Xyz Summon: material harus di field dengan Level = Rank."""
        self._in_extra(result)
        rank = level_of(result)
        if len(materials) < 2:
            raise SimError("Xyz Summon %s butuh minimal 2 material" % result)
        for m in materials:
            self._on_field(m)
            if level_of(m) != rank:
                raise SimError("Xyz %s (Rank %d): material %s Level %d — "
                               "tidak cocok" % (result, rank, m, level_of(m)))
        taken = [self._take_field_mon(m) for m in materials]
        self._take_extra(result)
        self._put_field_mon(result, materials=materials)
        self._note("Xyz Summon %s (material: %s)"
                   % (result, ", ".join(materials)))

    def dugares_effect2(self, target):
        """Dugares efek ke-2: detach 2 material, skip Main Phase 1 turn
        berikut, SS 1 monster dari GY dalam Defense."""
        mon = None
        for m in self.field_mon:
            if m["name"] == "Number 60: Dugares the Timeless":
                mon = m
                break
        if mon is None:
            raise SimError("Dugares tidak ada di field")
        if len(mon["materials"]) < 2:
            raise SimError("Dugares hanya punya %d material (butuh detach 2)"
                           % len(mon["materials"]))
        self._in_gy(target)
        mon["materials"] = []
        self._take_gy(target)
        self._put_field_mon(target, defense=True)
        self._note("Dugares efek 2: detach 2, SS %s dari GY (Defense, "
                   "skip MP1 turn berikut)" % target)

    def link_summon(self, result, materials):
        """Link Summon: jumlah material = Link Rating. I:P butuh 2 monster
        non-Link."""
        self._in_extra(result)
        if len(materials) != 2:
            raise SimError("Link Summon %s butuh 2 material (diberi %d)"
                           % (result, len(materials)))
        for m in materials:
            self._on_field(m)
            if result == "I:P Masquerena" and CARDS[m]["kind"] == "link":
                raise SimError("I:P Masquerena butuh 2 monster non-Link — "
                               "%s adalah Link" % m)
        for m in materials:
            self._take_field_mon(m)
            self.gy.append(m)
        self._take_extra(result)
        self._put_field_mon(result)
        self._note("Link Summon %s (material: %s)" % (result, ", ".join(materials)))

    # -- Shleepy (hancur) / Twin float / Droplet / S:P / King / Combined --
    def shleepy_destroy_send(self, name):
        """Shleepy hancur (battle/efek kartu): kirim 1 kartu Memento dari
        Deck ke GY (kecuali Shleepy)."""
        if "Mementotlan Shleepy" not in self.gy:
            raise SimError("Shleepy tidak ada di GY — efek hancurnya tidak bisa jalan")
        if not self.destroyed_by_effect:
            raise SimError("Shleepy tidak hancur oleh efek kartu turn ini")
        if name == "Mementotlan Shleepy":
            raise SimError("Shleepy tidak bisa mengirim dirinya sendiri")
        self.send_deck_to_gy([name])
        self._note("Shleepy (hancur): kirim %s dari Deck ke GY" % name)

    def twin_float(self, target):
        """Twin Dragon yang di-Fusion Summon lalu hancur: SS 1 monster
        Memento Level 6 atau lebih rendah dari GY."""
        if "Mementotlan Twin Dragon" not in self.gy:
            raise SimError("Twin Dragon tidak ada di GY — float-nya tidak bisa jalan")
        self._in_gy(target)
        if not is_memento(target):
            raise SimError("Twin float hanya SS monster Memento, bukan %s" % target)
        if level_of(target) is None or level_of(target) > 6:
            raise SimError("Twin float hanya SS Memento Level 6 atau lebih rendah "
                           "— %s Level %s" % (target, level_of(target)))
        self._take_gy(target)
        self._put_field_mon(target)
        self._note("Twin Dragon float: SS %s dari GY" % target)

    def droplet_cost(self, names):
        """Forbidden Droplet (biaya): buang kartu lain dari tangan/field ke GY.
        Negate efek monster lawan sebanyak kartu yang dibuang — target lawan
        tidak dimodelkan (tidak ada state lawan di sim), hanya dicatat."""
        self._in_hand("Forbidden Droplet")
        if not names:
            raise SimError("Droplet butuh minimal 1 kartu sebagai biaya")
        for n in names:
            if n == "Forbidden Droplet":
                raise SimError("Droplet tidak bisa membuang dirinya sendiri sebagai biaya")
            self._in_hand(n)
        self._take_hand("Forbidden Droplet")
        self.gy.append("Forbidden Droplet")
        for n in names:
            self._take_hand(n)
            self.gy.append(n)
        self._note("Forbidden Droplet: buang %s (biaya), negate %d efek monster "
                   "lawan + ATK mereka jadi setengah (target lawan tidak dimodelkan)"
                   % (", ".join(names), len(names)))

    def sp_banish(self):
        """S:P Little Knight (Quick Effect, giliran lawan): banish 1 kartu
        lawan + dirinya sendiri sampai End Phase. S:P BENAR-BENAR pergi dari
        field (zonanya kosong — ini yang memungkinkan revive Combined
        Creation dari board penuh 3/3); ia kembali lewat sp_return()."""
        self._on_field("S:P Little Knight")
        self._use_hopt("sp:banish", "S:P Little Knight (banish)")
        self._take_field_mon("S:P Little Knight")
        self.sp_banished.append("S:P Little Knight")
        self._note("S:P Little Knight: banish 1 kartu lawan + dirinya sendiri "
                   "sampai End Phase (1 zona monster kosong)")

    def sp_return(self):
        """S:P Little Knight kembali dari banish sementara di End Phase.
        Kalau tidak ada zona kosong, ia tetap ter-banish (aturan resmi)."""
        if "S:P Little Knight" not in self.sp_banished:
            raise SimError("S:P Little Knight tidak sedang ter-banish sementara")
        self._check_monster_zone()
        self.sp_banished.remove("S:P Little Knight")
        self._put_field_mon("S:P Little Knight")
        self._note("S:P Little Knight kembali ke field (End Phase)")

    def king_destroy(self, own_name):
        """Creation King (Quick Effect): hancurkan 1 monster Memento sendiri
        dan jumlah kartu lawan yang sama. Kartu lawan tidak dimodelkan — hanya
        dicatat. Efek lanjutan monster sendiri yang hancur (mis. Horned Dragon
        menghancurkan 3 kartu face-up) juga tidak dimodelkan."""
        self._on_field("Mementomictlan Tecuhtlica - Creation King")
        self._on_field(own_name)
        if not is_memento(own_name):
            raise SimError("King hanya menghancurkan monster Memento sendiri, "
                           "bukan %s" % own_name)
        self.destroy_monster(own_name, by_effect=True, by_memento_monster=True)
        self._note("Creation King Quick Effect: hancurkan %s + 1 kartu lawan "
                   "(efek lanjutan %s tidak dimodelkan)" % (own_name, own_name))

    def combined_creation_revive(self, name):
        """Combined Creation (1x/turn): kalau lawan mengaktifkan kartu/efek,
        SS 1 monster Memento dari tangan/GY."""
        if "Mementoal Tecuhtlica - Combined Creation" not in self._field_mon_names():
            raise SimError("Combined Creation tidak ada di field — efek "
                           "revive-nya tidak bisa jalan")
        self._use_hopt("combined:revive", "Combined Creation (revive)")
        if name in self.hand:
            self._take_hand(name)
        elif name in self.gy:
            self._take_gy(name)
        else:
            raise SimError("Combined Creation: %s tidak ada di tangan maupun GY"
                           % name)
        self._put_field_mon(name)
        self._note("Combined Creation (lawan aktifkan efek): SS %s" % name)

    # -- Cranium Burst / Chain Close -------------------------------------
    def cranium_negate(self):
        """Cranium Burst: negate efek monster lawan — butuh Combined Creation
        di field (ATK/DEF-nya -1000) dan Cranium Burst face-up."""
        if not any(s["name"] == "Mementotlan Cranium Burst" and s["face_up"]
                   for s in self.field_st):
            raise SimError("Cranium Burst tidak aktif face-up di field")
        if "Mementoal Tecuhtlica - Combined Creation" not in self._field_mon_names():
            raise SimError("Cranium Burst butuh Combined Creation di field "
                           "untuk negate — tidak ada di field "
                           "(field: %s)" % ", ".join(self._field_mon_names()))
        self._note("Cranium Burst: negate efek monster lawan "
                   "(Combined Creation -1000 ATK/DEF)")

    def chain_close(self):
        """Chain Close (Normal Trap per DLM): hanya bisa aktif saat ada kartu
        yang hancur (battle/efek) dan terkirim dari field ke GY."""
        if not self.destroyed_by_effect:
            raise SimError("Chain Close tidak bisa aktif: belum ada kartu yang "
                           "hancur turn ini")
        self._note("Chain Close aktif: lawan tidak bisa aktifkan Spell/Trap "
                   "turn ini")


# ---------------------------------------------------------------- encode combo
# Setiap combo di-encode sebagai LIST langkah (urutan = JSON). Satu langkah
# adalah fungsi yang menerima Sim `s` dan boleh:
#   - mengeksekusi aksi normal            -> langkah OK
#   - raise VagueError(pesan)             -> langkah VAGUE (pesan dicatat),
#     runner LANJUT ke langkah berikut. Kalau aksi sudah dieksekusi sebelum
#     raise, aksi itu tetap berlaku (asumsi paling menguntungkan, dicatat).
#   - raise SimError(pesan)               -> langkah ILEGAL, combo BERHENTI.
#
# Helper pembangun langkah: aksi ditulis sebagai (nama_metode, args).
def _seq(*actions):
    def run(s):
        for name, args in actions:
            getattr(s, name)(*args)
    return run


def _vague(msg, *actions):
    """Jalankan aksi (asumsi paling menguntungkan), lalu tandai VAGUE."""
    def run(s):
        for name, args in actions:
            getattr(s, name)(*args)
        raise VagueError(msg)
    return run


def _vague_only(msg):
    def run(s):
        raise VagueError(msg)
    return run


# -- setup tiap combo (tangan awal / board awal) -------------------------
def _setup_angwitch(s):
    s.setup_hand(["Mementotlan Angwitch"])


def _setup_dark_blade(s):
    s.setup_hand(["Mementotlan Dark Blade"])


def _setup_goblin(s):
    s.setup_hand(["Mementotlan Goblin"])


def _setup_tatsu(s):
    # v1.7: line 1-kartu — starter HANYA Tatsunootoshigo (bukan 2 kartu).
    s.setup_hand(["Mementotlan Tatsunootoshigo"])


def _setup_otk(s):
    # v1.7: tangan = Droplet (board breaker) + Angwitch (starter) + Dark Blade
    # (biaya buang Droplet langkah 1). Skill TIDAK dimodelkan — tangan awal
    # tetap kartu-kartu ini (Skill hanya cara mencari starter).
    s.setup_hand(["Forbidden Droplet", "Mementotlan Angwitch",
                  "Mementotlan Dark Blade"])


def _setup_disruption(s):
    # v1.7: board BARU (endboard Angwitch/Dark Blade): King + S:P + Combined
    # Creation + Mementomictlan + set Bone Party / Fusion / Cranium Burst.
    # GY = sisa nama dari line Angwitch (9 nama). Tangan = Chain Close
    # (asumsi yang ditulis di JSON).
    s.deck["Mementomictlan"] -= 1
    s.field_spell = "Mementomictlan"
    for st in ["Mementotlan Bone Party", "Mementotlan Fusion",
               "Mementotlan Cranium Burst"]:
        s.deck[st] -= 1
        s.field_st.append({"name": st, "face_up": False})
    for n in ["Mementotlan Angwitch", "Mementotlan Dark Blade",
              "Mementotlan Goblin", "Mementotlan Mace",
              "Mementotlan Ghattic", "Mementotlan Shleepy",
              "Mementotlan Tatsunootoshigo", "Mementotlan Akihiron",
              "Mementotlan-Horned Dragon"]:
        s.deck[n] -= 1
        s.gy.append(n)
    s.deck["Mementoal Tecuhtlica - Combined Creation"] -= 1
    s.field_mon.append({"name": "Mementoal Tecuhtlica - Combined Creation",
                        "materials": [], "defense": False})
    s._take_extra("Mementomictlan Tecuhtlica - Creation King")
    s.field_mon.append({"name": "Mementomictlan Tecuhtlica - Creation King",
                        "materials": [], "defense": False})
    s._take_extra("S:P Little Knight")
    s.field_mon.append({"name": "S:P Little Knight",
                        "materials": [], "defense": False})
    s._take_deck("Chain Close")
    s.hand.append("Chain Close")
    s._note("SETUP (board baru v1.7): field King + S:P + Combined Creation, "
            "Field Spell Mementomictlan, set Bone Party/Fusion/Cranium Burst, "
            "GY 9 nama, tangan Chain Close")


def _setup_robin(s):
    # Starter: Goblin + Mace + Enabler (placeholder) -> asumsi Angwitch.
    s.setup_hand(["Mementotlan Goblin", "Mementotlan Mace"])
    s._take_deck("Mementotlan Angwitch")
    s.hand.append("Mementotlan Angwitch")
    s._note("ASUMSI: enabler placeholder = Angwitch")


def _setup_dugares(s):
    s.setup_hand(["Mementotlan Angwitch", "Mementotlan Dark Blade",
                  "Mementotlan Fusion", "Mementotlan Bone Party"])


def _setup_recovery(s):
    s._note("SETUP: tidak ada state awal konkret (starter = situasi)")


SETUPS = {
    "angwitch-1-kartu-going-first": _setup_angwitch,
    "dark-blade-1-kartu-going-first": _setup_dark_blade,
    "goblin-1-kartu-going-first": _setup_goblin,
    "tatsunootoshigo-extender-2-kartu": _setup_tatsu,
    "otk-going-second-combined-creation": _setup_otk,
    "giliran-lawan-disruption": _setup_disruption,
    "goblin-mace-ensemblue-robin": _setup_robin,
    "dugares-ensemblue-robin": _setup_dugares,
    "kalau-combo-diganggu-recovery": _setup_recovery,
}

# -- langkah tiap combo ---------------------------------------------------
ANG = "Mementotlan Angwitch"
TATSU = "Mementotlan Tatsunootoshigo"
DBLADE = "Mementotlan Dark Blade"
GOBLIN = "Mementotlan Goblin"
MACE = "Mementotlan Mace"
GHATTIC = "Mementotlan Ghattic"
SHLEEPY = "Mementotlan Shleepy"
AKI = "Mementotlan Akihiron"
HORNED = "Mementotlan-Horned Dragon"
FUSION = "Mementotlan Fusion"
BONE = "Mementotlan Bone Party"
FIELD = "Mementomictlan"
TWIN = "Mementotlan Twin Dragon"
KING = "Mementomictlan Tecuhtlica - Creation King"
COMBINED = "Mementoal Tecuhtlica - Combined Creation"
CRANIUM = "Mementotlan Cranium Burst"
DUGARES = "Number 60: Dugares the Timeless"
ROBIN = "Lyrilusc - Ensemblue Robin"
IP = "I:P Masquerena"

COMBO_STEPS = {
    # 1. Angwitch 1 kartu (DLM guide §1, 20 langkah)
    "angwitch-1-kartu-going-first": [
        # 1. NS Angwitch, search Tatsu
        _seq(("normal_summon", (ANG,)), ("angwitch_search", (TATSU,))),
        # 2. SS Tatsu; hancurkan dirinya (Lv5), kirim Goblin+Mace+Shleepy (5)
        _seq(("ss_tatsu", ()),
             ("tatsu_effect", (TATSU, [GOBLIN, MACE, SHLEEPY]))),
        # 3. Angwitch efek 2: target Mace, hancurkan Angwitch, SS Mace
        _seq(("angwitch_eff2", (MACE, ANG))),
        # 4. Mace efek: hancurkan dirinya, search Fusion
        _seq(("mace_effect", (MACE, FUSION))),
        # 5. Fusion: Creation King (Tatsu + Mace + Angwitch dari GY)
        _seq(("fusion_spell", (KING, [(TATSU, "gy"), (MACE, "gy"),
                                       (ANG, "gy")]))),
        # 6. King kirim King ke-2 + Akihiron + Ghattic ke GY
        _seq(("creation_king_send", ([(KING, "extra"), (AKI, "deck"),
                                      (GHATTIC, "deck")],))),
        # 7. Ghattic revive, ambil Shleepy dari GY
        _seq(("ghattic_revive", ()), ("ghattic_add", (SHLEEPY,))),
        # 8. King ke-2 di GY: banish, add Mementomictlan; aktifkan
        _seq(("creation_king_gy_effect", ()), ("activate_field_spell", (FIELD,))),
        # 9. Shleepy SS dari tangan; Fusion Summon Twin Dragon
        _seq(("shleepy_ss_from_hand", ()),
             ("shleepy_fusion", (TWIN, [(SHLEEPY, "field"),
                                        (GHATTIC, "field")]))),
        # 10. Twin efek: hancurkan dirinya, add Horned + Combined Creation
        _seq(("twin_effect", (TWIN, "field", [HORNED, COMBINED]))),
        # 11. Chain: Twin revive Goblin, Akihiron SS sendiri
        _seq(("twin_float", (GOBLIN,)), ("akihiron_self_ss", ())),
        # 12. Fusion efek GY: banish, hancurkan Akihiron, add Bone Party
        _seq(("fusion_gy_effect", (AKI, BONE))),
        # 13. Chain: Mementomictlan revive Shleepy, Akihiron ambil Fusion
        _seq(("mementomictlan_trigger", (SHLEEPY, 5)),
             ("akihiron_destroy_add", (FUSION,))),
        # 14. Goblin efek: hancurkan Shleepy, kirim Dark Blade + Cranium Burst
        _seq(("goblin_effect", (SHLEEPY, [DBLADE, CRANIUM]))),
        # 15. Shleepy hancur: kirim Tatsunootoshigo ke-2 ke GY
        _seq(("shleepy_destroy_send", (TATSU,))),
        # 16. SS Horned Dragon dari tangan
        _seq(("horned_ss", ())),
        # 17. Link Summon S:P Little Knight (Horned + Goblin)
        _seq(("link_summon", ("S:P Little Knight", [HORNED, GOBLIN]))),
        # 18. SS Combined Creation (shuffle Twin, Ghattic, Shleepy, Goblin,
        #     Dark Blade)
        _seq(("combined_creation_ss", ([TWIN, GHATTIC, SHLEEPY, GOBLIN,
                                        DBLADE],))),
        # 19. Set Bone Party + Fusion
        _seq(("set_card", (BONE,)), ("set_card", (FUSION,))),
        # 20. End Phase: Mementomictlan Set Cranium Burst dari GY
        _seq(("mementomictlan_end_phase", (CRANIUM,))),
    ],
    # 2. Dark Blade 1 kartu (DLM guide §2, 22 langkah)
    "dark-blade-1-kartu-going-first": [
        # 1. NS Dark Blade (JANGAN pakai efek discard-nya)
        _seq(("normal_summon", (DBLADE,))),
        # 2. Dark Blade efek 2: hancurkan dirinya, SS Angwitch dari Deck
        _seq(("dark_blade_eff2", (ANG,))),
        # 3. Angwitch efek 1: search Tatsunootoshigo
        _seq(("angwitch_search", (TATSU,))),
        # 4. SS Tatsu; hancurkan dirinya, kirim Goblin+Mace+Shleepy (5)
        _seq(("ss_tatsu", ()),
             ("tatsu_effect", (TATSU, [GOBLIN, MACE, SHLEEPY]))),
        # 5. Angwitch efek 2: hancurkan dirinya, SS Mace dari GY
        _seq(("angwitch_eff2", (MACE, ANG))),
        # 6. Mace efek: hancurkan dirinya, search Fusion
        _seq(("mace_effect", (MACE, FUSION))),
        # 7. Fusion: Creation King (Tatsu + Mace + Dark Blade dari GY)
        _seq(("fusion_spell", (KING, [(TATSU, "gy"), (MACE, "gy"),
                                       (DBLADE, "gy")]))),
        # 8. King kirim King ke-2 + Akihiron + Ghattic ke GY
        _seq(("creation_king_send", ([(KING, "extra"), (AKI, "deck"),
                                      (GHATTIC, "deck")],))),
        # 9. Ghattic revive, ambil Shleepy dari GY
        _seq(("ghattic_revive", ()), ("ghattic_add", (SHLEEPY,))),
        # 10. King ke-2 di GY: banish, add Mementomictlan; aktifkan
        _seq(("creation_king_gy_effect", ()), ("activate_field_spell", (FIELD,))),
        # 11. SS Shleepy dari tangan; Fusion Summon Twin Dragon
        _seq(("shleepy_ss_from_hand", ()),
             ("shleepy_fusion", (TWIN, [(SHLEEPY, "field"),
                                        (GHATTIC, "field")]))),
        # 12. Twin efek: hancurkan dirinya, add Horned + Combined Creation
        _seq(("twin_effect", (TWIN, "field", [HORNED, COMBINED]))),
        # 13. Chain: Twin revive Goblin, Akihiron SS sendiri
        _seq(("twin_float", (GOBLIN,)), ("akihiron_self_ss", ())),
        # 14. Fusion efek GY: banish, hancurkan Akihiron, add Bone Party
        _seq(("fusion_gy_effect", (AKI, BONE))),
        # 15. Chain: Mementomictlan revive Shleepy, Akihiron ambil Fusion
        _seq(("mementomictlan_trigger", (SHLEEPY, 5)),
             ("akihiron_destroy_add", (FUSION,))),
        # 16. Goblin efek: hancurkan Shleepy, kirim Dark Blade + Cranium Burst
        _seq(("goblin_effect", (SHLEEPY, [DBLADE, CRANIUM]))),
        # 17. Shleepy hancur: kirim Tatsunootoshigo ke-2 ke GY
        _seq(("shleepy_destroy_send", (TATSU,))),
        # 18. SS Horned Dragon dari tangan
        _seq(("horned_ss", ())),
        # 19. Link Summon S:P Little Knight (Horned + Goblin)
        _seq(("link_summon", ("S:P Little Knight", [HORNED, GOBLIN]))),
        # 20. SS Combined Creation (shuffle Twin, Ghattic, Shleepy, Goblin,
        #     Dark Blade)
        _seq(("combined_creation_ss", ([TWIN, GHATTIC, SHLEEPY, GOBLIN,
                                        DBLADE],))),
        # 21. Set Bone Party + Fusion
        _seq(("set_card", (BONE,)), ("set_card", (FUSION,))),
        # 22. End Phase: Mementomictlan Set Cranium Burst dari GY
        _seq(("mementomictlan_end_phase", (CRANIUM,))),
    ],
    # 3. Goblin 1 kartu (DLM guide §3, 19 langkah)
    "goblin-1-kartu-going-first": [
        # 1. NS Goblin; efek: hancurkan dirinya, kirim Ghattic + Fusion
        _seq(("normal_summon", (GOBLIN,)),
             ("goblin_effect", (GOBLIN, [GHATTIC, FUSION]))),
        # 2. Ghattic revive, ambil Fusion dari GY
        _seq(("ghattic_revive", ()), ("ghattic_add", (FUSION,))),
        # 3. Fusion: Twin Dragon (Ghattic field + Goblin GY)
        _seq(("fusion_spell", (TWIN, [(GHATTIC, "field"), (GOBLIN, "gy")]))),
        # 4. Twin efek: hancurkan dirinya, add Shleepy + Tatsunootoshigo
        _seq(("twin_effect", (TWIN, "field", [SHLEEPY, TATSU]))),
        # 5. Twin float: SS Ghattic dari GY
        _seq(("twin_float", (GHATTIC,))),
        # 6. SS Shleepy dari tangan; Fusion Summon Creation King
        #    (Tatsu tangan + Shleepy + Ghattic field)
        _seq(("shleepy_ss_from_hand", ()),
             ("shleepy_fusion", (KING, [(TATSU, "hand"), (SHLEEPY, "field"),
                                        (GHATTIC, "field")]))),
        # 7. King kirim Dark Blade + Akihiron + Combined Creation ke GY
        _seq(("creation_king_send", ([(DBLADE, "deck"), (AKI, "deck"),
                                      (COMBINED, "deck")],))),
        # 8. Fusion efek GY: banish, hancurkan King, add Bone Party
        _seq(("fusion_gy_effect", (KING, BONE))),
        # 9. Akihiron SS sendiri dari GY
        _seq(("akihiron_self_ss", ())),
        # 10. King di GY: banish, add Mementomictlan; aktifkan
        _seq(("creation_king_gy_effect", ()), ("activate_field_spell", (FIELD,))),
        # 11. Bone Party: hancurkan Akihiron, SS Angwitch dari Deck
        _seq(("bone_party", (AKI, "field", "ss", ANG))),
        # 12. Chain: Mementomictlan SS Dark Blade, Angwitch search Horned,
        #     Akihiron ambil Fusion
        _seq(("mementomictlan_trigger", (DBLADE, 5)),
             ("angwitch_search", (HORNED,)),
             ("akihiron_destroy_add", (FUSION,))),
        # 13. Dark Blade efek 2: hancurkan dirinya, SS Mace dari Deck
        _seq(("dark_blade_eff2", (MACE,))),
        # 14. Mace efek: hancurkan dirinya, add Cranium Burst
        _seq(("mace_effect", (MACE, CRANIUM))),
        # 15. SS Horned Dragon dari tangan
        _seq(("horned_ss", ())),
        # 16. Link Summon S:P Little Knight (Horned + Angwitch)
        _seq(("link_summon", ("S:P Little Knight", [HORNED, ANG]))),
        # 17. SS Combined Creation dari GY (shuffle Twin, Ghattic, Shleepy,
        #     Mace, Tatsu)
        _seq(("combined_creation_ss", ([TWIN, GHATTIC, SHLEEPY, MACE,
                                        TATSU],))),
        # 18. Set Cranium Burst + Fusion
        _seq(("set_card", (CRANIUM,)), ("set_card", (FUSION,))),
        # 19. End Phase: Mementomictlan Set Bone Party dari GY
        _seq(("mementomictlan_end_phase", (BONE,))),
    ],
    # 4. Tatsunootoshigo 1 kartu (derived dari teks kartu, 16 langkah)
    "tatsunootoshigo-extender-2-kartu": [
        # 1. SS Tatsunootoshigo dari tangan
        _seq(("ss_tatsu", ())),
        # 2. Tatsu efek: hancurkan dirinya, kirim Goblin+Mace+Ghattic (4);
        #    Ghattic revive, ambil Mace
        _seq(("tatsu_effect", (TATSU, [GOBLIN, MACE, GHATTIC])),
             ("ghattic_revive", ()), ("ghattic_add", (MACE,))),
        # 3. Normal Summon Mace dari tangan
        _seq(("normal_summon", (MACE,))),
        # 4. Mace efek: hancurkan Ghattic, search Fusion; Ghattic revive
        #    lagi, ambil Goblin
        _seq(("mace_effect", (GHATTIC, FUSION)),
             ("ghattic_revive", ()), ("ghattic_add", (GOBLIN,))),
        # 5. Fusion: Creation King (Ghattic + Mace + Tatsu dari GY)
        _seq(("fusion_spell", (KING, [(GHATTIC, "field"), (MACE, "field"),
                                       (TATSU, "gy")]))),
        # 6. King efek: kirim King ke-2 + Akihiron + Shleepy ke GY
        _seq(("creation_king_send", ([(KING, "extra"), (AKI, "deck"),
                                      (SHLEEPY, "deck")],))),
        # 7. King ke-2 di GY: banish, add Mementomictlan; aktifkan
        _seq(("creation_king_gy_effect", ()), ("activate_field_spell", (FIELD,))),
        # 8. Fusion efek GY: banish, hancurkan King, add Bone Party —
        #    Akihiron + Goblin naik
        _seq(("fusion_gy_effect", (KING, BONE)),
             ("akihiron_self_ss", ()),
             ("mementomictlan_trigger", (GOBLIN, 9))),
        # 9. Bone Party: hancurkan Akihiron, SS Angwitch dari Deck;
        #    Akihiron ambil Fusion; Angwitch search Horned
        _seq(("bone_party", (AKI, "field", "ss", ANG)),
             ("angwitch_search", (HORNED,)),
             ("akihiron_destroy_add", (FUSION,))),
        # 10. Fusion: Twin Dragon (Angwitch + Goblin di field)
        _seq(("fusion_spell", (TWIN, [(ANG, "field"), (GOBLIN, "field")]))),
        # 11. Twin efek: hancurkan dirinya, add Combined Creation + Dark
        #     Blade; Twin float SS Ghattic
        _seq(("twin_effect", (TWIN, "field", [COMBINED, DBLADE])),
             ("twin_float", (GHATTIC,))),
        # 12. SS Horned Dragon dari tangan
        _seq(("horned_ss", ())),
        # 13. Link Summon S:P Little Knight (Horned + Ghattic)
        _seq(("link_summon", ("S:P Little Knight", [HORNED, GHATTIC]))),
        # 14. SS Combined Creation: shuffle Twin, Shleepy, Goblin,
        #     Dark Blade, Akihiron
        _seq(("combined_creation_ss", ([TWIN, SHLEEPY, GOBLIN, DBLADE,
                                        AKI],))),
        # 15. End Phase: Mementomictlan Set Bone Party dari GY
        #     (Fusion TIDAK bisa di-set: satu-satunya copy yang terjangkau
        #     sudah dipakai 2x dan berakhir di GY)
        _seq(("mementomictlan_end_phase", (BONE,))),
        # 16. End board: S:P + Combined Creation + Mementomictlan
        #     + set Bone Party (tidak ada aksi game)
        _seq(),
    ],
    # 5. OTK going second (core Angwitch, 19 langkah)
    "otk-going-second-combined-creation": [
        # 1. Board breaker dulu: Droplet buang Dark Blade (biaya)
        _seq(("droplet_cost", ([DBLADE],))),
        # 2. Normal Summon Angwitch, search Tatsunootoshigo
        _seq(("normal_summon", (ANG,)), ("angwitch_search", (TATSU,))),
        # 3. SS Tatsu; hancurkan dirinya, kirim Goblin+Mace+Shleepy (5)
        _seq(("ss_tatsu", ()),
             ("tatsu_effect", (TATSU, [GOBLIN, MACE, SHLEEPY]))),
        # 4. Angwitch efek 2: hancurkan dirinya, SS Mace dari GY
        _seq(("angwitch_eff2", (MACE, ANG))),
        # 5. Mace efek: hancurkan dirinya, search Fusion
        _seq(("mace_effect", (MACE, FUSION))),
        # 6. Fusion: Creation King (Tatsu + Mace + Angwitch dari GY)
        _seq(("fusion_spell", (KING, [(TATSU, "gy"), (MACE, "gy"),
                                       (ANG, "gy")]))),
        # 7. King efek: kirim King ke-2 + Akihiron + Ghattic ke GY
        _seq(("creation_king_send", ([(KING, "extra"), (AKI, "deck"),
                                      (GHATTIC, "deck")],))),
        # 8. Ghattic revive, ambil Shleepy dari GY
        _seq(("ghattic_revive", ()), ("ghattic_add", (SHLEEPY,))),
        # 9. King ke-2 di GY: banish, add Mementomictlan; aktifkan
        _seq(("creation_king_gy_effect", ()), ("activate_field_spell", (FIELD,))),
        # 10. SS Shleepy dari tangan; Fusion Summon Twin Dragon
        _seq(("shleepy_ss_from_hand", ()),
             ("shleepy_fusion", (TWIN, [(SHLEEPY, "field"),
                                        (GHATTIC, "field")]))),
        # 11. Twin efek: hancurkan dirinya, add Horned + Combined Creation
        _seq(("twin_effect", (TWIN, "field", [HORNED, COMBINED]))),
        # 12. Chain: Twin revive Goblin, Akihiron SS sendiri
        _seq(("twin_float", (GOBLIN,)), ("akihiron_self_ss", ())),
        # 13. Fusion efek GY: banish, hancurkan Akihiron, add Bone Party
        _seq(("fusion_gy_effect", (AKI, BONE))),
        # 14. Chain: Mementomictlan revive Shleepy, Akihiron ambil Fusion
        _seq(("mementomictlan_trigger", (SHLEEPY, 5)),
             ("akihiron_destroy_add", (FUSION,))),
        # 15. Goblin efek: hancurkan Shleepy, kirim Dark Blade + Cranium Burst
        _seq(("goblin_effect", (SHLEEPY, [DBLADE, CRANIUM]))),
        # 16. Shleepy hancur: kirim Tatsunootoshigo ke-2 ke GY
        _seq(("shleepy_destroy_send", (TATSU,))),
        # 17. Bone Party: hancurkan Goblin di field, ADD Angwitch ke-2
        #     ke tangan (bebaskan 1 zona monster)
        _seq(("bone_party", (GOBLIN, "field", "add", ANG))),
        # 18. Akihiron SS sendiri dari GY (direct attack aktif turn ini)
        _seq(("akihiron_self_ss", ())),
        # 19. SS Combined Creation: shuffle Twin, Ghattic, Shleepy,
        #     Dark Blade, Tatsu
        _seq(("combined_creation_ss", ([TWIN, GHATTIC, SHLEEPY, DBLADE,
                                        TATSU],))),
        # 20. Serang langsung: Combined Creation 5000 + King 3000 = 8000
        #     (tidak ada aksi state)
        _seq(),
    ],
    # 6. Giliran lawan — disruption (board baru v1.7, 6 langkah)
    "giliran-lawan-disruption": [
        # 1. S:P banish 1 kartu lawan (S:P ikut ter-banish -> 1 zona kosong)
        _seq(("sp_banish", ())),
        # 2. Lawan aktifkan efek -> Combined Creation revive Horned Dragon
        _seq(("combined_creation_revive", (HORNED,))),
        # 3. King Quick Effect: hancurkan Horned + 1 kartu lawan
        #    (Mementomictlan SENGAJA tidak dipakai — zonanya disimpan
        #    buat S:P kembali di End Phase)
        _seq(("king_destroy", (HORNED,))),
        # 4. Cranium Burst: balik + negate efek monster lawan
        _seq(("flip_trap", (CRANIUM,)), ("cranium_negate", ())),
        # 5. Chain Close: kunci Spell/Trap lawan turn ini
        _seq(("chain_close", ())),
        # 6. End Phase: S:P kembali; simpan follow-up
        _seq(("sp_return", ())),
    ],
    # 7. Goblin + Mace -> Robin (rebuilt v1.7, 14 langkah)
    "goblin-mace-ensemblue-robin": [
        # 1. NS Goblin; efek: hancurkan dirinya, kirim Ghattic + Fusion;
        #    Ghattic revive, ambil Fusion
        _seq(("normal_summon", (GOBLIN,)),
             ("goblin_effect", (GOBLIN, [GHATTIC, FUSION])),
             ("ghattic_revive", ()), ("ghattic_add", (FUSION,))),
        # 2. Fusion: Twin Dragon (Ghattic field + Goblin GY)
        _seq(("fusion_spell", (TWIN, [(GHATTIC, "field"), (GOBLIN, "gy")]))),
        # 3. Twin efek: hancurkan dirinya, add Shleepy + Tatsunootoshigo
        _seq(("twin_effect", (TWIN, "field", [SHLEEPY, TATSU]))),
        # 4. Twin float: SS Ghattic dari GY
        _seq(("twin_float", (GHATTIC,))),
        # 5. SS Shleepy dari tangan; Fusion Summon Creation King
        #    (Tatsu tangan + Shleepy + Ghattic field)
        _seq(("shleepy_ss_from_hand", ()),
             ("shleepy_fusion", (KING, [(TATSU, "hand"), (SHLEEPY, "field"),
                                        (GHATTIC, "field")]))),
        # 6. King efek: kirim King ke-2 + Akihiron + Combined Creation ke GY
        _seq(("creation_king_send", ([(KING, "extra"), (AKI, "deck"),
                                      (COMBINED, "deck")],))),
        # 7. King ke-2 di GY: banish, add Mementomictlan; aktifkan
        _seq(("creation_king_gy_effect", ()), ("activate_field_spell", (FIELD,))),
        # 8. Fusion efek GY: banish, hancurkan King, add Bone Party —
        #    Akihiron + Mace naik
        _seq(("fusion_gy_effect", (KING, BONE)),
             ("akihiron_self_ss", ()),
             ("mementomictlan_trigger", (MACE, 9))),
        # 9. Bone Party: hancurkan Akihiron, SS Goblin dari Deck;
        #    Akihiron ambil Fusion
        _seq(("bone_party", (AKI, "field", "ss", GOBLIN)),
             ("akihiron_destroy_add", (FUSION,))),
        # 10. Xyz Summon Ensemblue Robin (Mace + Goblin)
        _seq(("xyz_summon", (ROBIN, [MACE, GOBLIN]))),
        # 11. Fusion: Creation King ke-2 (Angwitch + Ghattic + Tatsu dari GY)
        _seq(("fusion_spell", (KING, [(ANG, "hand"), (GHATTIC, "gy"),
                                       (TATSU, "gy")]))),
        # 12. King ke-2 efek: kirim Dark Blade + Horned + Tatsu ke GY
        _seq(("creation_king_send", ([(DBLADE, "deck"), (HORNED, "deck"),
                                      (TATSU, "deck")],))),
        # 13. SS Combined Creation dari GY: shuffle Twin, Shleepy, Tatsu,
        #     Akihiron, Dark Blade
        _seq(("combined_creation_ss", ([TWIN, SHLEEPY, TATSU, AKI,
                                        DBLADE],))),
        # 14. End board: Robin + King + Combined Creation + Mementomictlan
        _seq(),
    ],
    # 8. Dugares -> Robin (17 langkah, langkah 6 diperbaiki v1.7)
    "dugares-ensemblue-robin": [
        # 1. NS Angwitch, search Tatsu
        _seq(("normal_summon", (ANG,)), ("angwitch_search", (TATSU,))),
        # 2. SS Tatsu; hancurkan dirinya (Lv5), kirim Mace+Goblin+Shleepy (5)
        _seq(("ss_tatsu", ()),
             ("tatsu_effect", (TATSU, [MACE, GOBLIN, SHLEEPY]))),
        # 3. Angwitch efek 2: target Goblin, hancurkan Angwitch, SS Goblin
        _seq(("angwitch_eff2", (GOBLIN, ANG))),
        # 4. Goblin: hancurkan dirinya, kirim Ghattic + Akihiron;
        #    Ghattic SS, add Shleepy ke tangan
        _seq(("goblin_effect", (GOBLIN, [GHATTIC, AKI])),
             ("ghattic_revive", ()), ("ghattic_add", (SHLEEPY,))),
        # 5. Shleepy SS dari tangan; Fusion Summon Twin Dragon
        _seq(("shleepy_ss_from_hand", ()),
             ("shleepy_fusion", (TWIN, [(GHATTIC, "field"),
                                        (SHLEEPY, "field")]))),
        # 6. Twin Dragon: hancurkan DIRINYA, add Horned + Tatsunootoshigo;
        #    Twin float SS Mace dari GY; Akihiron SS sendiri
        #    (PERBAIKAN v1.7 ronde 2: Mace naik lewat Twin float, BUKAN
        #    efek ke-2 Angwitch kedua — HOPT per nama kartu)
        _seq(("twin_effect", (TWIN, "field", [HORNED, TATSU])),
             ("twin_float", (MACE,)),
             ("akihiron_self_ss", ())),
        # 7. Fusion: Creation King (Akihiron field + Tatsu GY + Ghattic GY);
        #    King kirim 3 kartu ke GY (Mace tetap di field)
        _seq(("fusion_spell", (KING, [(AKI, "field"), (TATSU, "gy"),
                                       (GHATTIC, "gy")])),
             ("creation_king_send", ([(KING, "extra"), (CRANIUM, "deck"),
                                      (COMBINED, "deck")],))),
        # 8. King ke-2 di GY: banish, add Mementomictlan; aktifkan
        _seq(("creation_king_gy_effect", ()), ("activate_field_spell", (FIELD,))),
        # 9. Fusion di GY: banish, hancurkan King, add Bone Party #2;
        #    Akihiron SS sendiri; Mementomictlan SS Dark Blade #1 dari TANGAN
        _seq(("fusion_gy_effect", (KING, BONE)),
             ("akihiron_self_ss", ()),
             ("mementomictlan_trigger", (DBLADE, 9))),
        # 10. Bone Party #1: hancurkan Akihiron di field, SS Angwitch #2;
        #     Akihiron kembalikan Fusion yang ter-banish ke tangan
        _seq(("bone_party", (AKI, "field", "ss", ANG)),
             ("akihiron_destroy_add", (FUSION,))),
        # 11. Bone Party #2: hancurkan Angwitch #2 di field, SS Dark Blade #2
        _seq(("bone_party", (ANG, "field", "ss", DBLADE))),
        # 12. Overlay 2 Dark Blade -> Dugares
        _seq(("xyz_summon", (DUGARES, [DBLADE, DBLADE]))),
        # 13. Dugares efek 2: detach 2, SS Goblin dari GY (Defense)
        _seq(("dugares_effect2", (GOBLIN,))),
        # 14. Overlay Mace + Goblin -> Robin
        _seq(("xyz_summon", (ROBIN, [MACE, GOBLIN]))),
        # 15. SS Combined Creation dari GY (shuffle Twin, Shleepy, Akihiron,
        #     Angwitch, Horned)
        _seq(("combined_creation_ss", ([TWIN, SHLEEPY, AKI, ANG, HORNED],))),
        # 16. Set Fusion; End Phase Mementomictlan set Cranium Burst dari GY
        _seq(("set_card", (FUSION,)),
             ("mementomictlan_end_phase", (CRANIUM,))),
    ],
    # 9. Recovery — panduan cabang, bukan line linear
    "kalau-combo-diganggu-recovery": [
        _vague_only("combo ini panduan CABANG (keputusan 'kalau X, lakukan Y'), "
                    "bukan urutan linear — tidak bisa disimulasikan sebagai "
                    "satu line dari satu state awal"),
        _vague_only("cabang kondisional — tidak dieksekusi"),
        _vague_only("cabang kondisional — tidak dieksekusi"),
        _vague_only("cabang kondisional — tidak dieksekusi"),
        _vague_only("cabang kondisional — tidak dieksekusi"),
        _vague_only("cabang kondisional — tidak dieksekusi"),
        _vague_only("cabang kondisional — tidak dieksekusi"),
        _vague_only("cabang kondisional — tidak dieksekusi"),
    ],
}


# -- helper khusus: asumsi kartu ada di tangan (untuk langkah kondisional) --
def _assume_hand(self, name):
    self.hand.append(name)
    self._note("ASUMSI: %s ada di tangan" % name)


Effects._assume_hand = _assume_hand


# ---------------------------------------------------------------- runner
END_BOARD_KEYS = [
    ("Mementomictlan Tecuhtlica - Creation King", "field_mon"),
    ("I:P Masquerena", "field_mon"),
    ("S:P Little Knight", "field_mon"),
    ("Mementotlan Twin Dragon", "field_mon"),
    ("Lyrilusc - Ensemblue Robin", "field_mon"),
    ("Mementoal Tecuhtlica - Combined Creation", "field_mon"),
    ("Number 60: Dugares the Timeless", "field_mon"),
    ("Mementomictlan", "field_spell"),
    ("Mementotlan Cranium Burst", "field_st"),
    ("Mementotlan Fusion", "field_st"),
    ("Mementotlan Akihiron", "field_mon"),
]


def check_end_board(combo, final):
    """Bandingkan end_board yang diklaim JSON dengan state akhir sim.
    Return (cocok_bool, [kunci yang disebut tapi tidak ada], [kunci yang ada])."""
    claimed = combo.get("end_board", "")
    field_mon = final["field_mon"] if final else []
    field_st = [s.split(" (set)")[0] for s in (final["field_st"] if final else [])]
    field_spell = final["field_spell"] if final else "-"
    missing, present = [], []
    for name, where in END_BOARD_KEYS:
        if name in claimed:
            if where == "field_mon":
                here = name in field_mon
            elif where == "field_spell":
                here = field_spell == name
            else:
                here = name in field_st
            (present if here else missing).append(name)
    return (not missing, missing, present)


def run_combo(combo):
    cid = combo["id"]
    steps = combo["steps"]
    s = Effects()
    outcomes = []
    setup_note = ""
    try:
        SETUPS[cid](s)
    except VagueError as e:
        setup_note = str(e)
    except SimError as e:
        return {"id": cid, "nama": combo["nama"], "status": "ILEGAL",
                "outcomes": [(0, "setup", "ILEGAL", str(e))],
                "final": s.state_summary(), "end_board": combo.get("end_board", ""),
                "end_check": (False, [], []), "log": list(s.log),
                "setup_note": setup_note, "stopped_at": 0}
    status = "LOLOS"
    stopped_at = None
    fns = COMBO_STEPS[cid]
    for i, fn in enumerate(fns):
        no = i + 1
        judul = steps[i]["judul"] if i < len(steps) else "-"
        try:
            fn(s)
            outcomes.append((no, judul, "OK", ""))
        except VagueError as e:
            outcomes.append((no, judul, "VAGUE", str(e)))
        except SimError as e:
            outcomes.append((no, judul, "ILEGAL", str(e)))
            status = "ILEGAL"
            stopped_at = no
            break
    if status == "LOLOS" and any(o[2] == "VAGUE" for o in outcomes):
        status = "VAGUE"
    final = s.state_summary()
    ok, missing, present = check_end_board(combo, final)
    return {"id": cid, "nama": combo["nama"], "status": status,
            "outcomes": outcomes, "final": final,
            "end_board": combo.get("end_board", ""),
            "end_check": (ok, missing, present), "log": list(s.log),
            "setup_note": setup_note, "stopped_at": stopped_at}


def _export_state(s):
    """Snapshot state permainan untuk overlay: tangan/field/GY/banished."""
    return {
        "hand": list(s.hand),
        "field": s._field_mon_names(),
        "field_spell": s.field_spell,
        "field_st": [{"name": st["name"], "face_up": bool(st["face_up"])}
                     for st in s.field_st],
        "gy": list(s.gy),
        "banished": list(s.banished),
    }


def export_states(path=STATES_PATH):
    """Jalankan semua combo dan simpan state SESUDAH tiap langkah.

    Dipakai overlay v1.8: saat user mengikuti combo langkah demi langkah,
    GY + tangan yang ditampilkan adalah state langkah itu (bukan tebakan).
    Format: {combo_id: [state_sesudah_langkah_1, ..., state_sesudah_langkah_N]}
    (list index 0 = sesudah langkah 1 — sama seperti step_idx overlay).
    Langkah VAGUE tetap di-snapshot (state apa adanya); langkah ILEGAL
    menghentikan combo itu (langkah sesudahnya tidak ada).
    """
    with open(COMBOS_PATH, encoding="utf-8") as f:
        data = json.load(f)
    out = {}
    for combo in data["combos"]:
        cid = combo["id"]
        s = Effects()
        try:
            SETUPS[cid](s)
        except (VagueError, SimError):
            pass
        states = []
        for fn in COMBO_STEPS[cid]:
            try:
                fn(s)
            except VagueError:
                pass
            except SimError:
                break
            states.append(_export_state(s))
        out[cid] = states
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return out


def fmt_state(final):
    if final is None:
        return "  (tidak ada state akhir)"
    lines = [
        "  Field monster : %s" % (", ".join(final["field_mon"]) or "-"),
        "  Field Spell   : %s (zona sendiri, bukan S/T)" % final["field_spell"],
        "  Field S/T     : %s" % (", ".join(final["field_st"]) or "-"),
        "  Tangan        : %s" % (", ".join(final["hand"]) or "-"),
        "  GY (%d kartu, %d nama beda): %s"
        % (final["gy_count"], final["gy_distinct"], ", ".join(final["gy"]) or "-"),
        "  Banished      : %s" % (", ".join(final["banished"]) or "-"),
        "  Deck sisa     : %d kartu | Extra sisa: %d kartu"
        % (final["deck_left"], final["extra_left"]),
    ]
    return "\n".join(lines)


def build_report(results):
    lines = []
    lines.append("SIMULASI LINE COMBO MEMENTO — Duel Links Overlay v1.7")
    lines.append("=" * 70)
    lines.append("Simulator: simulator.py (state: tangan/field/GY/Deck/banished/")
    lines.append("Extra, zona 3 monster + 3 S/T + 1 Field Zone terpisah, HOPT,")
    lines.append("flag hancur-efek-kartu).")
    lines.append("Deck: Mizar Meta Weekly #451 (Main 30, Extra 9).")
    lines.append("Tangan awal = HANYA kartu starter yang tertera di JSON.")
    lines.append("Status: LOLOS = semua langkah legal | ILEGAL = berhenti di")
    lines.append("langkah itu | VAGUE = langkah tidak spesifik / cabang,")
    lines.append("dilanjutkan dengan asumsi paling menguntungkan (dicatat).")
    lines.append("")
    n_lolos = n_ilegal = n_vague = 0
    for r in results:
        if r["status"] == "LOLOS":
            n_lolos += 1
        elif r["status"] == "ILEGAL":
            n_ilegal += 1
        else:
            n_vague += 1
        lines.append("-" * 70)
        lines.append("[%s] %s" % (r["status"], r["nama"]))
        lines.append("id: %s" % r["id"])
        if r.get("setup_note"):
            lines.append("Setup: %s" % r["setup_note"])
        for no, judul, st, detail in r["outcomes"]:
            lines.append("  Langkah %d [%s]: %s" % (no, st, judul))
            if detail:
                lines.append("      -> %s" % detail)
        if r["stopped_at"]:
            lines.append("  BERHENTI di langkah %d — langkah sesudahnya tidak valid."
                         % r["stopped_at"])
        lines.append("  State akhir:")
        lines.append(fmt_state(r["final"]))
        ok, missing, present = r["end_check"]
        lines.append("  End board diklaim: %s" % r["end_board"])
        if r["status"] == "LOLOS":
            lines.append("  End board cocok: %s%s"
                         % ("YA" if ok else "TIDAK",
                            (" — hilang: %s" % ", ".join(missing)) if missing else ""))
        else:
            lines.append("  End board cocok: TIDAK TERCAPAI (combo %s%s)"
                         % ("berhenti" if r["status"] == "ILEGAL" else "tidak linear",
                            (" di langkah %d" % r["stopped_at"]) if r["stopped_at"] else ""))
        lines.append("")
    lines.append("=" * 70)
    lines.append("RINGKASAN: %d LOLOS | %d ILEGAL | %d VAGUE (dari %d combo)"
                 % (n_lolos, n_ilegal, n_vague, len(results)))
    lines.append("")
    lines.append("Catatan penting (v1.7 — rewrite):")
    lines.append("- Field Zone: Duel Links / Speed Duel punya 3 Main Monster Zone +")
    lines.append("  3 S/T Zone + 1 Field Zone TERPISAH — Mementomictlan TIDAK memakai")
    lines.append("  zona S/T, jadi endboard DLM (Mementomictlan + 3 set S/T) legal.")
    lines.append("  Sim v1.6 menaruh Field Spell di field_st (bug) — diperbaiki v1.7.")
    lines.append("- Angwitch / Dark Blade / Goblin 1-kartu: ditulis ulang dari tabel")
    lines.append("  DLM guide 'Introduction to Memento' (Tipstyshow_ / Wanderlust).")
    lines.append("  Koreksi typo DLM: 'Twin destroys King' -> 'Twin destroys itself'.")
    lines.append("- Tatsunootoshigo: line 1-kartu DERIVED dari teks kartu resmi")
    lines.append("  (bukan salinan video — transkrip video Dueling Unlocked 'Only")
    lines.append("  Tatsu Combo' tidak bisa diambil dari VM ini).")
    lines.append("- Robin: line rebuilt v1.7 (Goblin starter; Mace naik via")
    lines.append("  Mementomictlan saat King hancur; Goblin kembali via Bone Party).")
    lines.append("- Dugares -> Robin: langkah 6 diperbaiki (Twin add Tatsunootoshigo")
    lines.append("  #2, bukan Angwitch #2) sesuai temuan sim v1.6; ronde 2: Mace naik")
    lines.append("  lewat Twin float (langkah 6), BUKAN efek ke-2 Angwitch kedua —")
    lines.append("  efek itu HOPT per nama kartu, jadi tidak bisa dipakai 2x walau")
    lines.append("  oleh 2 copy berbeda. King langkah 7 pakai Akihiron+Tatsu+Ghattic.")
    lines.append("- Tatsu ronde 2: endboard awal mengklaim 'set Fusion', tapi")
    lines.append("  satu-satunya copy Fusion yang terjangkau sudah dipakai 2x dan")
    lines.append("  berakhir di GY — endboard yang benar hanya set Bone Party.")
    lines.append("- OTK ronde 2: Goblin harus dibuang dulu lewat Bone Party (mode")
    lines.append("  add) supaya Akihiron + Combined Creation muat di 3 zona monster.")
    lines.append("- Disruption ronde 2: S:P banish DULU (S:P ikut ter-banish sampai")
    lines.append("  End Phase, 1 zona kosong), baru Combined revive Horned; King")
    lines.append("  hancurkan Horned; Mementomictlan sengaja tidak dipakai supaya")
    lines.append("  S:P bisa kembali di End Phase.")
    lines.append("- Skill Precious Cards of the Dark TIDAK dimodelkan di sim —")
    lines.append("  tangan awal tetap starter saja (Skill hanya cara mencari starter).")
    lines.append("- Catatan lama v1.6 (temuan yang sudah diperbaiki v1.7):")
    lines.append("  Angwitch langkah 2 ilegal (kirim total Lv4 > Lv3 Angwitch);")
    lines.append("  Goblin langkah 3 ilegal (Fusion GY butuh monster di field);")
    lines.append("  Dugares langkah 10 ilegal (Angwitch #2 di dua tempat).")
    lines.append("  Akihiron: sim mengizinkan SS-diri 2x dalam satu turn (efeknya")
    lines.append("  tidak dicatat HOPT di brief) — kalau teks resmi ternyata HOPT,")
    lines.append("  line Dugares langkah 9 perlu dicek ulang.")
    return "\n".join(lines)


def main():
    with open(COMBOS_PATH, encoding="utf-8") as f:
        data = json.load(f)
    combos = data["combos"]
    results = []
    for combo in combos:
        results.append(run_combo(combo))
    report = build_report(results)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report + "\n")
    print(report)
    print("Laporan lengkap disimpan ke: %s" % REPORT_PATH)
    states = export_states()
    print("State per langkah disimpan ke: %s (%d combo)"
          % (STATES_PATH, len(states)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
