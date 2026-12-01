"""Terbitkan ramalan dari outputs/forecast.json ke tabel forecast_mingguan."""

from __future__ import annotations

import argparse
import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path

import pymysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def connect():
    """Buka koneksi ke TiDB memakai kredensial dari .env."""
    load_dotenv(ROOT / ".env")
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", 4000)),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        charset="utf8mb4",
        autocommit=False,
    )


def baca(path: Path) -> dict:
    """Muat berkas ramalan dan periksa kolom wajibnya."""
    data = json.loads(path.read_text(encoding="utf-8"))
    wajib = {"skema_versi", "model_unit", "minggu"}
    assert wajib <= data.keys(), f"kunci hilang: {wajib - data.keys()}"
    assert len(data["minggu"]) == 4, f"harus 4 pekan, dapat {len(data['minggu'])}"
    for m in data["minggu"]:
        for k in ("minggu", "unit", "unit_bawah", "unit_atas",
                  "pendapatan", "pendapatan_bawah", "pendapatan_atas"):
            assert k in m, f"kolom {k} hilang pada pekan {m.get('minggu')}"
        assert m["unit_bawah"] <= m["unit"] <= m["unit_atas"], f"interval unit tidak urut: {m['minggu']}"
        assert m["pendapatan_bawah"] <= m["pendapatan"] <= m["pendapatan_atas"], f"interval pendapatan tidak urut: {m['minggu']}"
    return data


def main() -> None:
    p = argparse.ArgumentParser(description="Terbitkan ramalan mingguan ke tabel forecast_mingguan")
    p.add_argument("--file", type=Path, default=ROOT / "outputs" / "forecast.json")
    p.add_argument("--apply", action="store_true", help="tulis ke database")
    args = p.parse_args()

    data = baca(args.file)
    model = data["model_unit"]
    dihitung = datetime.fromisoformat(data["dibuat_pada"]).replace(tzinfo=None)
    rows = []
    for i, m in enumerate(data["minggu"], start=1):
        mulai = date.fromisoformat(m["minggu"])
        rows.append((data["skema_versi"], model, i, mulai, mulai + timedelta(days=6),
                     m["unit"], m["unit_bawah"], m["unit_atas"],
                     m["pendapatan"], m["pendapatan_bawah"], m["pendapatan_atas"], dihitung))

    print(f"model: {model} | dihitung: {dihitung:%Y-%m-%d %H:%M}")
    for r in rows:
        print(f"  h{r[2]} {r[3]} s/d {r[4]} | unit {r[5]} [{r[6]}; {r[7]}] | Rp {r[8]:,.0f}")

    if not args.apply:
        print("DRY_RUN: 0 baris ditulis")
        return

    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO forecast_mingguan
                   (versi_skema, model, horizon, pekan_mulai, pekan_selesai,
                    unit_ramalan, unit_bawah, unit_atas,
                    pendapatan_ramalan, pendapatan_bawah, pendapatan_atas, dihitung_pada)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                   ON DUPLICATE KEY UPDATE
                     versi_skema=VALUES(versi_skema), horizon=VALUES(horizon),
                     pekan_selesai=VALUES(pekan_selesai),
                     unit_ramalan=VALUES(unit_ramalan), unit_bawah=VALUES(unit_bawah), unit_atas=VALUES(unit_atas),
                     pendapatan_ramalan=VALUES(pendapatan_ramalan),
                     pendapatan_bawah=VALUES(pendapatan_bawah), pendapatan_atas=VALUES(pendapatan_atas),
                     dihitung_pada=VALUES(dihitung_pada)""",
                rows,
            )
            pekan = tuple(r[3] for r in rows)
            cur.execute(
                "DELETE FROM forecast_mingguan WHERE model=%s AND pekan_mulai NOT IN (%s,%s,%s,%s)",
                (model, *pekan),
            )
            conn.commit()
            cur.execute("SELECT COUNT(*), MIN(pekan_mulai), MAX(pekan_mulai) FROM forecast_mingguan")
            print("DB:", cur.fetchone())
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
