import csv
import json
import re
from pathlib import Path


BASE = Path(__file__).resolve().parent
SOURCE = BASE / "sources"
OUTPUT = BASE / "output"

ROOTS = {
    "Q": ["一", "丷", "䒑"],
    "W": ["丨", "亅", "亠", "⺀", "二"],
    "E": ["十", "土", "士", "工", "王", "丁", "干", "丰", "正", "木", "艹", "钅", "古", "圭", "莫", "林", "廿", "卅", "卌", "廾"],
    "R": ["生", "禾", "艮", "三"],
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
    "乚": "B",
    "𠃌": "B",
    "㇂": "B",
    "乛": "B",
    "𠃊": "B",
    "𠃍": "B",
    "㇇": "B",
    "㇉": "B",
    "㇁": "B",
    "㇈": "B",
    "𠄌": "B",
    "㇋": "B",
    "𡿨": "B",
    "𠃋": "B",
    "乙": "B",
    "𠄎": "B",
    "𠃑": "B",
    "㇀": "Q",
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

KEYNAME_ROOTS = {
    "Q": "一",
    "W": "二",
    "E": "十",
    "R": "三",
    "A": "丿",
    "S": "丶",
    "Z": "人",
    "X": "大",
    "T": "口",
    "C": "日",
    "V": "目",
    "U": "手",
    "I": "心",
    "O": "止",
    "K": "山",
    "L": "石",
    "M": "厂",
    "B": "刀",
    "N": "力",
    "P": "糸",
    "Y": "言",
}

STRUCTURE_KEYS = {
    "左右": "D",
    "上下": "F",
    "杂合": "J",
}

RECOGNIZER_KEYS = {
    ("横", "左右"): "Q",
    ("横", "上下"): "W",
    ("横", "杂合"): "E",
    ("竖", "左右"): "R",
    ("竖", "上下"): "A",
    ("竖", "杂合"): "S",
    ("撇", "左右"): "Z",
    ("撇", "上下"): "X",
    ("撇", "杂合"): "T",
    ("捺", "左右"): "C",
    ("捺", "上下"): "V",
    ("捺", "杂合"): "U",
    ("折", "左右"): "I",
    ("折", "上下"): "O",
    ("折", "杂合"): "K",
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

if len(set(KEYNAME_ROOTS.values())) != len(KEYNAME_ROOTS):
    raise ValueError("Key-name roots must be unique")
if any(ROOT_KEY.get(root) != key for key, root in KEYNAME_ROOTS.items()):
    raise ValueError("Every key-name root must belong to its own key")
if set(ROOT_KEY.values()) & set(STROKE_KEYS):
    raise ValueError("Stroke keys cannot also be used as root keys")
if len(set(RECOGNIZER_KEYS.values())) != len(RECOGNIZER_KEYS):
    raise ValueError("Each end-stroke/structure pair must map to a unique key")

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
        raise ValueError("A stroke median must contain at least two points")
    sx, sy = points[0]
    ex, ey = points[-1]
    dx = ex - sx
    dy = ey - sy
    adx = abs(dx)
    ady = abs(dy)

    x_turn = sum(1 for i in range(1, len(points) - 1)
                  if (points[i][0] - points[i - 1][0]) * (points[i + 1][0] - points[i][0]) < 0)
    y_turn = sum(1 for i in range(1, len(points) - 1)
                  if (points[i][1] - points[i - 1][1]) * (points[i + 1][1] - points[i][1]) < 0)
    if adx >= 2 * ady:
        return "D"
    left_falling = dx < 0 and dy < 0 and adx >= 0.3 * ady
    if ady >= 2 * adx and not left_falling:
        return "F"
    if y_turn or x_turn > 1:
        return "J"
    if dx < 0 and dy < 0:
        return "G"
    if dx > 0 and dy < 0:
        return "H"
    if ady >= 2 * adx:
        return "F"
    return "J"


def stroke_codes(char, graphics):
    item = graphics.get(char)
    if not item:
        raise ValueError(f"No stroke data for {char!r}")
    medians = item.get("medians", [])
    codes = [classify_median(points) for points in medians]
    if not codes:
        raise ValueError(f"No stroke medians for {char!r}")
    return codes, codes[-1]


def structure_class(char, ids_map):
    tree = parse_ids(clean_ids_sequence(ids_map.get(char, "")))
    if not isinstance(tree, tuple):
        return "杂合"
    operator = tree[0]
    if operator in {"⿰", "⿲"}:
        return "左右"
    if operator in {"⿱", "⿳"}:
        return "上下"
    return "杂合"


def format_ids_tree(tree):
    if tree is None:
        return "?"
    if not isinstance(tree, tuple):
        return tree
    operator, children = tree
    return f"{operator}(" + ",".join(format_ids_tree(child) for child in children) + ")"


def describe_code(char, roots, root_codes, strokes, end_stroke, structure):
    if char in KEYNAME_ROOTS.values():
        return "键名字根：根键重复四次", f"{root_codes[0]}×4（键名字根{char}）"

    if len(roots) >= 4:
        selected = [
            f"{roots[0]}({root_codes[0]})",
            f"{roots[1]}({root_codes[1]})",
            f"{roots[2]}({root_codes[2]})",
            f"{roots[-1]}({root_codes[-1]})",
        ]
        omitted = roots[3:-1]
        explanation = " + ".join(selected)
        if omitted:
            explanation += f"；舍去中间根：{'、'.join(omitted)}"
        return "4根及以上：首三根+末根", explanation

    if len(roots) == 3:
        recognizer = RECOGNIZER_KEYS[(STROKE_KEYS[end_stroke], structure)]
        roots_text = " + ".join(
            f"{root}({key})" for root, key in zip(roots, root_codes)
        )
        return (
            "3根：三根+末笔×字型识别码",
            f"{roots_text} + 识别码[{STROKE_KEYS[end_stroke]}×{structure}]={recognizer}",
        )

    if len(roots) == 2:
        shape_key = STRUCTURE_KEYS[structure]
        roots_text = " + ".join(
            f"{root}({key})" for root, key in zip(roots, root_codes)
        )
        return (
            "2根：两根+末笔+字型",
            f"{roots_text} + 末笔{STROKE_KEYS[end_stroke]}({end_stroke})"
            f" + 字型{structure}({shape_key})",
        )

    first = strokes[0]
    second = strokes[1] if len(strokes) > 1 else strokes[-1]
    return (
        "1根：根+首笔+次笔+末笔",
        f"{roots[0]}({root_codes[0]}) + 首笔{STROKE_KEYS[first]}({first})"
        f" + 次笔{STROKE_KEYS[second]}({second})"
        f" + 末笔{STROKE_KEYS[end_stroke]}({end_stroke})",
    )


def encode_character(char, roots, ids_map, graphics):
    if not roots:
        raise ValueError(f"No decomposed roots for {char!r}")
    try:
        root_codes = [ROOT_KEY[root] for root in roots]
    except KeyError as error:
        raise ValueError(f"Unmapped component {error.args[0]!r} in {char!r}") from error

    if char in KEYNAME_ROOTS.values():
        return ROOT_KEY[char] * 4

    strokes, end_stroke = stroke_codes(char, graphics)
    structure = structure_class(char, ids_map)
    if len(roots) >= 4:
        code = root_codes[:3] + [root_codes[-1]]
    elif len(roots) == 3:
        final_key = RECOGNIZER_KEYS[(STROKE_KEYS[end_stroke], structure)]
        code = root_codes + [final_key]
    elif len(roots) == 2:
        code = root_codes + [end_stroke, STRUCTURE_KEYS[structure]]
    else:
        first = strokes[0]
        second = strokes[1] if len(strokes) > 1 else strokes[-1]
        code = [root_codes[0], first, second, end_stroke]

    if len(code) != 4:
        raise AssertionError(f"Internal error: {char!r} received {len(code)} codes")
    return "".join(code)


def render_keyboard_layout(roots_by_key):
    lines = [
        "特瑞四角码键盘映射（QWERTY键盘位置）",
        "区号标出字根分区；D/F/G/H/J 为末笔识别/补位键，不属字根分区。",
        "",
        "        Q[1]  W[1]  E[1]  R[1]  T[3]  Y[6]  U[4]  I[4]  O[4]  P[6]",
        "          A[2]  S[2]  D[*]  F[*]  G[*]  H[*]  J[*]  K[5]  L[5]",
        "            Z[2]  X[2]  C[3]  V[3]  B[6]  N[6]  M[5]",
        "",
        "分区主题：1横竖基础  2撇捺基础  3口目框类  4手心动类  5山石厂类  6刀力糸言类",
        "",
    ]
    for zone, keys in ZONE_KEYS.items():
        lines.append(
            f"{zone}区\t"
            + "  ".join(f"{key}: {' '.join(roots_by_key[key])}" for key in keys)
        )
    lines.extend(["", "末笔码"])
    lines.extend(f"{key}\t{stroke}" for key, stroke in STROKE_KEYS.items())
    lines.extend(["", "两根字时的字型码"])
    lines.extend(f"{shape}\t{key}" for shape, key in STRUCTURE_KEYS.items())
    lines.extend(["", "三根字时的末笔×字型识别码（第4码）"])
    lines.append("末笔\\字型\t左右\t上下\t杂合")
    for stroke in STROKE_KEYS.values():
        keys = [RECOGNIZER_KEYS[(stroke, shape)] for shape in ("左右", "上下", "杂合")]
        lines.append(f"{stroke}\t" + "\t".join(keys))
    return "\n".join(lines) + "\n"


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
    root_count_distribution = {}
    for char in first_3500:
        roots = extract_roots(char, ids_map)
        strokes, end_stroke = stroke_codes(char, GRAPHICS)
        structure = structure_class(char, ids_map)
        code = encode_character(char, roots, ids_map, GRAPHICS)
        if len(code) != 4 or not code.isascii() or not code.isalpha() or not code.isupper():
            raise ValueError(f"Invalid full code {code!r} for {char!r}")
        root_codes = [ROOT_KEY[root] for root in roots]
        ids_sequence = clean_ids_sequence(ids_map.get(char, ""))
        code_rule, code_explanation = describe_code(
            char, roots, root_codes, strokes, end_stroke, structure
        )
        table.append({
            "char": char,
            "ids": ids_sequence or "?",
            "ids_tree": format_ids_tree(parse_ids(ids_sequence)),
            "roots": " ".join(roots),
            "root_codes": "".join(root_codes),
            "root_count": len(roots),
            "stroke_codes": "".join(strokes),
            "last_stroke": STROKE_KEYS[end_stroke],
            "shape": structure,
            "code_rule": code_rule,
            "code_explanation": code_explanation,
            "code": code,
        })
        duplicate_codes.setdefault(code, []).append(char)
        root_count_distribution[len(roots)] = root_count_distribution.get(len(roots), 0) + 1
        for root in roots:
            if root not in ROOT_KEY:
                unmapped_roots[root] = unmapped_roots.get(root, 0) + 1

    code_path = OUTPUT / "terui-square-code-3500.tsv"
    with code_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "char",
                "ids",
                "ids_tree",
                "roots",
                "root_codes",
                "root_count",
                "stroke_codes",
                "last_stroke",
                "shape",
                "code_rule",
                "code_explanation",
                "code",
            ],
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
                root_role = "字根"
                if key in KEYNAME_ROOTS:
                    root_role += f"；键名字根{KEYNAME_ROOTS[key]}"
                writer.writerow([
                    key,
                    f"{zone_by_key[key]}区",
                    root_role,
                    " ".join(roots_by_key[key]),
                ])

    recognizer_path = OUTPUT / "recognizer-table.tsv"
    with recognizer_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["last_stroke", "shape", "recognizer_key"])
        for stroke in STROKE_KEYS:
            for shape in ("左右", "上下", "杂合"):
                writer.writerow([
                    STROKE_KEYS[stroke],
                    shape,
                    RECOGNIZER_KEYS[(STROKE_KEYS[stroke], shape)],
                ])
        writer.writerow([])
        writer.writerow(["two_root_shape", "key"])
        for shape, key in STRUCTURE_KEYS.items():
            writer.writerow([shape, key])

    keyboard_path = OUTPUT / "keyboard-layout.txt"
    keyboard_path.write_text(
        render_keyboard_layout(roots_by_key),
        encoding="utf-8",
        newline="",
    )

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
        handle.write("\nRoot-count distribution:\n")
        for count, amount in sorted(root_count_distribution.items()):
            handle.write(f"{count}\t{amount}\n")
        largest_duplicate = max(
            (len(chars) for chars in duplicate_codes.values()), default=0
        )
        handle.write(f"\nlargest_duplicate_group={largest_duplicate}\n")
        handle.write("\nMost frequent unmapped roots:\n")
        for root, count in sorted(unmapped_roots.items(), key=lambda item: (-item[1], item[0]))[:100]:
            handle.write(f"{root}\t{count}\n")
        handle.write("\nDuplicate code examples:\n")
        for code, chars in sorted(duplicate_codes.items()):
            if len(chars) > 1:
                handle.write(f"{code}\t{''.join(chars)}\n")

    examples = ["王", "整", "心", "佛", "旮", "旯", "于"]
    example_path = OUTPUT / "examples.txt"
    with example_path.open("w", encoding="utf-8") as handle:
        for char in examples:
            roots = extract_roots(char, ids_map)
            strokes, end_stroke = stroke_codes(char, GRAPHICS)
            structure = structure_class(char, ids_map)
            root_codes = [ROOT_KEY[root] for root in roots]
            code = encode_character(char, roots, ids_map, GRAPHICS)
            code_rule, code_explanation = describe_code(
                char, roots, root_codes, strokes, end_stroke, structure
            )
            ids_sequence = clean_ids_sequence(ids_map.get(char, ""))
            handle.write(
                f"{char}\tIDS={format_ids_tree(parse_ids(ids_sequence))}\t"
                f"roots={' '.join(roots)}\troot_codes={''.join(root_codes)}\t"
                f"root_count={len(roots)}\tstroke_codes={''.join(strokes)}\t"
                f"last_stroke={STROKE_KEYS[end_stroke]}\tshape={structure}\t"
                f"rule={code_rule}\twhy={code_explanation}\tcode={code}\n"
            )


if __name__ == "__main__":
    main()
