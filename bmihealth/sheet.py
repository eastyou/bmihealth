# -*- coding: utf-8 -*-
"""bmihealth 的练习纸、答案页与演示页生成。

HTML 全部用字符串拼接，所有来自数据或用户输入的文本都经过 html.escape，
不使用 xml.etree，保证在缺少可用 pyexpat 的环境里也能正常工作。
"""

import html
import random
from dataclasses import dataclass
from typing import List, Sequence, Tuple

from .core import (
    ACTIVITY_FACTORS,
    ACTIVITY_LABELS,
    BMI_CATEGORIES,
    CATEGORY_RANGES,
    DEFAULT_WATER_FACTOR,
    SEX_LABELS,
    bmi,
    bmi_category,
    bmr,
    daily_water,
    format_number,
    tdee,
    validate_count,
    validate_seed,
)

__all__ = ["Question", "make_questions", "render_sheet", "render_demo"]

NAMES: Tuple[str, ...] = ("小明", "小红", "小刚", "小丽", "小华", "小芳")
KINDS: Tuple[str, ...] = ("bmi", "bmr", "tdee", "water")
WATER_FACTORS: Tuple[float, ...] = (25.0, 30.0, 35.0, 40.0, 45.0, 50.0)

_SHEET_STYLE = """
@page { size: A4; margin: 16mm; }
body { font-family: "Songti SC", "SimSun", "Noto Serif CJK SC", serif;
       color: #1f2328; margin: 0 auto; max-width: 178mm; padding: 6mm;
       line-height: 1.75; background: #ffffff; }
h1 { font-size: 19pt; text-align: center; margin: 0 0 3mm; letter-spacing: 1px; }
h2 { font-size: 14pt; margin: 6mm 0 3mm; border-left: 4px solid #2f6f9f;
     padding-left: 3mm; }
.meta { text-align: center; color: #57606a; font-size: 9pt; margin-bottom: 5mm; }
.note { font-size: 9pt; color: #8c4b00; border-left: 3px solid #f0a020;
        padding-left: 3mm; margin: 0 0 5mm; }
.info { font-size: 10pt; color: #57606a; margin: 0 0 4mm; }
ol.questions { font-size: 11pt; padding-left: 8mm; margin: 0; }
ol.questions > li { margin-bottom: 5mm; page-break-inside: avoid; }
.blank { display: block; border-bottom: 1px solid #bfbfbf; height: 9mm;
         margin-top: 1mm; }
.answers { page-break-before: always; }
ol.answers-list > li { margin-bottom: 3mm; }
.answer-text { color: #0b6e4f; }
.detail { color: #57606a; font-size: 9pt; }
"""

_DEMO_STYLE = """
body { font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
       color: #1f2328; margin: 0; padding: 10mm; background: #f5f7fa; }
main { max-width: 960px; margin: 0 auto; }
h1 { font-size: 22pt; margin: 0 0 2mm; }
h2 { font-size: 14pt; margin: 8mm 0 3mm; border-left: 4px solid #2f6f9f;
     padding-left: 3mm; }
.sub { color: #57606a; font-size: 10pt; margin: 0 0 6mm; }
.note { font-size: 10pt; color: #8c4b00; background: #fff8e6;
        border-left: 3px solid #f0a020; padding: 3mm 4mm; margin: 0 0 6mm; }
.band { display: flex; border-radius: 4px; overflow: hidden; color: #ffffff;
        font-size: 11pt; text-align: center; margin: 0 0 3mm; }
.band > div { padding: 5mm 2mm; }
.cards { display: flex; flex-wrap: wrap; gap: 4mm; }
.card { flex: 1 1 260px; background: #ffffff; border: 1px solid #d8dee4;
        border-radius: 6px; padding: 4mm; }
.card h3 { margin: 0 0 2mm; font-size: 12pt; color: #2f6f9f; }
.card p { margin: 0 0 1mm; font-size: 10pt; }
table { width: 100%; border-collapse: collapse; background: #ffffff;
        font-size: 10pt; }
th, td { border: 1px solid #d8dee4; padding: 2mm 3mm; text-align: left; }
th { background: #eef3f8; font-weight: 600; }
.color-dot { display: inline-block; width: 4mm; height: 4mm; border-radius: 50%;
             margin-right: 2mm; vertical-align: middle; }
footer { margin-top: 8mm; color: #57606a; font-size: 9pt; }
"""


@dataclass
class Question:
    """一道练习题的题干、答案与解析。"""

    kind: str
    prompt: str
    answer: str
    detail: str


def _pick_sex(rng: random.Random) -> str:
    if rng.randrange(2) == 0:
        return "m"
    return "f"


def _pick_activity(rng: random.Random) -> str:
    keys = list(ACTIVITY_FACTORS.keys())
    return keys[rng.randrange(len(keys))]


def _bmi_question(rng: random.Random, name: str) -> Question:
    weight = rng.randint(40, 110)
    height = rng.randint(145, 195)
    value = bmi(float(weight), float(height))
    category = bmi_category(value)
    prompt = (
        "%s的体重为 %d kg，身高为 %d cm。请计算 BMI（保留 1 位小数），"
        "并按中国成人标准写出分级。" % (name, weight, height)
    )
    answer = "BMI = %.1f，分级：%s" % (value, category)
    detail = (
        "身高换算为 %s m，BMI = 体重 ÷ 身高² = %d ÷ %s² ≈ %.1f。"
        % (format_number(height / 100.0, 2), weight, format_number(height / 100.0, 2), value)
    )
    return Question("bmi", prompt, answer, detail)


def _bmr_question(rng: random.Random, name: str) -> Question:
    weight = rng.randint(45, 110)
    height = rng.randint(150, 195)
    age = rng.randint(18, 70)
    sex = _pick_sex(rng)
    value = bmr(float(weight), float(height), age, sex)
    sex_text = "男" if sex == "m" else "女"
    prompt = (
        "%s今年 %d 岁，性别：%s，体重 %d kg，身高 %d cm。"
        "请用 Mifflin-St Jeor 公式估算基础代谢率 BMR（保留整数）。"
        % (name, age, sex_text, weight, height)
    )
    answer = "BMR ≈ %.0f kcal/天" % value
    tail = "+ 5" if sex == "m" else "- 161"
    detail = (
        "10×%d + 6.25×%d - 5×%d %s = %.1f ≈ %.0f kcal/天。"
        % (weight, height, age, tail, value, value)
    )
    return Question("bmr", prompt, answer, detail)


def _tdee_question(rng: random.Random, name: str) -> Question:
    weight = rng.randint(45, 110)
    height = rng.randint(150, 195)
    age = rng.randint(18, 70)
    sex = _pick_sex(rng)
    activity = _pick_activity(rng)
    base = bmr(float(weight), float(height), age, sex)
    value = tdee(base, activity)
    prompt = (
        "%s的基础代谢率为 %.0f kcal/天，日常活动档位为「%s」（系数 %s）。"
        "请估算每日总能量消耗 TDEE（保留整数）。"
        % (name, base, ACTIVITY_LABELS[activity], format_number(ACTIVITY_FACTORS[activity], 3))
    )
    answer = "TDEE ≈ %.0f kcal/天" % value
    detail = (
        "%.0f × %s ≈ %.1f ≈ %.0f kcal/天。"
        % (base, format_number(ACTIVITY_FACTORS[activity], 3), value, value)
    )
    return Question("tdee", prompt, answer, detail)


def _water_question(rng: random.Random, name: str) -> Question:
    weight = rng.randint(40, 120)
    factor = WATER_FACTORS[rng.randrange(len(WATER_FACTORS))]
    value = daily_water(float(weight), factor)
    prompt = (
        "%s的体重为 %d kg，按每千克体重 %s mL 计算每日建议饮水量，"
        "结果分别用 mL 和 L 表示（L 保留 1 位小数）。"
        % (name, weight, format_number(factor, 1))
    )
    answer = "%.0f mL（约 %.1f L）" % (value, value / 1000.0)
    detail = (
        "%d × %s = %.0f mL = %.1f L。"
        % (weight, format_number(factor, 1), value, value / 1000.0)
    )
    return Question("water", prompt, answer, detail)


def make_questions(count: int, seed: int) -> List[Question]:
    """按固定次序混合四类题目，同一 seed 结果完全一致。"""
    total = validate_count(count)
    random_seed = validate_seed(seed)
    rng = random.Random(random_seed)
    questions: List[Question] = []
    for index in range(total):
        kind = KINDS[index % len(KINDS)]
        name = NAMES[rng.randrange(len(NAMES))]
        if kind == "bmi":
            questions.append(_bmi_question(rng, name))
        elif kind == "bmr":
            questions.append(_bmr_question(rng, name))
        elif kind == "tdee":
            questions.append(_tdee_question(rng, name))
        else:
            questions.append(_water_question(rng, name))
    return questions


def render_sheet(questions: Sequence[Question], answers: bool = False) -> str:
    """把题目渲染成 A4 练习纸；answers 为真时追加答案页。"""
    items = list(questions)
    if len(items) == 0:
        raise ValueError("题目列表不能为空")
    for index, item in enumerate(items):
        if not isinstance(item, Question):
            raise ValueError("第 %d 道题不是 Question 对象" % (index + 1))

    parts: List[str] = []
    parts.append("<!DOCTYPE html>")
    parts.append('<html lang="zh-CN">')
    parts.append("<head>")
    parts.append('<meta charset="utf-8">')
    parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    parts.append("<title>BMI 与每日能量练习纸</title>")
    parts.append("<style>%s</style>" % _SHEET_STYLE)
    parts.append("</head>")
    parts.append("<body>")
    parts.append("<h1>BMI 与每日能量练习纸</h1>")
    parts.append(
        '<p class="meta">共 %d 题 · 仅适用于成人 · 计算保留位数见各题说明</p>' % len(items)
    )
    parts.append(
        '<p class="note">提示：BMI = 体重(kg) ÷ 身高(m)²；'
        "BMR 使用 Mifflin-St Jeor 公式；TDEE = BMR × 活动系数。</p>"
    )
    parts.append('<p class="info">姓名：__________　班级：__________　日期：__________</p>')
    parts.append('<h2>题目</h2>')
    parts.append('<ol class="questions">')
    for item in items:
        parts.append("<li>")
        parts.append("<p>%s</p>" % html.escape(item.prompt, quote=True))
        parts.append('<span class="blank"></span>')
        parts.append("</li>")
    parts.append("</ol>")

    if answers:
        parts.append('<section class="answers">')
        parts.append("<h2>参考答案</h2>")
        parts.append('<ol class="answers-list">')
        for item in items:
            parts.append("<li>")
            parts.append(
                '<p class="answer-text">%s</p>' % html.escape(item.answer, quote=True)
            )
            parts.append('<p class="detail">%s</p>' % html.escape(item.detail, quote=True))
            parts.append("</li>")
        parts.append("</ol>")
        parts.append(
            '<p class="detail">数值按题目给定精度四舍五入；'
            "同一随机种子生成的题目与答案固定。</p>"
        )
        parts.append("</section>")

    parts.append("</body>")
    parts.append("</html>")
    return "\n".join(parts)


def render_demo() -> str:
    """生成演示页：分级色带、公式卡片与活动系数表。"""
    colors = {
        "偏瘦": "#5aa9d6",
        "正常": "#3f9d6d",
        "超重": "#e0a33a",
        "肥胖": "#cf5b4e",
    }
    advice = {
        "偏瘦": "保证能量与优质蛋白摄入，必要时咨询医生。",
        "正常": "保持规律饮食与运动，定期复查。",
        "超重": "减少精制糖与油脂，增加有氧运动。",
        "肥胖": "建议在医生或营养师指导下制定减重计划。",
    }
    parts: List[str] = []
    parts.append("<!DOCTYPE html>")
    parts.append('<html lang="zh-CN">')
    parts.append("<head>")
    parts.append('<meta charset="utf-8">')
    parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    parts.append("<title>bmihealth 演示页</title>")
    parts.append("<style>%s</style>" % _DEMO_STYLE)
    parts.append("</head>")
    parts.append("<body>")
    parts.append("<main>")
    parts.append("<h1>bmihealth 演示页</h1>")
    parts.append(
        '<p class="sub">BMI、BMR、TDEE 与每日饮水量的一次性速览。'
        "所有公式仅适用于成人，不替代医学诊断。</p>"
    )

    parts.append('<h2>BMI 分级色带（中国成人标准）</h2>')
    widths = {"偏瘦": 3, "正常": 5, "超重": 4, "肥胖": 3}
    parts.append('<div class="band">')
    for category in BMI_CATEGORIES:
        parts.append(
            '<div style="flex:%d;background:%s;">%s<br>%s</div>'
            % (
                widths[category],
                colors[category],
                html.escape(category, quote=True),
                html.escape(CATEGORY_RANGES[category], quote=True),
            )
        )
    parts.append("</div>")
    parts.append(
        '<p class="note">色带宽度只是示意，不代表数值比例。'
        "分级边界 18.5、24.0、28.0 归入较高一级。</p>"
    )

    parts.append('<h2>分级与建议</h2>')
    parts.append("<table>")
    parts.append("<tr><th>分级</th><th>BMI 区间</th><th>一般建议</th></tr>")
    for category in BMI_CATEGORIES:
        parts.append(
            "<tr><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (
                html.escape(category, quote=True),
                html.escape(CATEGORY_RANGES[category], quote=True),
                html.escape(advice[category], quote=True),
            )
        )
    parts.append("</table>")

    parts.append('<h2>公式卡片</h2>')
    parts.append('<div class="cards">')
    cards = [
        ("BMI", ["BMI = 体重(kg) ÷ 身高(m)²", "示例：65 ÷ 1.70² ≈ 22.5", "分级见上方色带"]),
        (
            "BMR（Mifflin-St Jeor）",
            [
                "男：10w + 6.25h - 5a + 5",
                "女：10w + 6.25h - 5a - 161",
                "w 为 kg，h 为 cm，a 为岁，结果单位 kcal/天",
            ],
        ),
        ("TDEE", ["TDEE = BMR × 活动系数", "活动档位见下表", "结果单位 kcal/天"]),
        (
            "每日饮水量",
            [
                "饮水量 = 体重(kg) × 系数(mL/kg)",
                "默认系数 35 mL/kg",
                "系数可调范围 20..60 mL/kg",
            ],
        ),
    ]
    for title, lines in cards:
        parts.append('<div class="card">')
        parts.append("<h3>%s</h3>" % html.escape(title, quote=True))
        for line in lines:
            parts.append("<p>%s</p>" % html.escape(line, quote=True))
        parts.append("</div>")
    parts.append("</div>")

    parts.append('<h2>活动系数表</h2>')
    parts.append("<table>")
    parts.append("<tr><th>档位</th><th>中文说明</th><th>系数</th></tr>")
    for key in ACTIVITY_FACTORS:
        parts.append(
            "<tr><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (
                html.escape(key, quote=True),
                html.escape(ACTIVITY_LABELS[key], quote=True),
                html.escape(format_number(ACTIVITY_FACTORS[key], 3), quote=True),
            )
        )
    parts.append("</table>")

    parts.append('<h2>计算示例</h2>')
    sample_weight = 65.0
    sample_height = 170.0
    sample_age = 30
    sample_bmi = bmi(sample_weight, sample_height)
    sample_bmr = bmr(sample_weight, sample_height, sample_age, "m")
    sample_tdee = tdee(sample_bmr, "moderate")
    sample_water = daily_water(sample_weight, DEFAULT_WATER_FACTOR)
    parts.append("<table>")
    parts.append("<tr><th>项目</th><th>输入</th><th>结果</th></tr>")
    rows = [
        (
            "BMI",
            "65 kg，170 cm",
            "%.1f（%s）" % (sample_bmi, bmi_category(sample_bmi)),
        ),
        (
            "BMR",
            "65 kg，170 cm，30 岁，%s" % SEX_LABELS["m"],
            "%.0f kcal/天" % sample_bmr,
        ),
        (
            "TDEE",
            "BMR %.0f，%s %s" % (sample_bmr, "moderate", format_number(1.55, 3)),
            "%.0f kcal/天" % sample_tdee,
        ),
        (
            "饮水量",
            "65 kg，%s mL/kg" % format_number(DEFAULT_WATER_FACTOR, 1),
            "%.0f mL（约 %.1f L）" % (sample_water, sample_water / 1000.0),
        ),
    ]
    for title, inputs, result in rows:
        parts.append(
            "<tr><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (
                html.escape(title, quote=True),
                html.escape(inputs, quote=True),
                html.escape(result, quote=True),
            )
        )
    parts.append("</table>")

    parts.append("<footer>")
    parts.append("本页由 bmihealth 生成，仅用于教学演示，不构成医疗建议。")
    parts.append("</footer>")
    parts.append("</main>")
    parts.append("</body>")
    parts.append("</html>")
    return "\n".join(parts)
