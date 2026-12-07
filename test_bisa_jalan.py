#!/usr/bin/env python3
"""Unit test panel "Bisa Jalan" v1.9.1.

Bagian A — verifikasi syarat `butuh` dengan simulator: untuk tiap combo
tangan, jalankan sim dengan tepat starting hand dari `butuh` (HARUS
LOLOS), lalu dengan `butuh` minus 1 kartu (HARUS gagal — line tidak
bisa jalan). Setup di-monkeypatch: setup_hand(hand) menggantikan
SETUPS asli (keadaan deck/tangan yang dihasilkan identik — setup
asli pun memakai setup_hand / _take_deck untuk kartu yang sama).

Bagian B — unit test fungsi murni evaluasi_tangan di main.py.

KOREKSI terhadap ekspektasi awal (dicatat jujur di sini): dua kasus
yang sempat diduga lain ternyata salah menurut sim —
  * tangan {Angwitch, Droplet} TIDAK bisa OTK: Droplet butuh buang
    1 kartu sebagai biaya (sim: droplet_cost([Dark Blade])) dan
    satu-satunya kartu lain di tangan adalah Angwitch sendiri
    (starter). OTK = KURANG 1 (Dark Blade).
  * tangan {Dark Blade} saja TIDAK membuat Dugares "KURANG 1":
    Dugares butuh 4 kartu, jadi kurang 3 (Angwitch, Fusion, Bone
    Party) = TIDAK BISA. Contoh KURANG 1 yang benar:
    {Angwitch, Dark Blade, Fusion} -> kurang Bone Party.

Jalankan dengan: ~/workspace/run-qt.sh test_bisa_jalan.py
(butuh venv + libEGL vendored karena import main memuat PySide6).
Exit 0 = semua kasus LOLOS.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import simulator as SIM
import main as M

FAILURES = []


def check(name, cond, detail=""):
    print("  [%s] %s%s" % ("LOLOS" if cond else "GAGAL", name,
                           (" — " + detail) if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def load_combos():
    import json
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "combos_memento.json"), encoding="utf-8") as f:
        return json.load(f)["combos"]


def run_with_hand(cid, combo, hand):
    """Jalankan sim combo dengan starting hand tertentu."""
    orig = SIM.SETUPS[cid]

    def setup(s, _hand=list(hand)):
        s.setup_hand(_hand)

    SIM.SETUPS[cid] = setup
    try:
        return SIM.run_combo(combo)
    finally:
        SIM.SETUPS[cid] = orig


def test_sim_butuh():
    """Bagian A: butuh persis -> LOLOS; butuh minus 1 -> gagal."""
    combos = load_combos()
    for combo in combos:
        cid = combo["id"]
        butuh = combo.get("butuh", [])
        if combo.get("situasional") or not butuh:
            check("sim: %s dilewati (situasional)" % cid, True)
            continue
        res = run_with_hand(cid, combo, butuh)
        check("sim: %s dengan butuh persis LOLOS" % cid,
              res["status"] == "LOLOS",
              "status=%s berhenti=%s" % (res["status"],
                                         res.get("stopped_at")))
        for card in butuh:
            kurang = [c for c in butuh if c != card]
            res2 = run_with_hand(cid, combo, kurang)
            check("sim: %s minus %s gagal" % (cid, card),
                  res2["status"] != "LOLOS",
                  "status=%s (seharusnya gagal)" % res2["status"])


def by_id(hasil, cid):
    for r in hasil:
        if r["combo"]["id"] == cid:
            return r
    return None


def test_evaluator():
    """Bagian B: evaluasi_tangan."""
    combos = M.load_combos()
    states = M.load_combo_states()
    ANG = "angwitch-1-kartu-going-first"
    DB = "dark-blade-1-kartu-going-first"
    GOB = "goblin-1-kartu-going-first"
    TATSU = "tatsunootoshigo-extender-2-kartu"
    OTK = "otk-going-second-combined-creation"
    ROBIN = "goblin-mace-ensemblue-robin"
    DUG = "dugares-ensemblue-robin"
    A = "Mementotlan Angwitch"
    D = "Mementotlan Dark Blade"
    G = "Mementotlan Goblin"
    MACE = "Mementotlan Mace"
    DROP = "Forbidden Droplet"
    FUS = "Mementotlan Fusion"
    BONE = "Mementotlan Bone Party"

    # 1. {Angwitch} -> Angwitch BISA + paling maksimal (skor 7).
    h = M.evaluasi_tangan([A], combos, states)
    r = by_id(h, ANG)
    check("{Angwitch}: Angwitch BISA", r["status"] == "BISA", str(r))
    check("{Angwitch}: Angwitch paling maksimal (urutan 0, skor 7)",
          h[0]["combo"]["id"] == ANG and h[0]["skor"] == 7,
          "urutan0=%s skor=%s" % (h[0]["combo"]["id"], h[0]["skor"]))
    check("{Angwitch}: hanya 1 combo BISA",
          sum(1 for x in h if x["status"] == "BISA") == 1,
          str([x["combo"]["id"] for x in h if x["status"] == "BISA"]))

    # 2. {Angwitch, Droplet} -> OTK KURANG 1 (Dark Blade).
    h = M.evaluasi_tangan([A, DROP], combos, states)
    r = by_id(h, OTK)
    check("{Angwitch, Droplet}: OTK KURANG 1 (bukan BISA)",
          r["status"] == "KURANG 1", str(r))
    check("{Angwitch, Droplet}: kartu kurang = Dark Blade",
          r["missing"] == [D], str(r["missing"]))
    check("{Angwitch, Droplet}: Angwitch tetap BISA + teratas",
          h[0]["combo"]["id"] == ANG, h[0]["combo"]["id"])

    # 3. {Angwitch, Droplet, Dark Blade} -> OTK BISA; teratas Angwitch.
    h = M.evaluasi_tangan([A, DROP, D], combos, states)
    bisa = [x["combo"]["id"] for x in h if x["status"] == "BISA"]
    check("{Angwitch, Droplet, Dark Blade}: 3 BISA (Angwitch, "
          "Dark Blade, OTK)", bisa == [ANG, DB, OTK], str(bisa))
    check("{Angwitch, Droplet, Dark Blade}: teratas Angwitch "
          "(skor 7, 20 langkah < Dark Blade 22)",
          h[0]["combo"]["id"] == ANG, h[0]["combo"]["id"])

    # 4. {Dark Blade} -> Dark Blade BISA; Dugares TIDAK BISA (kurang 3).
    h = M.evaluasi_tangan([D], combos, states)
    r = by_id(h, DUG)
    check("{Dark Blade}: Dugares TIDAK BISA (kurang 3, bukan KURANG 1)",
          r["status"] == "TIDAK BISA", str(r))
    check("{Dark Blade}: Dugares kurang Angwitch+Fusion+Bone Party",
          r["missing"] == [A, FUS, BONE], str(r["missing"]))

    # 5. {Angwitch, Dark Blade, Fusion} -> Dugares KURANG 1 (Bone Party).
    h = M.evaluasi_tangan([A, D, FUS], combos, states)
    r = by_id(h, DUG)
    check("{Angwitch, Dark Blade, Fusion}: Dugares KURANG 1",
          r["status"] == "KURANG 1", str(r))
    check("{Angwitch, Dark Blade, Fusion}: kartu kurang = Bone Party",
          r["missing"] == [BONE], str(r["missing"]))

    # 6. {Bone Party, Fusion} tanpa starter -> tidak ada yang BISA.
    h = M.evaluasi_tangan([BONE, FUS], combos, states)
    check("{Bone Party, Fusion}: tidak ada BISA",
          not any(x["status"] == "BISA" for x in h),
          str([x["combo"]["id"] for x in h if x["status"] == "BISA"]))

    # 7. Tangan kosong -> tidak ada BISA.
    h = M.evaluasi_tangan([], combos, states)
    check("tangan kosong: tidak ada BISA",
          not any(x["status"] == "BISA" for x in h))

    # 8. {Goblin, Mace} -> Goblin BISA (teratas, skor 6);
    #    Robin KURANG 1 (Angwitch).
    h = M.evaluasi_tangan([G, MACE], combos, states)
    check("{Goblin, Mace}: Goblin BISA + teratas",
          h[0]["combo"]["id"] == GOB and h[0]["status"] == "BISA",
          h[0]["combo"]["id"])
    r = by_id(h, ROBIN)
    check("{Goblin, Mace}: Robin KURANG 1 (Angwitch)",
          r["status"] == "KURANG 1" and r["missing"] == [A],
          str(r))

    # 9. {Goblin, Mace, Angwitch} -> BISA: Angwitch, Goblin, Robin.
    h = M.evaluasi_tangan([G, MACE, A], combos, states)
    bisa = [x["combo"]["id"] for x in h if x["status"] == "BISA"]
    check("{Goblin, Mace, Angwitch}: BISA = Angwitch, Goblin, Robin",
          bisa == [ANG, GOB, ROBIN], str(bisa))

    # 10. Ringkasan endboard dari state akhir sim.
    h = M.evaluasi_tangan([A], combos, states)
    check("ringkasan Angwitch",
          by_id(h, ANG)["ringkasan"]
          == "King + S:P + CC + Mementomictlan + 3 set",
          by_id(h, ANG)["ringkasan"])
    h = M.evaluasi_tangan([A, D, FUS, BONE], combos, states)
    check("ringkasan Dugares",
          by_id(h, DUG)["ringkasan"]
          == "Dugares + Robin + CC + Mementomictlan + 2 set",
          by_id(h, DUG)["ringkasan"])
    check("ringkasan Tatsu",
          by_id(h, TATSU)["ringkasan"]
          == "S:P + CC + Mementomictlan + 1 set",
          by_id(h, TATSU)["ringkasan"])

    # 11. Situasional (Disruption, Recovery) tidak ikut dievaluasi.
    h = M.evaluasi_tangan([A], combos, states)
    ids = [x["combo"]["id"] for x in h]
    check("Disruption + Recovery tidak dievaluasi",
          "giliran-lawan-disruption" not in ids
          and "kalau-combo-diganggu-recovery" not in ids, str(ids))


def main():
    print("== Bagian A: verifikasi butuh dengan simulator ==")
    test_sim_butuh()
    print("== Bagian B: unit test evaluasi_tangan ==")
    test_evaluator()
    print("----------------------------------------")
    if FAILURES:
        print("TOTAL: GAGAL (%d kasus): %s"
              % (len(FAILURES), ", ".join(FAILURES)))
        return 1
    print("TOTAL: LOLOS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
