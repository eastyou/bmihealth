# bmihealth

[![CI](https://github.com/eastyou/bmihealth/actions/workflows/ci.yml/badge.svg)](https://github.com/eastyou/bmihealth/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-brightgreen.svg)](pyproject.toml)

bmihealth 是一个零第三方依赖的命令行小工具，用于初中生物与健康课的教学演示：
计算成人 BMI 与分级、用 Mifflin-St Jeor 公式估算基础代谢率 BMR、按活动系数换算每日总能量消耗 TDEE，
以及根据体重估算每日建议饮水量。它还能生成可打印的 A4 练习纸与一页公式演示页。

> 本工具的所有公式与分级只适用于成人，结果仅用于教学演示，不构成医学诊断或营养建议。

## 特性

- 只依赖 Python 标准库，安装后无需联网即可运行。
- `bmi` 子命令输出 BMI（保留 1 位小数）与中国成人分级，分级边界 18.5、24.0、28.0 归入较高一级。
- `bmr` 子命令按 Mifflin-St Jeor 公式计算：男 `10w + 6.25h - 5a + 5`，女 `10w + 6.25h - 5a - 161`。
- `tdee` 子命令使用固定的五档活动系数：`sedentary` 1.2、`light` 1.375、`moderate` 1.55、`active` 1.725、`very_active` 1.9。
- `water` 子命令默认按 35 mL/kg 估算饮水量，系数可在 20..60 之间调整，同时给出 mL 与 L。
- `sheet` 子命令生成 A4 练习纸，混合 BMI、BMR、TDEE、饮水量四类题，可用 `--answers` 追加答案页。
- `demo` 子命令生成一页演示材料：BMI 分级色带、公式卡片、活动系数表与计算示例。
- 所有数值输入都做类型、范围、NaN/Inf 校验，错误信息为中文并写入标准错误。
- 练习纸使用固定随机种子即可完全复现，便于教师准备同一套题目。

## 安装

要求 Python 3.9 或更高版本。在仓库根目录执行：

```bash
python3 -m pip install -e .
```

安装后可直接调用 `bmihealth`；不安装也可以在当前目录使用 `python3 -m bmihealth`。

## 使用

以下输出均来自本仓库的实际运行结果（Python 3.9.6，macOS）。

### 计算 BMI 与分级

```bash
$ bmihealth bmi --weight 65 --height 170
BMI：22.5
分级：正常（18.5 ≤ BMI < 24.0）
```

```bash
$ bmihealth bmi --weight 72 --height 170
BMI：24.9
分级：超重（24.0 ≤ BMI < 28.0）
```

### 估算基础代谢率 BMR

```bash
$ bmihealth bmr --weight 65 --height 170 --age 30 --sex female
BMR：1402 kcal/天（女，30 岁）
```

`--sex` 接受 `m`/`male` 与 `f`/`female`（大小写不敏感）。

### 估算每日总能量消耗 TDEE

```bash
$ bmihealth tdee --weight 65 --height 170 --age 30 --sex m --activity moderate
TDEE：2430 kcal/天（活动档位：中度活动 1.55；BMR 1568 kcal/天）
```

### 计算每日建议饮水量

```bash
$ bmihealth water --weight 65 --factor 40
饮水量：2600 mL（约 2.6 L/天）
```

省略 `--factor` 时使用默认系数 35 mL/kg。

### 生成 A4 练习纸

```bash
$ bmihealth sheet --count 8 --seed 1 -o sheet.html --answers
练习纸已生成：sheet.html（8 题，seed=1，含答案）
```

去掉 `--answers` 就只生成题目页。同一 `--seed` 与 `--count` 会得到完全相同的题目。

### 生成演示页

```bash
$ bmihealth demo -o demo.html
演示页已生成：demo.html
```

演示页包含 BMI 分级色带、四个公式卡片、五档活动系数表和一组计算示例，可直接用浏览器打印。

### 参数

| 参数 | 适用子命令 | 说明 |
| --- | --- | --- |
| `--weight KG` | `bmi`、`bmr`、`tdee`、`water` | 体重，2..500 kg，必填 |
| `--height CM` | `bmi`、`bmr`、`tdee` | 身高，50..250 cm，必填 |
| `--age YEARS` | `bmr`、`tdee` | 年龄，1..120 的整数，必填 |
| `--sex SEX` | `bmr`、`tdee` | 性别，`m`/`male` 或 `f`/`female`，必填 |
| `--activity LEVEL` | `tdee` | 活动档位，取值 `sedentary`、`light`、`moderate`、`active`、`very_active`，必填 |
| `--factor ML_PER_KG` | `water` | 每千克体重对应毫升数，20..60，默认 35 |
| `--count N` | `sheet` | 题目数量，1..50，默认 8 |
| `--seed N` | `sheet` | 随机种子，0..2147483647，默认 1 |
| `-o, --output PATH` | `sheet`、`demo` | 输出 HTML 文件路径，必填 |
| `--answers` | `sheet` | 追加参考答案页 |

输入校验规则：

- 数值参数会先去掉首尾空白再解析；布尔值、空字符串、`nan`、`inf` 一律拒绝。
- 体重 2..500 kg，身高 50..250 cm，年龄 1..120 的整数，饮水系数 20..60 mL/kg。
- `--count` 为 1..50 的整数，`--seed` 为 0..2147483647 的整数；小数会被拒绝。
- 由输入算出的 BMR 必须为正数，否则报错并返回 2。

### 退出码

| 退出码 | 含义 |
| --- | --- |
| 0 | 计算成功，或 HTML 文件写入成功 |
| 2 | 输入非法（类型、范围、NaN/Inf、未知档位等）、写文件失败，或 argparse 参数错误 |

错误信息统一以 `错误：` 开头写入标准错误。例如：

```bash
$ bmihealth bmi --weight 1 --height 170
错误：体重必须在 2..500 kg 之间，收到 1
$ echo $?
2
```

## 作为库使用

```python
from bmihealth import ACTIVITY_FACTORS, bmi, bmi_category, bmr, daily_water, tdee

value = bmi(65.0, 170.0)
print(round(value, 1))            # 22.5
print(bmi_category(value))        # 正常

base = bmr(65.0, 170.0, 30, "m")
print(round(base))                # 1568
print(round(tdee(base, "moderate")))  # 2430
print(round(daily_water(65.0)))   # 2275
print(sorted(ACTIVITY_FACTORS))   # ['active', 'light', 'moderate', 'sedentary', 'very_active']
```

生成练习纸与演示页：

```python
from bmihealth import make_questions, render_demo, render_sheet

questions = make_questions(8, 1)
with open("sheet.html", "w", encoding="utf-8") as handle:
    handle.write(render_sheet(questions, answers=True))
with open("demo.html", "w", encoding="utf-8") as handle:
    handle.write(render_demo())
```

`bmihealth` 包对外暴露 `bmi`、`bmi_category`、`bmr`、`tdee`、`daily_water`、
`make_questions`、`render_sheet`、`render_demo`、`ACTIVITY_FACTORS` 以及各校验函数，
版本号为 `0.1.0`。

## 开发与测试

测试只用标准库 `unittest`，共 142 个测试方法，覆盖四个计算函数、输入校验、
练习纸与演示页的 HTML 解析、CLI 退出码与错误输出、随机种子的可复现性。

```bash
python3 -m unittest discover -s tests -v
```

仓库结构：

```text
bmihealth/
├── bmihealth/
│   ├── __init__.py     # 对外 API 与版本号
│   ├── __main__.py     # python -m bmihealth
│   ├── cli.py          # 命令行解析与输出
│   ├── core.py         # 计算、常量与输入校验
│   └── sheet.py        # 练习纸与演示页生成
├── tests/test_bmihealth.py
├── .github/workflows/ci.yml
├── pyproject.toml
├── LICENSE
└── README.md
```

## License

[MIT](LICENSE) © 2026 eastyou
