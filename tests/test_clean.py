import pytest

from ingest.load_pdf import is_dropped, normalize
from ingest.sources import LEY_30220, RCD_0003_2026, RENATI, UTP_V13

RCD_JUNK = [
    # pdfplumber puts the browser date/time and page title on one line
    "7/12/26, 7:50 a.m. Aprueban modificación del Reglamento del Registro Nacional de Grados y Títulos - RESOLUCION -",
    "https://busquedas.elperuano.pe/dispositivo/NL/2477436-1 11/12",
    "https://busquedas.elperuano.pe/dispositivo/NL/2477436-1",
    "3/12",
    "Buscar por palabra, OP (formato NNNNNNN",
    "PDF HTML Cuadernillo",
    "Buscar Filtros",
    "Buscador El Peruano – Diario Oficial – © 2026",
    "2477436-1",
]
RCD_KEEP = [
    "Fecha de publicación: 16/01/2026",
    "Aprueban modificación del Reglamento del",        # the real title on page 1, wrapped
    "Artículo 9.- Del diploma",
    "12.1 La Solicitud de inscripción de grados y títulos, suscrita por el Secretario",
]


@pytest.mark.parametrize("line", RCD_JUNK)
def test_rcd_browser_print_junk_is_dropped(line):
    assert is_dropped(line, RCD_0003_2026)


@pytest.mark.parametrize("line", RCD_KEEP)
def test_rcd_body_is_kept(line):
    assert not is_dropped(line, RCD_0003_2026)


@pytest.mark.parametrize("line", ["MARZO 2023", "REGLAMENTO DEL REGISTRO NACIONAL DE TRABAJOS",
                                  "CONDUCENTES A GRADOS Y TÍTULOS - RENATI", "- 12 -"])
def test_renati_page_headers_are_dropped(line):
    assert is_dropped(line, RENATI)


def test_renati_title_page_is_kept():
    assert not is_dropped("TÍTULOS – RENATI (*)", RENATI)


@pytest.mark.parametrize("line", ["Reglamento de Grados y Títulos", "Código: REC – RG002", "Versión: 13",
                                  "Página 7 de 22",
                                  "Prohibida la reproducción total o parcial de este documento sin la autorización de CAMC"])
def test_utp_page_headers_are_dropped(line):
    assert is_dropped(line, UTP_V13)


def test_utp_document_title_is_kept():
    assert not is_dropped("REGLAMENTO DE GRADOS Y TÍTULOS", UTP_V13)


def test_ley_end_marker_stops_before_signatures():
    assert LEY_30220.end_marker.search("Comuníquese al señor Presidente Constitucional de la")


def test_normalize_ligatures_and_spaces():
    assert normalize("modiﬁcado\tpor  la RCD ") == "modificado por la RCD"


# --- footnote numbers ------------------------------------------------------------------------------

from ingest.chunker import paragraphs
from ingest.load_pdf import Line, _line_text


def _line(parts):
    """A pdfplumber-like line from (text, size) runs; spaces between runs are added like the textmap does."""
    chars, text = [], ""
    for k, (run, size) in enumerate(parts):
        if k and run[0].isalpha():
            text += " "
        for ch in run:
            chars.append({"text": ch, "size": size})
            text += ch
    return {"text": text, "chars": chars}


def test_superscript_call_is_not_glued_to_the_year():
    line = _line([("antes del 10 de julio de 2014", 12.0), ("3", 8.0), ("acceden al grado", 12.0)])
    assert normalize(_line_text(line)) == "antes del 10 de julio de 2014 [nota 3] acceden al grado"


def test_two_digit_call_and_call_at_line_end():
    assert normalize(_line_text(_line([("máxima rigurosidad", 12.0), ("10", 8.0)]))) == "máxima rigurosidad [nota 10]"


def test_footnote_line_number_and_normal_digits():
    footnote = _line([("3", 6.5), ("Vigencia de la Ley Universitaria N° 30220.", 10.0)])
    assert normalize(_line_text(footnote)) == "[nota 3] Vigencia de la Ley Universitaria N° 30220."
    plain = _line([("un mínimo de 48 créditos y 360 horas", 12.0)])
    assert _line_text(plain) == plain["text"]


def test_footnote_line_opens_its_own_paragraph():
    ps = paragraphs([Line(6, "5) No tener deudas pendientes con la universidad."),
                     Line(6, "[nota 1] Ver Cuarta Disposición Transitoria del presente reglamento.")])
    assert [p.text[:8] for p in ps] == ["5) No te", "[nota 1]"]
