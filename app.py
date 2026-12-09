"""
TransManado - Smart Public Transportation
Aplikasi web semantik (Flask + RDFLib + owlrl + SPARQL).

Jalankan:  python app.py   lalu buka http://127.0.0.1:5000
"""
from flask import Flask, abort, jsonify, render_template, request

import ontology as onto
import quality
import services as svc
from queries import APP, KOMPETENSI, KOMPETENSI_BY_ID, PREFIX_TEXT

app = Flask(__name__)
app.json.ensure_ascii = False


def tampil(sparql):
    """Teks kueri lengkap dengan PREFIX untuk ditampilkan di halaman."""
    return PREFIX_TEXT + "\n" + sparql.strip()


@app.template_filter("angka")
def angka(v):
    return "%g" % v if isinstance(v, (int, float)) else v


app.jinja_env.globals["tampil"] = tampil  # global agar bisa dipakai di macro


# ---------------------------------------------------------------------------
# Halaman
# ---------------------------------------------------------------------------
@app.route("/")
def beranda():
    return render_template("index.html", nav="beranda", r=svc.ringkasan(),
                           titik=svc.semua_titik(), q_dropdown=APP["daftar_titik"])


@app.route("/rute")
def rute():
    return render_template("rute.html", nav="rute", koridor=svc.daftar_koridor(),
                           sparql=APP["daftar_koridor"])


@app.route("/rute/<kode>")
def rute_detail(kode):
    k = svc.detail_koridor(kode)
    if k is None:
        abort(404)
    return render_template("rute_detail.html", nav="rute", k=k, sparql=APP["urutan_koridor"])


@app.route("/halte")
def halte():
    q = request.args.get("q", "")
    koridor = request.args.get("koridor", "")
    return render_template("halte.html", nav="halte", titik=svc.cari_titik(q, koridor),
                           total=len(svc.semua_titik()), q=q, koridor=koridor,
                           koridor_list=svc.daftar_koridor(), sparql=APP["daftar_titik"])


@app.route("/halte/<slug>")
def halte_detail(slug):
    t = svc.detail_titik(slug)
    if t is None:
        abort(404)
    return render_template("halte_detail.html", nav="halte", t=t,
                           sparql_sebelum=APP["titik_sebelumnya"], sparql_terhubung=APP["terhubung"],
                           sparql_posisi=APP["koridor_titik"])


@app.route("/jadwal")
def jadwal():
    return render_template("jadwal.html", nav="jadwal", koridor=svc.daftar_koridor(),
                           sparql=APP["daftar_koridor"])


@app.route("/peta")
def peta():
    return render_template("peta.html", nav="peta", peta=svc.data_peta(),
                           koridor=svc.daftar_koridor(), sparql=APP["koordinat"])


@app.route("/cari")
def cari():
    asal = request.args.get("asal", "")
    tujuan = request.args.get("tujuan", "")
    hasil = svc.cari_rute(asal, tujuan) if (asal or tujuan) else None
    nama = {t["slug"]: t["nama"] for t in svc.semua_titik()}
    return render_template("cari.html", nav="cari", titik=svc.semua_titik(), asal=asal, tujuan=tujuan,
                           hasil=hasil, nama=nama, q1=APP["koridor_titik"], q2=APP["urutan_koridor"])


@app.route("/tentang")
def tentang():
    return render_template("tentang.html", nav="tentang", sumber=svc.sumber_data(),
                           info=onto.graph_info(), sparql=APP["sumber"])


# ---------------------------------------------------------------------------
# Halaman semantik: kompetensi, reasoning, kualitas, graf
# ---------------------------------------------------------------------------
def _param_pilihan():
    titik = request.args.get("titik", "")
    koridor = request.args.get("koridor", "")
    if titik and onto.uri_if(titik, "TitikPemberhentian") is None:
        titik = ""
    if koridor and onto.uri_if(koridor, "Koridor") is None:
        koridor = ""
    return titik, koridor


@app.route("/kompetensi")
def kompetensi():
    titik, koridor = _param_pilihan()
    hasil = []
    for k in KOMPETENSI:
        rows = svc.jalankan_kompetensi(k["id"], titik, koridor, "inferred")
        hasil.append({"k": k, "rows": rows or []})
    return render_template("kompetensi.html", nav="semantik", hasil=hasil, titik=titik or "",
                           koridor=koridor or "", semua_titik=svc.semua_titik(),
                           koridor_list=svc.daftar_koridor())


@app.route("/reasoning")
def reasoning():
    titik, koridor = _param_pilihan()
    return render_template("reasoning.html", nav="semantik", banding=svc.semua_perbandingan(titik, koridor),
                           info=onto.graph_info(), titik=titik, koridor=koridor,
                           semua_titik=svc.semua_titik(), koridor_list=svc.daftar_koridor())


@app.route("/kualitas")
def kualitas():
    return render_template("kualitas.html", nav="semantik", sparql_cek=quality.pemeriksaan_sparql(),
                           file_cek=quality.pemeriksaan_file())


@app.route("/graf")
def graf():
    fokus = request.args.get("fokus", "star_square")
    if onto.uri_if(fokus, "TitikPemberhentian") is None:
        fokus = ""
    return render_template("graf.html", nav="semantik", fokus=fokus, semua_titik=svc.semua_titik(),
                           sparql=APP["terhubung"])


# ---------------------------------------------------------------------------
# API JSON
# ---------------------------------------------------------------------------
@app.route("/api/koridor")
def api_koridor():
    data = svc.daftar_koridor()
    for k in data:
        k["titik"] = svc.urutan_koridor(k["kode"])
    return jsonify(data)


@app.route("/api/halte")
def api_halte():
    return jsonify(svc.cari_titik(request.args.get("q", ""), request.args.get("koridor", "")))


@app.route("/api/cari")
def api_cari():
    return jsonify(svc.cari_rute(request.args.get("asal", ""), request.args.get("tujuan", "")))


@app.route("/api/terhubung/<slug>")
def api_terhubung(slug):
    t = svc.detail_titik(slug)
    if t is None:
        return jsonify({"error": "Titik tidak ditemukan"}), 404
    return jsonify({"titik": t["nama"], "jumlah": t["jumlah_terhubung"], "terhubung": t["terhubung"],
                    "catatan": "Hasil reasoning OWL 2 RL (terhubungDengan: transitif + simetris)."})


@app.route("/api/graf")
def api_graf():
    return jsonify(svc.data_graf(request.args.get("fokus")))


@app.route("/api/kompetensi/<kid>")
def api_kompetensi(kid):
    if kid not in KOMPETENSI_BY_ID:
        return jsonify({"error": "Pertanyaan tidak ditemukan"}), 404
    titik, koridor = _param_pilihan()
    b = svc.bandingkan(kid, titik, koridor)
    if b is None:
        return jsonify({"error": "Parameter tidak valid"}), 400
    k = KOMPETENSI_BY_ID[kid]
    return jsonify({"id": kid, "pertanyaan": k["pertanyaan"], "sparql": tampil(k["sparql"]),
                    "tanpa_reasoning": b["sebelum"], "dengan_reasoning": b["sesudah"]})


@app.errorhandler(404)
def tidak_ada(_e):
    return render_template("404.html", nav=""), 404


if __name__ == "__main__":
    print("Memuat ontologi dan menjalankan reasoning OWL 2 RL ...")
    onto.graphs()
    print("Selesai:", onto.graph_info())
    app.run(debug=False, host="127.0.0.1", port=5000)
