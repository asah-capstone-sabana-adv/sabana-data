"""Ekspor skema sabana_db dari TiDB live. Mencetak JSON ke stdout.

Sumber kebenaran = database, bukan skrip lama. Tidak mencetak kredensial.
"""

import json
import os
from datetime import datetime
from pathlib import Path

import pymysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

conn = pymysql.connect(
    host=os.environ["DB_HOST"],
    port=int(os.environ.get("DB_PORT", 4000)),
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    database=os.environ["DB_NAME"],
    charset="utf8mb4",
    cursorclass=pymysql.cursors.DictCursor,
)

TABLES = [
    "kategori", "alat", "pelanggan", "pesanan", "item_pesanan",
    "jaminan", "pengeluaran", "rekap_harian_stok", "pegawai",
    "riwayat_status",
]

with conn.cursor() as cur:
    cur.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = DATABASE() ORDER BY table_name"
    )
    live = [r["table_name"] for r in cur.fetchall()]
    if sorted(live) != sorted(TABLES):
        raise SystemExit(f"skema live beda: {sorted(live)}")

    ddl, columns, counts = [], {}, {}
    for t in TABLES:
        cur.execute(f"SHOW CREATE TABLE `{t}`")
        ddl.append(list(cur.fetchone().values())[1])
        cur.execute(
            "SELECT column_name, column_type, is_nullable, column_default, column_key, extra "
            "FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = %s "
            "ORDER BY ordinal_position",
            (t,),
        )
        columns[t] = cur.fetchall()
        cur.execute(f"SELECT COUNT(*) AS n FROM `{t}`")
        counts[t] = cur.fetchone()["n"]

    cur.execute(
        "SELECT table_name, column_name, referenced_table_name, referenced_column_name "
        "FROM information_schema.key_column_usage "
        "WHERE table_schema = DATABASE() AND referenced_table_name IS NOT NULL "
        "ORDER BY table_name, constraint_name, ordinal_position"
    )
    fks = cur.fetchall()

stamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")

print(json.dumps({
    "stamp": stamp,
    "tables": TABLES,
    "ddl": ddl,
    "columns": {t: [{k: (None if v is None else str(v)) for k, v in c.items()} for c in columns[t]] for t in TABLES},
    "counts": counts,
    "fks": fks,
}, ensure_ascii=False))
