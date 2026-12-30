import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import generate


BASE = Path(__file__).resolve().parents[1]


class IdsExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ids = generate.read_primary_ids(BASE / "sources" / "ids_lv1.txt")

    def test_expands_unmapped_composite_and_keeps_mapped_roots(self):
        self.assertEqual(
            generate.extract_roots("佛", self.ids),
            ["亻", "丿", "丨", "弓"],
        )
        self.assertEqual(
            generate.extract_roots("旯", self.ids),
            ["日", "九"],
        )

    def test_all_3500_trial_characters_resolve_to_a_key(self):
        characters = (
            BASE / "sources" / "general-standard-characters.txt"
        ).read_text(encoding="utf-8").splitlines()[:3500]
        unresolved = {
            root
            for char in characters
            for root in generate.extract_roots(char, self.ids)
            if root not in generate.ROOT_KEY
        }
        self.assertEqual(unresolved, set())

    def test_ids_ternary_operator_has_three_children(self):
        tree = generate.parse_ids("⿲一二三")
        self.assertEqual(tree, ("⿲", ("一", "二", "三")))

    def test_root_mapping_has_no_ambiguous_duplicates(self):
        all_roots = [root for roots in generate.ROOTS.values() for root in roots]
        self.assertEqual(len(all_roots), len(set(all_roots)))
        self.assertFalse(set(all_roots) & set(generate.COMPONENT_ALIASES))

    def test_keyboard_assigns_every_letter_once_to_zone_or_stroke_role(self):
        zone_keys = [key for keys in generate.ZONE_KEYS.values() for key in keys]
        self.assertEqual(len(zone_keys), 21)
        self.assertEqual(len(zone_keys), len(set(zone_keys)))
        self.assertEqual(set(zone_keys), set(generate.ROOTS))
        self.assertEqual(set(generate.STROKE_KEYS), {"D", "F", "G", "H", "J"})
        self.assertEqual(set(zone_keys) | set(generate.STROKE_KEYS), set("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))


if __name__ == "__main__":
    unittest.main()
