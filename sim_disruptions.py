# -*- coding: utf-8 -*-
"""Simulator respons gangguan v1.9 — Duel Links Memento Overlay.

Menjalankan tiap respons gangguan dari `disruptions-draft.json` (Fase 1)
dari state yang diganggu, memakai engine `simulator.py` (v1.7) apa adanya.
HANYA entri yang LOLOS sim yang ditulis ke `disruptions.json`.

Konvensi state_before (dari diag /tmp/v19/diag_cut.py):
  - "before" = state SEBELUM langkah k (replay k langkah combo asli).
  - "after"  = state SESUDAH langkah k (replay k+1 langkah) — dipakai untuk
    gangguan yang di-chain ke trigger / hasil summon (Bystial vs Ghattic,
    Nibiru setelah summon ke-5, Baldrake pada hasil summon, Book of Moon
    pada monster yang baru di-SS).
  - 7 entri draf punya state_before yang salah (NEITHER): dikoreksi di
    BASE_OVERRIDE (lihat bawah) dan dicatat di laporan.

Doktrin ruling yang dipakai (teks kartu resmi, db.yugioh-card.com):
  - Ghost Ogre TIDAK menegate: efek yang sudah aktif tetap resolve sebisa
    mungkin. Efek "destroy X, and if you do, Y" gagal Y-nya kalau TIDAK ADA
    lagi monster Memento di field untuk dihancurkan (Mace/Angwitch-eff2/
    Goblin/Dark Blade-eff2 — target hancur satu-satunya adalah si pengaktif).
    Kalau masih ada Memento lain di field, efek menghancurkan YANG LAIN itu
    dan Y tetap jalan (Mace vs Ghattic di Tatsu idx3).
  - Tatsu memakai konjungsi "and" (bukan "and if you do") dan tidak
    mensyaratkan dirinya tetap di field: kalau Ogre menghancurkannya saat
    Angwitch masih di field, efek menghancurkan Angwitch dan kirim <= Lv3.
  - Flip Summon = manual position change: monster yang di-Normal/SS turn
    ini TIDAK boleh di-Flip Summon di turn yang sama.
  - HOPT per NAMA kartu (bukan per copy): efek yang sudah diaktifkan —
    walau dinegate — tidak bisa dipakai copy ke-2 di turn yang sama.
    (Ini membunuh pivot draf Dugares idx0: Angwitch ke-2 tidak bisa search.)
  - Akihiron self-SS dan Ghattic add memang HOPT menurut teks resmi, TAPI
    simulator.py v1.7 TIDAK menegakkannya (dan line asli v1.7 — Dugares,
    Tatsu — mengandalkan pemakaian 2x). Mengikuti simulator sebagai arbiter:
    sim v1.9 juga tidak menegakkannya; entri yang memakai 2x Akihiron SS
    ditandai dengan catatan peringatan di laporan + note JSON.
  - Droll & Lock Bird: memblokir semua add Deck -> tangan sisa turn.
    Yang tetap legal: kirim Deck -> GY, SS dari Deck/GY, add GY/banished
    ke tangan.
  - Nibiru: Tribute BUKAN destroy (tidak memicu Mementomictlan/Akihiron),
    Token Lv11 masuk field kita; Token yang dihancurkan Fusion GY effect
    memicu Mementomictlan (SS Memento Lv<11).
  - Bystial hanya banish monster LIGHT/DARK dari GY (Fusion Spell aman);
    D.D. Crow banish kartu apa pun dari GY.
  - Baldrake eff2 butuh Tribute 1 monster LIGHT/DARK lain (diasumsikan
    lawan punya body lain — tidak dimodelkan).
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import simulator as S  # noqa: E402

ANG = S.ANG; TATSU = S.TATSU; DBLADE = S.DBLADE; GOBLIN = S.GOBLIN
MACE = S.MACE; GHATTIC = S.GHATTIC; SHLEEPY = S.SHLEEPY; AKI = S.AKI
HORNED = S.HORNED; FUSION = S.FUSION; BONE = S.BONE; FIELD = S.FIELD
TWIN = S.TWIN; KING = S.KING; COMBINED = S.COMBINED; CRANIUM = S.CRANIUM
DUGARES = S.DUGARES; ROBIN = S.ROBIN
TOKEN = "Primal Being Token"
DRAFT_PATH = os.path.expanduser(
    "~/workspace/research_notes/memento-disruptions-20261202/"
    "disruptions-draft.json")
OUT_JSON = os.path.join(HERE, "disruptions.json")
REPORT_PATH = os.path.join(HERE, "SIMULASI-GANGGUAN-v1.9.txt")

# Token Nibiru: bukan di CARDS simulator — tambahkan di proses ini saja.
S.CARDS[TOKEN] = dict(level=11, kind="monster", memento=False)

# ------------------------------------------------------------------ droll
_orig_search_deck = S.Sim.search_deck


def _search_deck_droll(self, name):
    if getattr(self, "droll", False):
        raise S.SimError("Droll & Lock Bird aktif: tidak boleh add kartu "
                         "dari Deck ke tangan sisa turn ini (%s)" % name)
    return _orig_search_deck(self, name)


S.Sim.search_deck = _search_deck_droll


# ------------------------------------------------------------------ util
def snap(s):
    return {"hand": sorted(s.hand), "field": sorted(s._field_mon_names()),
            "field_spell": s.field_spell, "gy": sorted(s.gy),
            "banished": sorted(s.banished)}


def base_state(cid, n):
    """Replay SETUP + n langkah pertama combo asli. n=0 -> hanya setup."""
    s = S.Effects()
    s.droll = False
    s.face_down = set()
    S.SETUPS[cid](s)
    for fn in S.COMBO_STEPS[cid][:n]:
        fn(s)
    return s


def diag_tag(entry):
    """Cocokkan state_before draf dengan replay (seperti /tmp/v19/diag_cut.py)."""
    cid, k = entry["combo_id"], entry["step_index"]
    sb = entry["state_before"]
    norm = {"hand": sorted(sb.get("hand", [])),
            "field": sorted(sb.get("field", [])),
            "field_spell": sb.get("field_spell"),
            "gy": sorted(sb.get("gy", [])),
            "banished": sorted(sb.get("banished", []))}
    before = snap(base_state(cid, k))
    after = snap(base_state(cid, k + 1))
    b_ok = all(before[x] == norm[x] for x in norm)
    a_ok = all(after[x] == norm[x] for x in norm)
    if b_ok and not a_ok:
        return "before"
    if a_ok and not b_ok:
        return "after"
    if b_ok and a_ok:
        return "both"
    return "neither"


# Koreksi state_before draf yang NEITHER ( diverifikasi vs replay sim):
#   Tatsu idx1 (4 entri): state_before draf = tangan awal (sebelum langkah 0),
#     padahal gangguan menarget efek Tatsu (langkah 1) -> pakai sebelum langkah 1.
#   OTK idx0 (2 entri): state_before draf = tangan minus Dark Blade (tidak
#     konsisten); gangguan menarget Droplet langkah 0 yang sudah resolve ->
#     pakai sesudah langkah 0.
#   Dugares idx0 (1 entri): state_before draf = tangan setup + Tatsu (Tatsu
#     diasumsikan ada di tangan — salah); pakai tangan setup apa adanya.
BASE_OVERRIDE = {
    45: ("before", 1), 46: ("before", 1), 47: ("before", 1), 48: ("before", 1),
    55: ("after", 0), 56: ("after", 0),
    63: ("before", 0),
}


def build_base(idx, entry):
    """Return (sim, konvensi_str)."""
    cid, k = entry["combo_id"], entry["step_index"]
    if idx in BASE_OVERRIDE:
        when, kk = BASE_OVERRIDE[idx]
        n = kk if when == "before" else kk + 1
        return base_state(cid, n), "KOREKSI draf (%s langkah %d)" % (when, kk)
    tag = diag_tag(entry)
    if tag in ("before", "both"):
        return base_state(cid, k), tag
    if tag == "after":
        return base_state(cid, k + 1), tag
    return base_state(cid, k), "neither->before (fallback)"


# ------------------------------------------------------- penerapan gangguan
def apply_disruption(s, kind, target=None, hopt=None):
    """Terapkan efek gangguan ke state s. `kind` = kartu gangguan."""
    if kind == "veiler":
        if hopt:
            s.hopt.add(hopt)
        s._note("Gangguan: Effect Veiler — efek dinegate (HOPT %s terpakai)"
                % (hopt or "-"))
    elif kind == "ogre":
        # Ogre menghancurkan monster yang efeknya aktif (bukan efek Memento).
        s.destroy_monster(target, by_effect=True, by_memento_monster=False)
        if hopt:
            s.hopt.add(hopt)
        s._note("Gangguan: Ghost Ogre — %s hancur (efeknya tetap resolve "
                "sebisa mungkin)" % target)
    elif kind == "bystial":
        s.banish_from_gy(target)
        s._note("Gangguan: Bystial — banish %s dari GY, Bystial lawan SS "
                "(2500, tidak dimodelkan)" % target)
    elif kind == "crow":
        s.banish_from_gy(target)
        s._note("Gangguan: D.D. Crow — banish %s dari GY" % target)
    elif kind == "belle":
        if hopt:
            s.hopt.add(hopt)
        s._note("Gangguan: Ghost Belle — efek GY dinegate (HOPT %s terpakai)"
                % (hopt or "-"))
    elif kind == "droll":
        s.droll = True
        s._note("Gangguan: Droll & Lock Bird — add Deck->tangan terkunci "
                "sisa turn")
    elif kind == "nibiru":
        # Tribute semua monster face-up di field (BUKAN destroy) -> GY.
        for m in list(s.field_mon):
            s.field_mon.remove(m)
            s.gy.append(m["name"])
        s._put_field_mon(TOKEN)
        s._note("Gangguan: Nibiru — semua monster di-Tribute, Token Lv11 "
                "di field kita, Nibiru lawan tidak dimodelkan")
    elif kind == "book":
        for m in s.field_mon:
            if m["name"] == target:
                m["face_down"] = True
                s.face_down.add(target)
        s._note("Gangguan: Book of Moon — %s face-down" % target)
    elif kind == "baldrake":
        mon = s._take_field_mon(target)
        s.banished.append(target)
        s._note("Gangguan: Bystial Baldrake — banish %s dari field "
                "(Tribute monster LIGHT/DARK lain lawan diasumsikan ada)"
                % target)
    elif kind == "none":
        s._note("Gangguan: tidak ada (entri pengajaran — efek lawan tidak "
                "bisa dichain)")
    else:
        raise AssertionError("jenis gangguan tidak dikenal: %s" % kind)


# ------------------------------------------- varian efek yang tetap resolve
def angwitch_search_resolved(s, target=TATSU):
    """Ogre: Angwitch hancur tapi search tetap resolve (tidak butuh field)."""
    s._use_hopt("angwitch:search", "Angwitch (search)")
    s.search_deck(target)
    s._note("Angwitch efek 1 resolve walau Angwitch sudah hancur (Ogre): "
            "search %s" % target)


def mace_effect_resolved(s, destroy_target, search_name):
    """Ogre pada Mace: hancurkan Memento LAIN di field, search tetap jalan."""
    s._use_hopt("mace:search", "Mace (search)")
    s._on_field(destroy_target)
    s.destroy_monster(destroy_target, by_effect=True, by_memento_monster=True)
    s.search_deck(search_name)
    s._note("Mace efek resolve walau Mace sudah hancur (Ogre): hancurkan "
            "%s, search %s" % (destroy_target, search_name))


def tatsu_effect_resolved(s, destroy_target, sends):
    """Ogre pada Tatsu: hancurkan Memento LAIN (konjungsi 'and'), kirim."""
    s._use_hopt("tatsu:send", "Tatsunootoshigo (kirim)")
    s._on_field(destroy_target)
    cap = S.level_of(destroy_target)
    total = sum(S.level_of(n) for n in sends)
    if total > cap:
        raise S.SimError("Tatsu resolve Ogre: total kiriman %d > Lv%d"
                         % (total, cap))
    s.destroy_monster(destroy_target, by_effect=True, by_memento_monster=True)
    s.send_deck_to_gy(sends, by_monster_effect=True)
    s._note("Tatsu efek resolve walau Tatsu sudah hancur (Ogre): hancurkan "
            "%s, kirim %s" % (destroy_target, ", ".join(sends)))


# ------------------------------------------------- varian di bawah Droll
def twin_effect_droll(s, destroy_name, destroy_loc):
    """Twin di bawah Droll: hancurkan tetap jalan, add terblokir."""
    s._on_field(TWIN)
    if destroy_loc == "hand":
        s.destroy_from_hand(destroy_name, by_effect=True)
    else:
        s.destroy_monster(destroy_name, by_effect=True, by_memento_monster=True)
    s._note("Twin Dragon efek (Droll): hancurkan %s[%s], add GAGAL (Droll)"
            % (destroy_name, destroy_loc))


def fusion_gy_effect_droll(s, destroy_target):
    """Fusion GY di bawah Droll: banish + hancurkan jalan, add terblokir."""
    s._in_gy(FUSION)
    s._use_hopt("fusion:gy", "Mementotlan Fusion (efek GY)")
    s._on_field(destroy_target)
    s.banish_from_gy(FUSION)
    s.destroy_monster(destroy_target, by_effect=True, by_memento_monster=False)
    s._note("Fusion efek GY (Droll): banish, hancurkan %s, add GAGAL (Droll)"
            % destroy_target)


def king_gy_effect_droll(s):
    """King GY di bawah Droll: banish (cost) jalan, add terblokir."""
    s._in_gy(KING)
    s._use_hopt("king:gy", "Creation King (efek GY)")
    s.banish_from_gy(KING)
    s._note("King efek GY (Droll): banish, add Mementomictlan GAGAL (Droll)")


def mace_effect_droll(s, destroy_target):
    """Mace di bawah Droll: hancurkan jalan, search terblokir."""
    s._use_hopt("mace:search", "Mace (search)")
    s._on_field(destroy_target)
    s.destroy_monster(destroy_target, by_effect=True, by_memento_monster=True)
    s._note("Mace efek (Droll): hancurkan %s, search GAGAL (Droll)"
            % destroy_target)


# ------------------------------------------------------------- aksi rencana
def R(cid, a, b=None, ovr=None):
    """Replay langkah combo asli a..b-1 (b=None -> sampai akhir)."""
    ovr = ovr or {}

    def run(s):
        fns = S.COMBO_STEPS[cid]
        end = len(fns) if b is None else b
        for i in range(a, end):
            if i in ovr:
                sub = ovr[i]
                if sub is None:
                    s._note("Langkah %d dilewati (respons)" % (i + 1))
                    continue
                sub(s)
            else:
                fns[i](s)
    return run


def C(method, *args):
    def run(s):
        getattr(s, method)(*args)
    return run


def F(fn):
    return fn


def DROLL(s):
    s.droll = True
    s._note("Droll & Lock Bird aktif mulai sekarang")


def dugares_detach_cost(s):
    """Veiler pada Dugares eff2: detach adalah cost — material hilang,
    SS gagal."""
    for m in s.field_mon:
        if m["name"] == DUGARES:
            m["materials"] = []
    s._note("Dugares efek 2 dinegate (Veiler): detach sudah terjadi (cost), "
            "SS gagal — Dugares 0 material")


def twin_float_noop(s):
    s._note("Twin float gagal — tidak ada target valid di GY")


def no_cc(s):
    s._note("Combined Creation TIDAK bisa naik (nama GY tidak cukup / "
            "kartu masih di Deck) — sesuai respons")


def end_phase_set(s, name):
    s.mementomictlan_end_phase(name)
