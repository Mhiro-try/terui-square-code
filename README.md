# 特瑞四角码 v2 试制稿

这是可复现的方案试制包，不是已经人工审定的正式定稿。v2 重写了四码生成规则，并把键盘映射、完整规则、输入数据、许可文件和重码诊断一并放入项目。

## 先看这些

- [`特瑞四角码规则.md`](特瑞四角码规则.md)：码长、IDS 拆根、四种根数情形、末笔识别和边界规则。
- [`output/keyboard-layout.txt`](output/keyboard-layout.txt)：QWERTY 键盘形状图、六区根表、字型码和 15 类识别码。
- [`output/terui-root-table.tsv`](output/terui-root-table.tsv)：逐键根表及键名字根。
- [`output/recognizer-table.tsv`](output/recognizer-table.tsv)：末笔 × 字型识别码的完整映射。
- [`特瑞四角码.txt`](特瑞四角码.txt)：3500 字全码，UTF-8，每行 `四字母码<TAB>汉字`。
- [`output/terui-square-code-3500.tsv`](output/terui-square-code-3500.tsv)：包含 IDS、拆根和编码的审查表。
- [`output/examples.txt`](output/examples.txt)：王、整、心、佛、旮、旯等规则样例。
- [`output/test-report.txt`](output/test-report.txt)：根数分布、重码组和未映射根统计。

## 当前规则概要

- 每字输出固定四个大写字母。
- 根数不少于四个：依 IDS 展开次序取前三根和末根。
- 三根：三根码 + 末笔与字型的 15 类交叉识别码。
- 两根：两根码 + 末笔键 + 字型键。
- 单根字：根键 + 首笔 + 次笔 + 末笔；笔画不足时重复已有末笔码。
- 21 个字根键分为六区；`D F G H J` 是横竖撇捺折码。识别码在第四位使用，和字根键共享部分字母。

完整细节和已知限制以规则文档为准。

## 生成与验证

只需 Python 3，无需第三方 Python 包：

```bash
python3 generate.py
python3 -m unittest discover -s tests -v
```

`generate.py` 会在缺少 IDS 根、笔顺中线或产生非四码时直接报错，不用默认值伪造一个看似有效的码。

## 数据与许可

来源版本、数据用途和适用许可见 [`sources/SOURCES.md`](sources/SOURCES.md)。各第三方数据仍受其各自许可约束；本项目的规则与生成脚本不改变这些许可。
