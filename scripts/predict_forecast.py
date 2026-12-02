# Ramalan 4 pekan dari outputs/model/model_forecast.json, tanpa scikit-learn.
# Dipakai sebagai acuan implementasi backend dan sebagai cek bahwa JSON model sama dengan forecast.json.

import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def prediksi(spec, baris):
    z = [(baris[f] - m) / s for f, m, s in zip(spec["features"], spec["mean"], spec["scale"])]
    return sum(a * b for a, b in zip(z, spec["coef"])) + spec["intercept"]


def adalah_pekan_17_agustus(senin):
    return int(any((senin + timedelta(days=i)).month == 8 and (senin + timedelta(days=i)).day == 17 for i in range(7)))


def ramal(model):
    anchor = date.fromisoformat(model["anchor"])
    senin = date.fromisoformat(model["pekan_terakhir_data"])
    hist_u = list(model["unit_riwayat_terakhir"])
    hist_r = list(model["pendapatan_riwayat_terakhir"])
    t_rev = model["pendapatan_t_terakhir"]
    hasil = []
    for h in range(1, 5):
        senin += timedelta(weeks=1)
        kal = model["kalender_bulanan"][str(senin.month)]
        t_week = (senin - anchor).days / 7.0
        is17 = adalah_pekan_17_agustus(senin)

        fitur = {**kal, "is17": is17, "lag1": hist_u[-1], "ma4": sum(hist_u[-4:]) / 4}
        for k in range(1, 5):
            fitur[f"w_sin{k}"] = math.sin(2 * math.pi * k * t_week / model["year_weeks"])
            fitur[f"w_cos{k}"] = math.cos(2 * math.pi * k * t_week / model["year_weeks"])
        unit = prediksi(model["unit"], fitur)
        lo, hi = model["unit_interval_90"][str(h)]

        t = t_rev + h
        frev = {"is17": is17, "jumlah_hari_libur": kal["jumlah_hari_libur"],
                "is_musim_pendakian": kal["is_musim_pendakian"],
                "lag1": hist_r[-1], "ma4": sum(hist_r[-4:]) / 4}
        for k in (1, 2):
            frev[f"sin{k}"] = math.sin(2 * math.pi * k * t / 52)
            frev[f"cos{k}"] = math.cos(2 * math.pi * k * t / 52)
        pend = prediksi(model["pendapatan"], frev)
        rlo, rhi = model["pendapatan_interval_90"]

        hasil.append({
            "minggu": senin.isoformat(),
            "unit": round(unit), "unit_bawah": round(max(0.0, unit + lo)), "unit_atas": round(unit + hi),
            "pendapatan": round(pend), "pendapatan_bawah": max(0, round(pend + rlo)), "pendapatan_atas": round(pend + rhi),
        })
        hist_u.append(unit)
        hist_r.append(pend)
    return hasil


def main():
    model = json.loads((ROOT / "outputs" / "model" / "model_forecast.json").read_text(encoding="utf-8"))
    hasil = ramal(model)
    if "--cek" in sys.argv:
        acuan = json.loads((ROOT / "outputs" / "forecast.json").read_text(encoding="utf-8"))["minggu"]
        assert len(acuan) == len(hasil)
        for a, b in zip(acuan, hasil):
            assert a["minggu"] == b["minggu"], (a["minggu"], b["minggu"])
            for k in ("unit", "unit_bawah", "unit_atas"):
                assert abs(a[k] - b[k]) <= 1, (a["minggu"], k, a[k], b[k])
            for k in ("pendapatan", "pendapatan_bawah", "pendapatan_atas"):
                assert abs(a[k] - b[k]) <= 1, (a["minggu"], k, a[k], b[k])
        print("OK: ramalan dari model_forecast.json sama dengan forecast.json")
    print(json.dumps(hasil, indent=2))


if __name__ == "__main__":
    main()
