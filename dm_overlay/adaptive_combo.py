#!/usr/bin/env python3
"""Evaluator combo real-time untuk Dark Magician Duel Links Overlay.

Menentukan combo mana yang BISA JALAN, KURANG 1 KARTU, atau TIDAK BISA
berdasarkan kartu di tangan dan Skill yang dipilih, dengan memperhitungkan
kartu pengganti legal (mis. WANTED -> Diabellstar, Preparation -> Illusion of Chaos,
atau DARK Spellcaster apa saja untuk memicu Skill Master of the Dark & Chaos).
"""

DARK_SPELLCASTERS = {
    "Dark Magician",
    "Dark Magician Girl",
    "Magician's Rod",
    "Magicians' Souls",
    "Illusion of Chaos",
    "Apprentice Illusion Magician",
    "Diabellstar the Black Witch",
    "Dark Magician Girl the Magician's Apprentice",
    "Dark Magician the Magician of Black Magic",
}

EQUIVALENTS = {
    "Diabellstar the Black Witch": {"WANTED: Seeker of Sinful Spoils"},
    "WANTED: Seeker of Sinful Spoils": {"Diabellstar the Black Witch"},
    "Illusion of Chaos": {"Preparation of Rites"},
    "Timaeus the United Dragon": {"Illusion of Chaos", "Preparation of Rites"},
    "Lava Golem": {"The Winged Dragon of Ra - Sphere Mode"},
    "Dark Magic Curtain": {"Magician's Rod", "Illusion of Chaos"},
    "Magician's Rod": {"Dark Magic Curtain", "Illusion of Chaos"},
}


def _has_card_or_equiv(req, hand_set, skill):
    """Cek apakah kartu syarat `req` terpenuhi oleh tangan saat ini."""
    if req in hand_set:
        return True
    for eq in EQUIVALENTS.get(req, ()):
        if eq in hand_set:
            return True
    # Di Master of the Dark & Chaos, syarat DMG/DM untuk reveal Skill bisa diganti DARK Spellcaster lain
    if skill == "Master of the Dark & Chaos" and req in ("Dark Magician Girl", "Dark Magician"):
        if any(c in DARK_SPELLCASTERS for c in hand_set):
            return True
    return False


def evaluate_dm_combos(combos, hand_names, skill_filter="Semua Skill", turn_filter="Semua"):
    """Kelompokkan combo menjadi bisa_jalan, kurang_satu, dan tidak_bisa."""
    hand_set = set(hand_names or [])
    bisa = []
    kurang1 = []
    tidak = []

    for c in combos:
        skill = c.get("skill", "")
        if skill_filter and skill_filter != "Semua Skill" and skill != skill_filter:
            continue
        turn = c.get("turn", "first")
        if turn_filter == "Going 1st" and turn != "first":
            continue
        if turn_filter == "Going 2nd" and turn != "second":
            continue

        butuh = list(c.get("butuh", c.get("starter", [])))
        missing = [req for req in butuh if not _has_card_or_equiv(req, hand_set, skill)]
        skor = int(c.get("skor_endboard", 5))
        entry = {
            "combo": c,
            "missing": missing,
            "skor": skor,
        }
        if not missing:
            bisa.append(entry)
        elif len(missing) == 1:
            kurang1.append(entry)
        else:
            tidak.append(entry)

    bisa.sort(key=lambda e: (-e["skor"], e["combo"]["nama"]))
    kurang1.sort(key=lambda e: (-e["skor"], e["combo"]["nama"]))
    tidak.sort(key=lambda e: (-e["skor"], e["combo"]["nama"]))
    return {
        "bisa": bisa,
        "kurang1": kurang1,
        "tidak": tidak,
    }


# Prioritas kartu yang diambil oleh Skill sesuai build & isi tangan
_TACHI_SKILL_PRIORITY = [
    "Dark Magic Curtain",
    "Magician's Rod",
    "Soul Servant",
    "The Gaze of Timaeus",
    "Dark Magical Circle",
    "Magicians' Souls",
    "Eternal Soul",
    "Dark Magic Attack",
]

_EOUD_SKILL_PRIORITY = [
    "Dark Magic Curtain",
    "Magician's Rod",
    "Soul Servant",
    "The Gaze of Timaeus",
    "Dark Magical Circle",
    "Dark Magic Expanded",
    "Magicians' Souls",
]

_MOTDC_SKILL_PRIORITY = [
    "Magician's Salvation",
    "Dark Magic Curtain",
    "Magician's Rod",
    "Soul Servant",
    "Dark Magical Circle",
    "The Gaze of Timaeus",
]

_RETURN_PRIORITY = [
    "Dark Magician",
    "Dark Magician Girl",
    "Illusion of Chaos",
    "Timaeus the United Dragon",
    "Dark Magic Curtain",
]


_ONE_OF_SEARCH_TARGETS = {
    "Magician's Rod",
    "Soul Servant",
    "The Gaze of Timaeus",
    "Dark Magical Circle",
    "Magicians' Souls",
    "Eternal Soul",
    "Dark Magic Attack",
    "Magician's Salvation",
    "Dark Magic Expanded",
}


def suggest_skill_picks(
    skill_key,
    hand_names,
    gy_names=None,
    field_names=None,
    banished_names=None,
):
    """Hitung 2 kartu yang sebaiknya diambil Skill berdasarkan tangan + state Field/GY/Banish."""
    hand = set(hand_names or [])
    used_zones = set(gy_names or []) | set(field_names or []) | set(banished_names or [])

    def _already_covered(card):
        if card in hand:
            return True
        if card in _ONE_OF_SEARCH_TARGETS and card in used_zones:
            return True
        return False

    if skill_key == "Master of the Dark & Chaos":
        prio = _MOTDC_SKILL_PRIORITY
        return_hint = next((c for c in _RETURN_PRIORITY if c in hand), "1 kartu tak terpakai")
        picks = [c for c in prio if not _already_covered(c)][:2]
        return {
            "skill_name": "Master of the Dark & Chaos",
            "cost": f"Reveal DARK Spellcaster, kembalikan {return_hint}, kirim DMG ke GY",
            "picks": picks,
            "extra": "",
        }

    prio = _TACHI_SKILL_PRIORITY if "tachi" in skill_key.lower() else _EOUD_SKILL_PRIORITY
    return_hint = next((c for c in _RETURN_PRIORITY if c in hand), "1 kartu di tangan (yang duplikat/DM)")
    picks = [c for c in prio if not _already_covered(c)][:2]
    return {
        "skill_name": "The Eye of the United Dragon",
        "cost": f"Efek 2: kembalikan {return_hint} ke Deck & play Timaeus",
        "picks": picks,
        "extra": "Efek 3 (tetap): Set Dark Magician Girl + add The Eye of Timaeus",
    }
