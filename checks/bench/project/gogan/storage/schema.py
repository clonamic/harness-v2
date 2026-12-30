"""처음 만들 때의 표(버전 1). 그 뒤에 바뀐 것은 migrations.py에 단계로 쌓는다. 여기는 고치지 않는다."""

BASE = """
CREATE TABLE suppliers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    lead_days INTEGER NOT NULL DEFAULT 3,
    contact TEXT NOT NULL DEFAULT ''
);

CREATE TABLE items (
    sku TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    unit TEXT NOT NULL DEFAULT 'EA',
    pack_size INTEGER NOT NULL DEFAULT 1,
    reorder_point INTEGER NOT NULL DEFAULT 0,
    reorder_qty INTEGER NOT NULL DEFAULT 0,
    supplier_id INTEGER REFERENCES suppliers(id),
    unit_cost INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT NOT NULL REFERENCES items(sku),
    kind TEXT NOT NULL CHECK (kind IN ('in', 'out', 'adjust')),
    qty INTEGER NOT NULL,
    occurred_at TEXT NOT NULL,
    ref TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT ''
);

CREATE INDEX movements_by_sku ON movements (sku, occurred_at);
CREATE INDEX movements_by_time ON movements (occurred_at);
"""
