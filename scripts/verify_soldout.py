"""Verifikasi READ-ONLY: item + tanggal yang sekarang habis, dihitung dari item_pesanan."""
import json
import os
from datetime import date
from pathlib import Path

import pymysql
from dotenv import load_dotenv

load_dotenv(Path(r"C:\Users\akbar\champ\sabana-data\.env"))
c = pymysql.connect(host=os.environ["DB_HOST"], port=int(os.environ.get("DB_PORT", 4000)),
                    user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"],
                    database=os.environ["DB_NAME"], charset="utf8mb4",
                    cursorclass=pymysql.cursors.DictCursor)
PASANGAN = [("TND-07", "2026-12-05"), ("TND-03", "2026-12-12"),
            ("MSK-07", "2026-12-13"), ("FNT-01", "2026-12-19")]
out = []
with c.cursor() as cur:
    for id_alat, tgl in PASANGAN:
        cur.execute("""SELECT a.total_stok,
                              COALESCE(SUM(CASE WHEN p.id_pesanan IS NOT NULL THEN ip.jumlah_sewa ELSE 0 END),0) terpakai
                       FROM alat a
                       LEFT JOIN item_pesanan ip ON ip.id_alat = a.id_alat
                       LEFT JOIN pesanan p ON p.id_pesanan = ip.id_pesanan
                            AND p.status_sewa IN ('DIAJUKAN','DISIAPKAN','DIAMBIL')
                            AND %s BETWEEN p.tanggal_ambil AND p.tanggal_kembali
                       WHERE a.id_alat = %s
                       GROUP BY a.total_stok""", (tgl, id_alat))
        r = cur.fetchone()
        out.append({"alat": id_alat, "tanggal": tgl, "stok": int(r["total_stok"]),
                    "terpakai": int(r["terpakai"]), "sisa": int(r["total_stok"]) - int(r["terpakai"])})
print(json.dumps(out, ensure_ascii=False))
