"""Ekspor pertanyaan kompetensi + kueri SPARQL ke docs/pertanyaan_kompetensi.md"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from queries import KOMPETENSI, KUALITAS, PREFIX_TEXT

out = ["# Pertanyaan Kompetensi dan Kueri SPARQL\n",
       "Dihasilkan otomatis dari `queries.py` oleh `scripts/export_docs.py`. Hasil tanpa dan dengan reasoning "
       "dapat dilihat langsung di halaman `/reasoning` dan `/kompetensi` pada aplikasi, atau lewat `python tests/smoke_test.py`.\n"]
for k in KOMPETENSI:
    out.append(f"## {k['id']}. {k['pertanyaan']}\n")
    out.append(f"- Fitur SPARQL/OWL: {k['fitur']}")
    out.append(f"- Parameter: {'?' + k['param'] if k['param'] else '-'}")
    out.append(f"- Hasil berbeda sebelum vs sesudah reasoning: **{'Ya' if k['beda'] else 'Tidak'}**")
    if k["beda"]:
        out.append(f"- Aksioma penyebab: `{k['axiom']}`")
    out.append(f"- Penjelasan: {k['penjelasan']}\n")
    out.append("```sparql\n" + PREFIX_TEXT + "\n" + k["sparql"].strip() + "\n```\n")
out.append("# Pemeriksaan Kualitas Data\n")
for q in KUALITAS:
    out.append(f"## {q['id']}. {q['judul']}\n\n{q['tujuan']}\n")
    out.append("```sparql\n" + PREFIX_TEXT + "\n" + q["sparql"].strip() + "\n```\n")
    out.append(f"**Perbaikan:** {q['perbaikan']}\n")
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs" / "pertanyaan_kompetensi.md").write_text("\n".join(out), encoding="utf-8")
print("OK docs/pertanyaan_kompetensi.md")
