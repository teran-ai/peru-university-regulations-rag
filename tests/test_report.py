from scripts.report_chunks import heading_leaks, heading_titles, repeated_in_section

CHAPTER = ("CAPÍTULO VIII OBSERVACIONES Y/O CANCELACIONES DE LOS TRABAJOS DE INVESTIGACIÓN O TESIS REGISTRADOS "
           "EN EL RECOLECTOR DIGITAL RENATI (*)")


def chunk(text, kind="article", section=CHAPTER):
    return {"file": "renati.pdf", "kind": kind, "section": section, "text": "Reglamento RENATI > ruta\n" + text}


def test_heading_text_inside_an_article_body_is_a_leak():
    c = chunk("20.2 … efectuadas.\nDIGITAL RENATI (*) Facilitando para ello, los documentos …")
    assert heading_leaks(c, [CHAPTER]) == ["DIGITAL RENATI (*)"]


def test_acronyms_signatures_and_preamble_titles_are_not_leaks():
    c = chunk("informa a la SUNEDU y al SINEACE según la RCD N° 174-2019-SUNEDU/CD. La Sunedu RENATI publica.")
    assert heading_leaks(c, [CHAPTER]) == []
    preamble = chunk("REGLAMENTO DEL REGISTRO … – RENATI (*)\n(*) Denominación modificada", kind="preamble")
    assert heading_leaks(preamble, [CHAPTER]) == []
    other_caps = chunk("ARTÍCULO I Objeto. POR TANTO mando")    # uppercase but not in any heading
    assert heading_leaks(other_caps, [CHAPTER]) == []


def test_heading_titles_are_every_level_of_the_section_paths():
    cs = [chunk("…", section="TÍTULO I A > CAPÍTULO II B"), chunk("…", section="TÍTULO I A")]
    assert heading_titles(cs) == {"renati.pdf": ["CAPÍTULO II B", "TÍTULO I A"]}


def test_heading_line_read_twice_into_the_section_path():
    assert repeated_in_section(CHAPTER + " EN EL RECOLECTOR") == ["EN EL RECOLECTOR"]
    assert repeated_in_section(CHAPTER) == []


def test_same_name_on_two_levels_is_not_a_repeat():
    sunedu = "SUPERINTENDENCIA NACIONAL DE EDUCACIÓN SUPERIOR UNIVERSITARIA (SUNEDU)"
    assert repeated_in_section(f"CAPÍTULO II {sunedu} > SUBCAPÍTULO I {sunedu}") == []
