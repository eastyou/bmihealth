# -*- coding: utf-8 -*-
"""bmihealth 单元测试：只用标准库 unittest，全部临时产物写入 tempfile。"""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from html import escape
from html.parser import HTMLParser
from typing import List, Tuple

import bmihealth
from bmihealth import (
    ACTIVITY_FACTORS,
    ACTIVITY_LABELS,
    BMI_CATEGORIES,
    CATEGORY_RANGES,
    bmi,
    bmi_category,
    bmr,
    daily_water,
    format_number,
    make_questions,
    normalize_sex,
    render_demo,
    render_sheet,
    tdee,
    validate_activity,
    validate_age,
    validate_count,
    validate_factor,
    validate_height,
    validate_seed,
    validate_weight,
)
from bmihealth.cli import main
from bmihealth.sheet import Question


class _TagCollector(HTMLParser):
    """记录解析到的标签，用于验证 HTML 结构完整。"""

    def __init__(self) -> None:
        HTMLParser.__init__(self, convert_charrefs=True)
        self.tags: List[str] = []
        self.text_parts: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, str]]) -> None:
        self.tags.append(tag)

    def handle_data(self, data: str) -> None:
        self.text_parts.append(data)


def parse_tags(text: str) -> _TagCollector:
    parser = _TagCollector()
    parser.feed(text)
    parser.close()
    return parser


def run_main(argv: List[str]) -> Tuple[int, str, str]:
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestBmiFunction(unittest.TestCase):
    def test_common_value(self) -> None:
        self.assertAlmostEqual(bmi(65.0, 170.0), 22.4913, places=3)

    def test_minimum_inputs(self) -> None:
        self.assertAlmostEqual(bmi(2.0, 50.0), 8.0, places=6)

    def test_maximum_inputs(self) -> None:
        self.assertAlmostEqual(bmi(500.0, 250.0), 80.0, places=6)

    def test_accepts_numeric_strings(self) -> None:
        self.assertAlmostEqual(bmi("65", "170"), 22.4913, places=3)

    def test_rejects_weight_below_min(self) -> None:
        with self.assertRaises(ValueError):
            bmi(1.9, 170.0)

    def test_rejects_weight_above_max(self) -> None:
        with self.assertRaises(ValueError):
            bmi(500.1, 170.0)

    def test_rejects_height_below_min(self) -> None:
        with self.assertRaises(ValueError):
            bmi(65.0, 49.9)

    def test_rejects_height_above_max(self) -> None:
        with self.assertRaises(ValueError):
            bmi(65.0, 250.1)

    def test_rejects_boolean_weight(self) -> None:
        with self.assertRaises(ValueError):
            bmi(True, 170.0)

    def test_rejects_nan(self) -> None:
        with self.assertRaises(ValueError):
            bmi(float("nan"), 170.0)

    def test_rejects_infinity(self) -> None:
        with self.assertRaises(ValueError):
            bmi(float("inf"), 170.0)

    def test_rejects_text(self) -> None:
        with self.assertRaises(ValueError):
            bmi("六十五", 170.0)

    def test_rejects_empty_string(self) -> None:
        with self.assertRaises(ValueError):
            bmi("", 170.0)


class TestBmiCategory(unittest.TestCase):
    def test_thin(self) -> None:
        self.assertEqual(bmi_category(18.4), "偏瘦")

    def test_boundary_18_5_is_normal(self) -> None:
        self.assertEqual(bmi_category(18.5), "正常")

    def test_normal_upper_bound(self) -> None:
        self.assertEqual(bmi_category(23.99), "正常")

    def test_boundary_24_is_overweight(self) -> None:
        self.assertEqual(bmi_category(24.0), "超重")

    def test_overweight_upper_bound(self) -> None:
        self.assertEqual(bmi_category(27.99), "超重")

    def test_boundary_28_is_obese(self) -> None:
        self.assertEqual(bmi_category(28.0), "肥胖")

    def test_large_value_is_obese(self) -> None:
        self.assertEqual(bmi_category(40.0), "肥胖")

    def test_rejects_nan(self) -> None:
        with self.assertRaises(ValueError):
            bmi_category(float("nan"))

    def test_rejects_boolean(self) -> None:
        with self.assertRaises(ValueError):
            bmi_category(True)

    def test_rejects_text(self) -> None:
        with self.assertRaises(ValueError):
            bmi_category("正常")


class TestBmrFunction(unittest.TestCase):
    def test_male_standard(self) -> None:
        self.assertAlmostEqual(bmr(65.0, 170.0, 30, "m"), 1567.5, places=6)

    def test_female_standard(self) -> None:
        self.assertAlmostEqual(bmr(65.0, 170.0, 30, "f"), 1401.5, places=6)

    def test_male_alias(self) -> None:
        self.assertAlmostEqual(bmr(65.0, 170.0, 30, "male"), 1567.5, places=6)

    def test_female_alias(self) -> None:
        self.assertAlmostEqual(bmr(65.0, 170.0, 30, "female"), 1401.5, places=6)

    def test_sex_case_insensitive(self) -> None:
        self.assertAlmostEqual(bmr(65.0, 170.0, 30, "M"), 1567.5, places=6)

    def test_minimum_inputs_are_positive(self) -> None:
        value = bmr(2.0, 50.0, 1, "m")
        self.assertGreater(value, 0.0)
        self.assertTrue(value < 1000.0)

    def test_rejects_negative_result(self) -> None:
        with self.assertRaises(ValueError):
            bmr(2.0, 50.0, 120, "f")

    def test_rejects_age_zero(self) -> None:
        with self.assertRaises(ValueError):
            bmr(65.0, 170.0, 0, "m")

    def test_rejects_age_above_max(self) -> None:
        with self.assertRaises(ValueError):
            bmr(65.0, 170.0, 121, "m")

    def test_rejects_fractional_age(self) -> None:
        with self.assertRaises(ValueError):
            bmr(65.0, 170.0, 30.5, "m")

    def test_rejects_boolean_age(self) -> None:
        with self.assertRaises(ValueError):
            bmr(65.0, 170.0, True, "m")

    def test_rejects_unknown_sex(self) -> None:
        with self.assertRaises(ValueError):
            bmr(65.0, 170.0, 30, "x")

    def test_rejects_weight_out_of_range(self) -> None:
        with self.assertRaises(ValueError):
            bmr(600.0, 170.0, 30, "m")

    def test_rejects_height_out_of_range(self) -> None:
        with self.assertRaises(ValueError):
            bmr(65.0, 40.0, 30, "m")


class TestTdeeFunction(unittest.TestCase):
    def test_sedentary(self) -> None:
        self.assertAlmostEqual(tdee(1500.0, "sedentary"), 1800.0, places=6)

    def test_light(self) -> None:
        self.assertAlmostEqual(tdee(1600.0, "light"), 2200.0, places=6)

    def test_moderate(self) -> None:
        self.assertAlmostEqual(tdee(1567.5, "moderate"), 2429.625, places=6)

    def test_active(self) -> None:
        self.assertAlmostEqual(tdee(1500.0, "active"), 2587.5, places=6)

    def test_very_active(self) -> None:
        self.assertAlmostEqual(tdee(1500.0, "very_active"), 2850.0, places=6)

    def test_activity_case_insensitive(self) -> None:
        self.assertAlmostEqual(tdee(1500.0, "MODERATE"), 2325.0, places=6)

    def test_unknown_activity(self) -> None:
        with self.assertRaises(ValueError):
            tdee(1500.0, "extreme")

    def test_non_positive_bmr(self) -> None:
        with self.assertRaises(ValueError):
            tdee(0.0, "light")

    def test_nan_bmr(self) -> None:
        with self.assertRaises(ValueError):
            tdee(float("nan"), "light")

    def test_activity_factor_table(self) -> None:
        self.assertEqual(
            ACTIVITY_FACTORS,
            {
                "sedentary": 1.2,
                "light": 1.375,
                "moderate": 1.55,
                "active": 1.725,
                "very_active": 1.9,
            },
        )

    def test_activity_labels_complete(self) -> None:
        self.assertEqual(set(ACTIVITY_LABELS), set(ACTIVITY_FACTORS))


class TestDailyWater(unittest.TestCase):
    def test_default_factor(self) -> None:
        self.assertAlmostEqual(daily_water(65.0), 2275.0, places=6)

    def test_custom_factor(self) -> None:
        self.assertAlmostEqual(daily_water(60.0, 40.0), 2400.0, places=6)

    def test_minimum_factor(self) -> None:
        self.assertAlmostEqual(daily_water(50.0, 20.0), 1000.0, places=6)

    def test_maximum_factor(self) -> None:
        self.assertAlmostEqual(daily_water(50.0, 60.0), 3000.0, places=6)

    def test_factor_below_minimum(self) -> None:
        with self.assertRaises(ValueError):
            daily_water(65.0, 19.9)

    def test_factor_above_maximum(self) -> None:
        with self.assertRaises(ValueError):
            daily_water(65.0, 60.1)

    def test_invalid_weight(self) -> None:
        with self.assertRaises(ValueError):
            daily_water(0.0)

    def test_nan_factor(self) -> None:
        with self.assertRaises(ValueError):
            daily_water(65.0, float("nan"))


class TestValidationHelpers(unittest.TestCase):
    def test_weight_bounds_accepted(self) -> None:
        self.assertEqual(validate_weight(2), 2.0)
        self.assertEqual(validate_weight(500), 500.0)

    def test_height_bounds_accepted(self) -> None:
        self.assertEqual(validate_height(50), 50.0)
        self.assertEqual(validate_height(250), 250.0)

    def test_age_bounds_accepted(self) -> None:
        self.assertEqual(validate_age(1), 1)
        self.assertEqual(validate_age("120"), 120)

    def test_age_rejects_text(self) -> None:
        with self.assertRaises(ValueError):
            validate_age("三十")

    def test_validate_count_bounds(self) -> None:
        self.assertEqual(validate_count(1), 1)
        self.assertEqual(validate_count("50"), 50)

    def test_validate_count_zero(self) -> None:
        with self.assertRaises(ValueError):
            validate_count(0)

    def test_validate_count_too_large(self) -> None:
        with self.assertRaises(ValueError):
            validate_count(51)

    def test_validate_count_fractional(self) -> None:
        with self.assertRaises(ValueError):
            validate_count(2.5)

    def test_validate_count_boolean(self) -> None:
        with self.assertRaises(ValueError):
            validate_count(True)

    def test_validate_seed_bounds(self) -> None:
        self.assertEqual(validate_seed(0), 0)
        self.assertEqual(validate_seed(2 ** 31 - 1), 2 ** 31 - 1)

    def test_validate_seed_negative(self) -> None:
        with self.assertRaises(ValueError):
            validate_seed(-1)

    def test_validate_seed_too_large(self) -> None:
        with self.assertRaises(ValueError):
            validate_seed(2 ** 31)

    def test_validate_seed_fractional(self) -> None:
        with self.assertRaises(ValueError):
            validate_seed(1.5)

    def test_normalize_sex_aliases(self) -> None:
        for text in ("m", "M", "male", "Male", "男"):
            self.assertEqual(normalize_sex(text), "m")
        for text in ("f", "F", "female", "Female", "女"):
            self.assertEqual(normalize_sex(text), "f")

    def test_normalize_sex_empty(self) -> None:
        with self.assertRaises(ValueError):
            normalize_sex("  ")

    def test_normalize_sex_non_text(self) -> None:
        with self.assertRaises(ValueError):
            normalize_sex(1)

    def test_validate_activity_unknown(self) -> None:
        with self.assertRaises(ValueError):
            validate_activity("super")

    def test_validate_activity_empty(self) -> None:
        with self.assertRaises(ValueError):
            validate_activity("")

    def test_validate_factor_bounds(self) -> None:
        self.assertEqual(validate_factor(20), 20.0)
        self.assertEqual(validate_factor(60), 60.0)

    def test_validate_factor_infinite(self) -> None:
        with self.assertRaises(ValueError):
            validate_factor(float("inf"))


class TestFormatNumber(unittest.TestCase):
    def test_trims_trailing_zeros(self) -> None:
        self.assertEqual(format_number(65.0, 2), "65")
        self.assertEqual(format_number(22.5, 1), "22.5")

    def test_negative_zero(self) -> None:
        self.assertEqual(format_number(-0.0, 2), "0")

    def test_rounds(self) -> None:
        self.assertEqual(format_number(1.2345, 3), "1.234")
        self.assertEqual(format_number(0.0, 1), "0")

    def test_rejects_negative_digits(self) -> None:
        with self.assertRaises(ValueError):
            format_number(1.0, -1)

    def test_rejects_infinite(self) -> None:
        with self.assertRaises(ValueError):
            format_number(float("inf"))


class TestMakeQuestions(unittest.TestCase):
    def test_count_matches(self) -> None:
        self.assertEqual(len(make_questions(7, 3)), 7)

    def test_kinds_cover_four_types(self) -> None:
        kinds = [item.kind for item in make_questions(8, 1)]
        self.assertEqual(
            sorted(set(kinds)), ["bmi", "bmr", "tdee", "water"]
        )
        self.assertEqual(len(kinds), 8)

    def test_seed_reproducible(self) -> None:
        first = make_questions(12, 42)
        second = make_questions(12, 42)
        self.assertEqual(first, second)

    def test_different_seed_differs(self) -> None:
        first = [item.prompt for item in make_questions(4, 1)]
        second = [item.prompt for item in make_questions(4, 2)]
        self.assertNotEqual(first, second)

    def test_max_count(self) -> None:
        questions = make_questions(50, 9)
        self.assertEqual(len(questions), 50)

    def test_rejects_zero_count(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(0, 1)

    def test_rejects_large_count(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(51, 1)

    def test_rejects_bad_seed(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(4, -1)

    def test_fields_non_empty(self) -> None:
        for item in make_questions(8, 5):
            self.assertTrue(item.prompt)
            self.assertTrue(item.answer)
            self.assertTrue(item.detail)

    def test_bmi_answers_include_category(self) -> None:
        for item in make_questions(4, 6):
            if item.kind == "bmi":
                self.assertIn("分级", item.answer)

    def test_water_answers_include_litre(self) -> None:
        for item in make_questions(4, 6):
            if item.kind == "water":
                self.assertIn("L", item.answer)
                self.assertIn("mL", item.answer)

    def test_tdee_answers_include_activity_label(self) -> None:
        for item in make_questions(4, 8):
            if item.kind == "tdee":
                self.assertIn("TDEE", item.answer)


class TestRenderSheet(unittest.TestCase):
    def setUp(self) -> None:
        self.questions = make_questions(4, 1)

    def test_document_structure(self) -> None:
        html_text = render_sheet(self.questions, False)
        self.assertIn("<!DOCTYPE html>", html_text)
        self.assertIn("<html", html_text)
        self.assertIn("</html>", html_text)

    def test_a4_style(self) -> None:
        html_text = render_sheet(self.questions, False)
        self.assertIn("@page", html_text)
        self.assertIn("size: A4", html_text)

    def test_answers_section_toggle(self) -> None:
        without = render_sheet(self.questions, False)
        with_answers = render_sheet(self.questions, True)
        self.assertNotIn("参考答案", without)
        self.assertIn("参考答案", with_answers)
        self.assertGreater(len(with_answers), len(without))

    def test_contains_all_prompts(self) -> None:
        html_text = render_sheet(self.questions, True)
        for item in self.questions:
            self.assertIn(item.answer, html_text)

    def test_parseable_by_html_parser(self) -> None:
        parser = parse_tags(render_sheet(self.questions, True))
        self.assertIn("html", parser.tags)
        self.assertIn("body", parser.tags)
        self.assertIn("li", parser.tags)

    def test_escapes_user_text(self) -> None:
        item = Question("bmi", "<script>alert(1)</script>", "a&b", '"q"')
        html_text = render_sheet([item], True)
        self.assertNotIn("<script>", html_text)
        self.assertIn("&lt;script&gt;", html_text)
        self.assertIn("a&amp;b", html_text)

    def test_empty_questions_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_sheet([], False)

    def test_non_question_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_sheet(["not a question"], False)  # type: ignore[list-item]

    def test_mentions_adult_only(self) -> None:
        self.assertIn("仅适用于成人", render_sheet(self.questions, False))


class TestRenderDemo(unittest.TestCase):
    def test_parseable_by_html_parser(self) -> None:
        parser = parse_tags(render_demo())
        self.assertIn("html", parser.tags)
        self.assertIn("table", parser.tags)

    def test_contains_categories_and_ranges(self) -> None:
        html_text = render_demo()
        for category in BMI_CATEGORIES:
            self.assertIn(category, html_text)
            self.assertIn(escape(CATEGORY_RANGES[category], quote=True), html_text)

    def test_contains_activity_table(self) -> None:
        html_text = render_demo()
        for key in ACTIVITY_FACTORS:
            self.assertIn(key, html_text)
            self.assertIn(format_number(ACTIVITY_FACTORS[key], 3), html_text)

    def test_mentions_formulas(self) -> None:
        html_text = render_demo()
        self.assertIn("Mifflin-St Jeor", html_text)
        self.assertIn("TDEE", html_text)

    def test_deterministic(self) -> None:
        self.assertEqual(render_demo(), render_demo())

    def test_mentions_adult_only(self) -> None:
        self.assertIn("仅适用于成人", render_demo())


class TestCliBmi(unittest.TestCase):
    def test_success(self) -> None:
        code, out, err = run_main(["bmi", "--weight", "65", "--height", "170"])
        self.assertEqual(code, 0)
        self.assertIn("BMI：22.5", out)
        self.assertIn("分级：正常", out)
        self.assertEqual(err, "")

    def test_category_boundary_output(self) -> None:
        code, out, _ = run_main(["bmi", "--weight", "72", "--height", "170"])
        self.assertEqual(code, 0)
        self.assertIn("分级：超重", out)

    def test_invalid_weight_returns_2(self) -> None:
        code, out, err = run_main(["bmi", "--weight", "abc", "--height", "170"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("错误：", err)

    def test_out_of_range_returns_2(self) -> None:
        code, _, err = run_main(["bmi", "--weight", "1000", "--height", "170"])
        self.assertEqual(code, 2)
        self.assertIn("体重", err)

    def test_missing_arguments_exit_2(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            run_main(["bmi", "--weight", "65"])
        self.assertEqual(ctx.exception.code, 2)

    def test_help_exits_zero(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            run_main(["--help"])
        self.assertEqual(ctx.exception.code, 0)

    def test_no_subcommand_returns_2(self) -> None:
        code, _, err = run_main([])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_unknown_subcommand_exit_2(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            run_main(["unknown"])
        self.assertEqual(ctx.exception.code, 2)


class TestCliBmrTdee(unittest.TestCase):
    def test_bmr_success(self) -> None:
        code, out, err = run_main(
            ["bmr", "--weight", "65", "--height", "170", "--age", "30", "--sex", "m"]
        )
        self.assertEqual(code, 0)
        self.assertIn("BMR：1568 kcal/天", out)
        self.assertIn("男", out)
        self.assertEqual(err, "")

    def test_bmr_female_alias(self) -> None:
        code, out, _ = run_main(
            ["bmr", "--weight", "65", "--height", "170", "--age", "30", "--sex", "female"]
        )
        self.assertEqual(code, 0)
        self.assertIn("BMR：1402 kcal/天", out)

    def test_bmr_bad_age(self) -> None:
        code, _, err = run_main(
            ["bmr", "--weight", "65", "--height", "170", "--age", "0", "--sex", "m"]
        )
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_bmr_bad_sex(self) -> None:
        code, _, err = run_main(
            ["bmr", "--weight", "65", "--height", "170", "--age", "30", "--sex", "x"]
        )
        self.assertEqual(code, 2)
        self.assertIn("性别", err)

    def test_tdee_success(self) -> None:
        code, out, err = run_main(
            [
                "tdee",
                "--weight",
                "65",
                "--height",
                "170",
                "--age",
                "30",
                "--sex",
                "m",
                "--activity",
                "moderate",
            ]
        )
        self.assertEqual(code, 0)
        self.assertIn("TDEE：2430 kcal/天", out)
        self.assertIn("1.55", out)
        self.assertEqual(err, "")

    def test_tdee_sedentary(self) -> None:
        code, out, _ = run_main(
            [
                "tdee",
                "--weight",
                "65",
                "--height",
                "170",
                "--age",
                "30",
                "--sex",
                "m",
                "--activity",
                "sedentary",
            ]
        )
        self.assertEqual(code, 0)
        self.assertIn("TDEE：1881 kcal/天", out)

    def test_tdee_bad_activity(self) -> None:
        code, _, err = run_main(
            [
                "tdee",
                "--weight",
                "65",
                "--height",
                "170",
                "--age",
                "30",
                "--sex",
                "m",
                "--activity",
                "extreme",
            ]
        )
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)


class TestCliWater(unittest.TestCase):
    def test_default_success(self) -> None:
        code, out, err = run_main(["water", "--weight", "65"])
        self.assertEqual(code, 0)
        self.assertIn("2275 mL", out)
        self.assertIn("2.3 L", out)
        self.assertEqual(err, "")

    def test_custom_factor(self) -> None:
        code, out, _ = run_main(["water", "--weight", "60", "--factor", "40"])
        self.assertEqual(code, 0)
        self.assertIn("2400 mL", out)
        self.assertIn("2.4 L", out)

    def test_bad_factor(self) -> None:
        code, _, err = run_main(["water", "--weight", "65", "--factor", "100"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_bad_weight(self) -> None:
        code, _, err = run_main(["water", "--weight", "0"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)


class TestCliSheet(unittest.TestCase):
    def test_writes_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet.html")
            code, out, err = run_main(
                ["sheet", "--count", "6", "--seed", "1", "-o", path]
            )
            self.assertEqual(code, 0)
            self.assertIn("练习纸已生成", out)
            self.assertEqual(err, "")
            self.assertTrue(os.path.exists(path))
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            self.assertIn("<!DOCTYPE html>", content)
            self.assertNotIn("参考答案", content)
            self.assertIn("6 题", out)

    def test_answers_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet_answers.html")
            code, out, _ = run_main(
                ["sheet", "--count", "4", "--seed", "2", "-o", path, "--answers"]
            )
            self.assertEqual(code, 0)
            self.assertIn("含答案", out)
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            self.assertIn("参考答案", content)

    def test_seed_reproducible(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = os.path.join(tmp, "a.html")
            second = os.path.join(tmp, "b.html")
            third = os.path.join(tmp, "c.html")
            run_main(["sheet", "--count", "5", "--seed", "7", "-o", first])
            run_main(["sheet", "--count", "5", "--seed", "7", "-o", second])
            run_main(["sheet", "--count", "5", "--seed", "8", "-o", third])
            with open(first, encoding="utf-8") as handle:
                first_text = handle.read()
            with open(second, encoding="utf-8") as handle:
                second_text = handle.read()
            with open(third, encoding="utf-8") as handle:
                third_text = handle.read()
            self.assertEqual(first_text, second_text)
            self.assertNotEqual(first_text, third_text)

    def test_parseable_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet.html")
            run_main(["sheet", "--count", "3", "--seed", "0", "-o", path])
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            parser = parse_tags(content)
            self.assertIn("ol", parser.tags)
            self.assertIn("li", parser.tags)

    def test_bad_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet.html")
            code, _, err = run_main(["sheet", "--count", "0", "-o", path])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)
            self.assertFalse(os.path.exists(path))

    def test_bad_seed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet.html")
            code, _, err = run_main(["sheet", "--count", "5", "--seed", "-2", "-o", path])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)

    def test_write_failure_returns_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "missing_dir", "sheet.html")
            code, _, err = run_main(["sheet", "--count", "3", "-o", path])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)

    def test_output_required(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            run_main(["sheet", "--count", "3"])
        self.assertEqual(ctx.exception.code, 2)


class TestCliDemo(unittest.TestCase):
    def test_writes_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "demo.html")
            code, out, err = run_main(["demo", "-o", path])
            self.assertEqual(code, 0)
            self.assertIn("演示页已生成", out)
            self.assertEqual(err, "")
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            self.assertIn("Mifflin-St Jeor", content)

    def test_parseable_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "demo.html")
            run_main(["demo", "-o", path])
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            parser = parse_tags(content)
            self.assertIn("html", parser.tags)
            self.assertIn("table", parser.tags)
            self.assertNotIn("<script", content)

    def test_write_failure_returns_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "no_such_dir", "demo.html")
            code, _, err = run_main(["demo", "-o", path])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)


class TestPackageSurface(unittest.TestCase):
    def test_version(self) -> None:
        self.assertEqual(bmihealth.__version__, "0.1.0")

    def test_api_exports(self) -> None:
        for name in (
            "bmi",
            "bmi_category",
            "bmr",
            "tdee",
            "daily_water",
            "make_questions",
            "render_sheet",
            "render_demo",
            "ACTIVITY_FACTORS",
        ):
            self.assertTrue(hasattr(bmihealth, name))

    def test_categories_tuple(self) -> None:
        self.assertEqual(BMI_CATEGORIES, ("偏瘦", "正常", "超重", "肥胖"))

    def test_category_ranges_keys(self) -> None:
        self.assertEqual(set(CATEGORY_RANGES), set(BMI_CATEGORIES))


if __name__ == "__main__":
    unittest.main()
