"""
Logika aplikasi di atas ontologi. Modul ini TIDAK berisi HTML/Flask; hanya
mengubah hasil SPARQL menjadi struktur data Python yang siap ditampilkan.
"""
from rdflib import RDF

import ontology as onto
from queries import APP, KOMPETENSI, KOMPETENSI_BY_ID

TM = onto.TM


# ---------------------------------------------------------------------------
# Titik / halte
# ---------------------------------------------------------------------------
def _jenis(ref):
    g = onto.graphs()["base"]
    if (ref, RDF.type, TM.Terminal) in g:
        return "Terminal"
    if (ref, RDF.type, TM.Bandara) in g:
        return "Bandara"
    return "Titik pemberhentian"


def semua_titik():
    """Daftar titik unik (diambil dari graf hasil reasoning), urut nama."""
    rows = onto.run(APP["daftar_titik"], "inferred")
    titik = {}
    for r in rows:
        slug = onto.local(r["titik"])
        t = titik.setdefault(slug, {
            "slug": slug, "nama": r["nama"], "koridor": [],
        })
        if r.get("kode"):
            t["koridor"].append({"kode": r["kode"], "urutan": r["urutan"]})
    coords = koordinat()
    for slug, t in titik.items():
        ref = onto.uri_if(slug, "TitikPemberhentian")
        t["jenis"] = _jenis(ref)
        t["transfer"] = len(t["koridor"]) > 1
        t["punya_koordinat"] = slug in coords
    return sorted(titik.values(), key=lambda t: t["nama"].lower())


def cari_titik(q="", koridor=""):
    hasil = semua_titik()
    q = (q or "").strip().lower()
    if q:
        hasil = [t for t in hasil if q in t["nama"].lower()]
    if koridor:
        hasil = [t for t in hasil if any(k["kode"] == koridor for k in t["koridor"])]
    return hasil


def koordinat():
    """Koordinat hanya ada bila diisi di dataset. Tidak pernah dikarang."""
    out = {}
    for r in onto.run(APP["koordinat"], "inferred"):
        slug = onto.local(r["titik"])
        d = out.setdefault(slug, {"slug": slug, "nama": r["nama"], "lat": r["lat"],
                                  "lon": r["lon"], "koridor": []})
        if r["kode"] not in d["koridor"]:
            d["koridor"].append(r["kode"])
    return out


def detail_titik(slug):
    ref = onto.uri_if(slug, "TitikPemberhentian")
    if ref is None:
        return None
    t = next(x for x in semua_titik() if x["slug"] == slug)
    b = {"titik": ref}
    t["sebelumnya"] = [r["nama"] for r in onto.run(APP["titik_sebelumnya"], "inferred", b)]
    t["berikutnya"] = [r["nama"] for r in onto.run(APP["titik_berikutnya"], "inferred", b)]
    terhubung = onto.run(APP["terhubung"], "inferred", b)
    t["jumlah_terhubung"] = len(terhubung)
    t["terhubung"] = sorted(
        (x["nama"] for x in semua_titik() if x["slug"] in {onto.local(r["tujuan"]) for r in terhubung}),
        key=str.lower,
    )
    t["koordinat"] = koordinat().get(slug)
    t["tipe_eksplisit"] = _jenis(ref)
    t["ujung"] = (ref, RDF.type, TM.TitikUjungKoridor) in onto.graphs()["inferred"]
    t["ujung_eksplisit"] = (ref, RDF.type, TM.TitikUjungKoridor) in onto.graphs()["base"]
    return t


# ---------------------------------------------------------------------------
# Koridor
# ---------------------------------------------------------------------------
def daftar_koridor():
    out = []
    for r in onto.run(APP["daftar_koridor"], "inferred"):
        out.append({
            "kode": r["kode"], "nama": r["nama"], "awal": r["awal"], "akhir": r["akhir"],
            "headway": r["headway"], "jam": r["jam"],
            "jumlah_titik": len(urutan_koridor(r["kode"])),
        })
    return out


def urutan_koridor(kode):
    ref = onto.uri_if(kode, "Koridor")
    if ref is None:
        return []
    rows = onto.run(APP["urutan_koridor"], "inferred", {"koridor": ref})
    return [{"slug": onto.local(r["titik"]), "urutan": r["urutan"], "nama": r["nama"]} for r in rows]


def detail_koridor(kode):
    info = next((k for k in daftar_koridor() if k["kode"] == kode), None)
    if info is None:
        return None
    semua = {t["slug"]: t for t in semua_titik()}
    stops = urutan_koridor(kode)
    for s in stops:
        lain = [k["kode"] for k in semua[s["slug"]]["koridor"] if k["kode"] != kode]
        s["transfer_ke"] = lain
        s["jenis"] = semua[s["slug"]]["jenis"]
    info["titik"] = stops
    return info


# ---------------------------------------------------------------------------
# Peta
# ---------------------------------------------------------------------------
def data_peta():
    marker = list(koordinat().values())
    total = len(semua_titik())
    return {"marker": marker, "jumlah_dipetakan": len(marker), "total_titik": total}


# ---------------------------------------------------------------------------
# Pencarian rute
# ---------------------------------------------------------------------------
def _potong(stops, a, b):
    """Potong daftar titik koridor dari titik slug a ke b. Bila b berada sebelum a
    dalam urutan dataset, hasil dibalik dan ditandai berlawanan arah."""
    ia = next(i for i, s in enumerate(stops) if s["slug"] == a)
    ib = next(i for i, s in enumerate(stops) if s["slug"] == b)
    if ia <= ib:
        return stops[ia:ib + 1], False
    return list(reversed(stops[ib:ia + 1])), True


def cari_rute(asal, tujuan):
    """Cari rute dari titik asal ke tujuan. Perpindahan koridor hanya dilaporkan
    bila ada titik yang terbukti dilayani kedua koridor di dataset."""
    hasil = {"status": "", "pesan": "", "opsi": []}
    t_asal = onto.uri_if(asal, "TitikPemberhentian")
    t_tuju = onto.uri_if(tujuan, "TitikPemberhentian")
    if t_asal is None or t_tuju is None:
        hasil["status"] = "tidak_valid"
        hasil["pesan"] = "Pilih titik asal dan titik tujuan dari daftar."
        return hasil
    if asal == tujuan:
        hasil["status"] = "sama"
        hasil["pesan"] = "Titik asal dan tujuan sama."
        return hasil

    k_asal = {r["kode"]: r["urutan"] for r in onto.run(APP["koridor_titik"], "inferred", {"titik": t_asal})}
    k_tuju = {r["kode"]: r["urutan"] for r in onto.run(APP["koridor_titik"], "inferred", {"titik": t_tuju})}
    urutan = {k: urutan_koridor(k) for k in set(k_asal) | set(k_tuju)}

    # 1. Koridor yang sama
    for kode in sorted(set(k_asal) & set(k_tuju)):
        seg, balik = _potong(urutan[kode], asal, tujuan)
        hasil["opsi"].append({"jenis": "langsung", "segmen": [{"kode": kode, "titik": seg, "berlawanan": balik}]})

    # 2. Pindah koridor, hanya lewat titik yang dilayani kedua koridor
    if not hasil["opsi"]:
        for ka in sorted(k_asal):
            for kt in sorted(k_tuju):
                if ka == kt:
                    continue
                if kt not in urutan:
                    urutan[kt] = urutan_koridor(kt)
                if ka not in urutan:
                    urutan[ka] = urutan_koridor(ka)
                bersama = {s["slug"] for s in urutan[ka]} & {s["slug"] for s in urutan[kt]}
                for tf in sorted(bersama):
                    if tf in (asal, tujuan):
                        continue
                    s1, b1 = _potong(urutan[ka], asal, tf)
                    s2, b2 = _potong(urutan[kt], tf, tujuan)
                    nama_tf = next(s["nama"] for s in urutan[ka] if s["slug"] == tf)
                    hasil["opsi"].append({
                        "jenis": "transfer", "transfer_di": nama_tf,
                        "segmen": [{"kode": ka, "titik": s1, "berlawanan": b1},
                                   {"kode": kt, "titik": s2, "berlawanan": b2}],
                    })
    if hasil["opsi"]:
        hasil["status"] = "ditemukan"
        hasil["pesan"] = ("Rute langsung pada satu koridor." if hasil["opsi"][0]["jenis"] == "langsung"
                          else "Perlu berpindah koridor di titik yang dilayani kedua koridor.")
    else:
        hasil["status"] = "tidak_ditemukan"
        hasil["pesan"] = ("Rute tidak ditemukan di dataset: kedua titik tidak berada pada koridor yang sama "
                          "dan tidak ada titik penghubung antar koridor yang dapat dibuktikan.")
    hasil["kueri"] = ["koridor_titik", "urutan_koridor"]
    return hasil


# ---------------------------------------------------------------------------
# Ringkasan beranda & jadwal
# ---------------------------------------------------------------------------
def titik_utama():
    """Titik utama jaringan berdasarkan dataset (BUKAN data popularitas):
    terminal/bandara, titik ujung koridor, dan titik transfer."""
    uri_transfer = {onto.local(r["titik"]) for r in onto.run(APP["titik_transfer_uri"], "inferred")}
    uri_ujung = {onto.local(r["titik"]) for r in onto.run(APP["titik_ujung_uri"], "inferred")}
    out = []
    for t in semua_titik():
        alasan = []
        if t["slug"] in uri_transfer:
            alasan.append("Titik transfer antar koridor")
        if t["slug"] in uri_ujung:
            alasan.append("Titik ujung koridor")
        if t["jenis"] in ("Terminal", "Bandara"):
            alasan.append(t["jenis"])
        if alasan:
            t = dict(t)
            t["alasan"] = alasan
            out.append(t)
    return out


def ringkasan():
    koridor = daftar_koridor()
    titik = semua_titik()
    return {
        "jumlah_koridor": len(koridor),
        "jumlah_titik": len(titik),
        "jumlah_posisi": sum(k["jumlah_titik"] for k in koridor),
        "koridor": koridor,
        "titik_utama": titik_utama(),
    }


def sumber_data():
    return onto.run(APP["sumber"], "inferred")


# ---------------------------------------------------------------------------
# Perbandingan tanpa / dengan reasoning
# ---------------------------------------------------------------------------
def _param_default(k):
    return {"K2": "terminal_kalimas", "K3": "star_square", "K8": "star_square"}.get(k["id"], "")


def jalankan_kompetensi(kid, titik=None, koridor=None, graph="inferred"):
    k = KOMPETENSI_BY_ID[kid]
    bind = {}
    if k["param"] == "titik":
        ref = onto.uri_if(titik or _param_default(k), "TitikPemberhentian")
        if ref is None:
            return None
        bind["titik"] = ref
    elif k["param"] == "koridor":
        ref = onto.uri_if(koridor or "TM-01", "Koridor")
        if ref is None:
            return None
        bind["koridor"] = ref
    return onto.run(k["sparql"], graph, bind)


def bandingkan(kid, titik=None, koridor=None):
    sebelum = jalankan_kompetensi(kid, titik, koridor, "base")
    sesudah = jalankan_kompetensi(kid, titik, koridor, "inferred")
    if sebelum is None or sesudah is None:
        return None
    s_set = {tuple(r.items()) for r in sebelum}
    baru = [r for r in sesudah if tuple(r.items()) not in s_set]
    return {"sebelum": sebelum, "sesudah": sesudah, "baru": baru}


def semua_perbandingan(titik=None, koridor=None):
    out = []
    for k in KOMPETENSI:
        if not k["beda"]:
            continue
        b = bandingkan(k["id"], titik, koridor)
        if b:
            out.append({"k": k, **b})
    return out


# ---------------------------------------------------------------------------
# Graf untuk visualisasi
# ---------------------------------------------------------------------------
def data_graf(fokus=None):
    titik = semua_titik()
    nodes = [{"id": t["slug"], "label": t["nama"], "group": "terminal" if t["jenis"] != "Titik pemberhentian"
              else ("transfer" if t["transfer"] else "titik")} for t in titik]
    nodes += [{"id": k["kode"], "label": k["nama"], "group": "koridor"} for k in daftar_koridor()]
    edges = []
    for r in onto.run(APP["sisi_berikutnya"], "base"):
        edges.append({"from": onto.local(r["a"]), "to": onto.local(r["b"]), "tipe": "eksplisit", "label": ""})
    for r in onto.run(APP["sisi_dilayani"], "base"):
        edges.append({"from": onto.local(r["a"]), "to": onto.local(r["b"]), "tipe": "dilayani", "label": ""})
    ref = onto.uri_if(fokus, "TitikPemberhentian") if fokus else None
    if ref is not None:
        base_g = onto.graphs()["base"]
        for r in onto.run(APP["terhubung"], "inferred", {"titik": ref}):
            if (ref, TM.terhubungDengan, onto.URIRef(r["tujuan"])) not in base_g:
                edges.append({"from": fokus, "to": onto.local(r["tujuan"]), "tipe": "inferensi", "label": ""})
    return {"nodes": nodes, "edges": edges, "fokus": fokus if ref is not None else None}
