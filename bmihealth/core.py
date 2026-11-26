# -*- coding: utf-8 -*-
"""bmihealth 的核心计算、常量与输入校验。

本模块只依赖 Python 标准库，所有对外函数都对参数做了范围与类型校验，
非法输入统一抛出带中文说明的 ValueError。
"""

import math
from typing import Dict, Tuple

__all__ = [
    "ACTIVITY_FACTORS",
    "ACTIVITY_LABELS",
    "SEX_LABELS",
    "BMI_CATEGORIES",
    "CATEGORY_RANGES",
    "MIN_WEIGHT_KG",
    "MAX_WEIGHT_KG",
    "MIN_HEIGHT_CM",
    "MAX_HEIGHT_CM",
    "MIN_AGE",
    "MAX_AGE",
    "MIN_WATER_FACTOR",
    "MAX_WATER_FACTOR",
    "DEFAULT_WATER_FACTOR",
    "MIN_COUNT",
    "MAX_COUNT",
    "MAX_SEED",
    "parse_float",
    "parse_int",
    "validate_weight",
    "validate_height",
    "validate_age",
    "normalize_sex",
    "validate_activity",
    "validate_factor",
    "validate_count",
    "validate_seed",
    "format_number",
    "bmi",
    "bmi_category",
    "bmr",
    "tdee",
    "daily_water",
    "write_text",
]

# 输入范围常量：与 README 的参数表保持一致。
MIN_WEIGHT_KG = 2.0
MAX_WEIGHT_KG = 500.0
MIN_HEIGHT_CM = 50.0
MAX_HEIGHT_CM = 250.0
MIN_AGE = 1
MAX_AGE = 120
MIN_WATER_FACTOR = 20.0
MAX_WATER_FACTOR = 60.0
DEFAULT_WATER_FACTOR = 35.0
MIN_COUNT = 1
MAX_COUNT = 50
MAX_SEED = 2 ** 31 - 1

# 活动档位与系数固定，顺序即演示页与参数表的顺序。
ACTIVITY_FACTORS: Dict[str, float] = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "very_active": 1.9,
}

ACTIVITY_LABELS: Dict[str, str] = {
    "sedentary": "久坐少动",
    "light": "轻度活动",
    "moderate": "中度活动",
    "active": "高度活动",
    "very_active": "极高活动",
}

SEX_LABELS: Dict[str, str] = {"m": "男", "f": "女"}

# 中国成人 BMI 分级名称，由低到高。
BMI_CATEGORIES: Tuple[str, ...] = ("偏瘦", "正常", "超重", "肥胖")

CATEGORY_RANGES: Dict[str, str] = {
    "偏瘦": "BMI < 18.5",
    "正常": "18.5 ≤ BMI < 24.0",
    "超重": "24.0 ≤ BMI < 28.0",
    "肥胖": "BMI ≥ 28.0",
}

_SEX_ALIASES: Dict[str, str] = {
    "m": "m",
    "male": "m",
    "man": "m",
    "男": "m",
    "男性": "m",
    "f": "f",
    "female": "f",
    "woman": "f",
    "女": "f",
    "女性": "f",
}


def parse_float(value: object, name: str) -> float:
    """把外部输入转成有限浮点数；bool、空串、NaN、Inf 一律拒绝。"""
    if isinstance(value, bool):
        raise ValueError("%s必须是数字，不能是布尔值" % name)
    if isinstance(value, (int, float)):
        result = float(value)
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError("%s不能为空" % name)
        try:
            result = float(text)
        except ValueError:
            raise ValueError("%s必须是数字，收到 %r" % (name, value))
    else:
        raise ValueError("%s必须是数字" % name)
    if not math.isfinite(result):
        raise ValueError("%s必须是有限数值" % name)
    return result


def parse_int(value: object, name: str) -> int:
    """把外部输入转成整数；小数、bool、NaN、Inf 与空串一律拒绝。"""
    if isinstance(value, bool):
        raise ValueError("%s必须是整数，不能是布尔值" % name)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("%s必须是有限数值" % name)
        if value != int(value):
            raise ValueError("%s必须是整数，收到 %r" % (name, value))
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError("%s不能为空" % name)
        try:
            return int(text, 10)
        except ValueError:
            raise ValueError("%s必须是整数，收到 %r" % (name, value))
    raise ValueError("%s必须是整数" % name)


def format_number(value: float, digits: int = 2) -> str:
    """按指定小数位格式化，去掉多余的 0 与小数点。"""
    if not math.isfinite(value):
        raise ValueError("待格式化的数值必须是有限数值")
    if digits < 0:
        raise ValueError("小数位数不能为负数")
    text = ("%." + str(digits) + "f") % value
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("", "-0"):
        text = "0"
    return text


def _check_range(value: float, low: float, high: float, name: str, unit: str) -> float:
    if value < low or value > high:
        raise ValueError(
            "%s必须在 %s..%s %s 之间，收到 %s"
            % (name, format_number(low), format_number(high), unit, format_number(value))
        )
    return value


def validate_weight(value: object) -> float:
    """体重校验：2..500 kg。"""
    weight = parse_float(value, "体重")
    return _check_range(weight, MIN_WEIGHT_KG, MAX_WEIGHT_KG, "体重", "kg")


def validate_height(value: object) -> float:
    """身高校验：50..250 cm。"""
    height = parse_float(value, "身高")
    return _check_range(height, MIN_HEIGHT_CM, MAX_HEIGHT_CM, "身高", "cm")


def validate_age(value: object) -> int:
    """年龄校验：1..120 的整数。"""
    age = parse_int(value, "年龄")
    if age < MIN_AGE or age > MAX_AGE:
        raise ValueError("年龄必须在 1..120 岁之间，收到 %d" % age)
    return age


def normalize_sex(value: object) -> str:
    """性别归一：只接受 m/f 以及 male/female 等别名，统一返回 m 或 f。"""
    if not isinstance(value, str):
        raise ValueError("性别必须是文本")
    key = value.strip().lower()
    if not key:
        raise ValueError("性别不能为空")
    if key not in _SEX_ALIASES:
        raise ValueError("性别只能是 m/male 或 f/female，收到 %r" % value)
    return _SEX_ALIASES[key]


def validate_activity(value: object) -> str:
    """活动档位校验：必须在 ACTIVITY_FACTORS 内。"""
    if not isinstance(value, str):
        raise ValueError("活动档位必须是文本")
    key = value.strip().lower()
    if not key:
        raise ValueError("活动档位不能为空")
    if key not in ACTIVITY_FACTORS:
        raise ValueError(
            "未知的活动档位 %r，可选：%s"
            % (value, "、".join(sorted(ACTIVITY_FACTORS)))
        )
    return key


def validate_factor(value: object) -> float:
    """饮水系数校验：20..60 mL/kg。"""
    factor = parse_float(value, "饮水系数")
    return _check_range(factor, MIN_WATER_FACTOR, MAX_WATER_FACTOR, "饮水系数", "mL/kg")


def validate_count(value: object) -> int:
    """题目数量校验：1..50 的整数。"""
    count = parse_int(value, "题目数量")
    if count < MIN_COUNT or count > MAX_COUNT:
        raise ValueError("题目数量必须在 1..50 之间，收到 %d" % count)
    return count


def validate_seed(value: object) -> int:
    """随机种子校验：0..2**31-1 的整数。"""
    seed = parse_int(value, "seed")
    if seed < 0 or seed > MAX_SEED:
        raise ValueError("seed 必须在 0..2147483647 之间，收到 %d" % seed)
    return seed


def _ensure_finite_result(value: float, name: str) -> float:
    if not math.isfinite(value):
        raise ValueError("%s的计算结果不是有限数值" % name)
    return value


def bmi(weight_kg: float, height_cm: float) -> float:
    """计算 BMI：体重(kg) ÷ 身高(m) 的平方。"""
    weight = validate_weight(weight_kg)
    height = validate_height(height_cm)
    height_m = height / 100.0
    value = weight / (height_m * height_m)
    return _ensure_finite_result(value, "BMI")


def bmi_category(value: float) -> str:
    """按中国成人标准分级；边界 18.5、24.0、28.0 归入较高一级。"""
    number = parse_float(value, "BMI")
    if number < 18.5:
        return "偏瘦"
    if number < 24.0:
        return "正常"
    if number < 28.0:
        return "超重"
    return "肥胖"


def bmr(weight_kg: float, height_cm: float, age: int, sex: str) -> float:
    """Mifflin-St Jeor 公式估算基础代谢率（kcal/天）。"""
    weight = validate_weight(weight_kg)
    height = validate_height(height_cm)
    years = validate_age(age)
    key = normalize_sex(sex)
    base = 10.0 * weight + 6.25 * height - 5.0 * years
    if key == "m":
        value = base + 5.0
    else:
        value = base - 161.0
    _ensure_finite_result(value, "BMR")
    if value <= 0.0:
        raise ValueError("由输入算出的 BMR 不是正数，请检查体重、身高与年龄")
    return value


def tdee(bmr_value: float, activity: str) -> float:
    """按活动系数把 BMR 换算成每日总能量消耗（kcal/天）。"""
    base = parse_float(bmr_value, "BMR")
    if base <= 0.0:
        raise ValueError("BMR 必须是正数")
    key = validate_activity(activity)
    value = base * ACTIVITY_FACTORS[key]
    _ensure_finite_result(value, "TDEE")
    return value


def daily_water(weight_kg: float, factor: float = DEFAULT_WATER_FACTOR) -> float:
    """每日建议饮水量（mL）：体重 × 系数。"""
    weight = validate_weight(weight_kg)
    ratio = validate_factor(factor)
    value = weight * ratio
    return _ensure_finite_result(value, "饮水量")


def write_text(path: str, content: str) -> None:
    """以 UTF-8 写文件；任何 OSError 转成中文 ValueError。"""
    if not isinstance(path, str):
        raise ValueError("输出路径必须是文本")
    if not path.strip():
        raise ValueError("输出路径不能为空")
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content)
    except OSError as exc:
        raise ValueError("写入文件失败：%s（%s）" % (path, exc))
