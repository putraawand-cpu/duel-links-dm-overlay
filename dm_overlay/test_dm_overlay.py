#!/usr/bin/env python3
"""Unit tests for Dark Magician Duel Links Overlay."""

import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from adaptive_combo import evaluate_dm_combos, suggest_skill_picks
from simulator_dm import simulate_combo_states
from main import (
    OverlayWindow,
    PICK_CARD_NAMES,
    TEMPLATES_DIR,
    card_slug_filename,
    load_combos,
    load_decklist,
    load_disruptions,
)


class TestDMOverlay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)
        cls.combos = load_combos()

    def test_combo_counts_and_skills(self):
        self.assertEqual(len(self.combos), 15)
        tachi = [c for c in self.combos if c["skill"] == "!tachi (Cloudy City #81)"]
        motdc = [c for c in self.combos if c["skill"] == "Master of the Dark & Chaos"]
        eoud = [c for c in self.combos if c["skill"] == "The Eye of the United Dragon"]
        self.assertEqual(len(tachi), 5)
        self.assertEqual(len(motdc), 5)
        self.assertEqual(len(eoud), 5)

    def test_all_card_images_exist(self):
        missing = []
        for cname in PICK_CARD_NAMES:
            p = os.path.join(TEMPLATES_DIR, card_slug_filename(cname))
            if not os.path.exists(p) or os.path.getsize(p) < 500:
                missing.append(cname)
        for c in self.combos:
            for st in c["steps"]:
                for k in st.get("kartu", []):
                    cname = k["nama"]
                    p = os.path.join(TEMPLATES_DIR, card_slug_filename(cname))
                    if not os.path.exists(p) or os.path.getsize(p) < 500:
                        missing.append(cname)
        for cid, step_map in load_disruptions().items():
            for sidx, entries in step_map.items():
                for entry in entries:
                    self.assertTrue(entry.get("steps"), f"Disruption {cid}:{sidx} missing steps")
                    for st in entry["steps"]:
                        for k in st.get("kartu", []):
                            cname = k["nama"]
                            p = os.path.join(TEMPLATES_DIR, card_slug_filename(cname))
                            if not os.path.exists(p) or os.path.getsize(p) < 500:
                                missing.append(cname)
        self.assertEqual(missing, [], f"Missing card images: {missing}")

    def test_evaluate_hand_combos(self):
        res1 = evaluate_dm_combos(
            self.combos,
            ["Dark Magician Girl", "Magician's Rod"],
            "Master of the Dark & Chaos",
        )
        ids_bisa = [e["combo"]["id"] for e in res1["bisa"]]
        self.assertIn("motdc-f2p-photon-lord", ids_bisa)

        # WANTED counts as Diabellstar
        res2 = evaluate_dm_combos(
            self.combos,
            ["Timaeus the United Dragon", "Dark Magic Curtain", "WANTED: Seeker of Sinful Spoils"],
            "The Eye of the United Dragon",
        )
        ids_bisa2 = [e["combo"]["id"] for e in res2["bisa"]]
        self.assertIn("eoud-sinful-evolzar", ids_bisa2)

        # !tachi Sphere Mode + Rod -> triggers Lava Golem / Curtain OTK
        res3 = evaluate_dm_combos(
            self.combos,
            ["The Winged Dragon of Ra - Sphere Mode", "Magician's Rod"],
            "!tachi (Cloudy City #81)",
        )
        ids_bisa3 = [e["combo"]["id"] for e in res3["bisa"]]
        self.assertIn("tachi-g2-lava-sphere-otk", ids_bisa3)
        self.assertIn("tachi-g1-rod-curtain", ids_bisa3)

    def test_suggest_skill_picks_adapts_to_hand(self):
        rec_empty = suggest_skill_picks("!tachi (Cloudy City #81)", [])
        self.assertEqual(rec_empty["picks"], ["Dark Magic Curtain", "Magician's Rod"])

        rec_with_curtain_rod = suggest_skill_picks(
            "!tachi (Cloudy City #81)",
            ["Dark Magic Curtain", "Magician's Rod", "Dark Magician"],
        )
        self.assertEqual(rec_with_curtain_rod["picks"], ["Soul Servant", "The Gaze of Timaeus"])
        self.assertIn("Dark Magician", rec_with_curtain_rod["cost"])

        # 1-of di GY/Field tidak disarankan lagi oleh Skill
        rec_gy = suggest_skill_picks(
            "!tachi (Cloudy City #81)",
            ["Dark Magic Curtain"],
            gy_names=["Magician's Rod", "Soul Servant"],
        )
        self.assertEqual(rec_gy["picks"], ["The Gaze of Timaeus", "Dark Magical Circle"])

    def test_simulator_tracks_field_gy_banish_activated(self):
        combo = next(c for c in self.combos if c["id"] == "tachi-g1-rod-curtain")
        states = simulate_combo_states(combo)
        self.assertEqual(len(states), len(combo["steps"]))
        # Setelah langkah 4 (Dragoon): Dragoon di field, DM & Curtain di GY, Skill Efek 3 aktif
        s3 = states[3]
        self.assertIn("Red-Eyes Dark Dragoon", s3["field"])
        self.assertIn("Dark Magician", s3["gy"])
        self.assertIn("Dark Magic Curtain", s3["gy"])
        self.assertIn("Skill Efek 3", s3["activated"])
        # Setelah langkah 6 (Banish DMG -> DMOD): DMG di banished
        s5 = states[5]
        self.assertIn("Dark Magician Girl", s5["banished"])
        self.assertIn("Dark Magician of Destruction", s5["field"])

    def test_turn_filter_and_curtain_starter(self):
        res_g1 = evaluate_dm_combos(
            self.combos, ["Dark Magic Curtain", "Lava Golem"], "!tachi (Cloudy City #81)", "Going 1st"
        )
        self.assertTrue(all(e["combo"]["turn"] == "first" for e in res_g1["bisa"]))
        self.assertIn("tachi-g1-rod-curtain", [e["combo"]["id"] for e in res_g1["bisa"]])

        res_g2 = evaluate_dm_combos(
            self.combos, ["Dark Magic Curtain", "Lava Golem"], "!tachi (Cloudy City #81)", "Going 2nd"
        )
        self.assertTrue(all(e["combo"]["turn"] == "second" for e in res_g2["bisa"]))
        self.assertIn("tachi-g2-lava-sphere-otk", [e["combo"]["id"] for e in res_g2["bisa"]])

    def test_window_renders_all_combos(self):
        win = OverlayWindow(self.combos, load_decklist(), load_disruptions())
        for c in self.combos:
            win.select_combo(c["id"], 0)
            for idx in range(len(c["steps"])):
                win.step_idx = idx
                win._render_step()
        win.select_combo("tachi-g1-rod-curtain", 0)
        self.assertFalse(win.disrupt_frame.isHidden())
        win.close()


if __name__ == "__main__":
    unittest.main()
