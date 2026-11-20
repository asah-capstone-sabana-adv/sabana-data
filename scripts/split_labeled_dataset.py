"""Pembagian dataset berlabel pencocokan nama alat dan ekstraksi chat (Fitur 2.3).

Membaca katalog 48 alat langsung dari database live TiDB sabana_db, menyusun
pasangan pencocokan nama alat (864 baris) serta membagi dataset tersebut dan
750 chat WhatsApp sintetis menjadi kelompok train dan test (80:20) dengan
audit anti-leakage.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
from collections import defaultdict
from pathlib import Path

import pymysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]

PHRASE_VARIATIONS: dict[str, list[str]] = {
    "AKS-01": [
        "trekking pole", "trekpole", "treking pole", "tongkat gunung", "tongkat mendaki",
        "trekpol naturehike", "treking pole forclaz", "tongkat forclaz", "trekking pole teleskopik",
        "sewa tongkat jalan", "trekking pole sepasang", "trekking pol", "tongkat hiking", "trek pole",
    ],
    "AKS-02": [
        "sekop lipat", "sekop mini", "sekop survival", "sekop kecil camping", "sekop gali tanah",
        "sekop portable", "sekop multifungsi", "sekop lipat mini", "pacul kecil lipat", "sekop kemah",
    ],
    "AKS-03": [
        "kompas", "kompas bidik", "kompas orienteering", "kompas saku", "kompas penunjuk arah",
        "kompas prisma", "kompas militer", "sewa kompas", "kompas navigasi gunung", "kompas manual",
    ],
    "AKS-04": [
        "kacamata outdoor", "kacamata gorpcore", "kacamata sepeda", "kacamata uv", "kacamata trail",
        "sunglasses outdoor", "kacamata hitam gunung", "kacamata pelindung uv", "kacamata lari outdoor",
    ],
    "AKS-05": [
        "powerbank", "power bank outdoor", "pb 10000 mah", "powerbank 10.000", "pb kemping",
        "powerbank cas hp", "powerbank anti air", "power bank gunung", "baterai cadangan hp", "pb 10k",
    ],
    "CAR-01": [
        "carrier 70l", "carrier 80 liter", "carrier rei 75l", "tas gunung 80 liter", "tas carrier 85l",
        "keril rei 70", "tas keril 80l", "carrier besar 75 liter", "tas gunung ukuran besar",
        "ransel gunung 70 liter", "carier 75 ltr", "keril 85 liter rei", "carrier rei 80",
    ],
    "CAR-02": [
        "carrier 60l", "keril 60 liter", "tas carier 60l", "carier consina tarebi", "tas keril 60",
        "carrier rei admos 60", "carier cotrek 60l", "tas gunung 60 liter", "ransel consina 60",
        "carrier 60 literan", "keril tarebi", "carrier consina 60 liter", "tas carrier 60",
    ],
    "CAR-03": [
        "daypack", "tas daypack", "daypack 25l", "hydropack running", "tas lari gunung",
        "tas punggung 30 liter", "daypack kecil", "tas santai outdoor", "ransel kecil 25l",
        "daypack 30l", "tas hydropack", "daypack summit", "tas jalan santai",
    ],
    "CAR-04": [
        "raincover", "rain cover bag", "rain cover carier", "jas hujan tas", "sarung carrier",
        "cover tas gunung", "pelindung hujan tas", "raincover 60l", "raincover keril", "sarung keril",
    ],
    "FNT-01": [
        "kursi lipat mini", "kursi mini portable", "kursi mancing", "kursi kecil camping",
        "kursi duduk lipat", "kursi lipat tanpa sandaran", "kursi kemah mini", "kursi mini", "dingklik lipat",
    ],
    "FNT-02": [
        "kursi lipat sandaran", "kursi camping sandaran", "kursi santai lipat", "kursi kemping sedang",
        "kursi lipat size l", "kursi santai outdoor", "kursi lipat dhaulagiri", "kursi outdoor rebahan", "kursi lipat xxl",
    ],
    "FNT-03": [
        "meja lipat", "meja aluminium", "meja lipat camping", "meja portable alu", "meja kemping aluminium",
        "meja lipat ringan", "meja outdoor lipat", "meja gulung aluminium", "meja makan camping",
    ],
    "FNT-04": [
        "meja besi lipat", "meja rangka besi", "meja camping kuat", "meja lipat besar",
        "meja besi outdoor", "meja lipat kokoh", "meja kompor besi", "meja outdoor besi",
    ],
    "LMP-01": [
        "lampu tenda", "lentera tenda", "lampu gantung tenda", "lentera camping", "lampu led tenda",
        "lampu bohlam tenda", "lentera led", "lampu dalam tenda", "lampu gantung camping", "lampu kemah",
    ],
    "LMP-02": [
        "headlamp", "senter kepala", "head lamp", "senter jidat", "headlamp outdoor",
        "senter kepala led", "lampu kepala", "headlamp hiking", "senter gunung", "senter dahi",
    ],
    "MSK-01": [
        "nesting ds 200", "nesting ds200", "cooking set ds-200", "panci ds 200", "nesting kecil",
        "cooking set 2 orang", "panci masak camping ds200", "nesting isi 2", "alat masak ds200",
    ],
    "MSK-02": [
        "nesting ds 300", "nesting ds300", "cooking set ds-300", "panci ds 300", "nesting sedang",
        "alat masak ds300", "cooking set 4 orang", "panci camping ds300", "nesting teflon 300",
    ],
    "MSK-03": [
        "nesting ds 308", "cooking set ds308", "panci ketel ds 308", "nesting ada teko",
        "cooking set lengkap teko", "nesting ds-308", "panci teko camping", "alat masak ds308",
    ],
    "MSK-04": [
        "kompor mini", "kompor portable", "kompor kovar", "kompor gasmate", "kompor mawar",
        "kompor kotak mini", "kompor camping kecil", "kompor ultralight", "kompor gas mini",
    ],
    "MSK-05": [
        "kompor kotak", "kompor sedang 25x25", "kompor winngas", "kompor camping kotak",
        "kompor koper kotak", "kompor gas kotak", "kompor panggangan kotak", "kompor miyako camping",
    ],
    "MSK-06": [
        "grill pan", "panggangan bbq", "pan grill", "wajan panggangan", "alat bakar daging",
        "grill pan bulat", "panggangan sosis", "pan bbq camping", "wajan grill",
    ],
    "MSK-07": [
        "paket grill", "paket grill pan", "paket bbq camping", "sewa paket panggangan",
        "paket kompor plus pan grill", "set grill pan lengkap", "paket bakar bakar",
    ],
    "MSK-08": [
        "alat kukus", "kukusan nesting", "dandang mini", "alat kukus nasi outdoor",
        "kukusan camping", "alat nanak nasi nesting", "steamer nesting",
    ],
    "MSK-09": [
        "alat makan set", "sendok garpu camping", "set alat makan", "sendok lipat",
        "cutlery set outdoor", "sendok garpu outdoor", "alat makan portable",
    ],
    "MSK-10": [
        "gas refill", "isi ulang gas kaleng", "refill gas hicook", "gas kaleng isi ulang",
        "gas portable refill", "beli gas refill", "gas kaleng 230g refill",
    ],
    "MSK-11": [
        "gas baru", "gas kaleng baru", "gas kaleng segel", "gas hicook baru",
        "gas kaleng portable baru", "gas kaleng baru isi penuh", "tabung gas kaleng baru",
    ],
    "PKN-01": [
        "jaket polar", "jaket gunung waterproof", "jaket puffer", "jaket hangat gunung",
        "jaket winter gunung", "jaket polar tebal", "sewa jaket gunung", "jaket midlayer",
    ],
    "PKN-02": [
        "jaket windbreaker", "jaket cewek gunung", "jaket scuba", "jaket anak gunung",
        "jaket cewe outdoor", "jaket windproof wanita", "jaket parasut cewek",
    ],
    "PKN-03": [
        "celana gunung", "celana quickdry", "celana outdoor", "celana cargo gunung",
        "celana tracking", "celana cepat kering", "celana hiking pria", "celana sambung",
    ],
    "PKN-04": [
        "gaiter", "gaiter gunung", "pelindung sepatu pasir", "gaiter cover",
        "sarung sepatu pasir", "pelindung kerikil sepatu", "gaiters outdoor",
    ],
    "PKN-05": [
        "sarung tangan gunung", "glove polar", "sarung tangan polar", "sarung tangan anget",
        "sarung tangan windproof", "glove outdoor", "sarung tangan dingin",
    ],
    "PKN-06": [
        "topi rimba", "topi gunung", "topi bundar", "topi trail running",
        "topi mancing rimba", "topi outdoor lebar", "topi lapangan",
    ],
    "SLT-01": [
        "flysheet 3x3", "flysheet 3 x 3", "flaysit 3x3", "terpal 3x3", "flysheet kotak 3x3",
        "bivak 3x3", "flysit 3 meter", "tenda terpal 3x3", "canopy 3x3",
    ],
    "SLT-02": [
        "flysheet 3x4", "flysheet 3 x 4", "flaysit 3x4", "terpal 3x4", "flysheet ukuran 3x4",
        "flysit 3x4 meter", "kanopi 3x4", "atap terpal 3x4", "flysheet sedang 3x4",
    ],
    "SLT-03": [
        "flysheet hexagonal", "flysheet 4x6", "flysheet heksa 4x6", "terpal hexagonal",
        "flysheet besar 4x6", "flaysit hexagonal 4x6", "flysheet jumbo 4x6", "bivak hexagonal",
    ],
    "SLT-04": [
        "tiang flysheet", "tiang terpal", "tiang canopy", "tiang flysit 2 meter",
        "tongkat flysheet sepasang", "tiang tarp tent", "tiang penyangga flysheet", "pole flysheet",
    ],
    "SLT-05": [
        "hammock", "hamok", "ayunan gantung", "tempat tidur gantung", "hammock parasut",
        "hamok single", "hammock kemping", "tempat tidur pohon", "hammock santai",
    ],
    "SPT-01": [
        "sepatu gunung", "sepatu hiking", "sepatu karrimor", "sepatu rei", "sepatu cotrek",
        "sepatu trekking", "sepatu gunung waterproof", "sepatu boot hiking", "sepatu gunung pria", "sepatu outdoor",
    ],
    "TDR-01": [
        "sleeping bag", "sb polar", "sliping bag", "sleping bag", "kantung tidur",
        "sb standar", "sleeping bag tipis", "sb camping", "sleepingbag polar", "sb 1 orang",
    ],
    "TDR-02": [
        "sb bulu", "sleeping bag bulu", "sb polar bulu", "sleeping bag tebal", "sb anget",
        "sleeping bag polar tebel", "sb bulu tebal", "kantung tidur bulu", "sb anti dingin", "sliping bag bulu",
    ],
    "TDR-03": [
        "matras", "matras spon", "matras foil", "matras gulung", "matras cacing",
        "matras tenda", "alas tidur tenda", "matras alumunium foil", "matras camping", "karpet spon",
    ],
    "TND-01": [
        "tenda molucas 6", "tenda kapasitas 6", "tenda molucas", "wild shell mandala 6",
        "tenda 6 orang", "tenda dome kapasitas 6", "tenda besar molucas 6", "tenda mandala 6 orang",
    ],
    "TND-02": [
        "tenda borneo 6", "tenda java 6", "tenda go java 6", "tenda great outdoor 6 orang",
        "tenda kapasitas 6 borneo", "tenda dome borneo 6", "tenda 6 orang java", "tenda kemping 6p",
    ],
    "TND-03": [
        "tenda malano", "tenda malano 4.1", "tenda keluarga", "tenda hitam malano",
        "tenda arpenaz 4.1", "tenda ruang tamu", "tenda keluarga 4 orang", "tenda malano hitam",
    ],
    "TND-04": [
        "tenda borneo 4", "tenda java 4", "tenda kapasitas 4", "tenda tendaki 4", "tenda 4 orang",
        "tenda dome 4p", "tenda borneo 4 orang", "tenda tendaki borneo 4", "tenda java 4 orang",
        "tenda camping 4 orang", "tenda go borneo 4", "sewa tenda 4",
    ],
    "TND-05": [
        "tenda monodome 2", "tenda single layer", "tenda kapasitas 2", "tenda monodome",
        "tenda go monodome", "tenda 2 orang single layer", "tenda kecil 2 orang", "tenda mini 2p",
    ],
    "TND-06": [
        "tenda poluxx 2", "tenda java 2", "tenda double layer 2", "tenda frame alloy",
        "tenda kapasitas 2 orang", "tenda 2 orang double layer", "tenda poluxx alloy", "tenda tendaki 2p",
    ],
    "TND-07": [
        "tenda prisma", "tenda pramuka", "tenda regu", "tenda prisma pramuka", "tenda pleton mini",
        "tenda kapasitas 8 orang", "tenda kemah pramuka", "tenda prisma 8-10 orang", "tenda segitiga besar",
    ],
}


def load_live_catalog() -> dict[str, dict[str, str]]:
    """Ambil katalog alat dan kategori langsung dari database live TiDB sabana_db."""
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
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT a.id_alat, a.nama_alat, k.nama_kategori "
                "FROM alat a JOIN kategori k ON a.id_kategori = k.id_kategori "
                "ORDER BY a.id_alat"
            )
            rows = cur.fetchall()
    finally:
        conn.close()

    catalog = {
        r["id_alat"]: {
            "nama_alat": r["nama_alat"],
            "nama_kategori": r["nama_kategori"],
        }
        for r in rows
    }
    assert len(catalog) == 48, f"jumlah alat live harus 48, didapat {len(catalog)}"
    assert set(catalog.keys()) == set(PHRASE_VARIATIONS.keys()), "daftar id_alat katalog berbeda"
    return catalog


def build_tool_matching_rows(catalog: dict[str, dict[str, str]]) -> list[dict[str, object]]:
    """Susun 864 pasangan teks variasi chat dengan nama alat resmi dari TiDB live."""
    rng = random.Random(42)
    prefixes = ["sewa ", "mau sewa ", "ready ", "ada ", "booking "]
    rows: list[dict[str, object]] = []
    row_id = 1
    for id_alat in sorted(PHRASE_VARIATIONS.keys()):
        nama_resmi = catalog[id_alat]["nama_alat"]
        kategori = catalog[id_alat]["nama_kategori"]
        for phrase in PHRASE_VARIATIONS[id_alat]:
            rows.append({
                "id_pasangan": row_id,
                "teks_mentah_chat": phrase,
                "id_alat": id_alat,
                "nama_alat_resmi": nama_resmi,
                "kategori": kategori,
                "tipe_variasi": "nama_informal",
            })
            row_id += 1
            prefix = rng.choice(prefixes)
            rows.append({
                "id_pasangan": row_id,
                "teks_mentah_chat": prefix + phrase,
                "id_alat": id_alat,
                "nama_alat_resmi": nama_resmi,
                "kategori": kategori,
                "tipe_variasi": "kalimat_sewa",
            })
            row_id += 1
    return rows


PREFIX_SEWA = ("sewa ", "mau sewa ", "ready ", "ada ", "booking ")


def _core_phrase(text: str) -> str:
    """Buang awalan kalimat sewa supaya 'sewa X' dan 'X' dianggap satu contoh."""
    t = " ".join(str(text).lower().split())
    changed = True
    while changed:
        changed = False
        for pref in PREFIX_SEWA:
            if t.startswith(pref):
                t = t[len(pref):]
                changed = True
    return t.strip()


def split_tool_matching(rows: list[dict[str, object]]) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Bagi pasangan pencocokan nama alat per inti frasa, stratified per id_alat (80:20).

    Frasa yang sama dengan awalan berbeda ('X' dan 'sewa X') harus berada di sisi
    yang sama, kalau tidak model diuji dengan kalimat yang sudah dilihat.
    """
    rng = random.Random(42)
    groups: dict[tuple[str, str], list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[(str(row["id_alat"]), _core_phrase(row["teks_mentah_chat"]))].append(row)

    by_alat: dict[str, set[str]] = defaultdict(set)
    for (id_alat, core) in groups:
        by_alat[id_alat].add(core)

    train_rows: list[dict[str, object]] = []
    test_rows: list[dict[str, object]] = []
    for id_alat in sorted(by_alat.keys()):
        cores = sorted(by_alat[id_alat])
        rng.shuffle(cores)
        n_test = round(len(cores) * 0.2)
        test_cores = set(cores[:n_test])
        for core in cores:
            target_rows = test_rows if core in test_cores else train_rows
            split_name = "test" if core in test_cores else "train"
            for item in groups[(id_alat, core)]:
                copy_item = dict(item)
                copy_item["split"] = split_name
                target_rows.append(copy_item)

    train_rows.sort(key=lambda r: int(r["id_pasangan"]))
    test_rows.sort(key=lambda r: int(r["id_pasangan"]))
    return train_rows, test_rows


def split_chat_jsonl(
    chats: list[dict[str, object]],
    valid_names: set[str],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Bagi 750 chat WhatsApp secara stratified berdasarkan (kind, paruh_id) 80:20."""
    for c in chats:
        for item in c.get("order", {}).get("items", []):
            if item.get("catatan") == "tidak_ada":
                continue
            assert item["nama"] in valid_names, f"item di luar katalog live: {item['nama']} pada {c['id']}"

    rng = random.Random(42)
    strata: dict[tuple[str, str], list[dict[str, object]]] = defaultdict(list)
    for c in chats:
        num_id = int(str(c["id"]).split("-")[1])
        paruh = "akbar" if num_id <= 375 else "nopal"
        strata[(str(c["kind"]), paruh)].append(c)

    train_chats: list[dict[str, object]] = []
    test_chats: list[dict[str, object]] = []
    for key in sorted(strata.keys()):
        group = list(strata[key])
        n_test = round(len(group) * 0.2)
        indices = list(range(len(group)))
        rng.shuffle(indices)
        test_idx = set(indices[:n_test])
        for idx, chat in enumerate(group):
            if idx in test_idx:
                test_chats.append(chat)
            else:
                train_chats.append(chat)

    train_chats.sort(key=lambda c: int(str(c["id"]).split("-")[1]))
    test_chats.sort(key=lambda c: int(str(c["id"]).split("-")[1]))
    return train_chats, test_chats


def audit_splits(
    catalog: dict[str, dict[str, str]],
    all_rows: list[dict[str, object]],
    csv_train: list[dict[str, object]],
    csv_test: list[dict[str, object]],
    chat_train: list[dict[str, object]],
    chat_test: list[dict[str, object]],
) -> None:
    """Validasi anti-leakage dan kelengkapan seluruh 48 alat katalog live."""
    valid_names = {v["nama_alat"] for v in catalog.values()}

    # 1. Audit JSONL chat split
    assert len(chat_train) == 600, f"expected 600 train chats, got {len(chat_train)}"
    assert len(chat_test) == 150, f"expected 150 test chats, got {len(chat_test)}"
    assert len(chat_train) + len(chat_test) == 750

    train_ids = {c["id"] for c in chat_train}
    test_ids = {c["id"] for c in chat_test}
    assert not (train_ids & test_ids), "ID chat overlap antara train dan test"

    train_texts = {c["text"] for c in chat_train}
    test_texts = {c["text"] for c in chat_test}
    assert not (train_texts & test_texts), "Teks chat overlap antara train dan test"

    train_tools_in_chat = set()
    for c in chat_train:
        for item in c.get("order", {}).get("items", []):
            if item.get("catatan") != "tidak_ada":
                train_tools_in_chat.add(item["nama"])
    assert train_tools_in_chat == valid_names, "Tidak semua 48 alat hadir di chat train"

    # 2. Audit CSV pencocokan nama alat
    assert len(all_rows) == 864, f"expected 864 ground truth rows, got {len(all_rows)}"
    assert len(csv_train) + len(csv_test) == 864, "total baris pasangan harus 864"
    assert len(csv_test) >= 150, f"test terlalu kecil: {len(csv_test)} baris"

    csv_train_phrases = {r["teks_mentah_chat"] for r in csv_train}
    csv_test_phrases = {r["teks_mentah_chat"] for r in csv_test}
    assert len(csv_train_phrases) == len(csv_train), "Duplikasi teks di dataset_chat_train.csv"
    assert len(csv_test_phrases) == len(csv_test), "Duplikasi teks di dataset_chat_test.csv"
    assert not (csv_train_phrases & csv_test_phrases), "Teks overlap antara train dan test CSV"
    core_train = {(r["id_alat"], _core_phrase(r["teks_mentah_chat"])) for r in csv_train}
    core_test = {(r["id_alat"], _core_phrase(r["teks_mentah_chat"])) for r in csv_test}
    assert not (core_train & core_test), "Inti frasa yang sama muncul di train dan test"
    core_train = {(r["id_alat"], _core_phrase(r["teks_mentah_chat"])) for r in csv_train}
    core_test = {(r["id_alat"], _core_phrase(r["teks_mentah_chat"])) for r in csv_test}
    assert not (core_train & core_test), "Inti frasa yang sama muncul di train dan test"

    assert len({r["id_alat"] for r in csv_train}) == 48
    assert len({r["id_alat"] for r in csv_test}) == 48

    for r in all_rows:
        info = catalog[str(r["id_alat"])]
        assert r["nama_alat_resmi"] == info["nama_alat"]
        assert r["kategori"] == info["nama_kategori"]


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_jsonl(path: Path, records: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Split dataset berlabel Sabana (Fitur 2.3)")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "data" / "processed",
        help="Direktori keluaran hasil split",
    )
    args = parser.parse_args()
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    catalog = load_live_catalog()
    valid_names = {v["nama_alat"] for v in catalog.values()}

    all_rows = build_tool_matching_rows(catalog)
    csv_train, csv_test = split_tool_matching(all_rows)

    raw_chat_path = ROOT / "data" / "raw" / "chat_whatsapp_sintetis.jsonl"
    chats = [
        json.loads(line)
        for line in raw_chat_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    chat_train, chat_test = split_chat_jsonl(chats, valid_names)

    audit_splits(catalog, all_rows, csv_train, csv_test, chat_train, chat_test)

    write_csv(
        out_dir / "dataset_ground_truth_chat_sabana.csv",
        ["id_pasangan", "teks_mentah_chat", "id_alat", "nama_alat_resmi", "kategori", "tipe_variasi"],
        all_rows,
    )
    split_fields = [
        "id_pasangan", "teks_mentah_chat", "id_alat", "nama_alat_resmi", "kategori", "tipe_variasi", "split",
    ]
    write_csv(out_dir / "dataset_chat_train.csv", split_fields, csv_train)
    write_csv(out_dir / "dataset_chat_test.csv", split_fields, csv_test)
    write_jsonl(out_dir / "chat_whatsapp_train.jsonl", chat_train)
    write_jsonl(out_dir / "chat_whatsapp_test.jsonl", chat_test)

    train_kinds = {k: sum(1 for c in chat_train if c["kind"] == k) for k in ("format_toko", "casual")}
    test_kinds = {k: sum(1 for c in chat_test if c["kind"] == k) for k in ("format_toko", "casual")}
    print(f"Katalog live TiDB: {len(catalog)} alat")
    print(f"Tool matching CSV: total={len(all_rows)}, train={len(csv_train)}, test={len(csv_test)}, overlap=0")
    print(f"Chat JSONL train={len(chat_train)} {train_kinds}, test={len(chat_test)} {test_kinds}, overlap=0")


if __name__ == "__main__":
    main()
