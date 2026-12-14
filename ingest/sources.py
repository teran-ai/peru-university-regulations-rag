"""Registry of source documents (mirrors docs/sources.md) and their per-file extraction rules."""

from dataclasses import dataclass, field
import re


@dataclass(frozen=True)
class DocSpec:
    file: str
    doc_id: str              # short slug used in chunk_id
    document: str
    short: str               # label at the start of each chunk ("Ley 30220 > ...")
    issuer: str
    version_date: str
    in_force: bool
    pages: tuple[int, int]   # 1-based, inclusive range to index
    article_rx: tuple[re.Pattern, ...]            # article header; group 1 = article number
    preamble_label: str = "Preámbulo"             # label for text before the first heading/article
    columns: int = 1
    body_box: tuple[float, float] | None = None   # (top, bottom) crop that drops header/footer zones
    drop: tuple[re.Pattern, ...] = field(default_factory=tuple)  # lines removed on every page
    end_marker: re.Pattern | None = None          # this line and everything after it is dropped
    article_notes: dict[str, str] = field(default_factory=dict)  # article label -> note
    available: bool = True
    # how answers cite this document: "(<cite_name>, art. 45 — <cite_version>)"
    cite_name: str = ""
    cite_version: str = ""
    scope: str = "general"   # general = law / SUNEDU, applies to every university · utp = only UTP
    url: str = ""            # official source, the same link as in docs/sources.md (tests/test_sources.py checks it)
    # direct link to the official PDF and its sha256, for scripts/fetch_sources.py; empty = no PDF to download
    # (the file is made by hand, see the docs/sources.md notes)
    download_url: str = ""
    sha256: str = ""


def _rx(*patterns: str) -> tuple[re.Pattern, ...]:
    return tuple(re.compile(p) for p in patterns)


LEY_30220 = DocSpec(
    file="ley-30220_actualizada_2026-07-02.pdf",
    url="https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma=50",
    download_url="https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma=50",
    sha256="f1f8ea03fc47c00acff86f70a22df2ecb60af64750b4ceb6cf3f389f11ba39b3",
    doc_id="ley30220",
    document="Ley 30220, Ley Universitaria",
    short="Ley 30220",
    cite_name="Ley 30220",
    cite_version="versión 02/07/2026",
    issuer="Congreso / El Peruano",
    version_date="2026-07-02",
    in_force=True,
    pages=(4, 35),            # 1 = cover, 2-3 = table of contents
    columns=2,
    body_box=(70, 745),       # header: page no. + "NORMAS LEGALES ACTUALIZADAS" + "Ley Universitaria"; footer: "Ley Universitaria", "Inicio"
    # modified articles open with a quote: “Artículo 1. Objeto de la Ley
    article_rx=_rx(r"^[“\"]?Artículo (\d+(?:-[A-Z])?)\.\s+\S"),
    end_marker=re.compile(r"^Comuníquese al señor Presidente"),   # promulgation formula and signatures
)

RENATI = DocSpec(
    file="sunedu_renati_texto-integrado_2023.pdf",
    url="https://www.gob.pe/institucion/sunedu/informes-publicaciones/991491-reglamento-del-registro-nacional-de-trabajos-conducentes-a-grados-y-titulos-renati",
    download_url="https://cdn.www.gob.pe/uploads/document/file/4494607/Texto%20integrado%20del%20Reglamento%20Renati.pdf?v=1683039635",
    sha256="db6873cfbcdc9128eeeb5c98e910c57381d373322eeba18f7a2534184054e6ef",
    doc_id="renati",
    document="Reglamento RENATI (texto integrado)",
    short="Reglamento RENATI",
    cite_name="Reglamento RENATI",
    cite_version="texto integrado 03/2023",
    issuer="SUNEDU",
    version_date="2023-03",
    in_force=True,
    pages=(5, 27),            # 1-4 = cover, credits, table of contents; 28-48 = statement of reasons (excluded)
    columns=2,
    body_box=(70, 585),       # header: "REGLAMENTO DEL REGISTRO..." + "MARZO 2023"; footer: "- N -"
    preamble_label="Presentación",
    article_rx=_rx(
        r"^ARTÍCULO ([IVX]+)\s*\.\s*-",           # Título Preliminar: ARTÍCULO I.- Principio de Legalidad
        r"^Artículo (\d+)°\s*\.?\s*-",            # Artículo 8°.- / Artículo 1°. -
    ),
    drop=_rx(                  # safety net in case a header falls inside the body box
        r"^MARZO 2023$",
        r"^REGLAMENTO DEL REGISTRO NACIONAL DE TRABAJOS$",
        r"^CONDUCENTES A GRADOS Y TÍTULOS - RENATI( MARZO 2023)?$",
        r"^- \d+ -$",
    ),
)

# Validity of the RNGT arts. 9 and 11 amendments, resolved here so the LLM never computes the date.
_RNGT_VALIDITY_NOTE = ("La modificación entró en vigencia a más tardar a los 60 días hábiles contados desde el 17/01/2026 "
                       "(RCD 0003-2026, art. 3), aprox. mediados de abril de 2026; ya está vigente.")

RCD_0003_2026 = DocSpec(
    file="sunedu_rcd-0003-2026.pdf",
    url="https://busquedas.elperuano.pe/dispositivo/NL/2477436-1",
    doc_id="rcd0003",
    document="RCD N° 0003-2026-SUNEDU-CD (modifica el Reglamento del Registro Nacional de Grados y Títulos)",
    short="RCD 0003-2026-SUNEDU-CD",
    cite_name="RCD 0003-2026",
    issuer="SUNEDU",
    version_date="2026-01-15",
    in_force=True,
    pages=(1, 12),
    preamble_label="Considerandos",
    article_rx=_rx(r"^Artículo (\d+(?:-A)?)\.-"),
    drop=_rx(
        # browser print header: date/time + page title (same line), every page
        r"^\d{1,2}/\d{1,2}/\d{2}, \d{1,2}:\d{2} [ap]\. ?m\.",
        r"^Aprueban modificación del Reglamento del Registro Nacional de Grados y Títulos - RESOLUCI",
        # browser print footer: URL + "n/12", every page
        r"^https://busquedas\.elperuano\.pe/\S+( \d{1,2}/12)?$",
        r"^\d{1,2}/12$",
        # page 1 search bar and buttons
        r"^Buscar por palabra, OP \(formato",
        r"^((Buscar|Filtros|PDF|Cuadernillo|HTML)\s*)+$",
        # last page footer
        r"^Buscador El Peruano",
        r"^2477436-1$",
    ),
    end_marker=re.compile(r"^Regístrese y publíquese"),   # closing formula and signature
    article_notes={
        # in Spanish: the user reads it in the answer ("Nota (RNGT art. 11): …")
        "RNGT art. 9": _RNGT_VALIDITY_NOTE,
        "RNGT art. 11": _RNGT_VALIDITY_NOTE,
    },
)

_UTP_DROP = _rx(
    r"^Reglamento de Grados y Títulos$",
    r"^Código: REC – RG002$",
    r"^Versión: \d+$",
    r"^Página \d+ de \d+$",
    r"^Prohibida la reproducción total o parcial de este documento",
)

UTP_V13 = DocSpec(
    file="utp_ggtt_v13_2026.pdf",
    url="https://www.utp.edu.pe/web/sites/default/files/transparencia/REC%20-%20RG002%20Reglamento%20de%20Grados%20y%20Ti%CC%81tulos%20v13%20-%20PT-01.pdf",
    download_url="https://www.utp.edu.pe/web/sites/default/files/transparencia/REC%20-%20RG002%20Reglamento%20de%20Grados%20y%20Ti%CC%81tulos%20v13%20-%20PT-01.pdf",
    sha256="602aa721ee8322c6aa439e8634f69d5addd9d4a13252eada05d62a7ff5c9eb52",
    doc_id="utp_v13",
    document="Reglamento de Grados y Títulos UTP v13",
    short="Reglamento GyT UTP v13",
    cite_name="Reglamento GyT UTP v13",
    scope="utp",
    issuer="UTP",
    version_date="2026-10-21",
    in_force=True,
    pages=(3, 22),            # 1 = cover, 2 = table of contents
    article_rx=_rx(r"^Artículo (\d+)\.\s"),
    drop=_UTP_DROP,
)

UTP_V05 = DocSpec(
    file="utp_ggtt_v05_2022.pdf",
    url="https://www.utp.edu.pe/sites/default/files/transparencia/REC%E2%80%93RG002%20Reglamento%20de%20Grados%20y%20Titulos%20-%20PT.pdf",
    doc_id="utp_v05",
    document="Reglamento de Grados y Títulos UTP v05",
    short="Reglamento GyT UTP v05",
    cite_name="Reglamento GyT UTP v05",
    scope="utp",
    issuer="UTP",
    version_date="2022-12-07",
    in_force=False,           # replaced by v13: trap document
    pages=(3, 22),            # to confirm when the real v05 is available
    article_rx=_rx(r"^Artículo (\d+)\.\s"),
    drop=_UTP_DROP,
    available=False,          # pending: real v05 not found (see docs/sources.md)
)

ALL_DOCS = (LEY_30220, RENATI, RCD_0003_2026, UTP_V13, UTP_V05)
