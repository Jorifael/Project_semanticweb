"""
Uji asap pada tumpukan asli (Flask + RDFLib + owlrl).
Jalankan dari folder proyek:  python tests/smoke_test.py
Memeriksa: reasoning menghasilkan inferensi yang diharapkan, dan semua route merespons.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ontology as onto
import services as svc
from app import app

g = onto.graphs()
info = onto.graph_info()
print("Triple eksplisit:", info["eksplisit"], "| setelah reasoning:", info["terinferensi"])

gagal = []


def cek(nama, kondisi):
    print(("OK   " if kondisi else "GAGAL"), nama)
    if not kondisi:
        gagal.append(nama)


cek("reasoning menambah triple", info["baru"] > 0)
n = len(svc.semua_titik())
cek(f"37 titik unik di graf terinferensi (dapat {n})", n == 37)
k1 = svc.bandingkan("K1", koridor="TM-01")
cek("K1 kosong tanpa reasoning, 16 hasil dengan reasoning", len(k1["sebelum"]) == 0 and len(k1["sesudah"]) == 16)
k3 = svc.bandingkan("K3", titik="star_square")
cek("K3 kosong tanpa reasoning, 36 titik terhubung dengan reasoning", len(k3["sebelum"]) == 0 and len(k3["sesudah"]) == 36)
k5 = svc.bandingkan("K5")
cek("K5 kosong tanpa reasoning, 3 titik ujung dengan reasoning", len(k5["sebelum"]) == 0 and len(k5["sesudah"]) == 3)
k7 = svc.bandingkan("K7")
cek("K7 kosong tanpa reasoning, 37 simpul dengan reasoning", len(k7["sebelum"]) == 0 and len(k7["sesudah"]) == 37)
r = svc.cari_rute("star_square", "mtc")
cek("rute Star Square -> MTC langsung di TM-01", r["status"] == "ditemukan" and r["opsi"][0]["jenis"] == "langsung")
r = svc.cari_rute("star_square", "kayuwatu")
cek("rute Star Square -> Kayuwatu lewat transfer Terminal Kalimas",
    r["status"] == "ditemukan" and r["opsi"][0]["transfer_di"] == "Terminal Kalimas")

c = app.test_client()
for u in ["/", "/rute", "/rute/TM-01", "/rute/TM-02", "/halte", "/halte/star_square", "/jadwal", "/peta",
          "/cari?asal=star_square&tujuan=mtc", "/tentang", "/kompetensi", "/reasoning", "/kualitas", "/graf",
          "/api/koridor", "/api/halte", "/api/terhubung/star_square", "/api/graf?fokus=star_square", "/api/kompetensi/K3"]:
    cek(f"GET {u} -> 200", c.get(u).status_code == 200)

print("\nSEMUA LOLOS" if not gagal else f"\n{len(gagal)} GAGAL: {gagal}")
sys.exit(1 if gagal else 0)
