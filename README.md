# TransManado – Smart Public Transportation

Aplikasi web semantik informasi **Bus Trans Manado**. Data dimodelkan sebagai ontologi OWL, diperkaya reasoning OWL 2 RL, dan dikueri dengan SPARQL, lalu ditampilkan lewat Flask.

**Alur:** `OWL → RDFLib → owlrl → SPARQL → Flask`

- Mata kuliah: Semantic Web, S1 Teknik Informatika UNSRAT, 2026
- Domain: **Transportasi kota** (Halte/Titik, Koridor, Moda, Terminal)
- Namespace: `http://example.org/transmanado#`

## Anggota dan peran

| Nama | NIM | Peran |
|------|-----|-------|
| JONATHAN RIFAEL WEKU | 230211060043 | Ketua / integrator |
| NATHANIEL A.J TAMPENAWAS | 230211060010 | Ontology engineer |
| JONATHAN RAHASIA | 230211060006 | SPARQL & data |
| JOSHUA MARST LINTJEWAS | 230211060015 | Pengembang web |
| JOSHUA MARST LINTJEWAS | 230211060015 | Dokumentasi & QA |

## Cara menjalankan

Butuh Python 3.10+.

**Cara cepat**
- Windows: klik dua kali `run.bat`
- Linux/macOS: `./run.sh`

**Manual**
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python scripts/build_ontology.py     # opsional: membangun ulang data/trans_manado.owl dari data/source
python app.py
```
Buka http://127.0.0.1:5000. Saat start, aplikasi memuat OWL dan menjalankan reasoning satu kali (graf hasil reasoning di-cache di memori).

**Uji asap** (memeriksa inferensi dan semua route): `python tests/smoke_test.py`

## Struktur proyek

```
app.py                   route Flask
ontology.py              muat OWL, reasoning (owlrl) + cache, eksekusi SPARQL (prepareQuery + initBindings)
queries.py               semua kueri SPARQL (aplikasi, kompetensi, kualitas data)
services.py              logika aplikasi di atas hasil SPARQL (tanpa HTML)
quality.py               pemeriksaan kualitas data
templates/  static/      tampilan
data/trans_manado.owl    ontologi (RDF/XML)
data/source/             dataset asli: trans_manado.json, trans_manado_stops.csv, trans_manado_routes.csv
scripts/build_ontology.py  dataset -> ontologi
docs/pertanyaan_kompetensi.md
tests/smoke_test.py
```
Memperbarui data: ubah file di `data/source/` (mis. isi `latitude`/`longitude` di stops.csv), jalankan `python scripts/build_ontology.py`, lalu restart aplikasi.

## Ontologi

- **9 kelas**, hierarki 3 tingkat: `SimpulTransportasi ⊒ TitikPemberhentian ⊒ {Terminal, Bandara, TitikUjungKoridor}`; `Koridor`, `Moda`, `PosisiTitik`, `SumberData`.
- **10 object property** (semua dengan domain dan range): `dilayaniOleh`, `melayaniTitik`, `titikAwal`, `titikAkhir`, `berikutnya`, `sebelumnya`, `terhubungDengan`, `menggunakanModa`, `titikPada`, `koridorPada`.
- **12 datatype property** (domain dan range): `namaTitik`, `kodeTitik`, `urutan`, `kodeKoridor`, `namaKoridor`, `headwayMenit`, `jamOperasional`, `latitude`, `longitude` (disiapkan, belum terisi), `judulSumber`, `penerbitSumber`, `urlSumber`.
- **81 individu**: 37 titik unik, 38 posisi titik, 2 koridor, 1 moda, 3 sumber data.
- Nama titik tidak diubah dan urutan dipertahankan dari dataset. Titik yang muncul di dua koridor (Terminal Kalimas) digabung menjadi satu individu.

### Aksioma yang menghasilkan inferensi

| Aksioma | Inferensi |
|---|---|
| `rdfs:subClassOf` (Terminal ⊑ TitikPemberhentian ⊑ SimpulTransportasi) | Terminal/bandara juga bertipe TitikPemberhentian dan SimpulTransportasi |
| `owl:inverseOf` (`dilayaniOleh` ↔ `melayaniTitik`; `berikutnya` ↔ `sebelumnya`) | Koridor "melayani" titik; titik punya "sebelumnya" |
| `owl:TransitiveProperty` + `owl:SymmetricProperty` pada `terhubungDengan`, ditambah `berikutnya rdfs:subPropertyOf terhubungDengan` | Keterhubungan antar semua titik di jaringan, lintas koridor lewat titik transfer |
| `rdfs:range` (`titikAwal`, `titikAkhir` → TitikUjungKoridor) | Titik awal/akhir koridor otomatis bertipe TitikUjungKoridor |

## Pertanyaan kompetensi (K1–K8)

Lengkap dengan kueri di `docs/pertanyaan_kompetensi.md` dan halaman `/kompetensi`.

| ID | Pertanyaan | Fitur | Beda sebelum/sesudah reasoning |
|---|---|---|---|
| K1 | Titik apa saja yang dilayani sebuah koridor (berurutan)? | inverseOf | Ya |
| K2 | Koridor apa yang melayani sebuah titik? | pola dasar | Tidak |
| K3 | Titik mana yang dapat dicapai dari sebuah titik? | Transitive + Symmetric + subPropertyOf, FILTER | Ya |
| K4 | Titik mana yang dilayani lebih dari satu koridor? | COUNT, GROUP BY, HAVING | Tidak |
| K5 | Titik mana yang menjadi titik ujung koridor? | rdfs:range | Ya |
| K6 | Berapa titik pada tiap koridor? | COUNT, GROUP BY | Tidak |
| K7 | Titik mana saja simpul transportasi? | subClassOf 3 tingkat | Ya |
| K8 | Titik apa saja setelah sebuah titik menurut urutan dataset? | property path `berikutnya+` | Tidak |

## Fitur dan route

| Route | Fungsi |
|---|---|
| `/` | Beranda, statistik, dropdown asal/tujuan dari graf hasil reasoning |
| `/rute`, `/rute/<kode>` | Daftar dan detail koridor, dengan penanda titik transfer |
| `/halte`, `/halte/<slug>` | Pencarian nama, filter koridor, detail titik |
| `/jadwal` | Jam operasional dan headway (tanpa jadwal karangan) |
| `/peta` | Leaflet + OpenStreetMap; marker hanya bila koordinat ada |
| `/cari` | **Baru**: pencarian rute asal–tujuan, termasuk transfer yang terbukti dari dataset |
| `/kompetensi` | **Baru**: 8 pertanyaan kompetensi dengan SPARQL dan hasil |
| `/reasoning` | **Perbandingan hasil tanpa dan dengan reasoning**, beserta aksioma penyebab |
| `/kualitas` | **Baru**: pemeriksaan kualitas data, hasil, dan perbaikan |
| `/graf` | **Fitur pengembangan: visualisasi graf** (vis-network); triple eksplisit vs inferensi dibedakan warna |
| `/api/...` | **Fitur pengembangan: API JSON** |
| `/tentang` | Sumber data dan batasan |

Setiap halaman hasil menampilkan kueri SPARQL yang dijalankan. Semua kueri berparameter memakai `prepareQuery` + `initBindings` dan nilai input divalidasi terhadap graf (daftar putih); tidak ada f-string dari input URL.

### Contoh API JSON

```bash
curl "http://127.0.0.1:5000/api/koridor"
curl "http://127.0.0.1:5000/api/halte?q=mantos&koridor=TM-01"
curl "http://127.0.0.1:5000/api/cari?asal=star_square&tujuan=kayuwatu"
curl "http://127.0.0.1:5000/api/terhubung/star_square"
curl "http://127.0.0.1:5000/api/kompetensi/K3?titik=mtc"
```

## Kualitas data

Halaman `/kualitas` menjalankan 4 kueri SPARQL (titik tanpa koordinat, nama duplikat, titik tanpa koridor, konsistensi titik awal) dan pemeriksaan silang JSON, routes.csv, dan stops.csv. Temuan utama:
- Koordinat GPS dan jadwal per titik kosong di dataset. Tidak dikarang; ditampilkan "Data belum tersedia".
- Terminal Kalimas tercatat dua kali; diperbaiki dengan menggabungkannya menjadi satu individu titik transfer.

## Batasan data

Dataset belum menyediakan koordinat GPS, jadwal kedatangan/keberangkatan, tarif, data armada, posisi real-time, kepadatan penumpang, dan jalur geografis. Aplikasi menampilkan "Data belum tersedia" dan tidak membuat data simulasi. Headway adalah interval perkiraan antarbus, bukan jadwal pasti. Dataset tidak menyatakan apakah koridor dilayani dua arah, sehingga hasil pencarian rute yang berlawanan arah dengan urutan dataset diberi catatan. "Titik utama" di beranda dipilih dari struktur dataset, bukan data popularitas.

## Catatan pengembangan

- Antarmuka memakai CSS kustom (`static/css/style.css`) dengan palet Navy `#102A43` dan Cyan `#00B8D9`, bukan Tailwind. Leaflet, Lucide, dan vis-network dimuat dari CDN, jadi perlu internet saat membuka halaman.
- Penggunaan alat bantu AI: kerangka kode, template, dan dokumentasi proyek ini dibuat dengan bantuan Claude (Anthropic). Wajib dicantumkan di laporan sesuai kebijakan mata kuliah.
- Kerangka alur OWL → RDFLib → owlrl → SPARQL → Flask mengikuti starter project dosen (Ruindungan, D. G. S., *starter_project_semanticweb_ontology*).

## Sumber data

- Dinas Perhubungan Kota Manado, *Resmi Beroperasi Hari Ini, Bus Trans Manado Tandai Era Baru Transportasi Massal di Kota Tinutuan*.
- BPTD Kelas II Sulawesi Utara, *RAKORNIS Tahun 2025 dan Launching Layanan Angkutan Perkotaan Buy The Service – Trans Manado*.
- Farhan S. Fadhillah, *Transit Network Map of Manado* (CC BY 4.0).
