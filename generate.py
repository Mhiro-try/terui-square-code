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
    "R": ["生", "禾", "艮"],
    "A": ["丿", "彳", "彡"],
    "S": ["丶", "冫", "米", "卜", "占", "小", "少", "云", "乀"],
    "Z": ["人", "亻", "入", "八", "勹", "儿", "犭", "饣", "子", "令"],
    "X": ["大", "夫", "夭", "又", "久", "女", "马", "分", "羊", "夕", "矢", "交", "尧", "歹", "夲", "乂"],
    "T": ["口", "囗", "冂", "田", "回", "虫", "巾", "门", "皿", "鸟", "酉", "由", "中", "合", "佥", "可", "各"],
    "C": ["日", "曰", "白", "页", "昔", "曷"],
    "V": ["目", "罒", "且", "贝", "隹", "非", "青", "见", "⺝"],
    "U": ["手", "扌", "龵", "寸", "衤"],
    "I": ["心", "忄", "⺗", "月", "肉", "氵", "肖", "舟", "衣"],
    "O": ["攵", "夂", "辶", "止", "走", "歺", "阝", "火", "灬", "欠", "殳", "台", "厶"],
    "K": ["山", "屮", "出", "九"],
    "L": ["石", "立", "耳", "臣", "里"],
    "M": ["厂", "广", "疒", "宀", "尸", "穴", "冖", "几", "户", "方", "包", "皮", "匚", "区", "京", "鬼", "丬", "雨"],
    "B": ["刀", "刂", "ヒ", "弓", "斤", "匕", "戈", "⺈"],
    "N": ["力", "乃", "又力", "车", "牛"],
    "P": ["糸", "纟", "幺", "鱼", "羽"],
    "Y": ["言", "讠", "示", "者", "舌", "文"],
}

COMPONENT_ALIASES = {
    "コ": "T",
    "凵": "T",
    "⺆": "T",
    "㔾": "T",
    "卩": "T",
    "㠯": "T",
    "凸": "T",
    "凹": "T",
    "己": "T",
    "巳": "T",
    "了": "T",
    "𠂆": "M",
    "乚": "J",
    "𠃌": "J",
    "㇂": "J",
    "乛": "J",
    "𠃊": "J",
    "𠃍": "J",
    "㇇": "J",
    "㇉": "J",
    "㇁": "J",
    "㇈": "J",
    "𠄌": "J",
    "㇋": "J",
    "𡿨": "J",
    "𠃋": "J",
    "乙": "J",
    "𠄎": "J",
    "𠃑": "J",
    "㇀": "D",
}

ZONE_KEYS = {
    1: ("Q", "W", "E", "R"),
    2: ("A", "S", "Z", "X"),
    3: ("T", "C", "V"),
    4: ("U", "I", "O"),
    5: ("K", "L", "M"),
    6: ("B", "N", "P", "Y"),
}

STROKE_KEYS = {
    "D": "横",
    "F": "竖",
    "G": "撇",
    "H": "捺",
    "J": "折",
}

ROOT_KEY = {}
for key, roots in ROOTS.items():
    for root in roots:
        if root in ROOT_KEY:
            raise ValueError(f"Root {root!r} is assigned to multiple keys")
        ROOT_KEY[root] = key

for root, key in COMPONENT_ALIASES.items():
    if root in ROOT_KEY:
        raise ValueError(f"Root alias {root!r} conflicts with the root table")
    ROOT_KEY[root] = key

IDS_OPS = {
    **{chr(codepoint): 2 for codepoint in range(0x2FF0, 0x3000)},
    "⿲": 3,
    "⿳": 3,
}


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
    return sequence.strip()


def parse_ids(sequence):
    if not sequence or sequence in {"#", "?", "？"}:
        return None

    def parse_at(index):
        if index >= len(sequence):
            raise ValueError(f"Incomplete IDS: {sequence!r}")
        symbol = sequence[index]
        index += 1
        if symbol == "#":
            return None, index
        arity = IDS_OPS.get(symbol)
        if arity is None:
            return symbol, index
        children = []
        for _ in range(arity):
            child, index = parse_at(index)
            children.append(child)
        return (symbol, tuple(children)), index

    tree, end = parse_at(0)
    if end != len(sequence):
        raise ValueError(f"Unexpected trailing IDS data: {sequence!r}")
    return tree


def expand_component(component, ids_map, visited=frozenset()):
    if component is None:
        return []
    if isinstance(component, tuple):
        roots = []
        for child in component[1]:
            roots.extend(expand_component(child, ids_map, visited))
        return roots
    if component in ROOT_KEY:
        return [component]
    if component in visited:
        return [component]

    component_ids = clean_ids_sequence(ids_map.get(component, ""))
    if not component_ids or component_ids in {"#", "?", "？"}:
        return [component]
    nested = parse_ids(component_ids)
    if not isinstance(nested, tuple):
        return [component]
    return expand_component(nested, ids_map, visited | {component})


def extract_roots(char, ids_map):
    if char in ROOT_KEY:
        return [char]
    sequence = clean_ids_sequence(ids_map.get(char, ""))
    tree = parse_ids(sequence)
    if tree is None:
        return [char]
    return expand_component(tree, ids_map)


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


def take_root_codes(char, roots):
    if len(roots) >= 3:
        selected = [roots[0], roots[1], roots[-1]]
    else:
        selected = roots[:]
    codes = []
    for root in selected:
        key = ROOT_KEY.get(root)
        if key is None:
            raise ValueError(f"Unmapped component {root!r} in {char!r}")
        codes.append(key)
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
        writer = csv.DictWriter(
            handle,
            fieldnames=["char", "ids", "roots", "code"],
            delimiter="\t",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(table)

    full_code_path = BASE / "特瑞四角码.txt"
    with full_code_path.open("w", encoding="utf-8", newline="") as handle:
        for item in table:
            handle.write(f"{item['code']}\t{item['char']}\n")

    root_path = OUTPUT / "terui-root-table.tsv"
    with root_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["key", "zone", "role", "roots"])
        roots_by_key = {key: list(roots) for key, roots in ROOTS.items()}
        for root, key in COMPONENT_ALIASES.items():
            roots_by_key.setdefault(key, []).append(root)
        zone_by_key = {key: zone for zone, keys in ZONE_KEYS.items() for key in keys}
        key_order = [key for keys in ZONE_KEYS.values() for key in keys]
        key_order += list(STROKE_KEYS)
        for key in key_order:
            if key in STROKE_KEYS:
                writer.writerow([
                    key,
                    "识别码",
                    f"末笔{STROKE_KEYS[key]}",
                    " ".join(roots_by_key.get(key, [])) or "—",
                ])
            else:
                writer.writerow([
                    key,
                    f"{zone_by_key[key]}区",
                    "字根",
                    " ".join(roots_by_key[key]),
                ])

    keyboard_path = OUTPUT / "keyboard-layout.txt"
    with keyboard_path.open("w", encoding="utf-8", newline="") as handle:
        handle.write("特瑞四角码键盘映射（QWERTY键盘位置）\\n")
        handle.write("区号标出字根分区；D/F/G/H/J 为末笔识别/补位键，不属字根分区。\\n\\n")
        handle.write("        Q[1]  W[1]  E[1]  R[1]  T[3]  Y[6]  U[4]  I[4]  O[4]  P[6]\\n")
        handle.write("          A[2]  S[2]  D[*]  F[*]  G[*]  H[*]  J[*]  K[5]  L[5]\\n")
        handle.write("            Z[2]  X[2]  C[3]  V[3]  B[6]  N[6]  M[5]\\n\\n")
        handle.write("分区主题：1横竖基础  2撇捺基础  3口目框类  4手心动类  5山石厂类  6刀力糸言类\\n\\n")
        for zone, keys in ZONE_KEYS.items():
            handle.write(f"{zone}区\\t" + "  ".join(f"{key}: {' '.join(roots_by_key[key])}" for key in keys) + "\\n")
        handle.write("\\n末笔识别/补位键\\n")
        for key, stroke in STROKE_KEYS.items():
            handle.write(f"{key}\\t{stroke}\\n")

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
