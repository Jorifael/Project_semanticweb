"""
Kumpulan kueri SPARQL. Setiap kueri diberi nama (kunci) agar mudah ditampilkan
di halaman hasil dan dipakai ulang. Kueri berparameter memakai variabel yang
diikat lewat initBindings (lihat ontology.run), bukan f-string.
"""

PREFIX_TEXT = "PREFIX tm: <http://example.org/transmanado#>\n"

# ---------------------------------------------------------------------------
# Kueri pendukung aplikasi (bukan pertanyaan kompetensi)
# ---------------------------------------------------------------------------
APP = {
    "daftar_koridor": """
SELECT ?koridor ?kode ?nama ?headway ?jam ?awal ?akhir WHERE {
  ?koridor a tm:Koridor ;
           tm:kodeKoridor ?kode ;
           tm:namaKoridor ?nama ;
           tm:headwayMenit ?headway ;
           tm:jamOperasional ?jam ;
           tm:titikAwal ?a ; tm:titikAkhir ?z .
  ?a tm:namaTitik ?awal .
  ?z tm:namaTitik ?akhir .
}
ORDER BY ?kode""",
    "urutan_koridor": """
SELECT ?titik ?urutan ?nama WHERE {
  ?pos tm:koridorPada ?koridor ;
       tm:titikPada ?titik ;
       tm:urutan ?urutan .
  ?titik tm:namaTitik ?nama .
}
ORDER BY ?urutan""",
    "daftar_titik": """
SELECT ?titik ?nama ?kode ?urutan WHERE {
  ?titik a tm:TitikPemberhentian ;
         tm:namaTitik ?nama .
  OPTIONAL {
    ?pos tm:titikPada ?titik ;
         tm:koridorPada ?koridor ;
         tm:urutan ?urutan .
    ?koridor tm:kodeKoridor ?kode .
  }
}
ORDER BY ?nama ?kode""",
    "koridor_titik": """
SELECT ?kode ?urutan WHERE {
  ?pos tm:titikPada ?titik ;
       tm:koridorPada ?koridor ;
       tm:urutan ?urutan .
  ?koridor tm:kodeKoridor ?kode .
}
ORDER BY ?kode""",
    "titik_berikutnya": """
SELECT ?nama WHERE {
  ?titik tm:berikutnya ?x .
  ?x tm:namaTitik ?nama .
}
ORDER BY ?nama""",
    "titik_sebelumnya": """
SELECT ?nama WHERE {
  ?titik tm:sebelumnya ?x .
  ?x tm:namaTitik ?nama .
}
ORDER BY ?nama""",
    "koordinat": """
SELECT ?titik ?nama ?lat ?lon ?kode WHERE {
  ?titik tm:namaTitik ?nama ;
         tm:latitude ?lat ;
         tm:longitude ?lon ;
         tm:dilayaniOleh ?koridor .
  ?koridor tm:kodeKoridor ?kode .
}""",
    "sumber": """
SELECT ?judul ?penerbit ?url WHERE {
  ?s a tm:SumberData ;
     tm:judulSumber ?judul ;
     tm:penerbitSumber ?penerbit ;
     tm:urlSumber ?url .
}
ORDER BY ?s""",
    "sisi_berikutnya": "SELECT ?a ?b WHERE { ?a tm:berikutnya ?b }",
    "sisi_dilayani": "SELECT ?a ?b WHERE { ?a tm:dilayaniOleh ?b }",
    "terhubung": """
SELECT ?tujuan WHERE {
  ?titik tm:terhubungDengan ?tujuan .
  FILTER(?tujuan != ?titik)
}""",
    "titik_transfer_uri": """
SELECT ?titik WHERE {
  ?titik tm:dilayaniOleh ?k1 , ?k2 .
  FILTER(?k1 != ?k2)
}""",
    "titik_ujung_uri": "SELECT DISTINCT ?titik WHERE { ?titik a tm:TitikUjungKoridor }",
}

# ---------------------------------------------------------------------------
# Pertanyaan kompetensi. 'beda' = hasilnya berbeda sebelum vs sesudah reasoning.
# 'param' = nama variabel yang diikat dari input ('titik' atau 'koridor').
# ---------------------------------------------------------------------------
KOMPETENSI = [
    {
        "id": "K1",
        "pertanyaan": "Titik pemberhentian apa saja yang dilayani sebuah koridor, sesuai urutannya?",
        "param": "koridor",
        "beda": True,
        "fitur": "Sifat owl:inverseOf",
        "axiom": "dilayaniOleh owl:inverseOf melayaniTitik",
        "penjelasan": (
            "Dataset hanya menyatakan titik dilayaniOleh koridor. Tidak ada triple "
            "'koridor melayaniTitik titik' yang ditulis eksplisit. Karena melayaniTitik adalah "
            "kebalikan (owl:inverseOf) dari dilayaniOleh, reasoner OWL 2 RL (aturan prp-inv1/prp-inv2) "
            "membentuk triple tersebut. Tanpa reasoning hasilnya kosong."
        ),
        "sparql": """
SELECT ?urutan ?nama WHERE {
  ?koridor tm:melayaniTitik ?titik .
  ?titik tm:namaTitik ?nama .
  ?pos tm:titikPada ?titik ;
       tm:koridorPada ?koridor ;
       tm:urutan ?urutan .
}
ORDER BY ?urutan""",
    },
    {
        "id": "K2",
        "pertanyaan": "Koridor apa saja yang melayani sebuah titik pemberhentian?",
        "param": "titik",
        "beda": False,
        "fitur": "Pencocokan pola dasar",
        "axiom": "-",
        "penjelasan": "Fakta dilayaniOleh ditulis eksplisit di ontologi, sehingga hasilnya sama sebelum dan sesudah reasoning.",
        "sparql": """
SELECT ?kode ?nama WHERE {
  ?titik tm:dilayaniOleh ?koridor .
  ?koridor tm:kodeKoridor ?kode ;
           tm:namaKoridor ?nama .
}
ORDER BY ?kode""",
    },
    {
        "id": "K3",
        "pertanyaan": "Titik mana saja yang dapat dicapai (terhubung dalam jaringan) dari sebuah titik?",
        "param": "titik",
        "beda": True,
        "fitur": "owl:TransitiveProperty + owl:SymmetricProperty + rdfs:subPropertyOf",
        "axiom": "berikutnya rdfs:subPropertyOf terhubungDengan; terhubungDengan adalah Transitive dan Symmetric",
        "penjelasan": (
            "Dataset hanya mencatat pasangan titik berurutan (berikutnya). Karena berikutnya adalah "
            "sub-properti terhubungDengan, setiap pasangan berurutan juga terhubung. Sifat transitif "
            "(prp-trp) menyambung pasangan itu sepanjang koridor, dan sifat simetris (prp-symp) membuatnya dua arah. "
            "Terminal Kalimas dilayani dua koridor, sehingga keterhubungan menyeberang ke koridor lain. "
            "Tanpa reasoning tidak ada satu pun triple terhubungDengan."
        ),
        "sparql": """
SELECT DISTINCT ?nama WHERE {
  ?titik tm:terhubungDengan ?tujuan .
  ?tujuan tm:namaTitik ?nama .
  FILTER(?tujuan != ?titik)
}
ORDER BY ?nama""",
    },
    {
        "id": "K4",
        "pertanyaan": "Titik mana yang dilayani lebih dari satu koridor (titik transfer)?",
        "param": None,
        "beda": False,
        "fitur": "Agregasi: COUNT, GROUP BY, HAVING",
        "axiom": "-",
        "penjelasan": "Memakai agregasi atas fakta eksplisit dilayaniOleh. Hasil sama sebelum dan sesudah reasoning.",
        "sparql": """
SELECT ?nama (COUNT(DISTINCT ?koridor) AS ?jumlahKoridor) WHERE {
  ?titik tm:dilayaniOleh ?koridor ;
         tm:namaTitik ?nama .
}
GROUP BY ?titik ?nama
HAVING (COUNT(DISTINCT ?koridor) > 1)""",
    },
    {
        "id": "K5",
        "pertanyaan": "Titik mana yang merupakan titik ujung (awal atau akhir) sebuah koridor?",
        "param": None,
        "beda": True,
        "fitur": "rdfs:range",
        "axiom": "range dari titikAwal dan titikAkhir = TitikUjungKoridor",
        "penjelasan": (
            "Ontologi tidak menyatakan 'rdf:type TitikUjungKoridor' pada individu mana pun. "
            "Karena range dari titikAwal dan titikAkhir adalah TitikUjungKoridor, objek dari kedua properti itu "
            "otomatis bertipe TitikUjungKoridor (aturan prp-rng). Tanpa reasoning hasilnya kosong."
        ),
        "sparql": """
SELECT ?nama WHERE {
  ?titik a tm:TitikUjungKoridor ;
         tm:namaTitik ?nama .
}
ORDER BY ?nama""",
    },
    {
        "id": "K6",
        "pertanyaan": "Berapa jumlah titik pemberhentian pada setiap koridor?",
        "param": None,
        "beda": False,
        "fitur": "Agregasi: COUNT, GROUP BY",
        "axiom": "-",
        "penjelasan": "Menghitung baris posisi titik per koridor dari fakta eksplisit. Hasil sama sebelum dan sesudah reasoning.",
        "sparql": """
SELECT ?kode (COUNT(?pos) AS ?jumlahTitik) WHERE {
  ?pos tm:koridorPada ?koridor .
  ?koridor tm:kodeKoridor ?kode .
}
GROUP BY ?kode
ORDER BY ?kode""",
    },
    {
        "id": "K7",
        "pertanyaan": "Titik mana saja yang termasuk simpul transportasi?",
        "param": None,
        "beda": True,
        "fitur": "rdfs:subClassOf (hierarki 3 tingkat)",
        "axiom": "Terminal ⊑ TitikPemberhentian ⊑ SimpulTransportasi",
        "penjelasan": (
            "Tidak ada individu yang ditulis bertipe SimpulTransportasi. Reasoner menelusuri rantai subkelas "
            "(aturan cax-sco): Terminal/Bandara/TitikUjungKoridor adalah TitikPemberhentian, dan "
            "TitikPemberhentian adalah SimpulTransportasi. Tanpa reasoning hasilnya kosong."
        ),
        "sparql": """
SELECT DISTINCT ?nama WHERE {
  ?titik a tm:SimpulTransportasi ;
         tm:namaTitik ?nama .
}
ORDER BY ?nama""",
    },
    {
        "id": "K8",
        "pertanyaan": "Titik apa saja yang akan dilalui setelah sebuah titik menurut urutan dataset?",
        "param": "titik",
        "beda": False,
        "fitur": "Property path (berikutnya+)",
        "axiom": "-",
        "penjelasan": "Property path berikutnya+ menelusuri rantai fakta eksplisit, jadi hasilnya sama sebelum dan sesudah reasoning.",
        "sparql": """
SELECT DISTINCT ?nama WHERE {
  ?titik tm:berikutnya+ ?lanjut .
  ?lanjut tm:namaTitik ?nama .
}
ORDER BY ?nama""",
    },
]

KOMPETENSI_BY_ID = {k["id"]: k for k in KOMPETENSI}

# ---------------------------------------------------------------------------
# Pemeriksaan kualitas data (spesifikasi D)
# ---------------------------------------------------------------------------
KUALITAS = [
    {
        "id": "Q1",
        "judul": "Titik tanpa koordinat GPS",
        "tujuan": "Menemukan titik pemberhentian yang belum punya latitude/longitude (data tidak lengkap).",
        "graph": "inferred",
        "sparql": """
SELECT ?nama WHERE {
  ?titik a tm:TitikPemberhentian ;
         tm:namaTitik ?nama .
  FILTER NOT EXISTS { ?titik tm:latitude ?lat }
}
ORDER BY ?nama""",
        "ok_jika_kosong": True,
        "perbaikan": (
            "Koordinat tidak dapat diisi dari dalam aplikasi karena belum terverifikasi dan tidak boleh dikarang. "
            "Perbaikan: isi kolom latitude/longitude di data/source/trans_manado_stops.csv setelah survei, "
            "jalankan python scripts/build_ontology.py, lalu restart aplikasi. Halaman Peta akan menampilkan marker otomatis."
        ),
    },
    {
        "id": "Q2",
        "judul": "Nama titik yang muncul lebih dari satu kali (duplikat)",
        "tujuan": "Menemukan titik yang dicatat pada lebih dari satu baris di stops.csv.",
        "graph": "inferred",
        "sparql": """
SELECT ?nama (COUNT(?pos) AS ?jumlahBaris) WHERE {
  ?pos tm:titikPada ?titik .
  ?titik tm:namaTitik ?nama .
}
GROUP BY ?titik ?nama
HAVING (COUNT(?pos) > 1)""",
        "ok_jika_kosong": False,
        "perbaikan": (
            "Terminal Kalimas tercatat dua kali (akhir Koridor 1 dan awal Koridor 2). Ini bukan kesalahan, "
            "melainkan titik transfer. Perbaikan yang sudah diterapkan di scripts/build_ontology.py: kedua baris "
            "digabung menjadi SATU individu titik (nama tidak diubah) dan kedua kemunculannya disimpan sebagai "
            "PosisiTitik terpisah. Tanpa ini, Terminal Kalimas terhitung dua titik berbeda."
        ),
    },
    {
        "id": "Q3",
        "judul": "Titik yang tidak dilayani koridor mana pun",
        "tujuan": "Memastikan setiap titik terhubung ke minimal satu koridor (data yatim).",
        "graph": "inferred",
        "sparql": """
SELECT ?nama WHERE {
  ?titik a tm:TitikPemberhentian ;
         tm:namaTitik ?nama .
  FILTER NOT EXISTS { ?titik tm:dilayaniOleh ?k }
}""",
        "ok_jika_kosong": True,
        "perbaikan": "Tidak ada perbaikan diperlukan bila hasil kosong.",
    },
    {
        "id": "Q4",
        "judul": "Titik awal koridor tidak sama dengan titik urutan pertama",
        "tujuan": "Memeriksa konsistensi antara properti titikAwal dan urutan 1 pada daftar titik.",
        "graph": "inferred",
        "sparql": """
SELECT ?kode WHERE {
  ?koridor tm:kodeKoridor ?kode ;
           tm:titikAwal ?awal .
  FILTER NOT EXISTS {
    ?pos tm:koridorPada ?koridor ;
         tm:urutan 1 ;
         tm:titikPada ?awal .
  }
}""",
        "ok_jika_kosong": True,
        "perbaikan": "Tidak ada perbaikan diperlukan bila hasil kosong. Pemeriksaan silang JSON, routes.csv, dan stops.csv dilakukan juga oleh skrip pembangun ontologi.",
    },
]
