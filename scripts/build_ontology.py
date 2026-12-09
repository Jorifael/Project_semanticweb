"""
Membangun ontologi OWL (RDF/XML) dari dataset Trans Manado.

Sumber : data/source/trans_manado.json, trans_manado_stops.csv, trans_manado_routes.csv
Keluaran: data/trans_manado.owl

Jalankan dari folder proyek:
    python scripts/build_ontology.py

Skrip ini hanya memakai pustaka standar Python. Setiap kali dataset diperbarui
(misalnya kolom latitude/longitude di trans_manado_stops.csv sudah diisi),
jalankan ulang skrip ini lalu restart aplikasi.

Aturan: nama titik TIDAK diubah, urutan titik dipertahankan, tidak ada data yang
dikarang. Kolom yang kosong (koordinat, jadwal) tidak dibuatkan nilai.
"""
import csv
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "source"
OUT = ROOT / "data" / "trans_manado.owl"

BASE = "http://example.org/transmanado#"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
OWL = "http://www.w3.org/2002/07/owl#"
XSD = "http://www.w3.org/2001/XMLSchema#"


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def read_csv(path: Path):
    # utf-8-sig membuang BOM di awal file
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


# --------------------------------------------------------------------------
# 1. Baca dan validasi dataset
# --------------------------------------------------------------------------
def load_dataset():
    data = json.loads((SRC / "trans_manado.json").read_text(encoding="utf-8"))
    stops_rows = read_csv(SRC / "trans_manado_stops.csv")
    routes_rows = {r["route_id"]: r for r in read_csv(SRC / "trans_manado_routes.csv")}

    routes = OrderedDict()
    for r in data["routes"]:
        rid = r["route_id"]
        csv_names = [s.strip() for s in routes_rows[rid]["stop_sequence_names"].split(">")]
        if csv_names != r["stops"]:
            sys.exit(f"[GAGAL] Urutan titik {rid} di JSON dan routes.csv berbeda")
        rows = sorted((s for s in stops_rows if s["route_id"] == rid),
                      key=lambda s: int(s["stop_sequence"]))
        if [s["stop_name"] for s in rows] != r["stops"]:
            sys.exit(f"[GAGAL] Urutan titik {rid} di JSON dan stops.csv berbeda")
        if r["stops"][0] != r["origin"] or r["stops"][-1] != r["destination"]:
            sys.exit(f"[GAGAL] Titik awal/akhir {rid} tidak sama dengan origin/destination")
        routes[rid] = {"meta": r, "rows": rows}
    return data, routes


# --------------------------------------------------------------------------
# 2. Penulis RDF/XML sederhana
# --------------------------------------------------------------------------
def u(name):
    return BASE + name


class Writer:
    def __init__(self):
        self.parts = []

    def add(self, s):
        self.parts.append(s)

    def lit(self, prop, value, dtype="string", lang=None):
        v = escape(str(value))
        if lang:
            return f'    <{prop} xml:lang="{lang}">{v}</{prop}>\n'
        return f'    <{prop} rdf:datatype="{XSD}{dtype}">{v}</{prop}>\n'

    def ref(self, prop, target_uri):
        return f"    <{prop} rdf:resource={quoteattr(target_uri)}/>\n"

    def label(self, text):
        return f'    <rdfs:label xml:lang="id">{escape(text)}</rdfs:label>\n'


CLASSES = [
    # nama, label, induk, komentar
    ("SimpulTransportasi", "Simpul Transportasi", None,
     "Lokasi tempat penumpang naik/turun atau berpindah dalam jaringan."),
    ("TitikPemberhentian", "Titik Pemberhentian", "SimpulTransportasi",
     "Titik pemberhentian bus Trans Manado. Tidak otomatis berarti shelter fisik permanen."),
    ("Terminal", "Terminal", "TitikPemberhentian", "Titik pemberhentian berupa terminal."),
    ("Bandara", "Bandara", "TitikPemberhentian", "Titik pemberhentian berupa bandara."),
    ("TitikUjungKoridor", "Titik Ujung Koridor", "TitikPemberhentian",
     "Titik awal atau titik akhir sebuah koridor (disimpulkan dari range titikAwal/titikAkhir)."),
    ("Koridor", "Koridor", None, "Koridor/rute layanan bus."),
    ("Moda", "Moda Transportasi", None, "Jenis moda angkutan."),
    ("PosisiTitik", "Posisi Titik pada Koridor", None,
     "Kemunculan sebuah titik pada urutan tertentu di sebuah koridor (baris di stops.csv)."),
    ("SumberData", "Sumber Data", None, "Publikasi yang menjadi rujukan dataset."),
]

OBJ_PROPS = [
    # nama, label, domain, range, inverse, sub-property-of, karakteristik
    ("dilayaniOleh", "dilayani oleh", "TitikPemberhentian", "Koridor", "melayaniTitik", None, []),
    ("melayaniTitik", "melayani titik", "Koridor", "TitikPemberhentian", "dilayaniOleh", None, []),
    ("titikAwal", "titik awal", "Koridor", "TitikUjungKoridor", None, None, []),
    ("titikAkhir", "titik akhir", "Koridor", "TitikUjungKoridor", None, None, []),
    ("berikutnya", "titik berikutnya", "TitikPemberhentian", "TitikPemberhentian",
     "sebelumnya", "terhubungDengan", []),
    ("sebelumnya", "titik sebelumnya", "TitikPemberhentian", "TitikPemberhentian",
     "berikutnya", None, []),
    ("terhubungDengan", "terhubung dengan", "TitikPemberhentian", "TitikPemberhentian",
     None, None, ["TransitiveProperty", "SymmetricProperty"]),
    ("menggunakanModa", "menggunakan moda", "Koridor", "Moda", None, None, []),
    ("titikPada", "titik pada", "PosisiTitik", "TitikPemberhentian", None, None, []),
    ("koridorPada", "koridor pada", "PosisiTitik", "Koridor", None, None, []),
]

DATA_PROPS = [
    # nama, label, domain, tipe
    ("namaTitik", "nama titik", "TitikPemberhentian", "string"),
    ("kodeTitik", "kode titik", "PosisiTitik", "string"),
    ("urutan", "urutan pada koridor", "PosisiTitik", "integer"),
    ("kodeKoridor", "kode koridor", "Koridor", "string"),
    ("namaKoridor", "nama koridor", "Koridor", "string"),
    ("headwayMenit", "headway (menit)", "Koridor", "decimal"),
    ("jamOperasional", "jam operasional", "Koridor", "string"),
    ("latitude", "latitude", "TitikPemberhentian", "decimal"),
    ("longitude", "longitude", "TitikPemberhentian", "decimal"),
    ("judulSumber", "judul sumber", "SumberData", "string"),
    ("penerbitSumber", "penerbit sumber", "SumberData", "string"),
    ("urlSumber", "url sumber", "SumberData", "string"),
]


def build():
    data, routes = load_dataset()
    w = Writer()
    w.add('<?xml version="1.0" encoding="UTF-8"?>\n')
    w.add(
        f'<rdf:RDF xmlns="{BASE}" xml:base="http://example.org/transmanado" '
        f'xmlns:rdf="{RDF}" xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#" '
        f'xmlns:owl="{OWL}" xmlns:xsd="{XSD}">\n'
    )
    w.add(
        f'  <owl:Ontology rdf:about="http://example.org/transmanado">\n'
        f'    <rdfs:label xml:lang="id">Ontologi Trans Manado</rdfs:label>\n'
        f'    <rdfs:comment xml:lang="id">Dibangun dari Dataset Awal Trans Manado v{escape(data["version"])} '
        f'({escape(data["updated_at"])}). Bukan GTFS dan bukan data real-time.</rdfs:comment>\n'
        f'  </owl:Ontology>\n\n'
    )

    # --- Kelas
    for name, label, parent, comment in CLASSES:
        s = f'  <owl:Class rdf:about="{u(name)}">\n' + w.label(label)
        s += f'    <rdfs:comment xml:lang="id">{escape(comment)}</rdfs:comment>\n'
        if parent:
            s += w.ref("rdfs:subClassOf", u(parent))
        s += "  </owl:Class>\n\n"
        w.add(s)

    # --- Object property
    for name, label, dom, rng, inv, sub, chars in OBJ_PROPS:
        s = f'  <owl:ObjectProperty rdf:about="{u(name)}">\n' + w.label(label)
        for c in chars:
            s += f'    <rdf:type rdf:resource="{OWL}{c}"/>\n'
        s += w.ref("rdfs:domain", u(dom)) + w.ref("rdfs:range", u(rng))
        if inv:
            s += w.ref("owl:inverseOf", u(inv))
        if sub:
            s += w.ref("rdfs:subPropertyOf", u(sub))
        s += "  </owl:ObjectProperty>\n\n"
        w.add(s)

    # --- Datatype property
    for name, label, dom, dtype in DATA_PROPS:
        s = f'  <owl:DatatypeProperty rdf:about="{u(name)}">\n' + w.label(label)
        s += w.ref("rdfs:domain", u(dom))
        s += f'    <rdfs:range rdf:resource="{XSD}{dtype}"/>\n'
        s += "  </owl:DatatypeProperty>\n\n"
        w.add(s)

    # --- Individu: Moda
    w.add(
        f'  <owl:NamedIndividual rdf:about="{u("Bus")}">\n'
        f'    <rdf:type rdf:resource="{u("Moda")}"/>\n' + w.label("Bus Trans Manado") +
        "  </owl:NamedIndividual>\n\n"
    )

    # --- Individu: titik unik (digabung berdasarkan nama persis)
    stops = OrderedDict()  # nama -> {"slug", "type", "routes": [(rid, seq)], "next": set()}
    for rid, info in routes.items():
        names = [r["stop_name"] for r in info["rows"]]
        for i, row in enumerate(info["rows"]):
            nm = row["stop_name"]
            st = stops.setdefault(nm, {"slug": slugify(nm), "routes": [], "next": [],
                                       "lat": None, "lon": None})
            st["routes"].append(rid)
            if i + 1 < len(names) and names[i + 1] not in st["next"]:
                st["next"].append(names[i + 1])
            if row.get("latitude") and row.get("longitude"):
                st["lat"], st["lon"] = row["latitude"].strip(), row["longitude"].strip()
    slugs = [s["slug"] for s in stops.values()]
    if len(slugs) != len(set(slugs)):
        sys.exit("[GAGAL] Ada dua nama titik berbeda dengan slug yang sama")

    for nm, st in stops.items():
        if nm.startswith("Terminal "):
            cls = "Terminal"
        elif nm.startswith("Bandara "):
            cls = "Bandara"
        else:
            cls = "TitikPemberhentian"
        s = (f'  <owl:NamedIndividual rdf:about="{u(st["slug"])}">\n'
             f'    <rdf:type rdf:resource="{u(cls)}"/>\n' + w.label(nm) + w.lit("namaTitik", nm))
        for rid in st["routes"]:
            s += w.ref("dilayaniOleh", u(rid))
        for nxt in st["next"]:
            s += w.ref("berikutnya", u(stops[nxt]["slug"]))
        if st["lat"] and st["lon"]:
            s += w.lit("latitude", st["lat"], "decimal") + w.lit("longitude", st["lon"], "decimal")
        s += "  </owl:NamedIndividual>\n\n"
        w.add(s)

    # --- Individu: koridor
    for rid, info in routes.items():
        m = info["meta"]
        s = (f'  <owl:NamedIndividual rdf:about="{u(rid)}">\n'
             f'    <rdf:type rdf:resource="{u("Koridor")}"/>\n' + w.label(m["route_name"]) +
             w.lit("kodeKoridor", rid) + w.lit("namaKoridor", m["route_name"]) +
             w.lit("headwayMenit", m["headway_minutes"], "decimal") +
             w.lit("jamOperasional", m["operating_hours"]) +
             w.ref("titikAwal", u(stops[m["origin"]]["slug"])) +
             w.ref("titikAkhir", u(stops[m["destination"]]["slug"])) +
             w.ref("menggunakanModa", u("Bus")) +
             "  </owl:NamedIndividual>\n\n")
        w.add(s)

    # --- Individu: posisi titik (satu per baris stops.csv)
    n_pos = 0
    for rid, info in routes.items():
        for row in info["rows"]:
            n_pos += 1
            w.add(
                f'  <owl:NamedIndividual rdf:about="{u(row["stop_id"])}">\n'
                f'    <rdf:type rdf:resource="{u("PosisiTitik")}"/>\n' + w.label(f'{row["stop_id"]} {row["stop_name"]}') +
                w.lit("kodeTitik", row["stop_id"]) +
                w.lit("urutan", int(row["stop_sequence"]), "integer") +
                w.ref("titikPada", u(stops[row["stop_name"]]["slug"])) +
                w.ref("koridorPada", u(rid)) +
                "  </owl:NamedIndividual>\n\n"
            )

    # --- Individu: sumber data
    for i, src in enumerate(data.get("sources", []), 1):
        w.add(
            f'  <owl:NamedIndividual rdf:about="{u(f"sumber_{i}")}">\n'
            f'    <rdf:type rdf:resource="{u("SumberData")}"/>\n' + w.label(src["title"]) +
            w.lit("judulSumber", src["title"]) + w.lit("penerbitSumber", src["publisher"]) +
            w.lit("urlSumber", src["url"]) +
            "  </owl:NamedIndividual>\n\n"
        )

    w.add("</rdf:RDF>\n")
    OUT.write_text("".join(w.parts), encoding="utf-8")

    n_ind = 1 + len(stops) + len(routes) + n_pos + len(data.get("sources", []))
    print(f"OK  {OUT.relative_to(ROOT)}")
    print(f"    kelas={len(CLASSES)} object_property={len(OBJ_PROPS)} "
          f"datatype_property={len(DATA_PROPS)} individu={n_ind}")
    print(f"    titik unik={len(stops)} posisi titik={n_pos} koridor={len(routes)}")


if __name__ == "__main__":
    build()
