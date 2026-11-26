# -*- coding: utf-8 -*-
"""bmihealth 命令行入口。

约定：成功返回 0；输入非法或写文件失败返回 2，错误信息写入 stderr。
"""

import argparse
import sys
from typing import Optional, Sequence

from .core import (
    ACTIVITY_FACTORS,
    ACTIVITY_LABELS,
    CATEGORY_RANGES,
    SEX_LABELS,
    bmi,
    bmi_category,
    bmr,
    daily_water,
    format_number,
    normalize_sex,
    tdee,
    validate_activity,
    validate_age,
    validate_count,
    validate_factor,
    validate_height,
    validate_seed,
    validate_weight,
    write_text,
)
from .sheet import make_questions, render_demo, render_sheet

__all__ = ["main"]


def _ensure_utf8_console() -> None:
    """尽量把标准输出与标准错误切换为 UTF-8，失败时静默忽略。"""
    streams = (sys.stdout, sys.stderr)
    for stream in streams:
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            continue


def _add_body_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--weight", required=True, metavar="KG", help="体重，2..500 kg")
    parser.add_argument("--height", required=True, metavar="CM", help="身高，50..250 cm")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bmihealth",
        description="成人 BMI、BMR、TDEE 与每日饮水量计算器（零第三方依赖，仅适用于成人）。",
        epilog="示例：bmihealth bmi --weight 65 --height 170",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="子命令")

    bmi_parser = subparsers.add_parser("bmi", help="计算 BMI 与分级")
    _add_body_arguments(bmi_parser)

    bmr_parser = subparsers.add_parser("bmr", help="用 Mifflin-St Jeor 公式估算基础代谢率")
    _add_body_arguments(bmr_parser)
    bmr_parser.add_argument("--age", required=True, metavar="YEARS", help="年龄，1..120 的整数")
    bmr_parser.add_argument("--sex", required=True, metavar="SEX", help="性别：m/male 或 f/female")

    tdee_parser = subparsers.add_parser("tdee", help="按活动系数估算每日总能量消耗")
    _add_body_arguments(tdee_parser)
    tdee_parser.add_argument("--age", required=True, metavar="YEARS", help="年龄，1..120 的整数")
    tdee_parser.add_argument("--sex", required=True, metavar="SEX", help="性别：m/male 或 f/female")
    tdee_parser.add_argument(
        "--activity",
        required=True,
        metavar="LEVEL",
        help="活动档位：%s" % "、".join(sorted(ACTIVITY_FACTORS)),
    )

    water_parser = subparsers.add_parser("water", help="计算每日建议饮水量")
    water_parser.add_argument("--weight", required=True, metavar="KG", help="体重，2..500 kg")
    water_parser.add_argument(
        "--factor",
        default="35",
        metavar="ML_PER_KG",
        help="每千克体重所需毫升数，20..60，默认 35",
    )

    sheet_parser = subparsers.add_parser("sheet", help="生成 A4 练习纸")
    sheet_parser.add_argument("--count", default="8", metavar="N", help="题目数量，1..50，默认 8")
    sheet_parser.add_argument(
        "--seed", default="1", metavar="N", help="随机种子，0..2147483647，默认 1"
    )
    sheet_parser.add_argument("-o", "--output", required=True, metavar="PATH", help="输出 HTML 路径")
    sheet_parser.add_argument("--answers", action="store_true", help="追加答案页")

    demo_parser = subparsers.add_parser("demo", help="生成演示页")
    demo_parser.add_argument("-o", "--output", required=True, metavar="PATH", help="输出 HTML 路径")

    return parser


def _run(args: argparse.Namespace) -> int:
    command = args.command
    if command is None:
        raise ValueError("请指定子命令，可选：bmi、bmr、tdee、water、sheet、demo")

    if command == "bmi":
        weight = validate_weight(args.weight)
        height = validate_height(args.height)
        value = bmi(weight, height)
        category = bmi_category(value)
        print("BMI：%.1f" % value)
        print("分级：%s（%s）" % (category, CATEGORY_RANGES[category]))
        return 0

    if command == "bmr":
        weight = validate_weight(args.weight)
        height = validate_height(args.height)
        age = validate_age(args.age)
        sex = normalize_sex(args.sex)
        value = bmr(weight, height, age, sex)
        print("BMR：%.0f kcal/天（%s，%d 岁）" % (value, SEX_LABELS[sex], age))
        return 0

    if command == "tdee":
        weight = validate_weight(args.weight)
        height = validate_height(args.height)
        age = validate_age(args.age)
        sex = normalize_sex(args.sex)
        activity = validate_activity(args.activity)
        base = bmr(weight, height, age, sex)
        value = tdee(base, activity)
        print(
            "TDEE：%.0f kcal/天（活动档位：%s %s；BMR %.0f kcal/天）"
            % (
                value,
                ACTIVITY_LABELS[activity],
                format_number(ACTIVITY_FACTORS[activity], 3),
                base,
            )
        )
        return 0

    if command == "water":
        weight = validate_weight(args.weight)
        factor = validate_factor(args.factor)
        value = daily_water(weight, factor)
        print("饮水量：%.0f mL（约 %.1f L/天）" % (value, value / 1000.0))
        return 0

    if command == "sheet":
        count = validate_count(args.count)
        seed = validate_seed(args.seed)
        questions = make_questions(count, seed)
        content = render_sheet(questions, bool(args.answers))
        output = str(args.output)
        write_text(output, content)
        suffix = "，含答案" if args.answers else ""
        print("练习纸已生成：%s（%d 题，seed=%d%s）" % (output, len(questions), seed, suffix))
        return 0

    if command == "demo":
        output = str(args.output)
        write_text(output, render_demo())
        print("演示页已生成：%s" % output)
        return 0

    raise ValueError("未知子命令：%s" % command)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """命令行主入口，返回进程退出码。"""
    _ensure_utf8_console()
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except (TypeError, ValueError) as exc:
        print("错误：%s" % exc, file=sys.stderr)
        return 2
