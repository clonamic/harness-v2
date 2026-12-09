"""터미널에 글을 맞춰 찍는 도구. 한글은 두 칸으로 센다."""
import unicodedata


def width(text):
    """터미널에서 차지하는 칸 수."""
    return sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in str(text))


def pad(text, size, align="left"):
    """size칸이 되게 빈칸을 붙인다. 넘치면 그대로 둔다."""
    text = str(text)
    gap = max(size - width(text), 0)
    if align == "right":
        return " " * gap + text
    return text + " " * gap


def truncate(text, size, marker="…"):
    """size칸을 넘으면 자르고 표시를 붙인다."""
    text = str(text)
    if width(text) <= size:
        return text
    out, used = [], width(marker)
    for char in text:
        step = width(char)
        if used + step > size:
            break
        out.append(char)
        used += step
    return "".join(out) + marker


def render_table(headers, rows, align=None, max_width=40):
    """머리글과 행을 표로 만든다. align은 열마다 "left"나 "right"다. 숫자 열은 알아서 오른쪽에 붙인다."""
    rows = [[truncate("" if cell is None else cell, max_width) for cell in row] for row in rows]
    count = len(headers)
    if align is None:
        align = []
        for index in range(count):
            cells = [row[index] for row in rows if row[index] != ""]
            numeric = bool(cells) and all(_looks_numeric(cell) for cell in cells)
            align.append("right" if numeric else "left")
    sizes = [max([width(headers[i])] + [width(row[i]) for row in rows]) for i in range(count)]
    lines = ["  ".join(pad(headers[i], sizes[i], align[i]) for i in range(count)).rstrip()]
    lines.append("  ".join("-" * sizes[i] for i in range(count)))
    for row in rows:
        lines.append("  ".join(pad(row[i], sizes[i], align[i]) for i in range(count)).rstrip())
    return "\n".join(lines)


def _looks_numeric(cell):
    cleaned = str(cell).replace(",", "").replace("원", "").replace("-", "").replace("+", "").strip()
    return cleaned.isdigit()


def plural_count(count, noun):
    """ "3건", "0건"처럼 수와 단위를 붙인다."""
    return f"{count:,}{noun}"


def join_nonempty(parts, separator=", "):
    return separator.join(str(part) for part in parts if part not in (None, ""))
