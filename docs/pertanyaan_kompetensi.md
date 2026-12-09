# Pertanyaan Kompetensi dan Kueri SPARQL

Dihasilkan otomatis dari `queries.py` oleh `scripts/export_docs.py`. Hasil tanpa dan dengan reasoning dapat dilihat langsung di halaman `/reasoning` dan `/kompetensi` pada aplikasi, atau lewat `python tests/smoke_test.py`.

## K1. Titik pemberhentian apa saja yang dilayani sebuah koridor, sesuai urutannya?

- Fitur SPARQL/OWL: Sifat owl:inverseOf
- Parameter: ?koridor
- Hasil berbeda sebelum vs sesudah reasoning: **Ya**
- Aksioma penyebab: `dilayaniOleh owl:inverseOf melayaniTitik`
- Penjelasan: Dataset hanya menyatakan titik dilayaniOleh koridor. Tidak ada triple 'koridor melayaniTitik titik' yang ditulis eksplisit. Karena melayaniTitik adalah kebalikan (owl:inverseOf) dari dilayaniOleh, reasoner OWL 2 RL (aturan prp-inv1/prp-inv2) membentuk triple tersebut. Tanpa reasoning hasilnya kosong.

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT ?urutan ?nama WHERE {
  ?koridor tm:melayaniTitik ?titik .
  ?titik tm:namaTitik ?nama .
  ?pos tm:titikPada ?titik ;
       tm:koridorPada ?koridor ;
       tm:urutan ?urutan .
}
ORDER BY ?urutan
```

## K2. Koridor apa saja yang melayani sebuah titik pemberhentian?

- Fitur SPARQL/OWL: Pencocokan pola dasar
- Parameter: ?titik
- Hasil berbeda sebelum vs sesudah reasoning: **Tidak**
- Penjelasan: Fakta dilayaniOleh ditulis eksplisit di ontologi, sehingga hasilnya sama sebelum dan sesudah reasoning.

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT ?kode ?nama WHERE {
  ?titik tm:dilayaniOleh ?koridor .
  ?koridor tm:kodeKoridor ?kode ;
           tm:namaKoridor ?nama .
}
ORDER BY ?kode
```

## K3. Titik mana saja yang dapat dicapai (terhubung dalam jaringan) dari sebuah titik?

- Fitur SPARQL/OWL: owl:TransitiveProperty + owl:SymmetricProperty + rdfs:subPropertyOf
- Parameter: ?titik
- Hasil berbeda sebelum vs sesudah reasoning: **Ya**
- Aksioma penyebab: `berikutnya rdfs:subPropertyOf terhubungDengan; terhubungDengan adalah Transitive dan Symmetric`
- Penjelasan: Dataset hanya mencatat pasangan titik berurutan (berikutnya). Karena berikutnya adalah sub-properti terhubungDengan, setiap pasangan berurutan juga terhubung. Sifat transitif (prp-trp) menyambung pasangan itu sepanjang koridor, dan sifat simetris (prp-symp) membuatnya dua arah. Terminal Kalimas dilayani dua koridor, sehingga keterhubungan menyeberang ke koridor lain. Tanpa reasoning tidak ada satu pun triple terhubungDengan.

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT DISTINCT ?nama WHERE {
  ?titik tm:terhubungDengan ?tujuan .
  ?tujuan tm:namaTitik ?nama .
  FILTER(?tujuan != ?titik)
}
ORDER BY ?nama
```

## K4. Titik mana yang dilayani lebih dari satu koridor (titik transfer)?

- Fitur SPARQL/OWL: Agregasi: COUNT, GROUP BY, HAVING
- Parameter: -
- Hasil berbeda sebelum vs sesudah reasoning: **Tidak**
- Penjelasan: Memakai agregasi atas fakta eksplisit dilayaniOleh. Hasil sama sebelum dan sesudah reasoning.

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT ?nama (COUNT(DISTINCT ?koridor) AS ?jumlahKoridor) WHERE {
  ?titik tm:dilayaniOleh ?koridor ;
         tm:namaTitik ?nama .
}
GROUP BY ?titik ?nama
HAVING (COUNT(DISTINCT ?koridor) > 1)
```

## K5. Titik mana yang merupakan titik ujung (awal atau akhir) sebuah koridor?

- Fitur SPARQL/OWL: rdfs:range
- Parameter: -
- Hasil berbeda sebelum vs sesudah reasoning: **Ya**
- Aksioma penyebab: `range dari titikAwal dan titikAkhir = TitikUjungKoridor`
- Penjelasan: Ontologi tidak menyatakan 'rdf:type TitikUjungKoridor' pada individu mana pun. Karena range dari titikAwal dan titikAkhir adalah TitikUjungKoridor, objek dari kedua properti itu otomatis bertipe TitikUjungKoridor (aturan prp-rng). Tanpa reasoning hasilnya kosong.

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT ?nama WHERE {
  ?titik a tm:TitikUjungKoridor ;
         tm:namaTitik ?nama .
}
ORDER BY ?nama
```

## K6. Berapa jumlah titik pemberhentian pada setiap koridor?

- Fitur SPARQL/OWL: Agregasi: COUNT, GROUP BY
- Parameter: -
- Hasil berbeda sebelum vs sesudah reasoning: **Tidak**
- Penjelasan: Menghitung baris posisi titik per koridor dari fakta eksplisit. Hasil sama sebelum dan sesudah reasoning.

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT ?kode (COUNT(?pos) AS ?jumlahTitik) WHERE {
  ?pos tm:koridorPada ?koridor .
  ?koridor tm:kodeKoridor ?kode .
}
GROUP BY ?kode
ORDER BY ?kode
```

## K7. Titik mana saja yang termasuk simpul transportasi?

- Fitur SPARQL/OWL: rdfs:subClassOf (hierarki 3 tingkat)
- Parameter: -
- Hasil berbeda sebelum vs sesudah reasoning: **Ya**
- Aksioma penyebab: `Terminal ⊑ TitikPemberhentian ⊑ SimpulTransportasi`
- Penjelasan: Tidak ada individu yang ditulis bertipe SimpulTransportasi. Reasoner menelusuri rantai subkelas (aturan cax-sco): Terminal/Bandara/TitikUjungKoridor adalah TitikPemberhentian, dan TitikPemberhentian adalah SimpulTransportasi. Tanpa reasoning hasilnya kosong.

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT DISTINCT ?nama WHERE {
  ?titik a tm:SimpulTransportasi ;
         tm:namaTitik ?nama .
}
ORDER BY ?nama
```

## K8. Titik apa saja yang akan dilalui setelah sebuah titik menurut urutan dataset?

- Fitur SPARQL/OWL: Property path (berikutnya+)
- Parameter: ?titik
- Hasil berbeda sebelum vs sesudah reasoning: **Tidak**
- Penjelasan: Property path berikutnya+ menelusuri rantai fakta eksplisit, jadi hasilnya sama sebelum dan sesudah reasoning.

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT DISTINCT ?nama WHERE {
  ?titik tm:berikutnya+ ?lanjut .
  ?lanjut tm:namaTitik ?nama .
}
ORDER BY ?nama
```

# Pemeriksaan Kualitas Data

## Q1. Titik tanpa koordinat GPS

Menemukan titik pemberhentian yang belum punya latitude/longitude (data tidak lengkap).

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT ?nama WHERE {
  ?titik a tm:TitikPemberhentian ;
         tm:namaTitik ?nama .
  FILTER NOT EXISTS { ?titik tm:latitude ?lat }
}
ORDER BY ?nama
```

**Perbaikan:** Koordinat tidak dapat diisi dari dalam aplikasi karena belum terverifikasi dan tidak boleh dikarang. Perbaikan: isi kolom latitude/longitude di data/source/trans_manado_stops.csv setelah survei, jalankan python scripts/build_ontology.py, lalu restart aplikasi. Halaman Peta akan menampilkan marker otomatis.

## Q2. Nama titik yang muncul lebih dari satu kali (duplikat)

Menemukan titik yang dicatat pada lebih dari satu baris di stops.csv.

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT ?nama (COUNT(?pos) AS ?jumlahBaris) WHERE {
  ?pos tm:titikPada ?titik .
  ?titik tm:namaTitik ?nama .
}
GROUP BY ?titik ?nama
HAVING (COUNT(?pos) > 1)
```

**Perbaikan:** Terminal Kalimas tercatat dua kali (akhir Koridor 1 dan awal Koridor 2). Ini bukan kesalahan, melainkan titik transfer. Perbaikan yang sudah diterapkan di scripts/build_ontology.py: kedua baris digabung menjadi SATU individu titik (nama tidak diubah) dan kedua kemunculannya disimpan sebagai PosisiTitik terpisah. Tanpa ini, Terminal Kalimas terhitung dua titik berbeda.

## Q3. Titik yang tidak dilayani koridor mana pun

Memastikan setiap titik terhubung ke minimal satu koridor (data yatim).

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT ?nama WHERE {
  ?titik a tm:TitikPemberhentian ;
         tm:namaTitik ?nama .
  FILTER NOT EXISTS { ?titik tm:dilayaniOleh ?k }
}
```

**Perbaikan:** Tidak ada perbaikan diperlukan bila hasil kosong.

## Q4. Titik awal koridor tidak sama dengan titik urutan pertama

Memeriksa konsistensi antara properti titikAwal dan urutan 1 pada daftar titik.

```sparql
PREFIX tm: <http://example.org/transmanado#>

SELECT ?kode WHERE {
  ?koridor tm:kodeKoridor ?kode ;
           tm:titikAwal ?awal .
  FILTER NOT EXISTS {
    ?pos tm:koridorPada ?koridor ;
         tm:urutan 1 ;
         tm:titikPada ?awal .
  }
}
```

**Perbaikan:** Tidak ada perbaikan diperlukan bila hasil kosong. Pemeriksaan silang JSON, routes.csv, dan stops.csv dilakukan juga oleh skrip pembangun ontologi.
