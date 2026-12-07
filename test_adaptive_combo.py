#!/usr/bin/env python3
"""Unit test Adaptive Combo & Adaptive Disruption."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
import adaptive_combo as AC
import main as M

FAILURES = []


def check(name, cond, detail=""):
    print("  [%s] %s%s" % ("LOLOS" if cond else "GAGAL", name,
                           (" — " + detail) if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def run_tests():
    combos = M.load_combos()
    by_id = {c["id"]: c for c in combos}
    disruptions = M.load_disruptions()
    ang = by_id["angwitch-1-kartu-going-first"]

    print("== Bagian A: adapt_combo_steps ==")
    # 1. Bare hand -> no adaptation
    res_bare = AC.adapt_combo_steps(ang, ["Mementotlan Angwitch"], [], skill_uses=2)
    check("bare hand tidak ada adaptasi", not res_bare["has_adaptation"])

    # 2. Angwitch + Shleepy -> Tatsu mill (step 1) & Ghattic (step 6) beradaptasi
    res_shl = AC.adapt_combo_steps(
        ang, ["Mementotlan Angwitch", "Mementotlan Shleepy"], [], skill_uses=0)
    check("Angwitch+Shleepy has_adaptation", res_shl["has_adaptation"])
    check("Step 1 Tatsu mill menyebut Shleepy sudah di tangan",
          "Shleepy" in res_shl["step_notes"].get(1, ""),
          str(res_shl["step_notes"].get(1)))
    check("Step 6 Ghattic menyebut tidak perlu ambil Shleepy",
          "Shleepy" in res_shl["step_notes"].get(6, ""),
          str(res_shl["step_notes"].get(6)))

    # 3. Angwitch + Fusion + Bone Party -> Step 0 asuransi + Step 3 ganti search + Endboard bonus
    res_ext = AC.adapt_combo_steps(
        ang,
        ["Mementotlan Angwitch", "Mementotlan Fusion", "Mementotlan Bone Party"],
        [],
        skill_uses=0,
    )
    check("Step 0 ada asuransi Bone Party",
          "Bone Party" in res_ext["step_notes"].get(0, ""))
    check("Step 3 Mace ganti search karena Fusion sudah di tangan",
          "Fusion" in res_ext["step_notes"].get(3, ""))
    check("Endboard bonus menyertakan Bone Party",
          "Bone Party" in res_ext["end_board_bonus"])

    # 4. Angwitch + Ghattic + Mementomictlan -> Step 5 King mill & Step 7 langsung aktifkan
    res_garnet = AC.adapt_combo_steps(
        ang,
        ["Mementotlan Angwitch", "Mementotlan Ghattic", "Mementomictlan"],
        [],
        skill_uses=0,
    )
    check("Step 5 King mill beradaptasi karena Ghattic di tangan",
          "Ghattic" in res_garnet["step_notes"].get(5, ""))
    check("Step 7 langsung aktifkan Mementomictlan",
          "Mementomictlan" in res_garnet["step_notes"].get(7, ""))

    print("== Bagian B: build_realtime_disruption ==")
    step0_entries = disruptions[("angwitch-1-kartu-going-first", 0)]
    veiler = next(e for e in step0_entries if "Veiler" in e["disruption"]["card"])
    ogre = next(e for e in step0_entries if "Ogre" in e["disruption"]["card"])
    droll = next(e for e in step0_entries if "Droll" in e["disruption"]["card"])

    # 5. Veiler dengan Bone Party di tangan -> DODGE langsung di title & steps
    dv = AC.build_realtime_disruption(
        veiler, ["Mementotlan Angwitch", "Mementotlan Bone Party"], [], skill_uses=0)
    check("Veiler + Bone Party is_realtime", dv["is_realtime"])
    check("Veiler + Bone Party title menyebut DODGE",
          "DODGE" in dv["response"]["title"], dv["response"]["title"])
    check("Veiler + Bone Party step 1 memakai Bone Party",
          "Mementotlan Bone Party" in dv["response"]["steps"][0]["kartu"])

    # 6. Ogre dengan Mementotlan Fusion di tangan -> TIDAK STUCK langsung di title & steps
    do = AC.build_realtime_disruption(
        ogre, ["Mementotlan Angwitch", "Mementotlan Fusion"], [], skill_uses=2)
    check("Ogre + Fusion title menyebut TIDAK STUCK",
          "TIDAK STUCK" in do["response"]["title"], do["response"]["title"])
    check("Ogre + Fusion step 2 memanggil Creation King",
          any("Creation King" in k for k in do["response"]["steps"][1]["kartu"]))

    # 7. Droll dengan Mementotlan Fusion di tangan -> TIDAK MATI langsung di title & steps
    dd = AC.build_realtime_disruption(
        droll, ["Mementotlan Angwitch", "Mementotlan Fusion"], [], skill_uses=2)
    check("Droll + Fusion title menyebut TIDAK MATI",
          "TIDAK MATI" in dd["response"]["title"], dd["response"]["title"])
    check("Droll + Fusion menyebut ambil Shleepy dari GY legal",
          any("GY" in s["penjelasan"] for s in dd["response"]["steps"]))

    # 8. Top DLM disruptions baru (Imperm, Droplet, Eclipse, Lancea)
    imperm = next(e for e in step0_entries if "Impermanence" in e["disruption"]["card"])
    droplet = next(e for e in step0_entries if "Droplet" in e["disruption"]["card"])
    eclipse = next(e for e in step0_entries if "Eclipse" in e["disruption"]["card"])
    di = AC.build_realtime_disruption(
        imperm, ["Mementotlan Angwitch", "Mementotlan Bone Party"], [], skill_uses=2)
    check("Imperm + Bone Party DODGE", "DODGE" in di["response"]["title"])
    ddr = AC.build_realtime_disruption(
        droplet, ["Mementotlan Angwitch", "Mementotlan Bone Party"], [], skill_uses=2)
    check("Droplet + Bone Party menyebut non-targeting / pasca-Droplet",
          "Droplet" in ddr["response"]["title"])
    dec = AC.build_realtime_disruption(
        eclipse, ["Mementotlan Angwitch", "Mementotlan Fusion"], [], skill_uses=2)
    check("Book of Eclipse + Fusion menyebut face-down tetap sah",
          "face-down" in dec["response"]["title"])

    print("== Bagian C: Integrasi UI OverlayWindow (Line Realtime) ==")
    app = QApplication.instance() or QApplication([])
    win = M.OverlayWindow(combos, M.load_decklist())
    win.hand_picked = {"Mementotlan Angwitch", "Mementotlan Shleepy", "Mementotlan Bone Party"}
    win._update_picks()
    check("UI memilih Angwitch combo",
          win.current and win.current["id"] == "angwitch-1-kartu-going-first")
    check("UI menampilkan adaptive_summary_lbl",
          not win.adaptive_summary_lbl.isHidden())
    check("UI menampilkan disruption_title_lbl realtime (DODGE pakai Bone Party)",
          "DODGE" in win.disruption_title_lbl.text(),
          win.disruption_title_lbl.text())
    # Lompat ke Step 1 (Tatsu mill): judul & kartu harus sudah realtime tanpa Shleepy!
    win.step_idx = 1
    win._update_detail()
    check("Step 1 judul realtime tidak menyuruh kirim Shleepy",
          "Shleepy" not in win.step_title.text(),
          win.step_title.text())
    check("Step 1 jumlah kartu strip berkurang (Tatsu + Goblin + Mace = 3)",
          win.step_cards_lay.count() == 3,
          "count=%d" % win.step_cards_lay.count())

    # Tangan tanpa starter 1-kartu dari list: {Bone Party, Shleepy} -> dihitung dinamis!
    win.hand_picked = {"Mementotlan Bone Party", "Mementotlan Shleepy"}
    win._update_picks()
    check("UI menghitung combo dinamis untuk {Bone Party, Shleepy}",
          win.current and win.current["id"] == "calc-bone-party-memento",
          win.current["id"] if win.current else "None")
    check("Step 0 combo dinamis memakai Bone Party + Shleepy -> SS Angwitch",
          "Bone Party" in win.step_title.text() and "Shleepy" in win.step_title.text(),
          win.step_title.text())

    # {Fusion, Ghattic, Akihiron} -> dihitung dinamis!
    dyn_fus = AC.calculate_hand_combos(
        ["Mementotlan Fusion", "Mementotlan Ghattic", "Mementotlan Akihiron"],
        [], combos, 0)
    check("calculate_hand_combos {Fusion, Ghattic, Akihiron} menemukan line",
          len(dyn_fus) == 1 and dyn_fus[0]["combo"]["id"] == "calc-fusion-2memento")

    # {Mace, Tatsunootoshigo} -> dihitung dinamis!
    dyn_mt = AC.calculate_hand_combos(
        ["Mementotlan Mace", "Mementotlan Tatsunootoshigo"],
        [], combos, 0)
    check("calculate_hand_combos {Mace, Tatsu} menemukan line",
          len(dyn_mt) == 1 and dyn_mt[0]["combo"]["id"] == "calc-mace-tatsu")
    win.close()

    print("-" * 40)
    if FAILURES:
        print("TOTAL: GAGAL (%d: %s)" % (len(FAILURES), ", ".join(FAILURES)))
        return 1
    print("TOTAL: LOLOS")
    return 0


if __name__ == "__main__":
    sys.exit(run_tests())
