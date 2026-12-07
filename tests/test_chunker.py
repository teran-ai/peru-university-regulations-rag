from ingest import chunker
from ingest.chunker import (Paragraph, join_wrapped, paragraphs, parse_units, split_paragraphs,
                            word_vocabulary)
from ingest.load_pdf import Line
from ingest.sources import LEY_30220, RCD_0003_2026, RENATI, UTP_V13


def lines(*texts, page=1):
    return [Line(page, t) for t in texts]


def test_ley_quoted_article_header_and_note_stays_inside():
    units = parse_units(LEY_30220, lines(
        "CAPÍTULO I",
        "DISPOSICIONES GENERALES",
        "“Artículo 1. Objeto de la Ley",
        "La presente ley tiene por objeto establecer que",
        "con respeto a la Constitución y las leyes.” (*) Artículo",
        "modificado por el artículo 2 de la Ley N° 31520,",
        "publicada el 21 de julio de 2022.",
        "Artículo 2. Ámbito de aplicación",
        "La presente Ley regula a las universidades.",
    ))
    assert [u.label for u in units] == ["Artículo 1", "Artículo 2"]
    assert units[0].section == "CAPÍTULO I DISPOSICIONES GENERALES"
    assert "modificado por el artículo 2 de la Ley N° 31520" in " ".join(ln.text for ln in units[0].lines)


def test_ley_article_quoted_inside_a_disposition_is_not_an_article():
    units = parse_units(LEY_30220, lines(
        "DISPOSICIONES COMPLEMENTARIAS",
        "MODIFICATORIAS",
        "Primera. Modificación del primer párrafo del",
        "artículo 10 del Decreto Legislativo 882",
        "“Artículo 10. El Ministerio de Educación puede imponer sanciones.",
        "Segunda. Modificación del artículo 5 de la Ley 26271",
    ))
    assert [u.label for u in units] == ["Disposiciones Complementarias Modificatorias – Primera",
                                        "Disposiciones Complementarias Modificatorias – Segunda"]


def test_derogated_disposition_is_not_in_force():
    units = parse_units(LEY_30220, lines(
        "DISPOSICIONES COMPLEMENTARIAS",
        "FINALES",
        "Primera. Mecanismos de fomento para mejorar",
        "universidades públicas (*) Disposición derogada",
        "por el artículo 3 de la Ley N° 31520, publicada el 21 de",
        "julio de 2022.",
        "Segunda. Facultad de Teología Pontificia y",
        "La Facultad se gobierna por su propio Estatuto.",
    ))
    assert units[0].in_force is False
    assert units[0].note == "derogada por el artículo 3 de la Ley N° 31520, publicada el 21 de julio de 2022"
    assert units[1].in_force is True


def test_article_with_a_derogated_numeral_stays_in_force():
    units = parse_units(LEY_30220, lines(
        "Artículo 45. Obtención de grados y títulos",
        "La obtención de grados y títulos se realiza de acuerdo a las exigencias académicas que cada",
        "universidad establezca en sus respectivas normas internas, según los requisitos mínimos siguientes.",
        "45.3 Texto (*) Numeral derogado por el artículo 1 de la Ley N° 99999, publicada el 1 de enero de 2020.",
    ))
    assert units[0].in_force is True


def test_renati_uppercase_disposition_right_after_heading_is_not_heading_text():
    units = parse_units(RENATI, lines(
        "DISPOSICIÓN",
        "COMPLEMENTARIA",
        "MODIFICATORIA",
        "ÚNICA.– (*)",
        "(*) Disposición derogada por el Artículo 6 de",
        "la RCD N° 174-2019-SUNEDU/CD, publicada el",
        "27 de diciembre de 2019.",
    ))
    assert len(units) == 1
    assert units[0].label == "Disposición Complementaria Modificatoria – Única"
    assert units[0].in_force is False


def test_renati_removed_chapter_creates_one_derogated_unit_per_article():
    units = parse_units(RENATI, lines(
        "CAPÍTULO VI",
        "ALOJAMIENTO DE METADATOS",
        "(*) Capítulo eliminado al haberse derogado sus dos únicos artículos 17° y 18° por",
        "el Artículo 6 de la RCD N° 174-2019-SUNEDU/CD, publicada el 27 de diciembre de",
        "2019.",
        "CAPÍTULO VII",
        "OTRO",
        "Artículo 19°. - Alojamiento de metadatos",
        "19.1 Texto.",
    ))
    assert [(u.label, u.in_force) for u in units] == [("Artículo 17", False), ("Artículo 18", False),
                                                      ("Artículo 19", True)]
    assert "RCD N° 174-2019-SUNEDU/CD" in units[0].note


def test_renati_chapter_note_is_attached_to_the_first_article_not_loose():
    units = parse_units(RENATI, lines(
        "CAPÍTULO III",
        "RECOLECTOR DIGITAL(*)",
        "(*) Denominación modificada por el Artículo 2 de la RCD N° 174-2019-SUNEDU/CD, publicada el 27 de",
        "diciembre de 2019.",
        "Artículo 9°.- Naturaleza del Recolector Digital",
        "El Recolector Digital es una plataforma.",
    ))
    assert [u.kind for u in units] == ["article"]
    assert units[0].lines[0].text.startswith("Artículo 9°")
    assert [ln.text for ln in units[0].lines[-3:]] == [
        "Nota del capítulo:",
        "(*) Denominación modificada por el Artículo 2 de la RCD N° 174-2019-SUNEDU/CD, publicada el 27 de",
        "diciembre de 2019.",
    ]


def test_rcd_nested_rngt_articles_and_own_articles():
    units = parse_units(RCD_0003_2026, lines(
        "VISTOS:",
        "Que, la Sunedu administra el Registro;",
        "SE RESUELVE:",
        "Artículo 1.- Aprobar la modificación del Reglamento",
        "en los siguientes términos:",
        "Artículo 4.- Glosario",
        "4.8 Registro Nacional de Grados y Títulos",
        "Artículo 9.- Del diploma",
        "Artículo 2.- Aprobar la incorporación del artículo 17-A y la Cuarta",
        "Artículo 17-A.- De la cancelación de la inscripción en el registro",
        "Cuarta.- Toda referencia en el presente Reglamento a la Digrat",
        "Artículo 3.- Plazo de adecuación",
        "Artículo 4.- Publicación y difusión",
    ))
    assert [u.label for u in units] == [
        "Considerandos",
        "RCD 0003-2026 art. 1",
        "RNGT art. 4 (amended by RCD 0003-2026 art. 1)",
        "RNGT art. 9 (amended by RCD 0003-2026 art. 1)",
        "RCD 0003-2026 art. 2",
        "RNGT art. 17-A (incorporated by RCD 0003-2026 art. 2)",
        "RNGT Cuarta Disposición Complementaria Final (incorporated by RCD 0003-2026 art. 2)",
        "RCD 0003-2026 art. 3",
        "RCD 0003-2026 art. 4",
    ]
    rngt9 = units[3]
    assert rngt9.note == RCD_0003_2026.article_notes["RNGT art. 9"]
    assert "ya está vigente" in rngt9.note and "17/01/2026" in rngt9.note
    assert units[2].note == ""


def test_utp_title_wrapped_over_two_lines():
    units = parse_units(UTP_V13, lines(
        "TÍTULO IX DEL PROCESO DE TITULACIÓN PARA TÍTULO PROFESIONAL, TÍTULO DE",
        "SEGUNDA ESPECIALIDAD PROFESIONAL",
        "CAPÍTULO I: DEL ASESOR",
        "Artículo 40. El asesor es designado por la facultad.",
    ))
    assert units[0].section == ("TÍTULO IX DEL PROCESO DE TITULACIÓN PARA TÍTULO PROFESIONAL, TÍTULO DE "
                                "SEGUNDA ESPECIALIDAD PROFESIONAL > CAPÍTULO I: DEL ASESOR")


def test_paragraphs_break_at_numerals_and_notes():
    paras = paragraphs(lines("Artículo 8. Responsabilidades", "de las universidades:", "8.1 Primera regla",
                             "que sigue aquí.", "(*) Artículo modificado por la RCD"))
    assert [p.text for p in paras] == ["Artículo 8. Responsabilidades de las universidades:",
                                       "8.1 Primera regla que sigue aquí.", "(*) Artículo modificado por la RCD"]


def test_hyphen_at_line_end_joins_without_space():
    paras = paragraphs(lines("aprobado por Resolución del Consejo Directivo N° 009-", "2015-SUNEDU/CD",
                             "en los siguientes términos - con guion suelto", "que sigue."))
    assert paras[0].text == ("aprobado por Resolución del Consejo Directivo N° 009-2015-SUNEDU/CD "
                             "en los siguientes términos - con guion suelto que sigue.")


def test_hyphenated_word_split_by_line_break_is_rejoined():
    vocab = word_vocabulary(lines("la potestad autode-", "terminativa", "cooperación económica",
                                  "y el económico régimen"))
    assert join_wrapped("la potestad autode-", "terminativa para administrar", vocab) == \
        "la potestad autodeterminativa para administrar"


def test_hyphen_before_a_real_word_is_kept():
    vocab = word_vocabulary(lines("el régimen económico", "y la sustentación"))
    assert join_wrapped("cooperación técnica y económico-", "financiera", vocab) == \
        "cooperación técnica y económico-financiera"
    assert join_wrapped("antes de la sustentación-", "con la autorización", vocab) == \
        "antes de la sustentación-con la autorización"


def test_hyphen_before_digit_or_uppercase_is_kept():
    assert join_wrapped("Directivo N° 009-", "2015-SUNEDU/CD") == "Directivo N° 009-2015-SUNEDU/CD"
    assert join_wrapped("los protocolos OAI-", "PMH (Iniciativa") == "los protocolos OAI-PMH (Iniciativa"
    assert join_wrapped("incorporación del artículo 17-A y la", "Cuarta") == \
        "incorporación del artículo 17-A y la Cuarta"
    assert join_wrapped("Artículo 42-A.", "Reconocimiento") == "Artículo 42-A. Reconocimiento"


def test_split_never_starts_a_part_with_a_note(monkeypatch):
    monkeypatch.setattr(chunker, "count_tokens", lambda text: len(text.split()))
    paras = [Paragraph("uno dos tres cuatro", 1, 1), Paragraph("cinco seis siete ocho", 1, 1),
             Paragraph("(*) Numeral modificado por ley", 2, 2), Paragraph("nueve diez", 2, 2)]
    groups = split_paragraphs(paras, budget=5)
    assert all(not g[0].text.startswith("(*)") for g in groups)
    assert [p.text for p in groups[1]] == ["cinco seis siete ocho", "(*) Numeral modificado por ley"]


# --- paragraph starts: quoted terms and numeral references inside a sentence --------------------------

def _texts(*lines):
    return [p.text for p in paragraphs([Line(1, t) for t in lines])]


def test_quoted_term_continues_an_unfinished_sentence():
    assert _texts("incluyen, de forma preventiva, el rótulo", "“Observado” en el registro del trabajo") == \
        ["incluyen, de forma preventiva, el rótulo “Observado” en el registro del trabajo"]
    assert len(_texts("se efectúa de acuerdo con las", "“Directrices para el procesamiento de información en")) == 1
    assert len(_texts("los campos establecidos en el Anexo N° 04 -", "“Manual de Instrucciones del llenado”,")) == 1


def test_quote_still_opens_amended_numerals_and_articles():
    assert len(_texts("Los requisitos mínimos son los siguientes:", "“45.1 Grado de Bachiller: requiere haber")) == 2
    assert len(_texts("Artículo 13. Finalidad", "“13.1. La Superintendencia Nacional de")) == 2
    assert len(_texts("DISPOSICIONES GENERALES", "“Artículo 1. Objeto de la Ley")) == 2


def test_numeral_reference_inside_a_sentence_does_not_open_a_paragraph():
    assert _texts("las disposiciones contenidas en los numerales", "8.1, 8.2 y 8.3 del Artículo 8° se implementarán") == \
        ["las disposiciones contenidas en los numerales 8.1, 8.2 y 8.3 del Artículo 8° se implementarán"]
    assert len(_texts("En los casos previstos en los incisos 98.1 y", "98.2 los postulantes se sujetan")) == 1
    assert len(_texts("deberá aplicarse lo dispuesto en el numeral", "4.5 de los “Criterios técnicos")) == 1


def test_numeral_followed_by_a_capital_opens_a_paragraph():
    assert len(_texts("conducentes a grados y títulos registrados", "20.1 En caso la universidad")) == 2
    assert len(_texts("Artículo 126. Bienestar universitario", "126.1. Las universidades brindan")) == 2
