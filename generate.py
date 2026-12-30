import csv
import json
import re
from pathlib import Path


BASE = Path(__file__).resolve().parent
SOURCE = BASE / "sources"
OUTPUT = BASE / "output"

ROOTS = {
    "Q": ["一", "二", "三", "丷", "䒑"],
    "W": ["丨", "亅", "亠", "⺀"],
    "E": ["十", "土", "士", "工", "王", "丁", "干", "丰", "正", "木", "艹", "钅", "古", "圭", "莫", "林", "廿", "卅", "卌", "廾"],
    "R": ["廿", "卅", "卌", "廾", "生", "禾", "艮"],
    "A": ["丿", "彳", "彡"],
    "S": ["丶", "冫", "米", "卜", "占", "小", "少", "云", "乀"],
    "Z": ["人", "亻", "入", "八", "勹", "儿", "犭", "饣", "子", "令"],
    "X": ["大", "夫", "夭", "又", "久", "女", "马", "分", "羊", "肖", "夕", "矢", "交", "尧", "歹", "夲", "乂"],
    "T": ["口", "囗", "冂", "田", "回", "虫", "巾", "门", "皿", "鸟", "酉", "由", "中", "合", "佥", "可", "各", "各"],
    "C": ["日", "曰", "白", "页", "昔", "曷"],
    "V": ["目", "罒", "且", "贝", "隹", "非", "青", "见", "⺝"],
    "U": ["手", "扌", "龵", "寸", "衤", "立"],
    "I": ["心", "忄", "⺗", "月", "肉", "氵", "肖", "舟", "衣"],
    "O": ["攵", "夂", "辶", "止", "走", "歺", "阝", "火", "灬", "欠", "艮", "殳", "台", "厶"],
    "K": ["山", "屮", "出", "九", "⺈"],
    "L": ["石", "立", "耳", "臣", "里"],
    "M": ["厂", "广", "疒", "宀", "尸", "穴", "冖", "几", "户", "方", "包", "皮", "匚", "区", "京", "鬼", "丬", "雨"],
    "B": ["刀", "刂", "ヒ", "弓", "斤", "匕", "戈", "⺈"],
    "N": ["力", "乃", "又力", "车", "牛"],
    "P": ["糸", "纟", "幺", "鱼", "羽"],
    "Y": ["言", "讠", "示", "者", "舌", "文"],
}

ROOT_KEY = {}
for key, roots in ROOTS.items():
    for root in roots:
        ROOT_KEY[root] = key

IDS_OPS = set("⿰⿱⿲⿳⿴⿵⿶⿷⿸⿹⿺⿻")


def read_primary_ids(path):
    result = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2:
                continue
            char = parts[0]
            primary = parts[1]
            if primary:
                result[char] = primary
    return result


def clean_ids_sequence(sequence):
    sequence = sequence.split(";")[0]
    sequence = re.sub(r"\([^)]*\)", "", sequence)
    sequence = re.sub(r"\{[^}]*\}", "", sequence)
    sequence = re.sub(r"\[[^\]]*\]", "", sequence)
    return sequence


def extract_roots(char, ids_map):
    if char in ROOT_KEY:
        return [char]

    sequence = clean_ids_sequence(ids_map.get(char, ""))
    roots = []
    for ch in sequence:
        if ch in IDS_OPS or ch in ".？?":
            continue
        if "\u2e80" <= ch <= "\u2eff" or "\u31c0" <= ch <= "\u31ef" or "\u3400" <= ch <= "\u9fff":
            roots.append(ch)
    return roots


def load_graphics(path):
    result = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            item = json.loads(line)
            result[item["character"]] = item
    return result


def classify_median(points):
    if len(points) < 2:
        return "J"
    sx, sy = points[0]
    ex, ey = points[-1]
    dx = ex - sx
    dy = ey - sy
    adx = abs(dx)
    ady = abs(dy)

    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x_turn = sum(1 for i in range(1, len(points) - 1)
                  if (points[i][0] - points[i - 1][0]) * (points[i + 1][0] - points[i][0]) < 0)
    y_turn = sum(1 for i in range(1, len(points) - 1)
                  if (points[i][1] - points[i - 1][1]) * (points[i + 1][1] - points[i][1]) < 0)
    if x_turn or y_turn:
        return "J"
    if adx >= 2 * ady:
        return "D"
    if ady >= 2 * adx:
        return "F"
    if dx < 0 and ady > adx * 0.5:
        return "G"
    if dx > 0 and dy > 0:
        return "H"
    return "J"


def stroke_codes(char, graphics):
    item = graphics.get(char)
    if not item:
        return ["D"], "D"
    medians = item.get("medians", [])
    codes = [classify_median(points) for points in medians]
    if not codes:
        return ["D"], "D"
    return codes, codes[-1]


def deduplicate_adjacent_roots(roots):
    if not roots:
        return []
    result = [roots[0]]
    for root in roots[1:]:
        if root != result[-1]:
            result.append(root)
    return result


def take_root_codes(char, roots):
    roots = deduplicate_adjacent_roots(roots)
    if len(roots) >= 3:
        selected = [roots[0], roots[1], roots[-1]]
    else:
        selected = roots[:]
    codes = []
    for root in selected:
        codes.append(ROOT_KEY.get(root, classify_root_as_stroke(root)))
    if len(codes) < 3:
        strokes, _ = stroke_codes(char, GRAPHICS)
        root_count = len(codes)
        for index in range(root_count, 3):
            fill_index = index - root_count
            if fill_index < len(strokes):
                codes.append(strokes[fill_index])
            else:
                codes.append(strokes[0])
    return codes[:3]


def classify_root_as_stroke(root):
    if root in GRAPHICS:
        strokes, _ = stroke_codes(root, GRAPHICS)
        if strokes:
            return strokes[0]
    if root in {"一", "二", "三", "十", "土", "工", "王", "丁"}:
        return "D"
    if root in {"丨", "亅", "山", "儿", "门"}:
        return "F"
    if root in {"丿", "彳", "彡"}:
        return "G"
    if root in {"丶", "八", "八", "冫"}:
        return "H"
    if root in {"乚", "乙", "乛", "⺄"}:
        return "J"
    if root == "丶":
        return "H"
    if root == "丿":
        return "G"
    if root == "乀" or root == "㇏":
        return "H"
    if root in {"一", "㇀", "㇐"}:
        return "D"
    if root in {"丨", "亅", "㇑", "㇒", "㇓", "㇚"}:
        return "F"
    if root in {"𠃌", "乚", "乙", "乛", "⺄"}:
        return "J"
    return "J"


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    global GRAPHICS
    GRAPHICS = load_graphics(SOURCE / "makemeahanzi-graphics.txt")

    ids_map = read_primary_ids(SOURCE / "ids_lv1.txt")

    characters = []
    with (SOURCE / "general-standard-characters.txt").open("r", encoding="utf-8") as handle:
        characters = [line.strip() for line in handle if line.strip()]
    first_3500 = characters[:3500]

    table = []
    unmapped_roots = {}
    duplicate_codes = {}
    for char in first_3500:
        roots = extract_roots(char, ids_map)
        root_codes = take_root_codes(char, roots)
        _, end_code = stroke_codes(char, GRAPHICS)
        code = "".join(root_codes + [end_code])
        table.append({
            "char": char,
            "ids": clean_ids_sequence(ids_map.get(char, "")) or "?",
            "roots": " ".join(roots),
            "code": code,
        })
        duplicate_codes.setdefault(code, []).append(char)
        for root in roots:
            if root not in ROOT_KEY:
                unmapped_roots[root] = unmapped_roots.get(root, 0) + 1

    code_path = OUTPUT / "terui-square-code-3500.tsv"
    with code_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["char", "ids", "roots", "code"], delimiter="\t")
        writer.writeheader()
        writer.writerows(table)

    full_code_path = BASE / "特瑞四角码.txt"
    with full_code_path.open("w", encoding="utf-8", newline="") as handle:
        for item in table:
            handle.write(f"{item['code']}\t{item['char']}\n")

    root_path = OUTPUT / "terui-root-table.tsv"
    with root_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow(["key", "roots"])
        for key, roots in ROOTS.items():
            writer.writerow([key, " ".join(roots)])

    duplicate_count = sum(1 for chars in duplicate_codes.values() if len(chars) > 1)
    duplicate_items = sum(len(chars) for chars in duplicate_codes.values() if len(chars) > 1)
    unmapped_count = len(unmapped_roots)
    unmapped_total = sum(unmapped_roots.values())

    report_path = OUTPUT / "test-report.txt"
    with report_path.open("w", encoding="utf-8") as handle:
        handle.write(f"characters={len(table)}\n")
        handle.write(f"unique_codes={len(duplicate_codes)}\n")
        handle.write(f"duplicate_code_groups={duplicate_count}\n")
        handle.write(f"characters_in_duplicate_groups={duplicate_items}\n")
        handle.write(f"unmapped_root_types={unmapped_count}\n")
        handle.write(f"unmapped_root_occurrences={unmapped_total}\n")
        handle.write("\nMost frequent unmapped roots:\n")
        for root, count in sorted(unmapped_roots.items(), key=lambda item: (-item[1], item[0]))[:100]:
            handle.write(f"{root}\t{count}\n")
        handle.write("\nDuplicate code examples:\n")
        for code, chars in sorted(duplicate_codes.items()):
            if len(chars) > 1:
                handle.write(f"{code}\t{''.join(chars)}\n")

    examples = ["整", "心", "佛", "旮", "旯"]
    example_path = OUTPUT / "examples.txt"
    with example_path.open("w", encoding="utf-8") as handle:
        for char in examples:
            roots = extract_roots(char, ids_map)
            root_codes = take_root_codes(char, roots)
            strokes, end_code = stroke_codes(char, GRAPHICS)
            code = "".join(root_codes + [end_code])
            handle.write(
                f"{char}\tIDS={clean_ids_sequence(ids_map.get(char, '?'))}\t"
                f"roots={' '.join(roots)}\troot_codes={''.join(root_codes)}\t"
                f"stroke_codes={''.join(strokes)}\tcode={code}\n"
            )


if __name__ == "__main__":
    main()
