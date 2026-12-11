# Playbook: un RAG local sobre normas legales

[English version](playbook.md)

Cómo se construyó este repo, fase por fase: las decisiones y por qué, los errores y sus correcciones, y los
prompts de trabajo que guiaron cada paso, generalizados para poder reutilizarlos en otro RAG. Las cifras vienen
de `docs/log.md` (en español); los números de pregunta (#N) se refieren a `eval/questions.csv`. La sección 6 es la
excepción: trae los prompts completos del set v2, sin generalizar.

Reglas de trabajo que se mantuvieron en todas las fases:

- Mirar los datos antes de cambiar algo, y mostrarlos.
- Correr un experimento a la vez, detrás de un flag. El valor por defecto cambia solo con aprobación. Lo que no se
  adopta queda como opción apagada y se registra en el log.
- Hacer un commit por cambio. El push lo hace una persona.
- Todo lo que debe ser exacto (citas, notas, fechas, avisos) lo produce el código, nunca el LLM.

---

## 0. Selección del corpus

### Decisiones

- **Un solo tema:** grados académicos y títulos profesionales. Un corpus acotado permite evaluar a mano.
- **Una jerarquía legal dentro del corpus:** ley (Ley 30220) > ente regulador (SUNEDU: RENATI, RCD 0003-2026) >
  universidad (reglamento de la UTP). Así las preguntas pueden probar el ámbito ("¿lo exige la ley o solo la
  universidad?").
- **Documentos que ponen a prueba la vigencia:**
  - una norma modificatoria (RCD 0003-2026), que cambia artículos de otro reglamento con entrada en vigor
    diferida;
  - una versión sustituida como **documento trampa** (UTP v05 reemplazada por la v13). El RAG nunca debe citar la
    trampa como vigente.
- **Solo fuentes públicas y oficiales.** Cada archivo figura en `docs/sources.md` con su enlace oficial, fecha de
  versión y vigencia.
- **Licencias:**
  - pdfplumber (MIT) en lugar de PyMuPDF (AGPL), porque el repo es público;
  - los PDF son archivos de terceros, así que quedan fuera de git (`data/*.pdf`), y `docs/sources.md` indica dónde
    descargarlos.
- **Sin PDF escaneados en el pipeline base.** El OCR agrega una fuente de error que oculta todas las demás; se deja
  para un experimento posterior y separado.

### Errores y correcciones

- **La "v05" descargada era la v13.** El enlace oficial ahora sirve la versión nueva, y el nombre del archivo
  mentía. Se detectó comparando el texto ("Versión: 13", las mismas 22 páginas), no el nombre. El archivo está
  registrado como `available=False` y no se ingesta hasta que aparezca una copia real.

### Prompts (generalizados)

- *"Build a corpus on one topic with a normative hierarchy (law > regulator > institution), at least one
  amending act with deferred validity and one superseded document as a trap. Official public sources only. List
  each with its link, version date and validity before writing code."*
  - Sirve para: armar un corpus acotado y con trampas de vigencia, inventariado antes de escribir código.
- *"Verify every downloaded file is the version it claims to be, by its content, not its name."*
  - Sirve para: detectar archivos cuya versión real no coincide con la que dice el nombre o el enlace.

---

## 1. Ingesta y limpieza

### Decisiones

- **Una especificación por documento** (`ingest/sources.py`) en lugar de reglas globales: cada documento tiene su
  propia caja de cuerpo, patrones a descartar, rango de páginas y marcador de fin. Cada PDF tiene su propio ruido.
- **PDF impreso desde el navegador** (RCD 0003-2026): las líneas de fecha, URL y "n/12" de cada página se
  descartan con patrones propios del documento.
- **Exposición de motivos excluida:** las páginas 28–48 de RENATI son su *exposición de motivos*, no el
  reglamento, así que solo se indexan las páginas 1–27.
- **Las páginas a dos columnas** se leen en franjas horizontales: la columna izquierda y luego la derecha.
  - Una línea cuenta como de ancho completo (título centrado) cuando el espacio entre palabras en el centro de la
    página es **< 8 pt**.
  - El espacio entre columnas mide ≥ 11,3 pt en RENATI y ≥ 16,9 pt en la Ley, así que 8 pt separa los dos casos
    con margen.
- **Palabras cortadas con guion:** "autode- terminativa" se une solo si la primera parte nunca aparece como
  palabra suelta en el documento. Un compuesto real como "económico-financiera" se conserva.
- **Llamadas a nota al pie:** un dígito cuyo tamaño es ≤ 0,75 del tamaño dominante de su línea se escribe como
  `[nota N]`, y también el número que abre cada nota al pie. Una línea que empieza con `[nota N]` abre su propio
  párrafo.
- **Inicios de párrafo:**
  - Una línea que empieza con “ continúa la oración cuando la línea anterior está inconclusa (termina en
    minúscula, coma o guion) y, además, la línea cierra la cita o la línea anterior termina en artículo o
    preposición.
  - Un numeral abre párrafo solo cuando le sigue una mayúscula ("8.2 Las…"). En "8.1, 8.2 y 8.3 del…" es una
    referencia dentro de una oración.
- **Controles permanentes** en `scripts/report_chunks.py`, que se corren después de cada re-chunk:
  - conteos por documento;
  - cobertura de los artículos esperados;
  - chunks muy cortos y muy largos;
  - basura sobreviviente;
  - fugas de maquetación (texto de encabezado dentro del cuerpo de un artículo, texto repetido en la ruta de
    sección).

  Meta: 100 % de cobertura, 0 basura, 0 fugas.

### Errores y correcciones

| Síntoma | Causa | Corrección |
|---|---|---|
| "DIGITAL RENATI (\*)" dentro del art. 20; "EN EL RECOLECTOR" repetido en la ruta | Un título centrado sin ninguna palabra que cruzara el centro se partía entre las dos columnas | Regla de 8 pt de espacio en el centro más un nuevo control de fugas de maquetación |
| "10 de julio de 2014**3**": un año falso | Llamada a nota en superíndice (8 pt en texto de 12 pt) pegada a la palabra | Regla de proporción de tamaño → "2014 [nota 3]" |
| Líneas de notas al pie fusionadas con el párrafo anterior | `[nota N]` no coincidía con ninguna regla de inicio de párrafo | Agregada a la regex de inicio de párrafo |
| "el rótulo ⏎ “Observado”" | Toda línea que empezaba con “ abría un párrafo | Regla de oración inconclusa para las comillas |
| Una nota (\*\*) partida entre chunks (RENATI art. 8) | "8.1, 8.2 y 8.3 del…" se leía como el inicio del numeral 8.1 | Un numeral debe ir seguido de mayúscula |
| Caracteres sueltos | Texto vertical en los márgenes | Conservar solo los caracteres derechos |
| Firmas después del texto del reglamento | Sin marcador de fin | `end_marker` por documento |

Cada corrección reparó también otros casos con la misma causa; por eso se busca el patrón en todo el corpus antes
de corregir.

**Aún abierto:**
- una nota al pie en un salto de página cae a mitad de oración ("cinco [nota 6] Ver…");
- el LLM copia los marcadores `[nota N]` y el texto de las notas al pie en las respuestas (#1).

### Prompts (generalizados)

- *"Fix <symptom> in <document, article>. Search the whole corpus for the same pattern, add a permanent check to
  the chunk report, regenerate, reindex, run the tests, report the chunks that changed (before/after), and
  confirm every expected source of the eval set still resolves. Separate commit. Do not touch the eval file."*
  - Sirve para: corregir un defecto de ingesta en todos sus casos y comprobar que no rompe el set de evaluación.
- *"Write a log entry (max 4 lines): cause, the rule with its threshold and why that value, the new check,
  chunks affected."*
  - Sirve para: dejar en el log cada corrección de ingesta con su umbral justificado.
- *"Fix the N pending ingestion issues in one commit, regenerate, reindex, test, confirm the eval sources, then
  present the next plan and wait for my OK."*
  - Sirve para: cerrar en bloque los problemas de ingesta pendientes y detenerse antes del siguiente paso.
- *"Treat <data corruption found during review> before the baseline."*
  - Sirve para: no medir la línea base sobre datos que ya se sabe que están corruptos.

---

## 2. Chunking y metadatos

### Decisiones

- **Un artículo (o disposición) = un chunk.** Es la unidad que se cita. Por encima de 600 tokens un chunk se
  divide por numerales; los muy cortos se reportan, nunca se fusionan.
- **Los tokens se cuentan con el tokenizador del modelo de embeddings** (bge-m3): ese es el límite que importa.
- **Las notas se quedan con su artículo.** "(\*) Modificado por…" nunca abre un chunk.
- **Las disposiciones derogadas se indexan** como chunks cortos con `in_force=false`, y `note` nombra la norma
  derogatoria. Borrarlas haría imposible responder "fue derogado por…".
  - Cuando el texto derogado no está impreso, el chunk se arma a partir de la nota del capítulo (RENATI
    arts. 17–18).
- **Normas modificatorias:** los artículos del reglamento modificado que contiene la RCD se indexan como `RNGT
  art. N (amended by RCD 0003-2026 art. 1)`, aparte de los artículos propios de la RCD.
- **La vigencia diferida es una nota factual:** "entró en vigencia a más tardar a los 60 días hábiles contados
  desde el 17/01/2026, aprox. mediados de abril de 2026; ya está vigente".
  - El LLM nunca calcula una fecha.
  - La nota está en el idioma de la respuesta porque la lee el usuario.
- **Metadatos en cada chunk:** archivo, documento, emisor, artículo, ruta de sección, tipo, parte, fecha de
  versión, `in_force`, página, tokens, nota. Las citas se construyen con ellos.

### Errores y correcciones

- **Nota en inglés dentro de respuestas en español** (RNGT arts. 9 y 11) → reescrita en español. Todo lo que se
  agrega a las respuestas debe estar en el idioma de la respuesta.
- **Una nota partida entre dos partes** de un artículo largo → corregido antes, en la detección de párrafos
  (fase 1), no cambiando el tamaño del chunk.

### Prompts (generalizados)

- *"Show the full chunk and metadata for <reference>, and for every expected source of eval row N."*
  (`scripts/show_source.py`)
  - Sirve para: revisar a mano el texto exacto y los metadatos de una fuente o de las fuentes de una fila del set.

---

## 3. Respuesta

### Decisiones

- **Búsqueda en dos etapas:** bge-m3 top-50 → bge-reranker-v2-m3 → top-5 (top-8 desde exp-topk8, más hasta 2
  chunks que el tope por documento dejó fuera desde exp-extra; sección 5). El reranker se puede apagar para
  comparar.
- **Cada chunk llega al LLM con** una CITA lista, un ÁMBITO (ley/regulador = todas las universidades, o solo
  UTP), una VIGENCIA y una NOTA. El LLM copia las citas; nunca las construye.
- **El código hace después de generar:**
  1. normaliza las citas que el LLM alteró ("— versión vigente", una versión que falta) a la CITA exacta;
  2. agrega "Nota (ref): …" por cada chunk citado que tenga nota;
  3. agrega el aviso fijo;
  4. responde "no cubren" cuando la pregunta pide nombres y la respuesta no da ninguno (`rag/names_guard.py`).
- **Regla de normalización:** después del núcleo de la cita solo puede venir un sufijo. "art. 17 y 18" nunca
  debe recortarse a "art. 17".
- **La cobertura usa frases fijas**, para que el código clasifique la respuesta sin leer texto libre:
  - nada relevante → exactamente "Los documentos no cubren esta pregunta." (`none`);
  - cubierta en parte → la parte cubierta con citas más "Los documentos no cubren: …" (`partial`);
  - en otro caso, `full`.
- **Jerarquía en la respuesta:** lo que aplica a todas las universidades se separa de lo que aplica solo a la
  UTP. Una pregunta general no puede responderse solo con reglas de la UTP.
- **Generación:** `gemma4:26b`, temperatura 0, seed 42, num_ctx 8192, sin thinking. Si el prompt llega a
  num_ctx, falla en lugar de truncar en silencio.
- **GPU:** el modelo de embeddings y el reranker en fp16, y la caché de torch se libera después de cada búsqueda.

### Errores y correcciones

- **50–70 s por respuesta:** el modelo de embeddings y el reranker en fp32 usaban 5,1 GiB junto al LLM, y Windows
  pasaba a memoria compartida.
  - Se encontró midiendo el tiempo de cada etapa por separado: el LLM solo tardaba 2–4 s.
  - fp16 más `empty_cache` → 2,1 GiB y 2,4–4,4 s, con el mismo top-5.
- **El LLM omitía las notas** aunque se le pidiera → las agrega el código.
- **El LLM alteraba las citas** → normalización.
- **Las citas agrupadas "(A; B)" no se detectaban como citadas** → coincidencia por el núcleo de la cita.
- **La normalización recortaba "art. 17 y 18"** → regla de solo sufijo, con un test.

### Prompts (generalizados)

- *"Run the smoke test (one question per type) and give me only a table: question | ✅/⚠️ | citations detected
  | notes added | time. If everything is the same or better, done."*
  - Sirve para: comprobar rápido, con una pregunta por tipo, que un cambio no empeora las respuestas.
- *"From the smoke results: (1) the code appends the note of each cited chunk, with a test; (2) do not touch the
  reranker, log the hard case; (3) normalize citations in code, with a test; (4) log the criterion 'every claim
  carries a citation'. Split into commits."*
  - Sirve para: convertir los hallazgos del smoke test en correcciones por código, cada una con su test y commit.

---

## 4. Evaluación

### Decisiones

- **El set se organiza por tipo:** ley, regulador, institución, derogada, vigencia, entre documentos, fuera de
  alcance, parcial. 18 preguntas, cada una con `expected_answer`, `expected_sources`, `must_say`, `must_not_say`
  y `verified`.
- **Set v2 (45 preguntas, congelado):** las filas 1–18 sirvieron para ajustar el sistema; las 27 nuevas se sortearon
  con semilla y se redactaron con voz de estudiante antes de que el sistema las viera. Cada reporte separa los dos
  grupos (línea base: 16/2/0 y 16/7/4).
- **Medir primero el piso de ruido:** 3 corridas idénticas (0 filas cambian) y 1 con el prompt reescrito (1 fila).
- **Fijar la regla de decisión antes de los experimentos:** adoptar solo con ganancia neta de 3 filas o más,
  calificada a mano.
- **Cada fila se verifica a mano contra el texto de la norma** antes de contar (`show_source --eval N`).
  - Códigos de respuesta: A = aprobada, B = revisar de nuevo, C = error (se aplica la corrección y luego B o A).
  - Resultado: 10 filas aprobadas tal como estaban, 8 corregidas antes. Una tenía mal la respuesta esperada: la
    sustentación en la UTP es "pública **o privada**".
- **Reglas del comparador** (`eval/compare.py`, documentadas en `eval/README.md`):
  - sin mayúsculas, sin tildes, espacios colapsados;
  - un término empieza al inicio de una palabra pero puede terminar dentro de una, así la raíz `cerrad`
    encuentra "cerrada";
  - los numerales legales se leen de las dos formas: "dos (2) semestres" coincide con `dos semestres` y con
    `2 semestres`;
  - alternativas dentro de un término: `2 años / dos años`;
  - el aviso fijo se excluye; si no, siempre cumpliría `vigente`;
  - cada respuesta se revisa dos veces, sobre la **respuesta completa** y sobre el **texto del LLM solo**
    (`Answer.raw`), para distinguir lo que hizo el modelo de lo que agregó el código;
  - las fuentes esperadas se resuelven como en `show_source`, lo que da el **recall de recuperación** (¿estaba en
    el top-k?) y el **recall de cita** (¿se citó?);
  - una fuente esperada puede listar alternativas (`Ley 30220 art. 43 / Ley 30220 art. 45`): cualquiera de ellas
    la cumple y cuenta una sola vez.
- **Ollama no es determinista** ni con temperatura 0 y seed fija: la redacción cambia entre corridas.
  - Evaluar el contenido, no el texto exacto.
  - Una pregunta que falla un control se repite en la **misma** configuración para separar la variación del LLM
    de un fallo estable.
  - Las diferencias entre configuraciones son la medición, no ruido.
- **Los controles automáticos miden; una persona califica.**
  - `eval.run` exporta un xlsx con cada métrica, la respuesta, las citas y los chunks recuperados (id + score),
    más las columnas vacías `verdict` (✅/⚠️/❌) y `comment`.
  - Los xlsx se versionan; las corridas JSONL completas, no.
- **Calificar solo las filas que cambiaron.** Con `--suggest-from`, una fila con los mismos chunks recuperados y
  la misma respuesta que una corrida ya calificada recibe ese veredicto en `suggested`; quien revisa lo copia y
  lee solo las filas cambiadas (7 de 18 en `exp-diversity`). Antes del commit, los totales que reporta quien
  revisa se comparan con los veredictos del archivo.
- **`--recheck`** vuelve a evaluar una corrida guardada con el comparador y el CSV actuales sin llamar al LLM, así
  que corregir una regla no cuesta volver a correr.
- **CSV para usuarios de Excel:** UTF-8 **con BOM** (`utf-8-sig`), separador `;`, editado con el módulo `csv` de
  Python y nunca guardado desde Excel.

### Dónde no coincidieron los controles automáticos y la calificación manual

| # | Automático | Manual | Lección |
|---|---|---|---|
| 3 | falla de cita (citó art. 45, no art. 43) | ✅ | Bastaba una fuente. Corregido: `expected_sources` acepta `art. 43 / art. 45` |
| 15 | falla de must_say (sin "todas") | ✅ | La respuesta dijo "general" en su lugar. Corregido: el término ahora es `todas / general` |
| 1 (`exp-diversity`) | falla de recuperación + cita (1 de 4 fuentes) | ⚠️ (línea base ❌) | El recall por fila no puede mostrar una mejora parcial: hay que leer la respuesta |
| 16 | — | detectado en la verificación | Un solo término (`30 días hábiles`) dejaría pasar una respuesta que da solo uno de los dos plazos. Agregar un término que solo contiene la respuesta completa (`expedición`) |
| 6 | falla de must_say (`2 años`) | ✅ | El modelo escribió "dos años". Esto llevó a las alternativas con ` / ` |
| 6 (`exp-topk8`) | falla de must_say (`2 años / dos años`) | ✅ | La respuesta explica la diferencia y omite el plazo de prescripción, que la pregunta no pide. Un término de `must_say` puede exigir más que la pregunta |

### Errores y correcciones

- **Filas pegadas con un `;` sin comillas** partían sus campos → se volvieron a unir y se reescribieron con `csv`.
- **Un xlsx calificado no se había guardado de verdad:** todos los veredictos estaban vacíos y el archivo seguía
  con su fecha de modificación antigua.
  - Antes de hacer commit de las calificaciones, revisar la fecha de modificación del archivo y contar los
    veredictos.
  - Luego los conteos de veredictos no coincidían con los totales que dio quien revisaba → se preguntó antes del
    commit.
- **Contradicciones entre reglas encontradas al escribir el comparador:**
  - quitar los numerales rompía `48 créditos` → leer los numerales de las dos formas;
  - la coincidencia por palabra completa rompía las raíces → solo límite izquierdo;
  - el aviso contiene "vigente" → excluido.

### Prompts (generalizados)

- *"Create `eval/questions.csv` (`;`, BOM) with columns id; question; type; expected_answer; expected_sources;
  must_say; must_not_say; verified. Fill only the rows I give you."*
  - Sirve para: crear el archivo del set con el formato correcto, sin inventar filas.
- *"I will reply 'N A/B/C' after reading `show_source --eval N`. A → approved, B → review, C → error: propose the
  fix, apply it on my OK, set review."*
  - Sirve para: verificar las filas una por una con respuestas cortas y correcciones solo con aprobación.
- *"Plan the baseline: comparator per the README rules, a `raw` field in Answer, a run with and without the
  reranker. Wait for my OK."*
  - Sirve para: acordar el plan de la línea base antes de implementar el comparador y las corridas.
- *"Export an xlsx per run (`<date>_<label>`, sheets results + summary) with all metrics, the full answer,
  citations, retrieved chunks with scores, and empty verdict/comment columns. Do not compute any verdict."*
  - Sirve para: tener un archivo por corrida listo para calificar a mano, sin veredictos automáticos.
- *"If a question fails, repeat it in the same configuration. Differences between configurations are the
  measurement."*
  - Sirve para: separar la variación del LLM de un fallo real de la configuración.
- *"Add alternatives with ' / ' to the comparator, with a test. Re-evaluate the saved runs without calling the
  LLM and regenerate the xlsx, keeping verdict/comment empty."*
  - Sirve para: aflojar una regla del comparador y volver a medir sin gastar corridas del LLM.

---

## 5. Registro de resultados

| Corrida | ✅ | ⚠️ | ❌ | Notas |
|---|---|---|---|---|
| `baseline-rerank` (por defecto hasta 2026-12-08) | 16 | 0 | 2 | #1 recupera solo chunks de la UTP (sin RENATI/RNGT); #17 lista criterios de denegación en lugar de "no cubren" |
| `baseline-norerank` | 15 | 1 | 2 | #1 ⚠️ trae solo RENATI art. 20; #15 ❌ no trae la ley; #17 ❌ |
| `exp-diversity` (rerank + máx. 4 chunks por documento, top-5; por defecto el 2026-12-08 hasta top-8) | 16 | 1 | 1 | #1 ❌ → ⚠️ (RENATI art. 20; siguen faltando arts. 21–22 y RNGT 17-A); #17 ❌; las otras 6 filas cambiadas siguen ✅ |
| `exp-rewrite` (exp-diversity + multi-query: 3 variantes del LLM, RRF k=60, apagado por defecto) | — | — | — | **Rechazado**, sin calificar a propósito. 17 filas cambiaron. Automático: todos los controles ok 12/18 (exp-diversity 16), recall de recuperación 0,794 (0,956); #11–#14 empeoran (#11 y #13 confirmadas a mano) |
| `exp-enrich` (contexto + 3 preguntas del LLM por chunk en el embedding; solo recuperación, fuera del repo) | — | — | — | **Rechazado**, sin generar respuestas. Fuentes en el top-5: 21/24 con el reranker sobre el texto original (igual que exp-diversity), 19/24 con el reranker sobre el texto enriquecido (se rompen #8 y #11) |
| `exp-topk8` (exp-diversity con top-8, **por defecto desde 2026-12-08**) | 16 | 2 | 0 | #1 ⚠️ (gana RENATI art. 21; siguen faltando art. 22 y RNGT 17-A); #3 ✅ → ⚠️ (omite "48 créditos"); #17 ❌ → ✅ ("no cubren", frágil: ver exp-rules) |
| `exp-rules` (exp-topk8 + reglas de respuesta 12 y 13; también la regla 13 sola; apagado por defecto) | — | — | — | **Rechazado**, sin calificar a propósito. Reglas 12+13: todos los controles ok 15 (exp-topk8 15), #17 vuelve a romperse, #3 sin cambio. Regla 13 sola: 14, #13 empeora |

Desde aquí, el set v2 congelado (45 preguntas):

| Corrida | ✅ | ⚠️ | ❌ | Notas |
|---|---|---|---|---|
| `base-v2` (exp-topk8 en el set v2; por defecto hasta 2026-12-10) | 32 | 9 | 4 | Filas 1–18: 16/2/0; filas nuevas: 16/7/4. En 10 de las 11 filas nuevas sin ✅ falta una fuente en el top-8 |
| `exp-cap` (tope de 6, o sin tope; solo recuperación, fuera del repo) | — | — | — | **Rechazado**, sin generar respuestas. 45/59 fuentes en todos los casos: #30, #33 y #40 ganan una; #1, #19 y #25 pierden una |
| `exp-extra` (top-8 + hasta 2 chunks que deja entrar un tope de 6) | 34 | 8 | 3 | +2 netas: mejoran #30, #33, #40; empeora #17. No se adoptó solo |
| `exp-extra-guard` (exp-extra + regla de nombres, **por defecto desde 2026-12-10**) | 35 | 8 | 2 | +3 netas, sin pérdidas: la regla recupera la #17 |
| `exp-enrich-v2` (contexto del LLM por chunk, colección aparte; modos embed, embed_rerank, embed_rerank_fit; solo recuperación, apagado por defecto) | — | — | — | **Rechazado** (criterio fijado antes de la última corrida: ≥ +2 fuentes en el top-8 y #8 intacta). Fuentes en el top-8: off 45/59, embed 44, embed_rerank 43 (se rompe #8), embed_rerank_fit 43 (#8 intacta; pierde #1, #21, #22, gana #23 y #27 como extra) |

- **Cada configuración de la línea base gana una pregunta:** sin reranker en #1, con reranker en #15.
- **El tope de diversidad se eligió con datos.** N se simuló sobre los 50 candidatos reordenados:
  - N=4 recupera 22/25 fuentes esperadas (línea base 21), deja igual el top-5 de #15 y mete RENATI art. 20 en #1;
  - N=3 y N=2 cambian 16–18 filas, y N=3 pierde una fuente de #13.
- **Resultado de exp-diversity:**
  - #1 ahora responde con las reglas de RENATI ("Observado", 15 días hábiles) además de las de la UTP;
  - siguen faltando RENATI arts. 21–22 y RNGT art. 17-A (puestos 10, 12 y 37);
  - ninguna fila empeoró en los controles automáticos ni en la calificación manual;
  - adoptado como valor por defecto (`MAX_PER_DOC = 4`; `eval.run --diversity 0` lo apaga). Sin el reranker el
    tope también se aplica, sobre 50 candidatos por embeddings.
- **La reescritura de consulta se probó primero con una sola pregunta.** Un script fuera del repo midió, solo para
  #1, el puesto de cada fuente faltante con cada variante del LLM antes de escribir código. Solo una de las tres
  variantes ayudaba, y se esperaba que RRF trajera únicamente RENATI art. 21.
- **Resultado de exp-rewrite (`--rewrite`):**
  - #1 gana RENATI art. 21 (2 de 4 fuentes); RENATI art. 22 y RNGT art. 17-A siguen fuera;
  - #11–#14 empeoran: las preguntas que nombran una disposición ("artículo 4 del RENATI", "Primera Disposición
    Complementaria Final") pierden esa referencia en las variantes, porque el prompt prohíbe números de artículo,
    y tres variantes desviadas le ganan a la pregunta original en RRF;
  - tiempo medio 9,15 s vs. 3,97 s (+3,0 s de reescritura, +1,9 s por tres búsquedas más);
  - rechazado por las métricas automáticas, con las regresiones confirmadas a mano en #11 y #13; el resto no se
    calificó y `--rewrite` queda apagado. Lección: una reescritura
    debe conservar las referencias explícitas de la pregunta, o la original debe pesar más en la fusión.
- **Resultado de exp-enrich (enriquecimiento de chunks, estilo Contextual Retrieval / Doc2Query, diagnóstico fuera
  del repo):**
  - el LLM local escribió 1–2 frases de contexto y 3 preguntas cotidianas por chunk (~16 min para 331 chunks); el
    prompt no usó vocabulario del set de evaluación, para evitar fuga de datos;
  - los embeddings mejoran en #1 (RENATI arts. 21–22 del puesto 11–12 al 6–7 antes del reranker), pero el reranker
    decide el top-5 y lo deshace; RNGT art. 17-A sale del top-50;
  - reranker sobre el texto original: mismo recall que el valor por defecto (21/24); reranker sobre el texto
    enriquecido: 19/24;
  - chunks de la UTP en el top-5 de las 15 preguntas no UTP: 9 → 7; tiempo extra por pregunta ~0;
  - rechazado, sin cambios de código. El cuello de botella de #1 es el reranker y un top-5 para una pregunta que
    necesita 4 fuentes, no el vocabulario.
- **Lecciones de exp-enrich:**
  - Ollama no es determinista con peticiones concurrentes: tras un corte de luz corrieron dos procesos de
    enriquecimiento a la vez y 17 chunks salieron distintos con temperatura 0 y seed fija. Correr los lotes del LLM
    en un solo proceso y hacer el cache reanudable.
  - El reranker corta en 512 tokens: un prefijo largo empuja el encabezado "Artículo N" fuera de la ventana y rompe
    las preguntas que nombran un artículo por número. Todo prefijo que se agregue a un chunk debe revisarse contra
    el límite del reranker, o el reranker debe leer el texto original.
- **Lecciones de exp-enrich-v2 (solo contexto, en el repo detrás de `--enrich`):**
  - un contexto corto (mediana de 53 tokens) igual rompe #8: su chunk ya tiene 563 tokens, así que cualquier prefijo
    saca el final de la ventana del reranker. Leer el contexto solo cuando el par cabe arregla #8, pero no el total;
  - el contexto ayuda cuando nombra lo que nombra la pregunta (#23: "ENAP", del candidato 27 al 1.º) y estorba
    cuando resume el artículo con otras palabras (#21: Ley 30220 art. 47 sale de los 50 candidatos);
  - fijar el criterio de adopción antes de la última corrida, y medir primero solo la recuperación: cuatro modos
    cuestan ~15 min de LLM una vez y segundos por corrida, sin respuestas que calificar.
- **Resultado de exp-topk8 (`--top-k 8`, se mantiene el tope de 4 por documento):**
  - automático: todos los controles ok 15/18 (exp-diversity 16), recall de recuperación 0,971 (22/24 fuentes,
    antes 21/24); prompt_tokens medio 3.604 vs. 2.517 (+43 %); tiempo mediano 4,8 s vs. 3,65 s;
  - manual: 16 ✅ / 2 ⚠️ / 0 ❌ (exp-diversity 16 / 1 / 1). #1 gana RENATI art. 21; #3 omite "48 créditos"
    aunque sus fuentes llegan, una regresión de completitud; #17 ahora dice "no cubren";
  - adoptado como valor por defecto (`TOP_K = 8`; `eval.run --top-k 5` vuelve al anterior). Elimina el único ❌;
  - el top-8 de #17 sigue encabezado por la misma disposición que su top-5, así que tal vez la causa no sea el
    contexto extra. Tratar la mejora como frágil hasta que una regla de prompt la confirme.
- **Lecciones de exp-topk8:**
  - `--suggest-from` copia un veredicto solo si los chunks recuperados y la respuesta son idénticos. Un cambio de
    k cambia todas las listas recuperadas, así que no se sugiere nada: hay que planear calificar todas las filas.
  - Verificar los totales contra el archivo calificado antes de registrarlos: aquí el archivo y el mensaje
    diferían en una fila (#6), y quien calificó lo resolvió.
  - Más contexto puede hacer que el modelo resuma más y omita una cifra (#3). Calificar la completitud, no solo
    las fuentes.
- **Resultado de exp-rules (`--answer-rules`, reglas seleccionables por número):**
  - regla 12: responder "no cubren" cuando se pide un dato concreto (una lista, nombres, cifras) que no está,
    aunque haya texto relacionado; regla 13: no omitir cifras, plazos ni requisitos que se piden y están;
  - con las dos: la recuperación no cambia, se reescriben 13 de 18 respuestas; #17 vuelve a listar criterios; #3
    queda idéntica palabra por palabra, todavía sin "48 créditos"; #6 agrega un plazo de prescripción que nadie
    pidió;
  - aislamiento: la regla 12 sola rompe #17, la fila para la que se escribió; la regla 13 sola mantiene #17, pero
    #13 deja de responder desde cuándo rige la norma, algo que no pasaba con las dos reglas juntas;
  - rechazado, flag apagado (`ANSWER_RULES = ()`), resultados sin calificar a propósito.
- **Lecciones de exp-rules:**
  - Con un modelo local mediano y 18 preguntas, los cambios de prompt pequeños son ruido: los efectos no se suman y
    no se puede separar una regla del cambio de redacción que trae. Una regla que arregla una fila nombrando su
    síntoma puede provocar lo contrario.
  - El arreglo de #17 en exp-topk8 era frágil: cinco líneas más en el prompt lo deshacen. Top-8 se mantiene por su
    ganancia de recuperación (22/24 fuentes), no por #17.
  - Los controles que deben cumplirse (se pide una lista y no se da) van en el código, como ya pasa con las citas y
    las notas.
- **Resultado de exp-cap y exp-extra:**
  - el tope por documento dejaba fuera tres fuentes que el reranker tenía en los puestos 5 y 6. Subirlo solo
    trasladaba la pérdida a otras filas; agregar los chunks después de un top-8 intacto gana las tres y no pierde
    ninguna fuente (48/59);
  - el prompt más largo mide 6.087 tokens de 8.192, medido con un num_ctx mayor antes de la corrida.
- **Resultado de la regla de nombres (`rag/names_guard.py`):**
  - se probó con un archivo congelado aparte de 16 preguntas (8 dev, 8 test), porque en las 45 solo la #17 la activa;
  - dev 8/8 sin ajustes, test 8/8 en una sola corrida, y 569 respuestas guardadas en las que solo cambia la #17;
  - no actuó en ninguna fila test: el test muestra que no estorba, no que ayude.
- **Lecciones del set v2:**
  - "No cubren" cuando el corpus sí tiene la respuesta es un fallo, por prudente que suene. Respuestas idénticas
    llevan la misma nota.
  - ¿Reemplazar o agregar? Cambiar unos chunks por otros traslada las pérdidas; agregar conserva lo que ya funcionaba.
  - El recall medio por fila puede subir sin recuperar más fuentes: contar también las fuentes.
  - **Los dos cambios adoptados salieron de mirar estas 45 filas y la ganancia es justo la mínima.** La regla se
    cumplió, pero el resultado no está confirmado hasta probarlo con preguntas nuevas. Quien ajusta una regla no
    debería escribir sus preguntas test.
- **Mejoras pendientes, en orden:**
  1. diversidad y top-8 (arriba) — hechas, adoptadas; reescritura de consulta y enriquecimiento de chunks
     (arriba) — probados, rechazados;
  2. reglas de prompt sobre top-8 (arriba) — probadas, rechazadas; "no cubren" por código para #17 — hecha,
     adoptada. Pendiente: correr una sola vez el set ciego congelado (15 preguntas, `eval/questions-blind.csv`)
     para confirmar los dos valores por defecto del 2026-12-10; incluye respuestas correctas que describen sin
     nombrar, que la regla borraría (sección 6). Las formas de pedir nombres
     de #106 y #110 siguen sin detectarse;
  3. prompt: las notas se dejan al código (notas repetidas en #13 y #16);
  4. ingesta: quitar los marcadores `[nota N]` y revisar el formato del texto de la Ley 30220 art. 45 que llega
     al LLM (#3 omite "48 créditos" con cualquier prompt);
  5. eval: alternativas en `expected_sources` (fila 3) y en los términos de #15 — hecha.

### Prompts (generalizados)

- *"Commit the graded xlsx files. Log the manual totals per configuration and the next improvements in order.
  Separate commits, no push."*
  - Sirve para: guardar las calificaciones y dejar en el log los totales y el orden de las próximas mejoras.
- *"Run improvement N without waiting for my OK: a flag (default unchanged) with its parameter justified by the
  data of the cases it targets; tests; run the full set with the baseline's repeats; an xlsx with empty verdicts
  and a `suggested` column holding my baseline verdict only for identical rows; a per-question table in the log.
  If something fails or needs an important decision, stop and write it in the log."*
  - Sirve para: correr una mejora completa de forma autónoma, detrás de un flag y lista para calificar a mano.
- *"I graded the xlsx: totals X/Y/Z. Check them against the file, make the setting the default in code and README,
  fix the eval row the metric got wrong without rerunning, log the result and the metric/manual disagreements.
  Separate commits, show me the diff first, no push."*
  - Sirve para: adoptar un experimento ya calificado, verificando los totales y revisando el diff antes del commit.
- *"Design only, do not implement: propose the prompt for <technique>, run it on question N alone with a script
  outside the repo, give the rank of each missing source per variant, and propose the fusion and its time cost."*
  - Sirve para: medir si una técnica tiene sentido con un caso real antes de escribir código en el repo.
- *"Implement <technique> as proposed: a flag (off by default), the prompt in its own file, tests for the fusion,
  its intermediate output saved in the results xlsx, the full set with `--suggest-from` the current default; report
  changed rows, metrics vs the default and mean time, with attention to <rows>."*
  - Sirve para: implementar un experimento ya diseñado, medirlo en todo el set y dejarlo listo para calificar.
- *"Diagnosis only, outside the repo: enrich every chunk with the local LLM (context + questions a user would ask),
  with no eval vocabulary in the prompt; show me the prompt on 3 chunks and wait for my OK; then build a temporary
  collection and compare retrieval only against the default, with the reranker reading the enriched vs the original
  text."*
  - Sirve para: medir si enriquecer los chunks mejora la recuperación sin tocar el repo ni generar respuestas.
- *"After the experiment, write the playbook for this repo: per phase, decisions, errors and fixes, generalized
  prompts, and a checklist."*
  - Sirve para: documentar lo aprendido en un formato reutilizable para el próximo RAG.

---

## 6. Diario de trabajo: el set v2, día por día

Dos días de trabajo con sus prompts completos, no generalizados: aquí están los textos originales, en el orden en
que se enviaron, y la versión en inglés trae su traducción. No se listan los comandos ni las respuestas de una línea
("sí", una nota suelta). El detalle de cada experimento está en la sección 5 y en `docs/log.md`.

### Miércoles 9/12 (según el plan): escritura del set v2

**Fechas reales:** el plan (`docs/plan-eval-v2.md`) ponía esta parte el miércoles. El sorteo de los artículos se
adelantó al martes 8/12; según git, la plantilla, las preguntas y sus ajustes se hicieron el jueves 10/12, de 07:42 a
07:57. No hay commits del 9/12.

#### Prompts, en orden

1. Plantilla y chequeo anti-copia:

```text
Crea eval/questions-v2-draft.csv con las 27 filas nuevas de docs/eval-v2-sorteo.md:
id, tipo, fuente(s) sorteada(s), pregunta (vacía). No escribas preguntas ni respuestas.
Agrega también el chequeo del plan: avisar si alguna pregunta copia 4 o más palabras
seguidas del artículo fuente. Commit en inglés, sin push.
```

2. Redacción de las 27 preguntas:

```text
Redacta las 27 preguntas de eval/questions-v2-draft.csv (filas 19–45) a partir de
docs/eval-v2-sorteo.md y del texto de cada fuente. NO corras el RAG ni mires qué recupera.

Reglas:
1. Voz de estudiante o egresado peruano con un problema real, en lenguaje cotidiano
   ("mi tesis", "me cobran", "mi diploma"). Nada de "según el art. X" ni de términos técnicos
   de la norma si un estudiante no los usaría (ej.: "refrendar", "revalidación", "Dirgratu").
2. Evita a propósito el vocabulario del artículo: usa sinónimos o describe la situación.
3. cross_doc (19–27): cada parte de la pregunta debe necesitar una fuente distinta de la fila;
   si se quita una fuente, la respuesta queda incompleta.
4. derogated: pregunta por lo que decía la disposición como si siguiera vigente.
5. validity: no menciones fechas ni la modificación.
6. out_of_scope (41–44): preguntas creíbles del tema cuyo dato NO está en el corpus; respeta
   el subtipo (a)–(e) del sorteo. Fila 45: el artículo vecino debe parecer responder, sin hacerlo.
7. partial: la norma cubre solo una parte de lo que se pregunta.
8. Corre eval.check_questions y reescribe cualquier pregunta con aviso de copia.

Muéstramelas en una tabla: fila | tipo | pregunta | qué fuente responde cada parte.
No escribas respuestas esperadas. Commit en inglés, sin push, solo después de mi OK.
Anota en eval/README.md que las preguntas v2 las redactó un LLM con revisión humana.
```

3. Primera revisión:

```text
OK con cambios:
- 34: agrega la Única DCT del RENATI como fuente alternativa (con /).
- 36: acepta Ley arts. 13 y 22 como alternativas.
- 33: se queda; anota en eval-v2-sorteo.md la limitación (el corpus no conserva el texto).
- 24: deja una nota para la respuesta esperada: debe mencionar el choque UTP art. 31 vs Ley art. 100.
- 35, 36 y 37 (validity): antes del commit, dime en una línea por fila qué modificación o
  vigencia pone a prueba y qué respondería mal un sistema que use la versión antigua.
  Si alguna no prueba vigencia, propón cómo reescribirla.
Luego commit en inglés, sin push.
```

4. Segunda revisión (primera mitad del mensaje; la otra mitad abre el jueves):

```text
Aprobado: reescribe la 36 (fuente única Ley art. 13, elegida y no sorteada; anótalo en
eval-v2-sorteo.md), intercambia los tipos de la 29 y la 35, y verifica que el art. 13.4
del corpus diga que la licencia no caduca. Deja como pendiente opcional en el log comparar
los arts. 5 y 8 con el RNGT de 2015. Commit en inglés, sin push.
```

#### Decisiones

- **Plantilla con preguntas vacías** (`eval/questions-v2-draft.csv`: id, tipo, fuentes sorteadas, pregunta). Fija qué
  artículos se preguntan antes de escribir; así nadie elige los que el sistema encuentra fácil.
- **Chequeo anti-copia** (`eval/check_questions.py`): avisa si una pregunta repite 4 o más palabras seguidas de su
  fuente. Solo avisa; falla únicamente si la fuente no existe en el corpus.
- **Las preguntas las redactó un LLM, con revisión humana.** El plan pedía que las escribiera el autor del proyecto. Se
  cambió porque el autor no es especialista en derecho universitario.
  - Costo: el LLM vio los artículos al redactar y puede quedar un sesgo de vocabulario que el chequeo no detecta. Está
    anotado en `eval/README.md`.
  - Contrapeso: voz de estudiante, evitar a propósito el vocabulario de la norma y no mirar qué recupera el RAG.
- **#34 acepta una fuente alternativa:** la Única Disposición Complementaria Transitoria del RENATI, vigente, regula el
  mismo caso que el capítulo derogado.
- **#33 se queda, con su límite anotado:** el corpus no conserva el texto de la disposición derogada. La fila mide si el
  sistema dice que está derogada, no si explica lo que decía.

#### Errores y cómo se resolvieron

- **La #36 no probaba vigencia.** Con el art. 15 sorteado, la versión antigua de la ley daba la misma respuesta. Primero
  se aprobaron los arts. 13 y 22 como alternativas; al preguntar qué respondería mal un sistema con la versión antigua,
  se vio que no bastaba.
  - Se reescribió sobre la licencia permanente, con una sola fuente: art. 13 de la Ley 30220 (numeral 13.4, modificado
    por la Ley 32105). Quedó anotada como elegida, no sorteada.
- **La #29 y la #35 tenían el tipo cambiado.** Los considerandos de la RCD 0003-2026 dicen que el cambio incorpora plazos
  (#29), y no se confirmó que el art. 5 anterior dijera otra cosa (#35). La #29 pasó a `validity` y la #35 a `sunedu`;
  los totales por tipo no cambian.
- **No se pudo leer el reglamento de 2015** para confirmarlo, porque gob.pe bloquea la lectura automática. Quedó como
  pendiente opcional en el log.

#### Lecciones reutilizables

- Sortear las fuentes antes de escribir las preguntas.
- Para cada pregunta de vigencia, decir qué respondería mal la versión antigua; si nada, la pregunta no sirve.
- Si quien escribe no domina el tema, que redacte un LLM desde la fuente y revise una persona, y dejarlo escrito.
- Un chequeo de copia detecta frases repetidas, no el sesgo de vocabulario.
- Anotar qué filas se eligieron a mano y cuáles salieron del sorteo.

### Jueves 10/12: verificación, línea base y experimentos

#### Prompts, en orden

1. Respuestas esperadas, lote 1 (segunda mitad del mensaje anterior):

```text
Luego, lote 1 (filas 19–31): redacta la respuesta esperada de cada fila con el mismo método
de las 18. Solo desde el texto de las normas, sin correr el RAG:
- expected_answer breve, expected_sources (alternativas con /) y must_say.
- En la 24, menciona el choque entre UTP art. 31 y Ley art. 100.
- Si una pregunta no se puede responder bien con sus fuentes, márcala; no la fuerces.
Muéstramelas fila por fila para revisarlas con show_source --eval N. Sin commit hasta mi OK.
```

2. Veredictos del lote 1:

```text
19 B: cambia la pregunta a "Saqué mi bachiller en la UTP en 2010..." (el art. 13 es del
bachiller); el resto igual.
20 B: cambia la última parte de la pregunta a "¿y quién tiene que firmar el diploma?" y
quita "rige para todas las universidades" de la respuesta (en la Ley el gobierno del
art. 62 es de las públicas; la UTP es privada). Fuentes: Ley 30220 art. 62 / UTP v13 art. 69.
26: verifica que la respuesta no afirme que el art. 69 aplica a universidades privadas.
21 A / 22 A / 23 A / 24 A / 25 A / 26 A / 27 A / 28 A / 29 A / 30 A / 31 A
Corre de nuevo check_questions por las preguntas cambiadas. Commit en inglés, sin push.
Luego sigue con el lote 2 (filas 32–45), mismo formato.
```

3. Veredictos del lote 2 y congelación:

```text
19: sí, cambia "mi título" por "mi grado"; 19 y 20 pasan a approved.
32 A / 33 B: must_say solo "derogad" (el número de la RCD no es obligatorio) / 34 A /
35 A / 36 A / 37 A / 38 A / 39 A (art. 47 queda obligatorio) / 40 A / 41 A / 42 A /
43 A / 44 A / 45 A
Commit del lote 2 en inglés.

Luego congela el set: une las 45 filas en eval/questions.csv, borra o archiva el draft,
corre check_questions y los tests, y haz el commit "freeze eval set v2 (45 questions)"
ANTES de correr el sistema sobre las preguntas nuevas. Sin push; lo hago yo.
```

4. Reporte por segmento y piso de ruido:

```text
Sí:
1. Agrega a eval.run la separación v1 (1–18) / v2-nuevas (19–45) / total. Solo el reporte;
   tests y commit en inglés.
2. Corrida base = corrida 1 del piso de ruido. Luego las corridas 2 y 3, idénticas
   (misma config de exp-diversity + top-8, temp 0, seed 42). Todo en secuencia.
3. Antes de la corrida 4, muéstrame el prompt reescrito de forma neutra (mismo significado,
   otras palabras, sin reglas nuevas) y espera mi OK.
4. Solo métricas automáticas, sin calificar a mano (eso es mañana). Reporta por corrida
   y por segmento (v1 / v2 / total), y lista las filas que cambian de resultado
   entre corridas idénticas: eso es el ruido.
Commit de los resultados sin calificar, en inglés, sin push.
```

5. Corrida con el prompt neutro:

```text
Aprobado el prompt neutro tal cual. Va en archivo aparte con la opción apagada por defecto.
Lánzala como corrida 4 apenas terminen la 1, 2 y 3, en secuencia. Commit en inglés, sin push.
Al final: métricas por corrida y por segmento, filas que cambian entre 1-2-3 (ruido)
y filas que cambian en la 4 respecto de las tres (sensibilidad al prompt).
```

6. Diagnóstico por tipo y por fuente faltante:

```text
Bien. Dos cosas, sin correr nada nuevo:
1. Agrega al reporte de la corrida 1 la tabla por tipo (ley, sunedu, utp, cross_doc,
   derogated, validity, out_of_scope, partial), v1 vs v2-nuevas, para separar sobreajuste
   de dificultad.
2. Para las 10 filas que fallan por búsqueda: ¿en qué posición aparece la fuente que falta
   si traes top-20? (¿está cerca o ni siquiera aparece?). Solo diagnóstico, fuera del repo.
Anota en docs/log.md: regla de decisión (≥3 filas), y la #21 como falso negativo conocido
de must_say. Commit en inglés, sin push.
```

7. Calificación de la base. Primero, una imagen con las notas corregidas y este texto: "corrige en mi excel esto
   porfdavor." Después de revisar las dudas:

```text
Sí: 1 y 3 a ⚠️ (consistencia con exp-topk8). Commit del Excel calificado y entrada en
docs/log.md con la línea base v2: v1 16/2/0, v2-nuevas 16/7/4, total 32/9/4. Anota la
lección de calificación: "no cubren" cuando el dato sí está = fallo (negativa falsa), y
respuestas idénticas = misma nota. Commit en inglés, sin push.
```

8. exp-cap:

```text
Experimento exp-cap: tope por documento. Paso 1, solo recuperación (sin LLM), fuera del repo:
- Compara tope 4 (actual), 6 y sin tope, todos con top-8 y reranker.
- Para las 45 filas: recall de fuentes por fila, qué filas ganan y cuáles pierden fuentes.
- Atención a #1 y #15 (por ellas se adoptó el tope) y a #30, #33, #40.
Paso 2, con mi OK: corrida completa de la mejor variante solo si su ganancia neta de
fuentes es positiva. Luego califico a mano solo las filas que cambien.
Regla: se adopta solo con ganancia neta ≥3 filas confirmada a mano.
```

9. Cierre de exp-cap y exp-extra:

```text
Sí: cierra exp-cap como no adoptado en docs/log.md, con la corrección del piso de ruido
(la búsqueda varía levemente entre procesos: #22 y #38). Commit en inglés.

Luego exp-extra: top-8 actual + hasta 2 fragmentos extra que aporta el tope 6 (máx. 10),
detrás de un flag apagado por defecto.
- Antes de correr, verifica num_ctx de Ollama y que el prompt más largo de las 45 entre
  completo, sin truncar. Reporta el máximo de tokens.
- Corrida completa de las 45. Lista las filas cuyo texto o controles cambian vs base-v2-run1
  y arma el xlsx con solo esas filas para que las califique.
- Anota en el log el riesgo de sobreajuste (la idea salió de mirar estas 45 filas).
Commit en inglés, sin push.
```

10. Cierre de exp-extra y propuesta de la regla de nombres:

```text
Corregí la calificación por consistencia con la base: #1, #3, #19, #29 y #34 quedan en ⚠️
(mismo defecto que en base-v2). [Califiqué #25 y #26.]
Calcula la ganancia neta. Si es +2: cierra exp-extra como "no adoptado, prometedor": su única
pérdida es #17, que depende de la mejora 2 (detección por código del "no cubren").
Log y commit en inglés, sin push.

Luego, propuesta sin implementar de la mejora 2: detectar por código cuando la pregunta pide
"¿qué/cuáles X?" y la respuesta no menciona ninguna X concreta del contexto.
Cómo la probarías sin sobreajustar a la #17 (¿qué otras filas del set la activarían?).
```

11. Preguntas para la regla de nombres:

```text
Sí, redacta las 16 como borrador, con las mismas reglas del set v2:
- Voz de estudiante, chequeo anti-copia, sin correr el RAG ni mirar qué recupera.
- 8 negativas: verifica con búsqueda en el corpus que el dato NO está.
- 8 positivas: el nombre está en el corpus; indica fuente y los nombres esperados.
- Solo preguntas de una parte (como acordamos para empezar).
- Archivo aparte: eval/questions-names.csv (no toca el set v2 congelado).
- División dev/test con semilla fija: 4+4 y 4+4, balanceada. Anótala en el archivo.
Muéstramelas en tabla para revisarlas. Sin commit hasta mi OK.
Criterio de adopción de la regla: el tuyo (ninguna correcta borrada, ≥3 de 4 negativas test
en "no cubren", y en las 45 solo cambia #17).
```

12. Revisión de esas preguntas e implementación:

```text
101 A / 102 B: verifica que ninguna universidad privada nombrada en el corpus (ej. 5.ª DCF)
figure como asociativa o sin fines de lucro; si alguna lo es, reescribe la 102 o reemplázala
por otra negativa del mismo split / 103 A / 104 A / 105 A / 106 A / 107 A / 108 A /
109 A / 110 A con must_say de 3 nombres cualesquiera de los 12 (no los 12) / 111 A /
112 A / 113 A / 114 A / 115 A / 116 A.
Ajuste aprobado: no contar nombres que ya vienen en la pregunta.
Commit del archivo congelado. Luego implementa la regla detrás de un flag (apagado),
con tests, y ajústala SOLO con las 8 dev. No corras las test. Reporta resultados dev y el
control de regresión en las 45 (solo debe cambiar #17). Commits en inglés, sin push.
```

13. Corrida única de las `test` y corrida completa:

```text
Sí: corre una sola vez las 8 test con --names-guard. Después no se toca la regla.
Reporta contra el criterio: ninguna correcta borrada y ≥3 de 4 negativas en "no cubren".
Anota en el log: resultado test, que el test no era ciego para quien escribió las preguntas,
y como pendiente el caso "respuesta correcta descriptiva sin nombres" (límite 1).

Si cumple: corrida completa de las 45 con exp-extra + --names-guard. Lista las filas que
cambian vs base-v2-run1 y arma el xlsx solo con esas filas para calificar.
Si no cumple: no adoptes; cualquier ampliación del patrón necesitará preguntas test nuevas.
Commits en inglés, sin push.
```

14. Adopción:

```text
Confirmo las 22 notas sugeridas; pásalas a verdict y cierra la calificación.
Decisión: se adoptan exp-extra y --names-guard como nuevos valores por defecto, porque
cumplen la regla de decisión fijada de antemano (+3 netas, 0 pérdidas).
En docs/log.md: resultado 35/8/2, la advertencia de sobreajuste (ambas ideas salieron de
estas 45 filas; ganancia justo en el mínimo) y la confirmación pendiente: 12–15 preguntas
nuevas, incluido el caso "respuesta correcta descriptiva sin nombres" y las formas de
pedir nombres que no detecta (#106, #110).
Actualiza el playbook (en/es). Corre la suite completa. Commits en inglés, sin push.
```

15. Set ciego, primer pedido. La sesión que había ajustado la regla no lo ejecutó, porque ya conocía sus puntos débiles,
    y propuso hacerlo en una carpeta aislada:

```text
Tarea aislada. Lee SOLO data/ (el corpus de chunks) y show_source. NO leas eval/, docs/,
prompts/, el código de answer/ ni el historial de git: no debes saber cómo funciona el
sistema ni cómo se evalúa.

Redacta 15 preguntas que haría un estudiante o egresado peruano sobre grados, títulos,
tesis y universidades, en lenguaje cotidiano, sin copiar frases de las normas:
- 5 que se responden con un solo artículo.
- 3 que necesitan juntar 2 documentos distintos.
- 4 cuyo dato NO está en el corpus (verifícalo buscando), de las cuales 2 piden nombres
  ("¿qué/cuáles universidades…", "lista de…") y 2 piden otra cosa.
- 3 donde la respuesta correcta es una descripción, aunque la pregunta pida "¿qué
  universidades…?" (ej. un tipo de universidad, no nombres concretos).
Usa formas variadas de preguntar. Entrega una tabla: pregunta | tipo | fuente(s) o "no está".
Guárdala en un archivo nuevo eval/blind-draft.md. No hagas commit.
```

16. Set ciego, carpeta aislada. El encargo que leyó la otra sesión (`TAREA.md`) adapta el prompt anterior:

```text
Sí, crea D:\tmp\preguntas-ciegas\ con chunks.jsonl y TAREA.md. Anota en el log el límite
(el encargo orienta hacia el caso "respuesta descriptiva").
Cuando traigas el borrador: anti-copia, fuentes y verificación de los "no está"; señala
errores sin reescribir.
```

17. Revisión del borrador:

```text
Terminó. Trae D:\tmp\preguntas-ciegas\blind-draft.md a eval/blind-draft.md y haz tu
revisión (anti-copia, fuentes, "no está" verificados, descriptivas sin nombres concretos).
Señala errores sin reescribir. Marca solapes con el set v2 (ej. duplicado del diploma = #43).
Anota en el log los indicios que reportó el redactor: nombre de la carpeta, campos de
chunks.jsonl y la skill eval-driven-rag en su entorno (no la abrió).
```

18. Reemplazos. Después de "Apruebo las tres. Pásame el mensaje exacto para la sesión aislada.", este fue el mensaje
    para esa sesión (lo redactó el asistente):

```text
Necesito reemplazar dos preguntas de tu tabla: la cuarta (la del apellido mal escrito en Sunedu) y la novena (la de
las universidades que se quedaron sin licencia).

Redacta una pregunta nueva para cada una, del mismo tipo que la original:
- Reemplazo de la cuarta: se responde con un solo artículo.
- Reemplazo de la novena: pide nombres y el dato no está en chunks.jsonl (verifícalo buscando).

Cada una debe tratar un tema distinto del de tus 15 preguntas. Valen las mismas reglas de TAREA.md: lenguaje
cotidiano, sin copiar frases de las normas y leyendo solo chunks.jsonl.

No cambies blind-draft.md. Guarda las dos filas en un archivo nuevo, blind-draft-2.md, con la misma tabla:
pregunta | tipo | fuente(s) o "no está".
```

19. Armado del set ciego:

```text
Terminó. Trae blind-draft-2.md: las 2 reemplazan a la #4 y la #9. Haz tu revisión
(anti-copia, fuente, "no está" verificado). Si pasan: arma el set ciego de 15
(eval/questions-blind.csv), redacta las respuestas esperadas solo desde las normas (#14 con
las dos respuestas aceptadas) y muéstramelas para A/B/C. Marca los solapes con el set v2.
Sin commit hasta mi OK. No corras el sistema.
```

20. Veredictos, criterio y congelación:

```text
201 B: deja "el Estatuto puede preverlo desde la tercera" solo si está literalmente en el
art. 102; si no, quítalo. / 202 A / 203 A / 204 A / 205 A / 206 A / 207 A / 208 A /
209 A / 210 A / 211 A / 212 A / 213 A / 214 A / 215 A
Criterio aprobado, escrito en el archivo y en el log ANTES de correr: es de confirmación
(no empeorar), no de adopción.
Congela el set con commit en inglés. No lo corras hoy: la corrida única es mañana.
```

#### Decisiones

- **Respuestas esperadas solo desde las normas**, sin correr el RAG, verificadas con A/B/C en dos lotes (19–31 y 32–45).
- **Set v2 congelado antes de que el sistema viera las filas nuevas** (`582c0da`). Desde ahí solo se corrigen errores
  contra la norma; nunca se reescribe una fila porque el sistema falla.
- **Reporte separado: `v1` (1–18), `v2-nuevas` (19–45) y total.** El sistema se ajustó mirando `v1`. Controles
  automáticos de la base: 15/18, 14/27 y 29/45.
- **Piso de ruido antes de los experimentos.**
  - Tres corridas idénticas: 0 de 45 filas cambian. Con el prompt neutro cambia el texto en 25 de 45, pero solo una fila
    cambia de resultado.
  - Significa que una diferencia de 1 fila puede ser solo redacción. Por eso la regla pide una ganancia neta de 3 filas o
    más, confirmada a mano.
- **Diagnosticar antes de proponer.** Faltaban 12 fuentes en 10 filas:
  - tope: 3 las dejaba fuera el límite por documento;
  - cerca: 4 estaban entre los puestos 9 y 20;
  - lejos: 1 en el puesto 27 y 4 fuera de los 50 candidatos.
  - La mezcla de tipos no explica la caída: con las tasas de `v1` por tipo se esperaban unas 22 de 27, y salieron 14.
- **Base calificada a mano: 32/9/4** (✅/⚠️/❌). Es la referencia de los experimentos.
- **exp-cap, descartado:** 45 de 59 fuentes con tope 4, con tope 6 y sin tope. Se descartó sin gastar una corrida con LLM.
- **exp-extra, no adoptado pero prometedor:** 34/8/3, +2 netas. Agrega fragmentos sin quitar ninguno; su única pérdida es
  la #17.
- **Regla de nombres, con set propio:** 16 preguntas, 8 `dev` para ajustar y 8 `test` para una sola corrida, porque en
  las 45 solo la #17 la activa. Dev 8/8 y test 8/8.
- **Adopción conjunta: 35/8/2**, +3 netas y 0 pérdidas. Cumple la regla fijada de antemano.
  - Advertencia: las dos ideas salieron de mirar estas 45 filas y la ganancia es justo la mínima. Falta confirmarla.
- **Set ciego de 15 preguntas** (`eval/questions-blind.csv`), redactadas en una sesión aislada que solo tenía el corpus.
  - El criterio se fijó antes de correr y es de confirmación (no empeorar), no de adopción: la regla de nombres se apaga
    si borra una respuesta correcta; los fragmentos extra se quedan si no pierden más filas de las que ganan.
  - Al cierre del día está congelado y sin correr.

#### Errores y cómo se resolvieron

- **Filas corregidas en la verificación:**
  - #19: decía "me titulé", pero su artículo trata del bachiller; se cambió la pregunta;
  - #20: la última parte pasó a preguntar quién firma el diploma, y se quitó de la respuesta que el artículo rige para
    todas las universidades;
  - #33: `must_say` exigía el número de la resolución, que no es obligatorio; quedó solo `derogad`.
- **Negativas falsas calificadas como ✅.** "Los documentos no cubren" suena prudente, pero es un fallo si el dato está en
  el corpus. Se corrigió en una segunda pasada contra la respuesta esperada: ❌ si niega todo, ⚠️ si niega una parte.
- **Notas distintas para respuestas idénticas.** La #1 y la #3 volvieron a ⚠️, como en la corrida anterior.
- **Las correcciones de exp-extra no estaban en el Excel guardado.** Se aplicaron las notas dichas en el mensaje y se
  preguntó por las dos filas vacías (#25 y #26) antes del commit.
- **El piso de ruido no siempre es 0.** exp-cap mostró que la búsqueda varía un poco entre procesos (#22 y #38 cambiaron 1
  de 8 fragmentos). Se corrigió en el log; la causa no se investigó.
- **Dos preguntas ciegas repetían casi por completo filas del set v2** (#4 con #5, #9 con #17). La sesión aislada escribió
  los reemplazos (204 y 209) sin recibir el motivo.
- **La #14 del borrador ciego tenía dos respuestas defendibles.** Se aceptan las dos (fila 214), sin reescribirla.

#### Límites que quedan abiertos

- La regla de nombres no actuó en ninguna fila `test`: se probó que no estorba, no que ayude. Quien la ajustó también
  escribió esas preguntas.
- El set ciego no lo es del todo: el encargo orienta hacia respuestas descriptivas, las respuestas esperadas las escribió
  la sesión que ajustó el sistema y 6 filas se parecen a otras ya usadas (se reportará con y sin ellas).

#### Lecciones reutilizables

- Congelar el set con un commit antes de la primera corrida.
- Separar siempre las preguntas con las que se ajustó el sistema de las que nunca vio.
- Medir el ruido y fijar la ganancia mínima antes del primer experimento.
- Ubicar dónde se pierde cada fuente (tope, cerca, lejos) antes de elegir la mejora.
- Probar primero solo la búsqueda: es barato y puede descartar la idea sin usar el LLM.
- Contar fuentes además del recall medio, que puede subir sin recuperar ninguna más.
- Agregar contexto al final es más seguro que reemplazar el que ya funciona.
- Comprobar que el prompt más largo cabe en la ventana antes de agregar contexto.
- Calificar contra la respuesta esperada, no por lo razonable que suena.
- Dar la misma nota a respuestas idénticas, también entre corridas.
- Abrir el archivo calificado y contar las notas antes del commit.
- Si una sola fila activa una regla, crear un set propio con `dev` y `test`.
- Un test en el que la regla no actúa solo prueba que no estorba.
- Una mejora que sale de mirar el set se confirma con preguntas nuevas.
- Quien ajusta una regla no escribe las preguntas que la prueban.
- Aislar a quien redacta con una carpeta aparte: una sesión nueva en el mismo repo todavía ve pistas.
- Escribir el criterio de decisión antes de ver los resultados, y decir si es para adoptar o para confirmar.

---

## 7. 11/12 - enriquecimiento v2 + corrida ciega

### Prompt de contexto de `exp-enrich-v2`

Prompt de contexto de `exp-enrich-v2` (rechazado, ver la sección 5). Archivo: `prompts/context_es.txt`, texto exacto:

```text
Vas a situar un fragmento de una norma universitaria peruana dentro de su documento, para mejorar la búsqueda.

NORMA: {documento}
NOMBRE CORTO: {nombre_corto}
EMISOR: {emisor}

FRAGMENTO:
"""
{fragmento}
"""

Escribe como máximo 2 frases en español que digan qué norma es, qué artículo o sección es y de qué trata el fragmento.
Empieza con el nombre corto de la norma y el artículo o sección, seguidos de dos puntos (por ejemplo: "Reglamento RENATI, art. 8: ...").
Usa solo lo que dice el fragmento; no agregues datos que no estén en él.
Responde solo con las frases, sin comillas, viñetas ni encabezados.
```

- **Modelo:** `gemma4:26b` en Ollama, llamado por `ingest/enrich.py`, un chunk a la vez en un solo proceso.
- **Parámetros:** temperatura 0, seed 42, `num_predict` 120 (con 80 se cortaron 9 de 331 contextos a media frase),
  `think` apagado.
- **Entrada:** título (`{documento}`), nombre corto (`{nombre_corto}`) y emisor (`{emisor}`) del documento, de
  `ingest/sources.py`, más el texto del chunk (`{fragmento}`). Nada del set de evaluación.

### Corrida ciega: reglas tal como se aplicaron

- **Configuración congelada:** commit `579688b` con el árbol limpio; no se cambió código ni prompts antes ni durante
  las corridas. `gemma4:26b`, temperatura 0, seed 42, reranker, top-8, máx. 4 chunks por documento, `ENRICH_V2` off.
- **Una corrida por configuración**, en secuencia, un solo proceso, sin peticiones paralelas a Ollama, `--repeats 0`
  (cada pregunta se generó una vez): anterior (`--extra-cap 0 --no-names-guard`) y actual (`EXTRA_CAP` 6 +
  `NAMES_GUARD`).
- **Calificación manual** (✅ / ⚠️ / ❌) en el xlsx, primero la anterior; la actual guarda el texto del modelo antes de
  la regla de nombres (`raw`), que se califica aparte en las filas que la regla reemplazó.
- **Misma respuesta, misma nota:** `eval.pair_verdicts` marca las filas idénticas a la anterior (`igual_a_anterior`),
  pone primero las distintas y copia la nota a las idénticas (10 de 15).
- **Solapes:** el resultado se reporta en total y sin las 6 filas de solape alto o medio con otros sets (#202, #205,
  #207, #211, #213, #215).
- **No corregir mirando sus fallos:** el set ciego solo confirma o apaga; no se ajusta nada mirándolo, y sus preguntas
  y su criterio no cambian después de correr.

### Los dos criterios congelados y su resultado

| Corrida | Total (15) | Sin solapes (9) |
|---|---|---|
| Anterior (sin fragmentos extra, sin regla de nombres) | 13 ✅ / 1 ⚠️ / 1 ❌ | 7 / 1 / 1 |
| Actual, antes de la regla de nombres | 13 / 1 / 1 | 7 / 1 / 1 |
| Actual | 12 / 1 / 2 | 6 / 1 / 2 |

- **Los fragmentos extra se quedan si no pierden más filas de las que ganan** (anterior frente a actual antes de la
  regla): cambiaron el texto de #201, #206, #207, #208 y #214 y ninguna nota; 0 ganan, 0 pierden → **se quedan**
  (`EXTRA_CAP = 6`).
- **La regla de nombres se apaga si borra una sola respuesta correcta:** reemplazó la #214 por "no cubren" cuando el
  texto del modelo era ✅ → **se apaga** (`NAMES_GUARD = False`; `eval.run --names-guard` la enciende).
- Recuperación (fuentes en el top-8): ciego 13/14 (93 %), set de desarrollo 45/59 (76 %); los fragmentos extra no
  trajeron ninguna fuente esperada. Valores por defecto resultantes: los de `exp-extra` (34 ✅ / 8 ⚠️ / 3 ❌ en el set v2).

### Pendientes

- **#204** (dejar de estudiar un tiempo): la pregunta no usa el término normativo "reserva de matrícula"; Ley 30220
  art. 100 no se recupera en ninguna configuración (❌).
- **#208** (tesis con embargo): la respuesta no dice que los metadatos siguen visibles durante el embargo (⚠️).
- **El próximo ajuste exige un set ciego nuevo:** este ya se consumió. Un cambio hecho después de leer sus fallos ya no
  se puede confirmar con él.

## Checklist: próximo RAG

1. **Elegir un solo tema** con jerarquía normativa, una norma modificatoria y un documento trampa sustituido. Usar
   fuentes públicas y evitar escaneos.
2. **Inventariar las fuentes** (enlace, fecha de versión, vigencia, licencia). Verificar el contenido de cada
   archivo contra la versión que dice ser. Dejar los PDF fuera de git.
3. **Escribir una especificación de ingesta por documento:** caja de cuerpo, patrones a descartar, rango de
   páginas, marcador de fin, número de columnas.
4. **Mirar páginas reales** antes de escribir reglas: columnas (medir el espacio entre ellas), encabezados y pies
   de página, márgenes, superíndices (medir los tamaños de fuente), guiones de corte, comillas y numerales al
   inicio de línea.
5. **Hacer chunks por la unidad que se cita.** Mantener las notas dentro de su unidad, indexar el texto derogado
   con `in_force=false` y una nota, y resolver las fechas en notas factuales en el idioma de la respuesta. Contar
   los tokens con el tokenizador del modelo de embeddings.
6. **Escribir un reporte de chunks** con conteos, cobertura, longitudes atípicas, basura y fugas de maquetación.
   Mantenerlo en 100 % / 0 / 0 y volver a correrlo después de cada cambio.
7. **Indexar guardando el nombre y la dimensión del modelo.** Reindexar cada vez que cambie el modelo.
8. **Usar búsqueda en dos etapas** con un interruptor para el reranker. Usar fp16 y liberar la caché de la GPU si
   el LLM comparte la GPU, y medir el tiempo de cada etapa.
9. **Escribir un prompt** con ámbito y vigencia por chunk y frases fijas de cobertura. Las citas, las notas y el
   aviso los construye el código. Guardar el texto crudo del LLM.
10. **Armar el set de evaluación por tipo** y verificar cada fila a mano contra el texto de la fuente antes de
    usarla.
11. **Escribir las reglas del comparador** (normalización, inicio de palabra, numerales de las dos formas,
    alternativas, aviso excluido, completa vs. solo LLM) y probarlas con las filas reales.
12. **Correr la línea base** en cada configuración. Repetir los fallos en la misma configuración, exportar un
    xlsx con veredictos vacíos, calificarlo a mano y luego hacer commit de los archivos calificados.
13. **Correr una mejora a la vez** detrás de un flag, elegida con datos, contra el mismo set. Prellenar
    veredictos solo para las filas idénticas, calificar el resto y adoptar solo con aprobación. Fijar antes la
    ganancia mínima, por encima del piso de ruido, y confirmar con preguntas nuevas toda idea que salió del propio set.
14. **Registrar cada paso en el log:** causa, regla, chunks afectados, cifras.
