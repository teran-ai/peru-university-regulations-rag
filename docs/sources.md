# Fuentes

Corpus del RAG: normativa peruana sobre grados académicos y títulos profesionales.
Los PDF van en `data/` y **no se versionan** (`data/*.pdf` está en `.gitignore`); descárgalos de los enlaces
oficiales de abajo con `.venv/Scripts/python -m scripts.fetch_sources`, que verifica el sha256 de cada PDF
(enlace directo y hash en `ingest/sources.py`). La RCD 0003-2026 se imprime a PDF desde el navegador: el PDF de
El Peruano es una página de diario a 4 columnas que el chunker no procesa.

| # | Archivo | Documento | Emisor | Fecha / versión | ¿Vigente? | Notas | Enlace oficial |
|---|---|---|---|---|---|---|---|
| 1 | `ley-30220_actualizada_2026-07-02.pdf` | Ley 30220, Ley Universitaria | Congreso / El Peruano | Actualizada al 2026-07-02 (incluye la Ley 32680) | Sí | Las notas "modificado por" se mantienen dentro de su artículo | <https://diariooficial.elperuano.pe/Normas/obtenerDocumento?idNorma=50> |
| 2 | `sunedu_renati_texto-integrado_2023.pdf` | Reglamento RENATI (texto integrado) | SUNEDU | Marzo 2023 (RCD 033-2016, modificada por 174-2019 y 084-2022) | Sí, según el texto integrado 2023 | Solo se indexan las págs. 1–27; las 28–48 son la exposición de motivos (se excluyen) | <https://www.gob.pe/institucion/sunedu/informes-publicaciones/991491-reglamento-del-registro-nacional-de-trabajos-conducentes-a-grados-y-titulos-renati> |
| 3 | `sunedu_rcd-0003-2026.pdf` | RCD N° 0003-2026-SUNEDU-CD (modifica el Reglamento RNGT 2015) | SUNEDU | 2026-01-15, publicada el 2026-01-16 | Sí | Solo trae los artículos modificados; los arts. 9 y 11 entraron en vigor en un máximo de 60 días hábiles; es una impresión del navegador (se limpian encabezado y pie) | <https://busquedas.elperuano.pe/dispositivo/NL/2477436-1> |
| 4 | `utp_ggtt_v13_2026.pdf` | Reglamento de Grados y Títulos UTP v13 | UTP | RR 0429-2026, 2026-10-21 | Sí | — | <https://www.utp.edu.pe/web/sites/default/files/transparencia/REC%20-%20RG002%20Reglamento%20de%20Grados%20y%20Ti%CC%81tulos%20v13%20-%20PT-01.pdf> |
| 5 | `utp_ggtt_v05_2022.pdf` | Reglamento de Grados y Títulos UTP v05 | UTP | RR 0167-2022, 2022-12-07 | No (reemplazado por la v13) | Documento trampa: nunca citarlo como vigente. **Pendiente: no se encontró la v05 real (el enlace oficial ahora entrega la v13)**; no se ingiere | <https://www.utp.edu.pe/sites/default/files/transparencia/REC%E2%80%93RG002%20Reglamento%20de%20Grados%20y%20Titulos%20-%20PT.pdf> |

## Problemas conocidos

- **2026-12-07 · #5 pendiente: no se encontró la v05 real (el enlace oficial ahora entrega la v13).** El archivo
  descargado tiene un texto idéntico a la v13 ("Versión: 13", RR 0429-2026) en sus 22 páginas. Está registrado
  en `ingest/sources.py` con `available=False` e `in_force=False`; se ingerirá cuando aparezca una copia real de
  la v05.

## Notas de ingesta

- **Disposiciones derogadas:** se quedan en el índice como fragmentos cortos con `in_force=false` y un `note`
  que nombra la norma derogatoria, para que el RAG pueda responder "está derogado". Son los arts. 4, 7, 17, 18 y
  23 del RENATI y sus disposiciones finales 4.ª, 8.ª, 10.ª y 11.ª y la única disposición modificatoria (todas por
  la RCD 174-2019-SUNEDU/CD, art. 6), y la primera disposición final de la Ley 30220 (Ley 31520, art. 3). Los
  arts. 17–18 del RENATI no aparecen impresos en el texto integrado: sus fragmentos se construyen a partir de la
  nota "Capítulo eliminado al haberse derogado sus dos únicos artículos".
- **RCD 0003-2026:** cita los artículos del RNGT que modifica; se indexan como `RNGT art. N (amended by RCD
  0003-2026 art. 1)`. Los arts. 9 y 11 del RNGT llevan la nota "La modificación entró en vigencia a más tardar a los
  60 días hábiles contados desde el 17/01/2026 (RCD 0003-2026, art. 3), aprox. mediados de abril de 2026; ya está
  vigente.", en español porque el usuario la lee en la respuesta. La fecha ya viene resuelta para que el LLM nunca
  la calcule.
- **Ley 30220:** incluye los artículos 42-A, 65-A, 96-A, 96-B y 96-C, agregados por leyes posteriores.
