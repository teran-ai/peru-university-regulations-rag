# Sources

Corpus of the RAG: Peruvian regulations on academic degrees and professional titles.
The PDFs live in `data/` and are **not versioned** (`data/*.pdf` is in `.gitignore`); download them from the official links below.

| # | File | Document | Issuer | Date / version | In force? | Notes | Official link |
|---|---|---|---|---|---|---|---|
| 1 | `ley-30220_actualizada_2026-07-02.pdf` | Ley 30220, Ley Universitaria | Congreso / El Peruano | Updated to 2026-07-02 (includes Ley 32680) | Yes | Keep "modificado por" notes attached to each article | <https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma=50> |
| 2 | `sunedu_renati_texto-integrado_2023.pdf` | Reglamento RENATI (integrated text) | SUNEDU | March 2023 (RCD 033-2016, amended 174-2019 and 084-2022) | Yes, per 2023 integrated text | Index pages 1–27 only; 28–48 = statement of reasons (exclude) | <https://www.gob.pe/institucion/sunedu/informes-publicaciones/991491-reglamento-del-registro-nacional-de-trabajos-conducentes-a-grados-y-titulos-renati> |
| 3 | `sunedu_rcd-0003-2026.pdf` | RCD N° 0003-2026-SUNEDU-CD (amends RNGT Regulation 2015) | SUNEDU | 2026-01-15, published 2026-01-16 | Yes | Only amended articles; arts. 9 and 11 in force within max 60 business days; browser printout (clean header/footer) | <https://busquedas.elperuano.pe/dispositivo/NL/2477436-1> |
| 4 | `utp_ggtt_v13_2026.pdf` | Reglamento de Grados y Títulos UTP v13 | UTP | RR 0429-2026, 2026-10-21 | Yes | — | <https://www.utp.edu.pe/web/sites/default/files/transparencia/REC%20-%20RG002%20Reglamento%20de%20Grados%20y%20Ti%CC%81tulos%20v13%20-%20PT-01.pdf> |
| 5 | `utp_ggtt_v05_2022.pdf` | Reglamento de Grados y Títulos UTP v05 | UTP | RR 0167-2022, 2022-12-07 | No (replaced by v13) | Trap document: never cite as in force. **Pending: real v05 not found (official URL now serves v13)** — not ingested | <https://www.utp.edu.pe/sites/default/files/transparencia/REC%E2%80%93RG002%20Reglamento%20de%20Grados%20y%20Titulos%20-%20PT.pdf> |

## Known issues

- **2026-12-07 · #5 pending: real v05 not found (official URL now serves v13).** The downloaded file has text
  identical to v13 ("Versión: 13", RR 0429-2026) on all 22 pages. It is registered in `ingest/sources.py` with
  `available=False` and `in_force=False`; it will be ingested when a genuine v05 copy is found.

## Ingestion notes

- **Derogated provisions** stay in the index as short chunks with `in_force=false` and a `note` naming the
  derogating norm, so the RAG can answer "it is derogated": RENATI arts. 4, 7, 17, 18 and 23 and final
  dispositions 4th, 8th, 10th, 11th and the single amending disposition (all by RCD 174-2019-SUNEDU/CD, art. 6);
  Ley 30220 first final disposition (Ley 31520, art. 3). RENATI arts. 17–18 are not printed in the integrated
  text: their chunks are built from the note "Capítulo eliminado al haberse derogado sus dos únicos artículos".
- **RCD 0003-2026** quotes the RNGT articles it amends: they are indexed as `RNGT art. N (amended by RCD
  0003-2026 art. 1)`. RNGT arts. 9 and 11 carry the note "Amendment took effect within max 60 business days
  counted from 2026-01-17 (RCD 0003-2026 art. 3), i.e. by approx. mid-April 2026; already in force." The date
  is resolved in the note so the LLM never computes it.
- **Ley 30220** includes articles 42-A, 65-A, 96-A, 96-B and 96-C, added by later laws.
