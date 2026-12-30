"""유통기한 알림 작업. 임박한 로트를 찾아 알림 파일로 남긴다. 파일은 다른 도구가 가져가 메일로 보낸다."""
from pathlib import Path

from gogan.services import alerts
from gogan.util import timeutil


def run(conn, config, today=None):
    """임박한 로트를 찾는다. 있으면 outbox 폴더에 그날의 파일을 쓴다. (로트 목록, 파일 경로 또는 None)을 돌려준다."""
    today = today or timeutil.today()
    rows = alerts.expiring_lots(conn, today, config.expiry_warn_days)
    if not rows:
        return rows, None
    path = Path(config.outbox_dir) / f"expiry-{today.isoformat()}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(rows, today), encoding="utf-8")
    return rows, path


def render(rows, today):
    lines = [f"유통기한 임박 로트 ({today.isoformat()} 기준, {len(rows)}건)", ""]
    for row in rows:
        if row["days_left"] < 0:
            when = f"{-row['days_left']}일 지남"
        elif row["days_left"] == 0:
            when = "오늘까지"
        else:
            when = f"{row['days_left']}일 남음"
        lines.append(f"- {row['sku']} {row['name']} / 로트 {row['lot_no']} / {row['qty']:,}개 / {row['expires_on']} ({when})")
    return "\n".join(lines) + "\n"
