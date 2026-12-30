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
        cls.graphics = generate.load_graphics(
            BASE / "sources" / "makemeahanzi-graphics.txt"
        )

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
        self.assertEqual(generate.format_ids_tree(tree), "⿲(一,二,三)")

    def test_code_explanation_describes_discarded_middle_roots(self):
        rule, explanation = generate.describe_code(
            "整",
            ["十", "口", "人", "攵", "正"],
            ["E", "T", "Z", "O", "E"],
            list("DFDDFGHGDGJDFDFD"),
            "D",
            "上下",
        )
        self.assertEqual(rule, "4根及以上：首三根+末根")
        self.assertEqual(
            explanation,
            "十(E) + 口(T) + 人(Z) + 正(E)；舍去中间根：攵",
        )

    def test_key_name_root_explanation_calls_out_the_exception(self):
        rule, explanation = generate.describe_code(
            "心", ["心"], ["I"], list("FDHH"), "H", "左右"
        )
        self.assertEqual(rule, "键名字根：根键重复四次")
        self.assertEqual(explanation, "I×4（键名字根心）")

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
        self.assertFalse(set(generate.ROOT_KEY.values()) & set(generate.STROKE_KEYS))
        self.assertEqual(set(zone_keys) | set(generate.STROKE_KEYS), set("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))

    def test_keyboard_layout_uses_real_line_breaks(self):
        roots_by_key = {key: list(roots) for key, roots in generate.ROOTS.items()}
        text = generate.render_keyboard_layout(roots_by_key)
        self.assertIn("Q[1]  W[1]  E[1]  R[1]", text)
        self.assertIn("1区\tQ:", text)
        self.assertIn("三根字时的末笔×字型识别码", text)
        self.assertNotIn("\\n", text)
        self.assertTrue(text.endswith("\n"))

    def test_stroke_shapes_match_representative_source_glyphs(self):
        expected = {
            "王": ["D", "D", "F", "D"],
            "十": ["D", "F"],
            "土": ["D", "F", "D"],
            "口": ["F", "J", "D"],
            "人": ["G", "H"],
            "大": ["D", "G", "H"],
        }
        for char, strokes in expected.items():
            with self.subTest(char=char):
                self.assertEqual(
                    generate.stroke_codes(char, self.graphics),
                    (strokes, strokes[-1]),
                )
        self.assertEqual(
            generate.encode_character("王", ["王"], self.ids, self.graphics),
            "EDDD",
        )

    def test_four_code_rules_for_root_counts_one_through_four(self):
        examples = {
            "一": "QQQQ",
            "二": "WWWW",
            "三": "RRRR",
            "王": "EDDD",
            "明": "CIDD",
            "于": "QWQA",
            "佛": "ZAWB",
            "整": "ETZE",
        }
        for char, expected in examples.items():
            with self.subTest(char=char):
                roots = generate.extract_roots(char, self.ids)
                self.assertEqual(
                    generate.encode_character(char, roots, self.ids, self.graphics),
                    expected,
                )

    def test_two_root_shape_uses_last_stroke_and_shape_codes(self):
        self.assertEqual(generate.structure_class("明", self.ids), "左右")
        self.assertEqual(generate.structure_class("旮", self.ids), "上下")
        roots = generate.extract_roots("明", self.ids)
        self.assertEqual(
            generate.encode_character("明", roots, self.ids, self.graphics),
            "CIDD",
        )

    def test_every_trial_character_has_a_four_letter_code(self):
        characters = (
            BASE / "sources" / "general-standard-characters.txt"
        ).read_text(encoding="utf-8").splitlines()[:3500]
        for char in characters:
            roots = generate.extract_roots(char, self.ids)
            code = generate.encode_character(char, roots, self.ids, self.graphics)
            self.assertRegex(code, r"^[A-Z]{4}$", msg=char)

    def test_missing_stroke_data_is_an_error_not_a_fallback_code(self):
        with self.assertRaisesRegex(ValueError, "No stroke data"):
            generate.stroke_codes("?", {})


if __name__ == "__main__":
    unittest.main()
