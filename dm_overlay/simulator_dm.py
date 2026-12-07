#!/usr/bin/env python3
"""Simulator State Duel Real-Time untuk Dark Magician Overlay.

Melacak state kartu per langkah combo:
- field: kartu yang sedang ada di Monster / Spell & Trap Zone
- gy: kartu yang sudah masuk Graveyard
- banished: kartu yang sedang ter-banish
- activated: efek/kartu HOPT & Skill yang sudah dipakai turn ini
"""

# Kartu Extra Deck & monster yang biasanya meninggalkan field saat dipakai material
_SPELL_TRAPS_TO_GY_ON_ACTIVATE = {
    "Dark Magic Curtain",
    "Soul Servant",
    "The Eye of Timaeus",
    "The Gaze of Timaeus",
    "Dark Magic Attack",
    "Preparation of Rites",
    "Secrets of Dark Magic",
    "Dark Magic Expanded",
    "WANTED: Seeker of Sinful Spoils",
    "Original Sinful Spoils - Snake-Eye",
}

_CONTINUOUS_ST = {
    "Dark Magical Circle",
    "Eternal Soul",
    "Tyrant's Tirade",
    "Magician's Salvation",
    "Magicians' Combination",
    "Shining Sarcophagus",
    "Evo-Singularity",
}


def _add_unique(lst, item):
    if item and item not in lst:
        lst.append(item)


def _remove_if_present(lst, item):
    if item in lst:
        lst.remove(item)


def simulate_combo_states(combo, extra_hand=None, extra_gy=None):
    """Simulasikan state (field, gy, banished, activated) untuk setiap langkah combo.

    Mengembalikan list dict sepanjang len(combo["steps"]), di mana index `i`
    merepresentasikan state SETELAH langkah ke-`i` dijalankan.
    """
    steps = combo.get("steps", [])
    field = []
    gy = list(extra_gy or [])
    banished = []
    activated = []
    hand = list(extra_hand or [])

    states = []
    for st in steps:
        judul = st.get("judul", "").lower()
        penjelasan = st.get("penjelasan", "").lower()

        for k in st.get("kartu", []):
            cname = k.get("nama", "")
            aksi = k.get("aksi", "")
            if not cname:
                continue

            if aksi == "skill":
                if "efek 3" in judul or "dark magician girl" in cname.lower():
                    _add_unique(activated, "Skill Efek 3")
                    _add_unique(field, cname)
                elif "efek 2" in judul or "timaeus" in cname.lower():
                    _add_unique(activated, "Skill Efek 2")
                    _add_unique(field, cname)
                else:
                    _add_unique(activated, "Skill")
                    _add_unique(field, cname)

            elif aksi in ("summon", "revive"):
                _remove_if_present(gy, cname)
                _remove_if_present(hand, cname)
                if cname not in ("Lava Golem", "The Winged Dragon of Ra - Sphere Mode"):
                    _add_unique(field, cname)
                # Fusion / Link / Xyz menghabiskan material dari field
                if cname == "Red-Eyes Dark Dragoon":
                    _remove_if_present(field, "Dark Magician")
                    _add_unique(gy, "Dark Magician")
                    _remove_if_present(field, "Timaeus the United Dragon")
                    if "timaeus the united dragon" in penjelasan:
                        _add_unique(gy, "Timaeus the United Dragon")
                elif cname == "Dark Magician the Dragon Knight":
                    _remove_if_present(field, "Dark Magician of Destruction")
                    _add_unique(gy, "Dark Magician of Destruction")
                    _remove_if_present(field, "Timaeus the United Dragon")
                    if "timaeus" in penjelasan:
                        _add_unique(gy, "Timaeus the United Dragon")
                elif cname == "S:P Little Knight":
                    for mat in ("Dark Magician the Dragon Knight", "Magician's Rod", "Dark Magician Girl"):
                        if mat.lower().split()[0] in penjelasan and mat in field:
                            _remove_if_present(field, mat)
                            _add_unique(gy, mat)
                elif cname == "Master of Chaos":
                    if "gaze" in judul or "gaze" in penjelasan:
                        # Material dari GY di-shuffle kembali ke Deck
                        _remove_if_present(gy, "Dark Magician of Destruction")
                        _remove_if_present(gy, "Dark Magician the Dragon Knight")
                elif cname == "Dark Magician of Destruction":
                    _add_unique(activated, "DMOD (Search)")

            elif aksi == "set":
                _remove_if_present(hand, cname)
                _add_unique(field, cname)

            elif aksi == "aktifkan":
                _add_unique(activated, cname)
                if cname in _SPELL_TRAPS_TO_GY_ON_ACTIVATE:
                    _remove_if_present(field, cname)
                    _remove_if_present(hand, cname)
                    _add_unique(gy, cname)
                elif cname in _CONTINUOUS_ST:
                    _add_unique(field, cname)
                elif cname == "Magicians' Souls":
                    _add_unique(activated, "Magicians' Souls")

            elif aksi == "cari":
                _add_unique(hand, cname)

            elif aksi == "kirim":
                _remove_if_present(field, cname)
                _remove_if_present(hand, cname)
                _add_unique(gy, cname)

            elif aksi == "buang":
                _remove_if_present(hand, cname)
                _add_unique(gy, cname)

            elif aksi == "banish":
                _remove_if_present(field, cname)
                _remove_if_present(gy, cname)
                _add_unique(banished, cname)

            elif aksi == "hancurkan":
                _remove_if_present(field, cname)
                _add_unique(gy, cname)

            elif aksi == "draw":
                _add_unique(activated, cname)
                if cname == "Soul Servant":
                    _remove_if_present(gy, "Soul Servant")
                    _add_unique(banished, "Soul Servant")

        # Penanganan khusus banish Soul Servant di teks langkah
        if "banish soul servant" in judul or "banish soul servant" in penjelasan:
            _remove_if_present(gy, "Soul Servant")
            _add_unique(banished, "Soul Servant")

        states.append({
            "field": list(field),
            "gy": list(gy),
            "banished": list(banished),
            "activated": list(activated),
        })

    return states
