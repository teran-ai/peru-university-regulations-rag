"""Experiment (off by default): "not covered" decided by code when a question asks for names and the answer has none.

"¿Qué universidades tienen la licencia denegada?" → the LLM describes when a licence is denied instead of saying that
no university is named. missing_names() is true only when all of this holds:

1. the question has a single part and asks which institutions ("qué universidades", "cuáles son las escuelas",
   "lista de los institutos", "cómo se llaman las universidades");
2. the answer does not already say "no cubren";
3. outside its citations, the answer has no institution name that is also in the retrieved chunks. Words that come in
   the question do not count ("¿Qué facultades tiene la UTP?" → repeating "UTP" names no faculty).

When in doubt it keeps the answer: deleting a correct one is worse than missing a bad one.
"""

import re
import unicodedata

_NOUN = (r"(universidad(?:es)?|escuelas?|facultad(?:es)?|institutos?|conservatorios?|seminarios?|"
         r"institucion(?:es)?|entidad(?:es)?|oficinas?)\b")
_ASKS = re.compile(
    rf"\bque {_NOUN}"
    rf"|\bcual(?:es)?(?: es| son)?(?: las?| los| el)? {_NOUN}"
    rf"|\b(?:lista|relacion|nombres?) de (?:las? |los )?{_NOUN}"
    rf"|\bcomo se llaman? (?:las?|los|el) {_NOUN}")

_CAP = r"[A-ZÁÉÍÓÚÑ][\wÁÉÍÓÚÑáéíóúñü]*"
_SCHOOL = r"(?:Universidad|Escuela|Facultad|Instituto|Conservatorio|Seminario|Academia|Centro)"
_STATE = r"(?:Oficina|Ministerio|Superintendencia)"   # an answer only to "qué institución / entidad / oficina"


def _name_pattern(head: str) -> re.Pattern:
    """Head + capitalized words, with the connectors of a name in between; another head starts another name."""
    word = rf"(?!{_SCHOOL}\b|{_STATE}\b){_CAP}"
    return re.compile(rf"\b(?:{head}) (?:(?:de|del|la|las|los) )*{word}(?: (?:(?:de|del|la|las|los|y) )*{word})*"
                      r"(?: \((?P<acronym>[A-Z]{3,})\))?")


_SCHOOL_NAME = _name_pattern(_SCHOOL)
_ANY_NAME = _name_pattern(f"{_SCHOOL}|{_STATE}")
# capitalized words that do not tell one institution from another ("Escuela de Posgrado", "Universidad Nacional")
_GENERIC = set("""universidad escuela escuelas facultad instituto institutos conservatorio seminario academia centro
oficina ministerio superintendencia nacional nacionales regional mayor superior superiores publica publico privada
privado peruana peruano peru formacion artistica arte musica educacion estudios altos autonoma posgrado postgrado
profesional profesionales investigacion universitaria universitario pregrado consejo asamblea director rector decano
""".split())
_CITATION = re.compile(r"\([^()]*(?:\bart\.|\bDisp\.|\bRNGT\b|\bRCD\b|\bLey \d|\bReglamento\b)[^()]*\)")


def _plain(text: str) -> str:
    s = unicodedata.normalize("NFKD", text)
    return re.sub(r"\s+", " ", "".join(ch for ch in s if not unicodedata.combining(ch)).lower())


def asks_for_names(question: str) -> bool:
    """One question mark only: in a question with several parts the guard would delete the good ones."""
    return question.count("?") == 1 and bool(_ASKS.search(_plain(question)))


def _capitalized(text: str) -> set[str]:
    return {_plain(w) for w in re.findall(rf"\b{_CAP}", text)}


def names_in_answer(question: str, answer: str, chunks: list[dict]) -> list[str]:
    """Institution names of the chunks that the answer gives, by acronym or by more than half of their distinctive
    words. Words of the question and citations are ignored."""
    asked = set(re.findall(r"\w+", _plain(question)))
    said = _capitalized(_CITATION.sub(" ", answer))
    kind = _ASKS.search(_plain(question))
    wants_state = kind and next(filter(None, kind.groups())).startswith(("institucion", "entidad", "oficina"))
    found = []
    for c in chunks:
        for m in (_ANY_NAME if wants_state else _SCHOOL_NAME).finditer(c["text"]):
            name, acronym = m.group(0), _plain(m.group("acronym") or "")
            words = _capitalized(name) - _GENERIC - asked - {acronym}
            by_words = words and len(words & said) * 2 > len(words)
            by_acronym = acronym and acronym not in asked and acronym in said
            if (by_words or by_acronym) and name not in found:
                found.append(name)
    return found


def missing_names(question: str, answer: str, chunks: list[dict]) -> bool:
    return (asks_for_names(question) and "no cubren" not in _plain(answer)
            and not names_in_answer(question, answer, chunks))
