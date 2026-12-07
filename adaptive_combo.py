#!/usr/bin/env python3
"""Adaptive & Real-Time Combo / Disruption Generator (Duel Links Memento).

Menghitung ulang line combo (judul, penjelasan, strip kartu, end board)
dan respons gangguan secara real-time berdasarkan kartu yang ada di tangan,
GY, serta sisa penggunaan Skill Precious Cards of the Dark.

Fungsi-fungsi di modul ini murni (tanpa dependensi Qt) supaya mudah diuji.
"""

import copy

# Jumlah copy di Main Deck (30 kartu, Mizar v1.4 Meta Weekly #451).
# Kartu 1x di Deck = kalau sudah ada di tangan, sisa di Deck = 0!
DECK_COPIES = {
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

ONE_OF_CARDS = {name for name, cnt in DECK_COPIES.items() if cnt == 1}

CARD_LEVELS = {
    "Mementotlan Goblin": 1,
    "Mementotlan Mace": 1,
    "Mementotlan Ghattic": 2,
    "Mementotlan Angwitch": 3,
    "Mementotlan Shleepy": 3,
    "Mementotlan Dark Blade": 4,
    "Mementotlan Tatsunootoshigo": 5,
    "Mementotlan Akihiron": 5,
    "Mementotlan-Horned Dragon": 8,
    "Mementoal Tecuhtlica - Combined Creation": 11,
}

SET_BACKROW_CARDS = {
    "Mementotlan Bone Party",
    "Mementotlan Fusion",
    "Mementotlan Cranium Burst",
    "Forbidden Droplet",
    "Cosmic Cyclone",
    "Chain Close",
    "Book of Eclipse",
}

SHORT_NAMES = {
    "Mementotlan Angwitch": "Angwitch",
    "Mementotlan Tatsunootoshigo": "Tatsu",
    "Mementotlan Dark Blade": "Dark Blade",
    "Mementotlan Goblin": "Goblin",
    "Mementotlan Mace": "Mace",
    "Mementotlan Ghattic": "Ghattic",
    "Mementotlan Shleepy": "Shleepy",
    "Mementotlan Akihiron": "Akihiron",
    "Mementotlan-Horned Dragon": "Horned Dragon",
    "Mementoal Tecuhtlica - Combined Creation": "Combined Creation",
    "Mementotlan Fusion": "Fusion",
    "Mementotlan Bone Party": "Bone Party",
    "Mementomictlan": "Mementomictlan",
    "Mementotlan Cranium Burst": "Cranium Burst",
    "Forbidden Droplet": "Droplet",
    "Cosmic Cyclone": "Cosmic Cyclone",
    "Chain Close": "Chain Close",
    "Book of Eclipse": "Book of Eclipse",
    "Lightning Storm": "Lightning Storm",
}


def _short(name):
    return SHORT_NAMES.get(name, name)


def _step_cards_by_action(step, action):
    return [
        k.get("nama", "")
        for k in step.get("kartu", [])
        if k.get("aksi") == action and k.get("nama")
    ]


def _is_tatsu_mill_step(step):
    judul = step.get("judul", "").lower()
    sent = _step_cards_by_action(step, "kirim")
    return ("tatsu" in judul and len(sent) >= 2
            and ("goblin" in judul or "mace" in judul or "shleepy" in judul))


def _is_king_mill_step(step):
    judul = step.get("judul", "").lower()
    sent = _step_cards_by_action(step, "kirim")
    return ("king" in judul and "kirim" in judul and len(sent) >= 2)


def _is_goblin_mill_step(step):
    judul = step.get("judul", "").lower()
    sent = _step_cards_by_action(step, "kirim")
    return ("goblin" in judul and "kirim" in judul and len(sent) >= 1)


def _choose_tatsu_mill(orig_sent, hand, gy):
    """Hitung target kirim Tatsu yang legal (total Level <= 5, kartu ada di Deck)."""
    kept = [c for c in orig_sent if not (c in ONE_OF_CARDS and (c in hand or c in gy))]
    total_lv = sum(CARD_LEVELS.get(c, 0) for c in kept)
    # Jika ada yang hilang karena sudah di tangan, coba isi sisa Level <= 5
    # dengan kartu 1x Memento berguna yang masih di Deck (prioritas Ghattic Lv2).
    if len(kept) < len(orig_sent):
        for cand in ("Mementotlan Ghattic", "Mementotlan Dark Blade",
                     "Mementotlan Goblin", "Mementotlan Mace",
                     "Mementotlan Shleepy"):
            if cand in kept or cand in hand or cand in gy:
                continue
            lv = CARD_LEVELS.get(cand, 99)
            if total_lv + lv <= 5 and cand != "Mementotlan Ghattic":
                kept.append(cand)
                total_lv += lv
                break
    return kept, total_lv


def _choose_king_mill(orig_sent, hand, gy, sent_so_far):
    """Hitung 3 target kirim Creation King dari Deck/ED yang legal."""
    out = []
    used = set(sent_so_far)
    substitutes = [
        "Mementomictlan",
        "Mementotlan Cranium Burst",
        "Mementotlan Dark Blade",
        "Mementotlan Tatsunootoshigo",
        "Mementotlan-Horned Dragon",
        "Mementotlan Ghattic",
        "Mementotlan Akihiron",
    ]
    for c in orig_sent:
        is_extra = "Creation King" in c or "Twin Dragon" in c
        if is_extra or not (c in ONE_OF_CARDS and (c in hand or c in gy)):
            out.append(c)
            used.add(c)
        else:
            rep = next(
                (s for s in substitutes
                 if s not in hand and s not in gy and s not in used and s not in out),
                None,
            )
            if rep:
                out.append(rep)
                used.add(rep)
    return out


def build_realtime_combo(combo, hand_names, gy_names=None, skill_uses=0):
    """Bangun salinan combo dengan langkah-langkah yang dihitung real-time
    berdasarkan kartu di tangan (`hand_names`), `gy_names`, dan `skill_uses`.

    Mengembalikan dict combo baru (tidak memutasi `combo` asli) dengan field
    tambahan:
      - `is_realtime`: True jika ada penyesuaian dari tangan
      - `realtime_summary`: ringkasan singkat kondisi tangan
      - `step_badges`: dict {step_idx: badge}
      - `step_notes`: dict {step_idx: catatan_singkat}
    """
    if not combo:
        return combo
    hand = set(hand_names or [])
    gy = set(gy_names or [])
    rt = copy.deepcopy(combo)
    rt["is_realtime"] = False
    rt["realtime_summary"] = ""
    rt["step_badges"] = {}
    rt["step_notes"] = {}

    if not hand or combo.get("situasional"):
        return rt

    butuh = set(combo.get("butuh") or [])
    extra_cards = sorted(hand - butuh)
    steps = rt.get("steps", [])
    sent_to_gy = set(gy)
    mace_in_hand = "Mementotlan Mace" in hand
    shleepy_in_hand = "Mementotlan Shleepy" in hand
    ghattic_in_hand = "Mementotlan Ghattic" in hand
    fusion_in_hand = "Mementotlan Fusion" in hand
    tatsu_in_hand = ("Mementotlan Tatsunootoshigo" in hand
                     and "Mementotlan Tatsunootoshigo" not in butuh)
    bone_in_hand = ("Mementotlan Bone Party" in hand
                    and "Mementotlan Bone Party" not in butuh)
    mictlan_in_hand = "Mementomictlan" in hand
    horned_in_hand = "Mementotlan-Horned Dragon" in hand
    cc_in_hand = "Mementoal Tecuhtlica - Combined Creation" in hand
    cranium_in_hand = "Mementotlan Cranium Burst" in hand

    summary_parts = []
    one_ofs = [c for c in sorted(hand) if c in ONE_OF_CARDS and c not in butuh]
    if one_ofs:
        summary_parts.append("Di tangan (1x): " + ", ".join(_short(c) for c in one_ofs))
    extenders = [
        c for c in ("Mementotlan Bone Party", "Mementotlan Fusion",
                    "Mementotlan Shleepy", "Mementotlan-Horned Dragon",
                    "Mementotlan Tatsunootoshigo", "Mementomictlan")
        if c in hand and c not in butuh
    ]
    if extenders:
        summary_parts.append("Extender: " + ", ".join(_short(c) for c in extenders))
    if skill_uses < 2 and extra_cards:
        summary_parts.append("Skill %d/2 siap" % skill_uses)

    changed_any = False

    for idx, step in enumerate(steps):
        judul = step.get("judul", "")
        judul_low = judul.lower()
        sent = _step_cards_by_action(step, "kirim")
        searched = _step_cards_by_action(step, "cari")

        # 1. Angwitch search Tatsu saat Tatsu sudah di tangan.
        if ("angwitch" in judul_low and "tatsunootoshigo" in judul_low
                and "Mementotlan Tatsunootoshigo" in searched and tatsu_in_hand):
            target = "Mementotlan Dark Blade" if "Mementotlan Dark Blade" not in hand else "Mementotlan Tatsunootoshigo"
            step["judul"] = "Normal Summon Angwitch, search %s (Tatsu sudah di tangan)" % _short(target)
            step["penjelasan"] = (
                "Tatsunootoshigo sudah ada di tangan — Angwitch mengambil %s sebagai extender/material tambahan."
                % target
            )
            step["kartu"] = [
                {"nama": "Mementotlan Angwitch", "aksi": "summon"},
                {"nama": target, "aksi": "cari"},
            ]
            rt["step_badges"][idx] = "REALTIME"
            changed_any = True
            continue

        # 2. Tatsunootoshigo mill (total Level <= 5).
        if _is_tatsu_mill_step(step):
            missing = [c for c in sent if c in ONE_OF_CARDS and c in hand]
            if missing:
                actual, lv = _choose_tatsu_mill(sent, hand, sent_to_gy)
                sent_to_gy.update(actual)
                names_txt = " + ".join(_short(c) for c in actual) if actual else "-"
                step["judul"] = "SS Tatsunootoshigo, hancurkan dirinya, kirim %s" % names_txt
                lv_detail = " + ".join("%s (%d)" % (_short(c), CARD_LEVELS.get(c, 0)) for c in actual)
                step["penjelasan"] = (
                    "%s sudah di tangan (1x di Deck), jadi Tatsu hanya mengirim yang masih di Deck: %s = Level %d (<= 5). LEGAL."
                    % (" & ".join(_short(c) for c in missing), lv_detail, lv)
                )
                step["kartu"] = [{"nama": "Mementotlan Tatsunootoshigo", "aksi": "summon"}] + [
                    {"nama": c, "aksi": "kirim"} for c in actual
                ]
                rt["step_badges"][idx] = "REALTIME"
                changed_any = True
                continue
            else:
                sent_to_gy.update(sent)

        # 3. Angwitch efek 2 revive Mace saat Mace di tangan (tidak di GY).
        if ("angwitch" in judul_low and "mace" in judul_low
                and "revive" in str(step.get("kartu", [])).lower()
                and mace_in_hand):
            if "Mementotlan Goblin" in sent_to_gy:
                step["judul"] = "Angwitch efek 2: hancurkan dirinya, SS Goblin dari GY (Mace di tangan)"
                step["penjelasan"] = (
                    "Karena Mace ada di tangan (bukan di GY), Angwitch menghancurkan dirinya untuk revive Goblin (Lv 1 <= 2) dari GY."
                )
                step["kartu"] = [
                    {"nama": "Mementotlan Angwitch", "aksi": "hancurkan"},
                    {"nama": "Mementotlan Goblin", "aksi": "revive"},
                ]
            elif bone_in_hand:
                step["judul"] = "Aktifkan Bone Party: hancurkan Mace di tangan, SS Goblin dari Deck"
                step["penjelasan"] = (
                    "Mace ada di tangan — pakai Bone Party hancurkan Mace di tangan untuk SS Goblin dari Deck (syarat hancur untuk Fusion terpenuhi)."
                )
                step["kartu"] = [
                    {"nama": "Mementotlan Bone Party", "aksi": "aktifkan"},
                    {"nama": "Mementotlan Mace", "aksi": "hancurkan"},
                    {"nama": "Mementotlan Goblin", "aksi": "summon"},
                ]
            rt["step_badges"][idx] = "REALTIME"
            changed_any = True
            continue

        # 4. Mace search Fusion saat Fusion sudah di tangan.
        if ("mace" in judul_low and "fusion" in judul_low
                and "Mementotlan Fusion" in searched and fusion_in_hand):
            alt_search = "Mementotlan Bone Party"
            if mictlan_in_hand and cranium_in_hand:
                alt_search = "Mementotlan Bone Party"
            elif not mictlan_in_hand and not bone_in_hand:
                alt_search = "Mementotlan Bone Party"
            step["judul"] = "Mace efek: hancurkan dirinya, search %s (Fusion sudah di tangan)" % _short(alt_search)
            step["penjelasan"] = (
                "Mementotlan Fusion sudah ada di tangan — Mace langsung mencari %s sebagai extender/disruption tambahan."
                % alt_search
            )
            step["kartu"] = [
                {"nama": "Mementotlan Mace", "aksi": "hancurkan"},
                {"nama": alt_search, "aksi": "cari"},
            ]
            rt["step_badges"][idx] = "REALTIME"
            changed_any = True
            continue

        # 5. Creation King mill 3.
        if _is_king_mill_step(step):
            missing = [c for c in sent if c in ONE_OF_CARDS and c in hand]
            if missing:
                actual = _choose_king_mill(sent, hand, sent_to_gy, sent_to_gy)
                sent_to_gy.update(actual)
                step["judul"] = "King efek: kirim %s ke GY" % " + ".join(_short(c) for c in actual)
                step["penjelasan"] = (
                    "%s sudah di tangan (1x di Deck), jadi Creation King mengirim pengganti dari Deck/ED: %s."
                    % (" & ".join(_short(c) for c in missing), ", ".join(_short(c) for c in actual))
                )
                step["kartu"] = [{"nama": c, "aksi": "kirim"} for c in actual]
                rt["step_badges"][idx] = "REALTIME"
                changed_any = True
                continue
            else:
                sent_to_gy.update(sent)

        # 6. Ghattic revive / ambil Shleepy saat Ghattic atau Shleepy di tangan.
        if ("ghattic" in judul_low and "shleepy" in judul_low):
            if ghattic_in_hand:
                step["judul"] = "Ghattic ada di tangan — simpan untuk material Fusion Twin Dragon"
                step["penjelasan"] = (
                    "Karena Ghattic di tangan (tidak dikirim dari Deck), ia tidak perlu revive dari GY. Pakai Ghattic + Shleepy dari tangan saat Fusion Twin Dragon."
                )
                step["kartu"] = [{"nama": "Mementotlan Ghattic", "aksi": "kirim"}]
                rt["step_badges"][idx] = "REALTIME"
                changed_any = True
                continue
            elif shleepy_in_hand:
                step["judul"] = "Ghattic revive, ambil monster Memento dari GY (Shleepy sudah di tangan)"
                step["penjelasan"] = (
                    "Shleepy sudah ada di tangan — Ghattic mengambil monster Memento lain dari GY (mis. Angwitch / Dark Blade) untuk follow-up."
                )
                step["kartu"] = [
                    {"nama": "Mementotlan Ghattic", "aksi": "revive"},
                    {"nama": "Mementotlan Angwitch", "aksi": "cari"},
                ]
                rt["step_badges"][idx] = "REALTIME"
                changed_any = True
                continue

        # 7. King ke-2 banish add Mementomictlan saat Mementomictlan di tangan.
        if ("mementomictlan" in judul_low and "banish" in judul_low
                and mictlan_in_hand):
            step["judul"] = "Aktifkan Mementomictlan langsung dari tangan (hemat King ke-2 di GY)"
            step["penjelasan"] = (
                "Mementomictlan sudah ada di tangan (1x di Deck) — langsung aktifkan tanpa perlu banish Creation King ke-2 dari GY."
            )
            step["kartu"] = [{"nama": "Mementomictlan", "aksi": "aktifkan"}]
            rt["step_badges"][idx] = "REALTIME"
            changed_any = True
            continue

        # 8. Twin Dragon search Horned Dragon + Combined Creation saat salah satu di tangan.
        if ("twin" in judul_low and ("horned" in judul_low or "combined" in judul_low)
                and (horned_in_hand or cc_in_hand)):
            targets = []
            if not horned_in_hand:
                targets.append("Mementotlan-Horned Dragon")
            if not cc_in_hand:
                targets.append("Mementoal Tecuhtlica - Combined Creation")
            if len(targets) < 2:
                for cand in ("Mementotlan Bone Party", "Mementotlan Fusion",
                             "Mementotlan Cranium Burst", "Mementotlan Angwitch"):
                    if cand not in targets and (cand not in ONE_OF_CARDS or cand not in hand):
                        targets.append(cand)
                    if len(targets) == 2:
                        break
            step["judul"] = "Twin efek: hancurkan dirinya, add %s" % " + ".join(_short(t) for t in targets)
            step["penjelasan"] = (
                "Kartu yang sudah di tangan tidak perlu dicari lagi — Twin Dragon langsung mencari %s."
                % " + ".join(targets)
            )
            step["kartu"] = [{"nama": "Mementotlan Twin Dragon", "aksi": "hancurkan"}] + [
                {"nama": t, "aksi": "cari"} for t in targets
            ]
            rt["step_badges"][idx] = "REALTIME"
            changed_any = True
            continue

        # 9. Goblin mill (mis. Dark Blade + Cranium Burst) saat 1x di tangan.
        if _is_goblin_mill_step(step):
            missing = [c for c in sent if c in ONE_OF_CARDS and c in hand]
            if missing:
                actual = [c for c in sent if c not in missing]
                for cand in ("Mementotlan-Horned Dragon", "Mementotlan Ghattic",
                             "Mementotlan Tatsunootoshigo", "Mementotlan Dark Blade"):
                    if cand not in hand and cand not in sent_to_gy and cand not in actual:
                        actual.append(cand)
                        break
                sent_to_gy.update(actual)
                step["judul"] = "Goblin efek: kirim %s" % " + ".join(_short(c) for c in actual)
                step["penjelasan"] = (
                    "%s sudah ada di tangan — Goblin mengirim %s sebagai gantinya."
                    % (" & ".join(_short(c) for c in missing), " + ".join(_short(c) for c in actual))
                )
                step["kartu"] = [{"nama": "Mementotlan Goblin", "aksi": "hancurkan"}] + [
                    {"nama": c, "aksi": "kirim"} for c in actual
                ]
                rt["step_badges"][idx] = "REALTIME"
                changed_any = True
                continue
            else:
                sent_to_gy.update(sent)

        # 10. Langkah Set terakhir: masukkan kartu backrow ekstra di tangan.
        if idx == len(steps) - 1 or judul_low.startswith("set "):
            extra_sets = [
                c for c in sorted(hand)
                if c in SET_BACKROW_CARDS and c not in butuh
                and not any(k.get("nama") == c for k in step.get("kartu", []))
            ]
            if extra_sets:
                extra_txt = " + ".join(_short(c) for c in extra_sets)
                step["judul"] = "%s + Set %s dari tangan" % (judul, extra_txt)
                step["penjelasan"] = (
                    step.get("penjelasan", "")
                    + " Tambahan dari tangan: Set %s (perhatikan batas 3 zona S/T Duel Links)."
                    % ", ".join(extra_sets)
                )
                step["kartu"] = list(step.get("kartu", [])) + [
                    {"nama": c, "aksi": "set"} for c in extra_sets
                ]
                rt["step_badges"][idx] = "BONUS"
                changed_any = True

    # Bonus catatan asuransi di langkah 0 (tanpa mengubah kartu langkah 0).
    if steps and bone_in_hand and 0 not in rt["step_notes"]:
        rt["step_notes"][0] = (
            "Asuransi tangan: Bone Party siap di-chain jika starter kena Veiler / Imperm / Book of Moon."
        )

    # Update end_board dengan kartu tambahan dari tangan.
    extra_end = []
    for c in sorted(hand):
        if c in butuh:
            continue
        if c in SET_BACKROW_CARDS:
            extra_end.append("set " + _short(c))
        elif c == "Mementotlan-Horned Dragon" and "horned" not in rt.get("end_board", "").lower():
            extra_end.append("Horned Dragon (SS jika GY >= 3 nama)")
    if extra_end:
        rt["end_board"] = "%s + %s" % (rt.get("end_board", ""), " + ".join(extra_end))
        changed_any = True

    rt["is_realtime"] = changed_any or bool(summary_parts)
    rt["realtime_summary"] = " • ".join(summary_parts)
    return rt


def build_realtime_disruption(entry, hand_names, gy_names=None, skill_uses=0):
    """Bangun respons gangguan real-time berdasarkan kartu di tangan & GY.

    Jika kartu di tangan memungkinkan DODGE atau PIVOT (tidak stuck seperti
    bare line), mengganti `response.title`, `response.steps`, dan
    `response.end_board` secara langsung dengan jalur yang bisa jalan!
    """
    if not entry:
        return entry
    hand = set(hand_names or [])
    gy = set(gy_names or [])
    out = copy.deepcopy(entry)
    out["is_realtime"] = False
    if not hand and skill_uses >= 2:
        return out

    disruption = out.get("disruption") or {}
    response = out.get("response") or {}
    dcard = disruption.get("card", "")
    dcard_low = dcard.lower()

    is_targeting_field = any(
        kw in dcard_low for kw in ("veiler", "impermanence", "imperm", "book of moon")
    )
    is_ogre = "ogre" in dcard_low
    is_droll = "droll" in dcard_low
    is_gy_hate = any(kw in dcard_low for kw in ("bystial", "crow", "belle", "skull meister"))
    is_nibiru = "nibiru" in dcard_low
    is_droplet = "droplet" in dcard_low
    is_eclipse = "eclipse" in dcard_low
    is_lancea = "lancea" in dcard_low
    is_compulse = "compulsory" in dcard_low
    is_sp = "s:p" in dcard_low or "little knight" in dcard_low

    # 1. Bone Party dodge targeting field (Veiler / Imperm / Book of Moon).
    if "Mementotlan Bone Party" in hand and is_targeting_field:
        out["is_realtime"] = True
        out["response"] = {
            "title": "DODGE pakai Bone Party — Combo tetap jalan penuh!",
            "steps": [
                {
                    "judul": "Chain Bone Party target monster yang ditarget %s" % _short(dcard),
                    "kartu": ["Mementotlan Bone Party", "Mementotlan Dark Blade"],
                    "penjelasan": (
                        "Hancurkan monstermu yang ditarget dan SS Dark Blade / Goblin / Angwitch dari Deck. Karena target keluar dari field, %s fizzle dan efek pencarian/kirim tetap resolve!"
                        % dcard
                    ),
                },
                {
                    "judul": "Lanjutkan combo utama dengan tambahan body dari Deck",
                    "kartu": ["Mementotlan Tatsunootoshigo", "Mementomictlan Tecuhtlica - Creation King"],
                    "penjelasan": "Efek tetap resolve + ada monster tambahan di field untuk lanjut menuju Creation King & endboard penuh.",
                },
            ],
            "end_board": "Full Endboard (Creation King + S:P + Combined Creation + Mementomictlan + set)",
            "note": "Bone Party menyelamatkan efek monster sekaligus memenuhi syarat 'monster hancur' untuk Mementotlan Fusion.",
        }
        return out

    # 2. Ghost Ogre + Mementotlan Fusion di tangan -> tidak stuck!
    if "Mementotlan Fusion" in hand and is_ogre:
        out["is_realtime"] = True
        out["response"] = {
            "title": "TIDAK STUCK — Lanjut Fusion Creation King dari tangan!",
            "steps": [
                {
                    "judul": "Efek tetap resolve (Ghost Ogre tidak menegate)",
                    "kartu": ["Mementotlan Tatsunootoshigo"],
                    "penjelasan": "Ogre menghancurkan monster di field tapi efek tetap jalan. Syarat 'monster hancur turn ini' untuk Fusion juga sudah terpenuhi!",
                },
                {
                    "judul": "Aktifkan Mementotlan Fusion dari tangan -> Creation King",
                    "kartu": ["Mementotlan Fusion", "Mementomictlan Tecuhtlica - Creation King"],
                    "penjelasan": "Fusion pakai material Memento di GY/tangan untuk memanggil Creation King, lalu kirim King ke-2 + Akihiron + Ghattic dan lanjutkan combo penuh.",
                },
            ],
            "end_board": "Creation King + S:P Little Knight + Combined Creation + Mementomictlan + set",
            "note": "Dengan Fusion di tangan, Ghost Ogre tidak menghentikan line ke Creation King.",
        }
        return out

    # 3. Droll & Lock Bird + Mementotlan Fusion di tangan -> pivot legal!
    if "Mementotlan Fusion" in hand and is_droll:
        out["is_realtime"] = True
        out["response"] = {
            "title": "TIDAK MATI di bawah Droll — Pivot ke Creation King + Shleepy GY!",
            "steps": [
                {
                    "judul": "Lanjut ke GY setup tanpa perlu search Fusion dari Deck",
                    "kartu": ["Mementotlan Tatsunootoshigo", "Mementotlan Goblin", "Mementotlan Mace", "Mementotlan Shleepy"],
                    "penjelasan": "Droll hanya melarang add dari Deck ke tangan. Kirim dari Deck ke GY tetap legal, dan kamu sudah pegang Mementotlan Fusion.",
                },
                {
                    "judul": "Aktifkan Fusion -> Creation King -> kirim King + Akihiron + Ghattic",
                    "kartu": ["Mementotlan Fusion", "Mementomictlan Tecuhtlica - Creation King", "Mementotlan Ghattic"],
                    "penjelasan": "Ghattic revive dan mengambil Shleepy dari GY (mengambil dari GY BUKAN dari Deck, jadi LEGAL di bawah Droll!).",
                },
                {
                    "judul": "SS Shleepy -> Fusion Twin Dragon (pakai float revive, skip add)",
                    "kartu": ["Mementotlan Shleepy", "Mementotlan Twin Dragon"],
                    "penjelasan": "Twin Dragon hancurkan diri untuk float revive dari GY, lalu lanjutkan ke Combined Creation / S:P.",
                },
            ],
            "end_board": "Creation King + Combined Creation / S:P (pivot tanpa search Deck)",
            "note": "Kunci di bawah Droll: add dari GY (Ghattic/Akihiron) dan SS dari Deck (Bone Party) tetap LEGAL.",
        }
        return out

    # 3b. Droll & Lock Bird + Bone Party / Shleepy di tangan (tanpa Fusion).
    if is_droll and ("Mementotlan Bone Party" in hand or "Mementotlan Shleepy" in hand):
        cards = []
        steps_droll = []
        if "Mementotlan Bone Party" in hand:
            cards.append("Mementotlan Bone Party")
            steps_droll.append({
                "judul": "Aktifkan Bone Party -> SS dari Deck (LEGAL di bawah Droll!)",
                "kartu": ["Mementotlan Bone Party", "Mementotlan Goblin"],
                "penjelasan": "Droll hanya melarang add ke tangan; Special Summon langsung dari Deck dengan Bone Party tetap legal untuk menambah body & kirim GY.",
            })
        if "Mementotlan Shleepy" in hand:
            cards.append("Mementotlan Shleepy")
            steps_droll.append({
                "judul": "SS Shleepy -> Fusion Twin Dragon / Creation King tanpa search",
                "kartu": ["Mementotlan Shleepy", "Mementotlan Twin Dragon"],
                "penjelasan": "Karena ada monster hancur, Shleepy bisa SS dari tangan dan langsung Fusion tanpa perlu search Mementotlan Fusion.",
            })
        out["is_realtime"] = True
        out["response"] = {
            "title": "PIVOT di bawah Droll pakai %s!" % " + ".join(_short(c) for c in cards),
            "steps": steps_droll,
            "end_board": "Creation King / Twin Dragon + body Memento (tanpa search Deck)",
            "note": "Bone Party (SS dari Deck) dan Shleepy (Fusion dari tangan) tetap legal di bawah Droll.",
        }
        return out

    # 4. Tatsunootoshigo di tangan saat kena Veiler / Imperm / Book of Moon.
    if "Mementotlan Tatsunootoshigo" in hand and is_targeting_field:
        out["is_realtime"] = True
        out["response"] = {
            "title": "PIVOT pakai Tatsunootoshigo dari tangan!",
            "steps": [
                {
                    "judul": "SS Tatsunootoshigo dari tangan (semua monster field Memento)",
                    "kartu": ["Mementotlan Tatsunootoshigo", "Mementotlan Goblin", "Mementotlan Mace", "Mementotlan Shleepy"],
                    "penjelasan": "Meskipun starter dinegate, Tatsu tetap bisa SS sendiri, menghancurkan dirinya (atau monster yang dinegate), dan mengirim Goblin + Mace + Shleepy ke GY.",
                },
                {
                    "judul": "Lanjut ke Creation King jika ada Fusion / Bone Party / Angwitch efek 2",
                    "kartu": ["Mementomictlan Tecuhtlica - Creation King"],
                    "penjelasan": "Dengan 3 nama Memento masuk GY + syarat hancur terpenuhi, lanjutkan ke jalur Fusion.",
                },
            ],
            "end_board": "Creation King / S:P + Combined Creation (tergantung sisa kartu tangan)",
            "note": "Tatsu di tangan membuat negate pada Normal Summon tidak menghentikan setup GY.",
        }
        return out

    # 4b. Non-targeting / Bounce / Banish / Lancea dengan extender di tangan.
    if is_droplet and ("Mementotlan Bone Party" in hand or "Mementotlan Tatsunootoshigo" in hand or "Mementotlan Fusion" in hand):
        cards = [c for c in ("Mementotlan Tatsunootoshigo", "Mementotlan Bone Party", "Mementotlan Fusion") if c in hand]
        out["is_realtime"] = True
        out["response"] = {
            "title": "PIVOT pasca-Droplet pakai %s!" % " + ".join(_short(c) for c in cards),
            "steps": [
                {
                    "judul": "Jangan chain Bone Party untuk dodge (Droplet non-targeting) — aktifkan SETELAH Droplet resolve",
                    "kartu": cards,
                    "penjelasan": "Setelah Droplet selesai menegate monster di field, gunakan %s di tangan untuk SS/Fusion extender baru dan lanjut ke Creation King." % " / ".join(_short(c) for c in cards),
                }
            ],
            "end_board": "Creation King / S:P + Combined Creation (tergantung sisa tangan)",
            "note": "Droplet tidak menarget sehingga menghancurkan target tidak membatalkannya; simpan extender untuk dipakai sesudahnya.",
        }
        return out

    if is_eclipse and ("Mementotlan Bone Party" in hand or "Mementotlan Fusion" in hand):
        cards = [c for c in ("Mementotlan Bone Party", "Mementotlan Fusion") if c in hand]
        out["is_realtime"] = True
        out["response"] = {
            "title": "LANJUT pakai %s (monster face-down tetap sah jadi material)!" % " + ".join(_short(c) for c in cards),
            "steps": [
                {
                    "judul": "Pakai monster Memento face-down dengan %s" % " / ".join(_short(c) for c in cards),
                    "kartu": cards,
                    "penjelasan": "Bone Party dan Mementotlan Fusion tetap bisa menghancurkan/memakai monster Memento yang tertutup face-down oleh Book of Eclipse!",
                }
            ],
            "end_board": "Creation King / Twin Dragon + body Memento",
            "note": "Hati-hati: Tatsu di tangan tidak bisa SS sendiri selama ada monster face-down di field — pakai Bone Party atau Fusion dulu.",
        }
        return out

    if (is_compulse or is_sp) and ("Mementotlan Bone Party" in hand or "Mementotlan Fusion" in hand or "Mementotlan Shleepy" in hand):
        cards = [c for c in ("Mementotlan Bone Party", "Mementotlan Fusion", "Mementotlan Shleepy") if c in hand]
        out["is_realtime"] = True
        out["response"] = {
            "title": "PIVOT pasca-%s pakai %s!" % (_short(dcard), " + ".join(_short(c) for c in cards)),
            "steps": [
                {
                    "judul": "Gunakan %s di tangan untuk lanjut bangun board" % " / ".join(_short(c) for c in cards),
                    "kartu": cards,
                    "penjelasan": "Meski monster kunci di-bounce/banish oleh %s, extender di tangan masih bisa memanggil body baru / Fusion ke Creation King atau Twin Dragon." % dcard,
                }
            ],
            "end_board": "Creation King / S:P + Combined Creation",
            "note": "Jika Cosmic Cyclone juga di tangan saat going second, tembak backrow lawan sebelum commit monster.",
        }
        return out

    if is_lancea and ("Mementotlan Shleepy" in hand or "Mementotlan Bone Party" in hand):
        out["is_realtime"] = True
        out["response"] = {
            "title": "Lancea mengunci banish — tetap bisa endboard King + S:P + Combined Creation!",
            "steps": [
                {
                    "judul": "Skip banish King ke-2 & Fusion GY, lanjutkan Shleepy / Bone Party dari tangan",
                    "kartu": [c for c in ("Mementotlan Shleepy", "Mementotlan Bone Party") if c in hand] + ["S:P Little Knight", "Mementoal Tecuhtlica - Combined Creation"],
                    "penjelasan": "Lancea hanya menghentikan Mementomictlan & Fusion GY banish; summon Twin Dragon, Horned Dragon, S:P, dan Combined Creation tetap jalan!",
                }
            ],
            "end_board": "Creation King + S:P Little Knight + Combined Creation",
            "note": "Simpan Bone Party di tangan untuk di-Set atau tambah body langsung karena Fusion GY tidak bisa banish.",
        }
        return out

    # 5. Shleepy / Bone Party / Fusion di tangan saat kena Nibiru / Ogre / GY hate.
    if is_nibiru and (
        "Mementotlan Bone Party" in hand
        or "Mementotlan Fusion" in hand
        or "Mementotlan Shleepy" in hand
    ):
        pivots = []
        cards = []
        if "Mementotlan Fusion" in hand:
            cards.append("Mementotlan Fusion")
            pivots.append("Aktifkan Fusion pakai monster di GY -> Creation King / Twin Dragon")
        if "Mementotlan Shleepy" in hand:
            cards.append("Mementotlan Shleepy")
            pivots.append("SS Shleepy dari tangan -> Fusion Twin Dragon")
        if "Mementotlan Bone Party" in hand:
            cards.append("Mementotlan Bone Party")
            pivots.append("Bone Party SS Memento dari Deck")
        out["is_realtime"] = True
        out["response"] = {
            "title": "RECOVERY PASCA-NIBIRU dari tangan!",
            "steps": [
                {
                    "judul": "Manfaatkan kartu recovery di tangan: %s" % " + ".join(_short(c) for c in cards),
                    "kartu": cards,
                    "penjelasan": " ; ".join(pivots) + ". Jika GY punya 5 nama Memento, Combined Creation juga bisa langsung SS!",
                }
            ],
            "end_board": "Creation King / S:P + Combined Creation (recovery penuh pasca-Nibiru)",
            "note": "Nibiru tidak menghentikan turn jika kamu masih pegang Fusion / Shleepy / Bone Party.",
        }
        return out

    # 6. Catatan tambahan jika ada opsi minor (Droplet, Skill, Horned Dragon, GY hate).
    extra_notes = []
    if "Forbidden Droplet" in hand and is_targeting_field:
        extra_notes.append(
            "Opsi Droplet: jika lawan punya monster di field, chain Droplet kirim monster yang ditarget sebagai cost untuk dodge %s."
            % _short(dcard)
        )
    if "Mementotlan-Horned Dragon" in hand and len(gy) >= 3:
        extra_notes.append(
            "Horned Dragon di tangan: GY sudah punya >= 3 nama Memento, bisa SS gratis (2850 ATK)."
        )
    if is_gy_hate and ("Mementotlan Bone Party" in hand or "Mementotlan Fusion" in hand):
        extra_notes.append(
            "Ada cadangan Bone Party/Fusion di tangan untuk mengganti material GY yang dibanish."
        )
    if skill_uses < 2 and len(hand) >= 2:
        extra_notes.append(
            "Skill Precious Cards of the Dark (%d/2) masih siap: buang 1 kartu ke GY & draw 2."
            % skill_uses
        )

    if extra_notes:
        out["is_realtime"] = True
        resp = dict(response)
        old_note = resp.get("note", "")
        resp["note"] = (old_note + " | " if old_note else "") + " ".join(extra_notes)
        out["response"] = resp

    return out


def adapt_combo_steps(combo, hand_names, gy_names=None, skill_uses=0):
    """Wrapper kompatibilitas untuk ringkasan & catatan adaptasi per langkah."""
    rt = build_realtime_combo(combo, hand_names, gy_names, skill_uses)
    if not rt:
        return {
            "has_adaptation": False,
            "summary": "",
            "extra_cards": [],
            "step_notes": {},
            "step_badges": {},
            "end_board_bonus": "",
        }
    butuh = set(combo.get("butuh") or [])
    extra_cards = sorted(set(hand_names or []) - butuh)
    step_notes = dict(rt.get("step_notes", {}))
    for idx, badge in rt.get("step_badges", {}).items():
        if idx not in step_notes:
            step_notes[idx] = rt["steps"][idx]["penjelasan"]
    return {
        "has_adaptation": bool(rt.get("is_realtime")),
        "summary": rt.get("realtime_summary", ""),
        "extra_cards": extra_cards,
        "step_notes": step_notes,
        "step_badges": rt.get("step_badges", {}),
        "end_board_bonus": rt.get("end_board", ""),
    }


def adapt_disruption_entry(entry, hand_names, gy_names=None, skill_uses=0):
    """Wrapper kompatibilitas untuk evaluasi respons gangguan."""
    rt = build_realtime_disruption(entry, hand_names, gy_names, skill_uses)
    if not rt or not rt.get("is_realtime"):
        return {"has_adaptation": False, "status_label": "", "pivots": []}
    resp = rt.get("response") or {}
    pivots = [s.get("penjelasan", "") for s in resp.get("steps", []) if s.get("penjelasan")]
    if not pivots and resp.get("note"):
        pivots = [resp["note"]]
    return {
        "has_adaptation": True,
        "status_label": resp.get("title", "REALTIME PIVOT"),
        "pivots": pivots,
    }


MEMENTO_MONSTERS = (
    "Mementoal Tecuhtlica - Combined Creation",
    "Mementotlan-Horned Dragon",
    "Mementotlan Akihiron",
    "Mementotlan Shleepy",
    "Mementotlan Ghattic",
    "Mementotlan Mace",
    "Mementotlan Goblin",
    "Mementotlan Dark Blade",
    "Mementotlan Tatsunootoshigo",
    "Mementotlan Angwitch",
)


def calculate_hand_combos(hand_names, gy_names=None, base_combos=None, skill_uses=0):
    """Hitung line combo dinamis langsung dari kartu di tangan (di luar daftar statis).

    Mengembalikan list dict {combo, skor, ringkasan} untuk kombinasi kartu
    yang tidak ada di `butuh` combos_memento.json tapi BISA JALAN penuh
    (mis. Bone Party + monster Memento apa saja, Fusion + 2 Memento, atau
    Mace + Tatsunootoshigo).
    """
    hand = set(hand_names or [])
    gy = set(gy_names or [])
    if not hand:
        return []

    by_id = {c["id"]: c for c in (base_combos or [])}
    ang_base = by_id.get("angwitch-1-kartu-going-first")
    memento_in_hand = [m for m in MEMENTO_MONSTERS if m in hand]
    has_1card_starter = any(
        c in hand for c in (
            "Mementotlan Angwitch",
            "Mementotlan Dark Blade",
            "Mementotlan Goblin",
            "Mementotlan Tatsunootoshigo",
        )
    )

    results = []

    # Jalur 1: Bone Party + monster Memento apa saja di tangan -> SS Angwitch dari Deck!
    if "Mementotlan Bone Party" in hand and memento_in_hand and not has_1card_starter:
        sac = next((m for m in memento_in_hand if m != "Mementotlan Angwitch"), memento_in_hand[0])
        tail_steps = copy.deepcopy(ang_base["steps"][1:]) if ang_base else []
        steps = [
            {
                "judul": "Aktifkan Bone Party: hancurkan %s di tangan, SS Angwitch dari Deck" % _short(sac),
                "penjelasan": (
                    "Bone Party menghancurkan %s dari tangan untuk Special Summon Mementotlan Angwitch langsung dari Deck (belum pakai Normal Summon!). Syarat 'monster hancur turn ini' untuk Fusion juga langsung aktif."
                    % sac
                ),
                "kartu": [
                    {"nama": "Mementotlan Bone Party", "aksi": "aktifkan"},
                    {"nama": sac, "aksi": "hancurkan"},
                    {"nama": "Mementotlan Angwitch", "aksi": "summon"},
                ],
            },
            {
                "judul": "Angwitch efek 1 (on SS): search Tatsunootoshigo",
                "penjelasan": "Angwitch yang di-SS oleh Bone Party langsung mencari Tatsunootoshigo dari Deck.",
                "kartu": [
                    {"nama": "Mementotlan Angwitch", "aksi": "aktifkan"},
                    {"nama": "Mementotlan Tatsunootoshigo", "aksi": "cari"},
                ],
            },
        ] + tail_steps

        dyn = {
            "id": "calc-bone-party-memento",
            "nama": "Dihitung dari Tangan: Bone Party + %s -> Full Board" % _short(sac),
            "tag": "Dihitung Real-Time",
            "difficulty": "Menengah",
            "starter": ["Mementotlan Bone Party", sac],
            "butuh": ["Mementotlan Bone Party", sac],
            "skor_endboard": 7,
            "end_board": (ang_base or {}).get(
                "end_board",
                "Creation King + S:P Little Knight + Combined Creation + Mementomictlan + set",
            ),
            "notes": "Line dihitung otomatis dari tangan tanpa membutuhkan starter 1-kartu.",
            "steps": steps,
        }
        dyn = build_realtime_combo(dyn, hand, gy, skill_uses)
        results.append({
            "combo": dyn,
            "skor": 7,
            "ringkasan": "King + S:P + CC + Mementomictlan + set",
        })

    # Jalur 2: Mementotlan Fusion + 2 monster Memento di tangan -> Twin Dragon -> Angwitch + Tatsu!
    if "Mementotlan Fusion" in hand and len(memento_in_hand) >= 2 and not has_1card_starter:
        m1, m2 = memento_in_hand[0], memento_in_hand[1]
        steps = [
            {
                "judul": "Aktifkan Mementotlan Fusion: Fusion Twin Dragon (%s + %s)" % (_short(m1), _short(m2)),
                "penjelasan": (
                    "Gunakan Mementotlan Fusion memakai %s dan %s dari tangan untuk memanggil Mementotlan Twin Dragon."
                    % (m1, m2)
                ),
                "kartu": [
                    {"nama": "Mementotlan Fusion", "aksi": "aktifkan"},
                    {"nama": "Mementotlan Twin Dragon", "aksi": "summon"},
                ],
            },
            {
                "judul": "Twin Dragon: hancurkan diri, add Angwitch + Tatsunootoshigo; float revive %s" % _short(m1),
                "penjelasan": "Twin Dragon menghancurkan dirinya untuk search Angwitch + Tatsunootoshigo, lalu efek float membangkitkan %s dari GY." % m1,
                "kartu": [
                    {"nama": "Mementotlan Twin Dragon", "aksi": "hancurkan"},
                    {"nama": "Mementotlan Angwitch", "aksi": "cari"},
                    {"nama": "Mementotlan Tatsunootoshigo", "aksi": "cari"},
                ],
            },
            {
                "judul": "Normal Summon Angwitch -> search Mace / Dark Blade",
                "penjelasan": "Normal Summon Angwitch untuk menambah ekstender Memento dari Deck ke tangan.",
                "kartu": [
                    {"nama": "Mementotlan Angwitch", "aksi": "summon"},
                    {"nama": "Mementotlan Mace", "aksi": "cari"},
                ],
            },
            {
                "judul": "SS Tatsunootoshigo -> kirim Goblin + Ghattic (+ Shleepy) -> Fusion Creation King",
                "penjelasan": "SS Tatsunootoshigo, hancurkan diri untuk kirim material ke GY, lalu lanjutkan ke Creation King (banish Fusion GY cari Bone Party) -> S:P + Combined Creation!",
                "kartu": [
                    {"nama": "Mementotlan Tatsunootoshigo", "aksi": "summon"},
                    {"nama": "Mementomictlan Tecuhtlica - Creation King", "aksi": "summon"},
                    {"nama": "Mementoal Tecuhtlica - Combined Creation", "aksi": "summon"},
                ],
            },
        ]
        dyn = {
            "id": "calc-fusion-2memento",
            "nama": "Dihitung dari Tangan: Fusion + %s + %s" % (_short(m1), _short(m2)),
            "tag": "Dihitung Real-Time",
            "difficulty": "Menengah",
            "starter": ["Mementotlan Fusion", m1, m2],
            "butuh": ["Mementotlan Fusion", m1, m2],
            "skor_endboard": 6,
            "end_board": "Creation King + S:P Little Knight + Combined Creation + Mementomictlan",
            "notes": "Line Fusion 2-material dihitung otomatis dari tangan saat tidak ada starter 1-kartu.",
            "steps": steps,
        }
        dyn = build_realtime_combo(dyn, hand, gy, skill_uses)
        results.append({
            "combo": dyn,
            "skor": 6,
            "ringkasan": "King + S:P + CC + Mementomictlan",
        })

    # Jalur 3: Mace + Tatsunootoshigo di tangan (tanpa Angwitch/Goblin/Bone Party).
    if ("Mementotlan Mace" in hand and "Mementotlan Tatsunootoshigo" in hand
            and "Mementotlan Angwitch" not in hand and "Mementotlan Goblin" not in hand):
        steps = [
            {
                "judul": "Normal Summon Mace: hancurkan diri, search Mementotlan Fusion",
                "penjelasan": "Mace menghancurkan dirinya di field untuk mencari Mementotlan Fusion (dan syarat hancur turn ini terpenuhi).",
                "kartu": [
                    {"nama": "Mementotlan Mace", "aksi": "hancurkan"},
                    {"nama": "Mementotlan Fusion", "aksi": "cari"},
                ],
            },
            {
                "judul": "SS Tatsunootoshigo: hancurkan diri, kirim Goblin + Ghattic ke GY",
                "penjelasan": "Kirim Goblin (1) + Ghattic (2) = Lv 3 <= 5. Ghattic langsung revive dari GY!",
                "kartu": [
                    {"nama": "Mementotlan Tatsunootoshigo", "aksi": "summon"},
                    {"nama": "Mementotlan Goblin", "aksi": "kirim"},
                    {"nama": "Mementotlan Ghattic", "aksi": "kirim"},
                ],
            },
            {
                "judul": "Ghattic revive, ambil Mace dari GY -> aktifkan Fusion -> Creation King",
                "penjelasan": "Fusion pakai Tatsu + Goblin + Mace dari GY menjadi Creation King; kirim King ke-2 + Akihiron + Shleepy ke GY.",
                "kartu": [
                    {"nama": "Mementotlan Ghattic", "aksi": "revive"},
                    {"nama": "Mementotlan Fusion", "aksi": "aktifkan"},
                    {"nama": "Mementomictlan Tecuhtlica - Creation King", "aksi": "summon"},
                ],
            },
            {
                "judul": "Banish King ke-2 -> Mementomictlan; banish Fusion GY -> Bone Party -> S:P + Combined Creation",
                "penjelasan": "Aktifkan Mementomictlan, banish Fusion GY untuk add Bone Party, lanjutkan ke S:P Little Knight + Combined Creation.",
                "kartu": [
                    {"nama": "Mementomictlan", "aksi": "aktifkan"},
                    {"nama": "S:P Little Knight", "aksi": "summon"},
                    {"nama": "Mementoal Tecuhtlica - Combined Creation", "aksi": "summon"},
                ],
            },
        ]
        dyn = {
            "id": "calc-mace-tatsu",
            "nama": "Dihitung dari Tangan: Mace + Tatsunootoshigo -> Creation King + CC",
            "tag": "Dihitung Real-Time",
            "difficulty": "Menengah",
            "starter": ["Mementotlan Mace", "Mementotlan Tatsunootoshigo"],
            "butuh": ["Mementotlan Mace", "Mementotlan Tatsunootoshigo"],
            "skor_endboard": 6,
            "end_board": "Creation King + S:P Little Knight + Combined Creation + Mementomictlan",
            "notes": "Line Mace + Tatsu dihitung otomatis dari tangan.",
            "steps": steps,
        }
        dyn = build_realtime_combo(dyn, hand, gy, skill_uses)
        results.append({
            "combo": dyn,
            "skor": 6,
            "ringkasan": "King + S:P + CC + Mementomictlan",
        })

    return results
