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
