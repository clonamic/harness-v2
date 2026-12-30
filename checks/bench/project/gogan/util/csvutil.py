"""CSV 읽고 쓰기. 엑셀에서 저장한 파일(CP949, BOM 붙은 UTF-8)도 읽는다."""
import csv
import io
from pathlib import Path

ENCODINGS = ("utf-8-sig", "cp949")


def read_text(path):
    """파일을 글로 읽는다. UTF-8로 안 읽히면 CP949로 읽는다."""
    data = Path(path).read_bytes()
    for encoding in ENCODINGS:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"인코딩을 알 수 없는 파일이다: {path}")


def read_rows(path, required=()):
    """머리글이 있는 CSV를 딕셔너리 목록으로 읽는다. 머리글과 값의 앞뒤 공백은 뗀다.

    required에 적은 열이 없으면 ValueError를 낸다. 빈 줄은 건너뛴다.
    줄 번호(머리글이 1)는 "_line"에 담는다.
    """
    reader = csv.reader(io.StringIO(read_text(path)))
    try:
        headers = [name.strip() for name in next(reader)]
    except StopIteration:
        raise ValueError(f"빈 파일이다: {path}") from None
    missing = [name for name in required if name not in headers]
    if missing:
        raise ValueError(f"열이 없다: {', '.join(missing)}")
    rows = []
    for number, cells in enumerate(reader, start=2):
        if not any(cell.strip() for cell in cells):
            continue
        row = {name: (cells[i].strip() if i < len(cells) else "") for i, name in enumerate(headers)}
        row["_line"] = number
        rows.append(row)
    return rows


def write_rows(path, headers, rows):
    """딕셔너리나 목록의 행을 UTF-8 CSV로 쓴다. 쓴 행 수를 돌려준다."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        for row in rows:
            writer.writerow([row.get(name, "") for name in headers] if isinstance(row, dict) else list(row))
            count += 1
    return count


def to_csv_text(headers, rows):
    """파일 없이 CSV 글을 만든다."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow([row.get(name, "") for name in headers] if isinstance(row, dict) else list(row))
    return buffer.getvalue()
