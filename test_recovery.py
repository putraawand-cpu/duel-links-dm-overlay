#!/usr/bin/env python3
"""Unit test hitungan Recovery v1.8 (fungsi murni recovery_plays di main.py).

Jalankan dengan: ~/workspace/run-qt.sh test_recovery.py
(butuh venv + libEGL vendored karena import main memuat PySide6).
Exit 0 = semua kasus LOLOS.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import main as M

FAILURES = []


def check(name, cond, detail=""):
    print("  [%s] %s%s" % ("LOLOS" if cond else "GAGAL", name,
                           (" — " + detail) if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def play_by_name(plays, fragment):
    for p in plays:
        if fragment in p["name"]:
            return p
    return None


def test_combined_creation_tersedia():
    """GY 5 nama + Combined Creation di tangan -> BISA."""
    hand = ["Mementoal Tecuhtlica - Combined Creation"]
    gy = ["Mementotlan Goblin", "Mementotlan Mace", "Mementotlan Ghattic",
          "Mementotlan Shleepy", "Mementotlan Tatsunootoshigo"]
    counts, plays = M.recovery_plays(hand, gy)
    check("GY 5 nama dihitung", counts["gy_memento"] == 5,
          "dapat %d" % counts["gy_memento"])
    p = play_by_name(plays, "Combined Creation")
    check("Combined Creation BISA", p is not None and p["status"] == "bisa",
          str(p))


def test_combined_creation_kurang():
    """GY 2 nama + Combined Creation di tangan -> BELUM + 'kurang 3'."""
    hand = ["Mementoal Tecuhtlica - Combined Creation"]
    gy = ["Mementotlan Goblin", "Mementotlan Mace"]
    counts, plays = M.recovery_plays(hand, gy)
    check("GY 2 nama dihitung", counts["gy_memento"] == 2,
          "dapat %d" % counts["gy_memento"])
    p = play_by_name(plays, "Combined Creation")
    check("Combined Creation BELUM", p is not None
          and p["status"] == "belum", str(p))
    check("Alasan menyebut kurang 3",
          p is not None and "Kurang 3 nama" in p["detail"], str(p))


def test_horned_tersedia():
    """GY 3 nama + Horned Dragon di tangan -> Horned BISA."""
    hand = ["Mementotlan-Horned Dragon"]
    gy = ["Mementotlan Goblin", "Mementotlan Mace", "Mementotlan Ghattic"]
    counts, plays = M.recovery_plays(hand, gy)
    check("GY 3 nama dihitung", counts["gy_memento"] == 3,
          "dapat %d" % counts["gy_memento"])
    p = play_by_name(plays, "Horned Dragon")
    check("Horned Dragon BISA", p is not None and p["status"] == "bisa",
          str(p))


def test_horned_kurang():
    """GY 2 nama + Horned Dragon di tangan -> Horned BELUM."""
    hand = ["Mementotlan-Horned Dragon"]
    gy = ["Mementotlan Goblin", "Mementotlan Mace"]
    _, plays = M.recovery_plays(hand, gy)
    p = play_by_name(plays, "Horned Dragon")
    check("Horned Dragon BELUM (2 nama)", p is not None
          and p["status"] == "belum", str(p))


def test_fusion_gy():
    """Fusion di GY -> efek GY BISA."""
    _, plays = M.recovery_plays([], ["Mementotlan Fusion"])
    p = play_by_name(plays, "Fusion (di GY)")
    check("Fusion GY BISA", p is not None and p["status"] == "bisa", str(p))


def test_ghattic_syarat():
    """Ghattic di GY -> status CEK (syarat riwayat, jangan diasumsikan)."""
    _, plays = M.recovery_plays([], ["Mementotlan Ghattic"])
    p = play_by_name(plays, "Ghattic")
    check("Ghattic CEK (bukan BISA)", p is not None
          and p["status"] == "cek", str(p))
    check("Ghattic menyebut efek monster",
          p is not None and "MONSTER Memento" in p["detail"], str(p))


def test_bone_party():
    """Bone Party di tangan + monster Memento di tangan -> BISA;
    Bone Party saja -> BELUM."""
    _, plays = M.recovery_plays(
        ["Mementotlan Bone Party", "Mementotlan Angwitch"], [])
    p = play_by_name(plays, "Bone Party")
    check("Bone Party BISA (ada monster di tangan)",
          p is not None and p["status"] == "bisa", str(p))
    _, plays = M.recovery_plays(["Mementotlan Bone Party"], [])
    p = play_by_name(plays, "Bone Party")
    check("Bone Party BELUM (tanpa monster)",
          p is not None and p["status"] == "belum", str(p))


def test_mementomictlan():
    """Mementomictlan di GY + Cranium Burst di GY -> BISA (ada target Set);
    tanpa target -> BELUM."""
    _, plays = M.recovery_plays(
        [], ["Mementomictlan", "Mementotlan Cranium Burst"])
    p = play_by_name(plays, "Mementomictlan (di GY)")
    check("Mementomictlan BISA (target ada)",
          p is not None and p["status"] == "bisa", str(p))
    _, plays = M.recovery_plays([], ["Mementomictlan"])
    p = play_by_name(plays, "Mementomictlan (di GY)")
    check("Mementomictlan BELUM (tanpa target)",
          p is not None and p["status"] == "belum", str(p))


def test_shleepy_akihiron_cek():
    """Shleepy di tangan / Akihiron di GY -> CEK (syarat riwayat)."""
    _, plays = M.recovery_plays(["Mementotlan Shleepy"], [])
    p = play_by_name(plays, "Shleepy")
    check("Shleepy CEK", p is not None and p["status"] == "cek", str(p))
    _, plays = M.recovery_plays([], ["Mementotlan Akihiron"])
    p = play_by_name(plays, "Akihiron")
    check("Akihiron CEK", p is not None and p["status"] == "cek", str(p))


def test_non_memento_tidak_dihitung():
    """Kartu non-Memento di GY tidak masuk hitungan nama."""
    counts, _ = M.recovery_plays(
        [], ["Mementotlan Goblin", "Forbidden Droplet",
             "Cosmic Cyclone", "Chain Close"])
    check("Hanya Goblin dihitung (1 nama)",
          counts["gy_memento"] == 1, "dapat %d" % counts["gy_memento"])


if __name__ == "__main__":
    for fn in [test_combined_creation_tersedia,
               test_combined_creation_kurang,
               test_horned_tersedia,
               test_horned_kurang,
               test_fusion_gy,
               test_ghattic_syarat,
               test_bone_party,
               test_mementomictlan,
               test_shleepy_akihiron_cek,
               test_non_memento_tidak_dihitung]:
        print("== %s ==" % fn.__name__)
        fn()
    print("----------------------------------------")
    if FAILURES:
        print("GAGAL: %s" % ", ".join(FAILURES))
        sys.exit(1)
    print("TOTAL: LOLOS (10 kasus)")
