"""
Lapisan ontologi: memuat file OWL, menjalankan reasoning OWL 2 RL sekali saja
(di-cache), dan menjalankan kueri SPARQL berparameter.

Alur: OWL -> RDFLib -> owlrl -> SPARQL -> Flask
"""
import threading
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import owlrl
from rdflib import OWL, RDF, RDFS, XSD, Graph, Literal, Namespace, URIRef
from rdflib.plugins.sparql import prepareQuery

BASE = "http://example.org/transmanado#"
TM = Namespace(BASE)
OWL_FILE = Path(__file__).resolve().parent / "data" / "trans_manado.owl"

_NS = {"tm": TM, "rdf": RDF, "rdfs": RDFS, "owl": OWL, "xsd": XSD}
_lock = threading.Lock()
_cache = {}


def _load():
    """Muat OWL (graf eksplisit) lalu hitung closure OWL 2 RL (graf terinferensi)."""
    base = Graph()
    base.parse(str(OWL_FILE), format="xml")
    base.bind("tm", TM)

    inferred = Graph()
    inferred.bind("tm", TM)
    for triple in base:
        inferred.add(triple)
    owlrl.DeductiveClosure(
        owlrl.OWLRL_Semantics, axiomatic_triples=False, datatype_axioms=False
    ).expand(inferred)

    return {"base": base, "inferred": inferred}


def graphs():
    """Kembalikan {'base': graf eksplisit, 'inferred': graf hasil reasoning}.
    Reasoning hanya dihitung sekali (cache di memori proses)."""
    if not _cache:
        with _lock:
            if not _cache:
                _cache.update(_load())
    return _cache


def reload():
    """Buang cache (dipakai setelah file .owl diperbarui)."""
    with _lock:
        _cache.clear()
    return graphs()


def graph_info():
    g = graphs()
    return {
        "eksplisit": len(g["base"]),
        "terinferensi": len(g["inferred"]),
        "baru": len(g["inferred"]) - len(g["base"]),
    }


@lru_cache(maxsize=None)
def _prepared(text):
    return prepareQuery(text, initNs=_NS)


def _py(term):
    if isinstance(term, Literal):
        v = term.toPython()
        return float(v) if isinstance(v, Decimal) else v
    return str(term)


def run(sparql, graph="inferred", bindings=None):
    """Jalankan kueri SPARQL pada graf 'base' atau 'inferred'.

    Parameter pengguna TIDAK PERNAH disisipkan ke teks kueri (bukan f-string);
    nilainya diikat lewat initBindings pada kueri yang sudah di-prepare.
    """
    q = _prepared(sparql)
    init = {k: v for k, v in (bindings or {}).items()}
    res = graphs()[graph].query(q, initBindings=init)
    return [{str(k): _py(v) for k, v in row.asdict().items()} for row in res]


def local(uri):
    return str(uri).replace(BASE, "")


def uri_if(local_name, cls):
    """Ubah nama lokal dari input pengguna menjadi URIRef hanya bila benar-benar
    individu bertipe `cls` di graf terinferensi (daftar putih)."""
    if not local_name:
        return None
    ref = URIRef(BASE + local_name)
    if (ref, RDF.type, TM[cls]) in graphs()["inferred"]:
        return ref
    return None
