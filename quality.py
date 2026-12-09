"""
Pemeriksaan kualitas data: (1) kueri SPARQL pada ontologi, (2) pemeriksaan silang
antar file sumber (JSON, routes.csv, stops.csv).
"""
import csv
import json
from pathlib import Path

import ontology as onto
from queries import KUALITAS

SRC = Path(__file__).resolve().parent / "data" / "source"


def _csv(name):
    with open(SRC / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def pemeriksaan_sparql():
    out = []
    for q in KUALITAS:
        rows = onto.run(q["sparql"], q["graph"])
        if q["ok_jika_kosong"]:
            status = "ok" if not rows else "perlu_perbaikan"
        else:
            status = "info" if rows else "ok"
        out.append({**q, "hasil": rows, "status": status})
    return out


def pemeriksaan_file():
    data = json.loads((SRC / "trans_manado.json").read_text(encoding="utf-8"))
    stops = _csv("trans_manado_stops.csv")
    routes = {r["route_id"]: r for r in _csv("trans_manado_routes.csv")}
    cek = []

    for r in data["routes"]:
        rid = r["route_id"]
        dari_routes = [s.strip() for s in routes[rid]["stop_sequence_names"].split(">")]
        cek.append({"judul": f"{rid}: urutan titik JSON sama dengan routes.csv",
                    "ok": dari_routes == r["stops"],
                    "detail": f"{len(r['stops'])} titik di JSON, {len(dari_routes)} di routes.csv"})
        baris = sorted((s for s in stops if s["route_id"] == rid), key=lambda s: int(s["stop_sequence"]))
        cek.append({"judul": f"{rid}: urutan titik stops.csv sama dengan JSON",
                    "ok": [s["stop_name"] for s in baris] == r["stops"],
                    "detail": f"{len(baris)} baris di stops.csv"})
        cek.append({"judul": f"{rid}: nomor urut 1..n tanpa lompatan",
                    "ok": [int(s["stop_sequence"]) for s in baris] == list(range(1, len(baris) + 1)),
                    "detail": ""})

    nama_unik = {s["stop_name"] for s in stops}
    cek.append({"judul": "Jumlah titik unik di ontologi sama dengan nama unik di stops.csv",
                "ok": len(nama_unik) == len(_titik_ontologi()),
                "detail": f"{len(nama_unik)} nama unik dari {len(stops)} baris"})

    kosong_koor = sum(1 for s in stops if not (s["latitude"] or "").strip() or not (s["longitude"] or "").strip())
    cek.append({"judul": "Kelengkapan koordinat (latitude/longitude)",
                "ok": kosong_koor == 0, "info": True,
                "detail": f"{kosong_koor} dari {len(stops)} baris belum punya koordinat (tidak dikarang)"})
    kosong_jadwal = sum(1 for s in stops if not (s["arrival_time"] or "").strip()
                        and not (s["departure_time"] or "").strip())
    cek.append({"judul": "Kelengkapan jadwal kedatangan/keberangkatan per titik",
                "ok": kosong_jadwal == 0, "info": True,
                "detail": f"{kosong_jadwal} dari {len(stops)} baris belum punya jadwal (tidak dikarang)"})
    return cek


def _titik_ontologi():
    from services import semua_titik
    return semua_titik()
