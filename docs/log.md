# Bitácora

## 2026-12-07 · Fases 0–2: entorno, ingesta + fragmentación, índice

- **Objetivo:** fragmentos limpios por artículo de los 4 PDF disponibles y un índice vectorial local, sin generar respuestas.
- **Entorno:** Python 3.14.6, torch 2.15.0+cu134 (PyPI dio `+cpu`), RTX 5090, pdfplumber (MIT; no PyMuPDF/AGPL por ser repo
  público), bge-m3 + Chroma del playbook anterior; tokens contados con el tokenizador de bge-m3.
- **Decisiones:** Ley y RENATI a dos columnas, leídas columna por columna; derogados como fragmentos `in_force=false` con la
  norma derogatoria en `note`; la RCD 0003-2026 se divide en sus artículos + los del RNGT que modifica o incorpora.
- **Problema → solución:** la "v05" de la UTP es copia de la v13 → pendiente. Artículos que abren con “ → la regex lo acepta.
  Notas de capítulo sueltas → al primer artículo. "autode- terminativa" se une solo si el fragmento nunca es palabra suelta.
- **Cifras:** 331 fragmentos (Ley 177, RENATI 53, RCD 20, UTP 81) · 11 no vigentes · cobertura 100 % · basura 0 · 41 tests.
- **Pendiente:** v05 real de la UTP; set de evaluación (preguntas + citas verificadas) antes de ajustar la búsqueda.

## 2026-12-07 · Fase 3: generación de respuestas (CLI)

- **Construido:** `rag/search.py` (bge-m3 top-50 → bge-reranker-v2-m3 top-5, `--no-rerank`), `rag/answer.py`, `ask.py`;
  `gemma4:26b`, temperatura 0, seed 42, num_ctx 8192, sin thinking. Prompt: v1 del playbook anterior + reglas de normas +
  corrección de premisa acotada.
- **Decisiones:** cita, ámbito, vigencia y nota armados desde los metadatos; aviso final agregado por código; la frase "no
  cubren" solo si nada es relevante, `Los documentos no cubren: …` para lo parcial. Nota de RNGT 9/11 hecha factual.
- **Problema → solución:** generación de 50–70 s con embeddings + reranker en fp32 en la GPU (5,1 GiB, desborde a memoria
  compartida) → fp16 + `empty_cache`: 2,1 GiB, 2,4–4,4 s, mismo top-5. Citas agrupadas "(A; B)" → se compara el núcleo.
- **Humo (6 p.):** 2,6–4,6 s cada una; #3 dice que el art. 17 está derogado; #6 "no cubren". Problemas: #2 omite la NOTA;
  #5 solo recupera fragmentos de la UTP; el LLM altera citas ("— versión vigente"). 65 tests OK.

## 2026-12-07 · Fase 3: notas y citas exactas por código

- **Construido:** tras generar, el código reemplaza las citas que el LLM alteró ("— versión vigente", versión faltante) por la
  CITA exacta y agrega "Nota (RNGT art. 11): …" por cada fragmento citado con nota, antes del aviso final. Tras el núcleo
  de la cita solo puede venir un sufijo, así "art. 17 y 18" nunca se recorta a "art. 17". 73 tests OK.
- **Humo:** #2 ya muestra la nota del art. 11 del RNGT; no quedan citas alteradas. La redacción de #3 cambió entre corridas
  con temperatura 0 → la salida de Ollama no es idéntica bit a bit; evaluar contenido, no texto exacto.
- **Para el set de evaluación:** pregunta difícil #5 (plagio en tesis registrada): RENATI art. 20 baja de #4 a #6 con
  rerank; la UTP gana por la palabra literal "plagio". El reranker no se toca hasta medirlo.
- **Criterio de evaluación:** cada afirmación lleva cita (en #1 dos requisitos del art. 45 de la Ley quedaron sin cita).

## 2026-12-07 · Idioma de la documentación

- **Decisión:** `README.md` en inglés (portada pública) y `README.es.md` en español; bitácora, fuentes y apuntes de estudio
  (`docs/notes/`) en español; código, tests y commits siguen en inglés. Regla actualizada en `CLAUDE.md`.
- **Hecho:** se tradujeron `docs/log.md` y `docs/sources.md`; nuevo `docs/notes/playbook.md`, escrito desde cero con lo
  aprendido en este repo.

## 2026-12-07 · Fix de ingesta: título de capítulo partido por el corte de columnas

- **Causa:** la línea "EN EL RECOLECTOR DIGITAL RENATI (*)" (RENATI, cap. VIII) no cruza el centro con ninguna palabra, se partió en columnas: "DIGITAL RENATI (*)" cayó en el art. 20 y "EN EL RECOLECTOR" se repitió en la ruta.
- **Regla:** una línea es de ancho completo si el espacio en el centro es < 8 pt (aquí 4,5 pt); el canal entre columnas mide ≥ 11,3 pt (RENATI) y ≥ 16,9 pt (Ley).
- **Chequeo nuevo** en `report_chunks.py` (sección 5): texto de títulos en el cuerpo de artículos y texto repetido en la ruta; 0 tras el fix.
- **Afectados:** 4 de 331 fragmentos (`renati-0032`..`0035`, arts. 20–23); reindexado, 88 tests OK.

## 2026-12-07 · Fix de ingesta: llamadas a nota al pie pegadas al texto (UTP)

- **Causa:** las llamadas a nota son dígitos más chicos que su línea (8 pt en texto de 12 pt) y pdfplumber los pegaba a la palabra: "10 de julio de 20143" (año falso), "créditos.9", "rigurosidad10".
- **Regla:** un dígito ≤ 0,75 del tamaño principal de su línea se escribe "[nota N]", igual que el número que abre cada nota al pie; esa línea abre párrafo propio.
- **Afectados:** 11 de 331 fragmentos, todos de la UTP; Ley, RENATI y RCD sin cambios. Reindexado, 92 tests OK, las 25 fuentes del set se encuentran.
- **Pendiente:** una nota al pie al final de página queda entre dos mitades de una frase (UTP arts. 22, 25 y 47: "cinco [nota 6] Ver…").

## 2026-12-07 · Set de evaluación verificado (18 preguntas)

- **Hecho:** las 18 filas de `eval/questions.csv` revisadas a mano contra el texto de sus fuentes (`show_source --eval N`); 10 aprobadas tal cual y 8 corregidas antes de aprobar.
- **Correcciones:** #10 tenía la respuesta mal (la sustentación UTP es en acto público **o privado**); #3 y #15 con fuentes o respuesta incompletas; #6, #9, #12, #16 con `must_say` débil o que fallaría con una respuesta correcta; #13 precisión ("a más tardar"); #16 tipo `sunedu`, no `cross_doc`.
- **Reglas del comparador** (aún sin implementar) en `eval/README.md`: sin mayúsculas ni tildes, inicio de palabra, cifras "(2)" en dos variantes, aviso fijo excluido, respuesta completa vs solo LLM.
- **Hallazgos de ingesta durante la revisión:** año falso "20143" (corregido); pendientes: salto de línea antes de “Observado” (RENATI art. 20), nota (**) partida (RENATI art. 8), nota de RNGT 9/11 en inglés.

## 2026-12-07 · Fix de ingesta: comillas, numerales en frase y nota del RNGT en español

- **“Observado” (RENATI art. 20):** una línea que empieza con “ abría párrafo siempre. Ahora sigue la frase si la anterior está inconclusa (termina en minúscula, coma o guion) y la línea cierra la comilla o la anterior acaba en artículo/preposición. Lo mismo arregló RENATI art. 15, RNGT art. 16 y los considerandos de la RCD.
- **Nota (\*\*) partida (RENATI art. 8):** "8.1, 8.2 y 8.3 del…" se leía como inicio del numeral 8.1. Un numeral abre párrafo solo si lo sigue una mayúscula; el art. 8 pasa de 3 a 2 partes con la nota entera. Igual en Ley art. 98 y RENATI art. 19.
- **Nota de vigencia de RNGT 9 y 11:** ahora en español, porque el usuario la lee en la respuesta.
- Fragmentos: RENATI 53 → 52, RCD 20 → 21 (considerandos en 5 partes), total 331. Reindexado, 96 tests OK, las 25 fuentes del set se encuentran.

## 2026-12-07 · Pendiente de ingesta: marcadores de nota copiados en la respuesta

- **Visto en la línea base:** el LLM copia en la respuesta los marcadores "[nota N]" y el texto de la nota al pie, o los mete dentro de una cita.
- **Casos:** #1 con reranker ("… [nota 5] Artículo 40 de la Ley N° 30220, Ley Universitaria.") y #15 sin reranker ("(Reglamento GyT UTP v13, art. 11 [nota 4] — versión vigente)", presentando la nota de la UTP como si fuera la Ley).
- **Causa probable:** la nota al pie queda dentro del texto del artículo (a veces a mitad de frase, en el salto de página) y el LLM la toma como parte de la norma.
- **Estado:** sin tocar; se trata como experimento aparte después de calificar la línea base.

## 2026-12-07 · Línea base calificada a mano (18 preguntas, gemma4:26b, top-5)

- **Con reranker:** 16 ✅ / 0 ⚠️ / 2 ❌ (#1 solo UTP, sin RENATI ni RNGT; #17 responde los supuestos de licencia denegada en vez de "no cubren").
- **Sin reranker:** 15 ✅ / 1 ⚠️ / 2 ❌ (#1 ⚠️ trae RENATI art. 20 pero no arts. 21, 22 ni RNGT 17-A; #15 ❌ no trae la Ley art. 45; #17 ❌ igual).
- **Cada config gana una:** sin reranker gana en #1, con reranker gana en #15. La diversidad por documento (mejora 1) busca las dos a la vez.
- **Controles automáticos vs mano:** #3 y #15 (con reranker) fallan el control pero son ✅: la regla es demasiado estricta (mejora 5).
- Archivos: `eval/results/2026-12-07_baseline-*.xlsx`. El valor por defecto (con reranker) no cambia.

## 2026-12-07 · Mejoras pendientes tras la línea base (en este orden, una a la vez)

1. **Búsqueda:** diversidad por documento en el top-5 (#1: el reranker trae solo UTP).
2. **Prompt:** si piden algo concreto (lista, nombres) y no está en los fragmentos, "no cubren" (#17).
3. **Prompt:** el LLM no escribe las notas; las agrega el código (nota repetida en #13 y #16).
4. **Ingesta:** quitar los marcadores "[nota N]" del texto que llega al LLM (#1).
5. **Eval:** alternativas " / " en `expected_sources` (#3: art. 43 / art. 45) y `must_say` de #15 ("todas / general").

## 2026-12-07 · Mejora 1: diversidad por documento (`exp-diversity`, con reranker, apagada por defecto)

- **Qué:** `--diversity 4` = máx. 4 fragmentos por documento en el top-5 (`MAX_PER_DOC = None` por defecto). N elegido simulando sobre los 50 candidatos: N=4 recupera 22/25 fuentes (base 21), deja igual el top-5 de #15 y mete RENATI art. 20 en #1; N=3 y N=2 cambian 16–18 filas y N=3 pierde una fuente de #13.

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base rerank, mano | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| base, auto (M say · R recup. · C cita · V cob.) | MRC | | C | | | | | | | | | | | | M | | MV | |
| exp, auto | RC | | C | | | | | | | | | | | | M | | MV | |
| cambió (● fragmentos y texto · ○ solo fragmentos) | ● | | ● | | | | ● | | | ● | | | | ● | | | ○ | ○ |

- **Resultado:** #1 ahora responde con RENATI art. 20 (“Observado”, 15 días hábiles) además de la UTP; siguen faltando RENATI 21, 22 y RNGT 17-A (puestos 10, 12 y 37 de 50). #15 igual. Ninguna fila empeora en los controles automáticos. En #11 los 50 candidatos son de RENATI: el tope no cambia nada.
- **Pendiente:** calificar a mano las 7 filas que cambiaron en `eval/results/2026-12-07_exp-diversity.xlsx` (las 11 idénticas traen el veredicto de la línea base en `suggested`) antes de decidir si se adopta.

## 2026-12-08 · Mejora 1 calificada y adoptada: `MAX_PER_DOC = 4` por defecto

- **Mano (18):** `exp-diversity` 16 ✅ / 1 ⚠️ / 1 ❌ vs. línea base con reranker 16 / 0 / 2. Las 7 filas cambiadas: #1 ❌ → ⚠️, las otras 6 siguen ✅.
- **#1 ⚠️:** recupera RENATI art. 20; faltan RENATI 21, 22 y RNGT 17-A (anulación → cancelación del registro). **#17 ❌:** sigue sin decir "no cubren" (mejora 2, prompt).
- **Decisión:** adoptar `MAX_PER_DOC = 4` (`config.py`; `eval.run --diversity 0` lo apaga). Mejora la única fila con problema de búsqueda, no empeora ninguna y recupera 22/25 fuentes (base 21).
- **Efecto lateral:** sin reranker (`--no-rerank`) también se piden 50 candidatos y se aplica el tope.
- **Métrica vs mano:** #1 falla recuperación y cita (faltan 3 de 4 fuentes) pero es ⚠️, no ❌: la métrica no ve la mejora parcial. #3 falla cita (cita art. 45, el set exigía 43) y es ✅. #15 falla `must_say` ("todas") y es ✅.
- **Set:** #3 acepta `Ley 30220 art. 43 / Ley 30220 art. 45` (alternativas con ` / ` en `expected_sources`, cuentan como una fuente); #15 `must_say` pasa de `todas` a `todas / general`. No se volvió a correr la evaluación.

## 2026-12-08 · Mejora 1b: reescritura de consulta (`exp-rewrite`, multi-query, apagada por defecto)

- **Qué:** `--rewrite` = el LLM escribe 3 variantes con vocabulario normativo (`prompts/rewrite_es.txt`, sin números de artículo); original + 3 variantes con reranker y tope 4, fusión RRF k=60, tope 4 sobre la lista fusionada. `QUERY_REWRITE = False` por defecto.
- **Automático (18, vs `exp-diversity` rechequeado con el CSV actual):** todo ok 12 vs 16; recall de recuperación 0,794 vs 0,956 (18/24 vs 21/24 fuentes); 17 de 18 filas cambiaron (solo #3 idéntica).
- **#1:** entra RENATI art. 21 (2/4 fuentes, antes 1/4); siguen fuera RENATI 22 y RNGT 17-A. **#15:** pasa, igual que antes. **#17:** sigue sin decir "no cubren"; cita la misma 12.ª Disp. Compl. Final, con otra redacción.
- **Regresiones:** #11 y #12 → "no cubren" (pierden RENATI art. 4 y la Primera Disp. Compl. Final); #13 y #14 pierden RCD 0003-2026 art. 3. Causa: las preguntas que nombran una disposición concreta pierden esa referencia en las variantes (el prompt prohíbe citar artículos) y 3 variantes desviadas le ganan a la original en RRF.
- **Tiempo medio:** 9,15 s vs 3,97 s (+3,0 s de reescritura con el LLM, +1,9 s por las 3 búsquedas extra).
- **Decisión:** no se adopta; `--rewrite` queda apagado. Rechazado por métricas automáticas; regresiones confirmadas a mano en #11 y #13; no se calificó el resto (`eval/results/2026-12-08_exp-rewrite.xlsx` queda sin calificar a propósito). Posible variante: conservar las referencias explícitas de la pregunta o dar más peso a la original en RRF.

## 2026-12-08 · Mejora 1c: enriquecimiento de chunks (`exp-enrich`, solo diagnóstico, fuera del repo)

- **Qué:** gemma4:26b (temp 0, seed 42) escribe por chunk 1–2 frases de contexto + 3 preguntas en lenguaje de estudiante (prompt sin vocabulario de `eval/questions.csv`); colección Chroma temporal con embedding de contexto + preguntas + texto original. Solo recuperación, sin generar respuestas.
- **Costo:** ~16 min de LLM para los 331 chunks (mediana 2,8 s); tiempo extra por pregunta ~0 (0,37 s vs 0,37 s).
- **Recall top-5 (fuentes):** línea base `exp-diversity` 21/24; reranker leyendo el chunk enriquecido 19/24 (rompe #8 y #11: RENATI art. 8 pasa de 1.º a 9.º, art. 4 de 2.º a 7.º); reranker leyendo el original 21/24, mismas filas que la base.
- **#1:** los embeddings mejoran (RENATI 21 y 22 del puesto 11–12 al 6–7 antes del reranker), pero el reranker decide el top-5 y lo deshace; RNGT 17-A sale del top-50. Sigue 1/4. **#11–#14** iguales con el reranker sobre el original. **#17** sin cambio útil.
- **UTP en el top-5 de las 15 preguntas no UTP:** 9 → 7 (#2 y #3).
- **Calidad:** en 2 chunks al azar, una pregunta pide algo que el chunk no dice ("¿Por qué se seleccionaron estas universidades?").
- **Lecciones:** (1) Ollama no es determinista con peticiones concurrentes: tras un corte de luz corrieron dos procesos y 17 chunks salieron distintos con temp 0 y seed 42; se regeneraron en un solo proceso. (2) El reranker corta en 512 tokens: un prefijo largo empuja fuera el encabezado "Artículo N" y rompe las preguntas que citan un artículo por número.
- **Decisión:** no se adopta, sin cambios de código. El cuello de botella de #1 es el reranker + top-5 (necesita 4 fuentes), no el vocabulario: siguiente experimento `top_k = 8`.

## 2026-12-08 · Mejora 1d: `top_k = 8` (`exp-topk8`), calificada y adoptada

- **Qué:** `eval.run --top-k 8` (flag nuevo, default sin cambiar en la corrida); tope de 4 por documento igual. Automático vs `exp-diversity`: todo ok 15 vs 16; recall de recuperación 0,971 (22/24) vs 0,956 (21/24); prompt_tokens medio 3.604 vs 2.517 (+43 %, máx. 4.531 < num_ctx 8192); tiempo mediano 4,8 s vs 3,65 s (medio 5,64 vs 3,97, con dos valores raros: #16 13,8 s y #2 7,0 s).
- **Mano (18):** 16 ✅ / 2 ⚠️ / 0 ❌ vs `exp-diversity` 16 / 1 / 1. #1 ⚠️ (entra RENATI art. 21; siguen faltando arts. 22 / RNGT 17-A, anulación → cancelación). #3 ✅ → ⚠️ (omite "48 créditos" aunque recupera sus fuentes: regresión de completitud). #17 ❌ → ✅ (dice "no cubren").
- **Decisión:** adoptar `TOP_K = 8` por defecto (`config.py`; `eval.run --top-k 5` vuelve al anterior). Elimina el único ❌; cuesta ~+1 s de mediana y +43 % de tokens.
- **Métrica vs mano:** #6 falla `must_say` ("2 años / dos años") pero es ✅: explica bien la diferencia y la prescripción no se pide. No se tocó el set.
- **Duda sobre #17:** el top-8 sigue encabezado por la misma 12.ª Disp. Compl. Final que el top-5; no está confirmado que el "no cubren" venga de tener más contexto. Puede ser un efecto frágil: se revisa con la regla de prompt.
- **Calificación:** `--suggest-from` no sugirió ninguna fila (con otro k los chunks recuperados siempre cambian): se calificaron las 18. El xlsx tenía #6 en ⚠️; se corrigió a ✅ tras confirmar los totales.
- **Pendiente (siguiente experimento, sobre top-8):** reglas de prompt: "no cubren" cuando piden una lista o nombres que no están en los fragmentos (#17), y completitud: no omitir cifras o requisitos de las fuentes citadas (#3).
- **Nota posterior (exp-rules):** el "no cubren" de #17 es frágil: 5 líneas más en el prompt lo vuelven a romper. Top-8 se mantiene por su ganancia de recuperación (22/24 fuentes), no por #17.

## 2026-12-08 · Mejora 2: reglas de prompt 12 y 13 (`exp-rules`, sobre top-8, apagadas por defecto)

- **Qué:** `--answer-rules 12,13 | 12 | 13` agrega reglas de `prompts/answer_rules_es.txt` tras la regla 11 (sin flag, prompt idéntico). 12: "no cubren" si piden un dato concreto (lista, nombres, cifras) que no está, aunque haya texto relacionado. 13: no omitir cifras, plazos ni requisitos pedidos que estén en los fragmentos usados.
- **12 + 13 (vs `exp-topk8`):** todo ok 15 vs 15; recuperación igual (0,971); +129 tokens; 13 de 18 textos cambian. #17 vuelve a listar criterios (❌); #3 idéntica (sin "48 créditos"); #6 agrega la prescripción, que no se pide.
- **Solo 13:** todo ok 14; #17 dice "no cubren"; #13 deja de responder desde cuándo rige (no cita RCD 0003-2026 art. 3: regresión real); #14 falla solo por "adecuen" vs "adecuación" (métrica); #3 idéntica.
- **Solo 12 (#17 con `ask.py`):** lista criterios. Aislamiento: la #17 la rompe la regla 12, la que debía arreglarla; la #13 la rompe la 13 sola, no con las dos juntas.
- **Conclusión:** con gemma4:26b y 18 preguntas, los cambios de prompt pequeños son ruido: los efectos no se suman ni se separan de la redacción. Ninguna regla logra su objetivo.
- **Decisión:** no se adoptan; `ANSWER_RULES = ()` (flag apagado). `eval/results/2026-12-08_exp-rules.xlsx` y `..._exp-rules13.xlsx` quedan sin calificar a propósito.
- **Siguientes:** #17 por código (detectar "¿qué/cuáles X?" sin ninguna X en la respuesta); #3 pasa a la mejora 4 (formato del texto del art. 45 que llega al LLM).

## 2026-12-10 · Set de evaluación v2: preguntas redactadas (sin correr el RAG)

- **Qué:** 27 preguntas (19–45) en `eval/questions-v2-draft.csv`, redactadas por un LLM desde las normas y revisadas a mano; chequeo de copia (`eval.check_questions`) en 0 avisos.
- **Cambios en la revisión:** la 36 se reescribió sobre la licencia permanente (Ley art. 13.4, elegida); la 29 pasa a `validity` y la 35 a `sunedu`. Detalle en `docs/eval-v2-sorteo.md`.
- **Pendiente opcional:** comparar los arts. 5 y 8 del RNGT con el texto original de 2015 (RCD 009-2015-SUNEDU/CD), para confirmar que la 29 prueba vigencia y la 35 no. gob.pe bloquea la lectura automática: hay que bajarlo a mano.
- **Set congelado:** 45 filas en `eval/questions.csv`, todas `approved` (18 de `v1` + 27 nuevas), antes de correr el sistema sobre las nuevas. El borrador se borró (queda en git). Desde aquí solo se corrigen errores de verificación.
- **Siguiente:** corrida base y piso de ruido, en secuencia (`docs/plan-eval-v2.md`, sección 4).

## 2026-12-10 · Línea base v2 y piso de ruido (45 preguntas, sin calificar a mano)

- **Qué:** 3 corridas idénticas (`base-v2-run1..3`, commit `7122054`: reranker, tope 4, top-8, temp 0, seed 42) y 1 con el prompt neutro (`--prompt neutral`: reglas 1, 5, 9 y 11 con otras palabras; commit `8ccd62b`), en secuencia, ~5 min cada una.
- **Automático, 1 = 2 = 3 (v1 / v2-nuevas / total):** todo ok 15/18, 14/27, 29/45; fuentes recuperadas 22/24, 23/35, 45/59; recall medio 0,971 / 0,621 / 0,774; cobertura ok 18, 19, 37. Los 18 textos de v1 son idénticos a `exp-topk8`.
- **Ruido entre corridas idénticas:** 0 de 45 filas cambian (texto, fragmentos, citas y controles).
- **Límite de ese 0:** las tres repiten la misma secuencia de llamadas. Al repetir una pregunta dentro de la corrida (solo las que fallan), el texto cambia en 6 de 16 (#1, #19, #23, #28, #40, #42), sin cambiar controles. En la corrida 4, la #6 falla y pasa en sus 2 repeticiones. Causa no confirmada (posible caché de prompt de Ollama).
- **Sensibilidad al prompt (corrida 4 vs 1–3):** cambia el texto en 25 de 45 (v1 10, v2 15), las citas en 7 (#1, #15, #19, #21, #23, #29, #42) y los controles en 1 (#21, ok → falla); todo ok 28/45. La búsqueda no cambia.
- **#21 es un falso fallo de la métrica:** dice "autorice" y `must_say` pide `autoriza`. El set está congelado: no se toca, se califica a mano.
- **Dónde falla v2-nuevas (13 filas):** en 10 falta alguna fuente en el top-8 (#19, #22, #23, #24, #27, #29, #30, #33, #38, #40); en 3 no es la búsqueda (#28 y #42 cobertura, #34 no dice que está derogado).
- **Siguiente:** calificar a mano `eval/results/2026-12-10_base-v2-run1.xlsx`.

## 2026-12-10 · Regla de decisión y diagnóstico de la búsqueda en v2-nuevas

- **Regla de decisión:** un experimento cuenta como mejora solo si gana **≥3 filas** netas (ganadas − perdidas) en las 45, por encima del piso de ruido (0 filas entre corridas idénticas, 1 con el prompt neutro), y la calificación manual lo confirma. Con 1–2 filas no se adopta.
- **Falso negativo conocido de `must_say`, #21:** con el prompt neutro responde "autorice" y el término es `autoriza`. El set está congelado: no se toca; si reaparece, no cuenta como fila perdida.
- **Por tipo (corrida 1, hoja `summary`):** la mezcla de tipos no explica la caída. Con las tasas de v1 por tipo, v2-nuevas daría ~22/27 y da 14/27. No separa sobreajuste de dificultad: v1 tiene 1–2 filas en 7 de 8 tipos, y las preguntas v2 evitan a propósito el vocabulario de la norma.
- **Fuentes que faltan (12 en 10 filas), puesto del reranker sin tope:** 3 dentro del top-8 (#30 5.º, #33 6.º, #40 5.º), 4 entre 9 y 20 (#27 9.º, #23 RNGT 28 11.º, #29 12.º, #38 13.º), 1 en el 27.º (#23 Ley 3.ª DCF) y 4 fuera de los 50 candidatos (#19, #22 ×2, #24).
- **El tope de 4 por documento deja fuera #30, #33 y #40:** sus fuentes entrarían en el top-8 sin él. No se midió qué filas perdería quitarlo (se adoptó por #1 y #15).
- **Top-20 con el tope actual:** recuperaría 7 de las 12 y completaría 6 de las 10 filas (#27, #29, #30, #33, #38, #40). Las 4 fuera de los 50 están entre el 56.º y el 170.º por embeddings: ahí falla el primer paso, no el reranker.

## 2026-12-10 · Línea base v2 calificada a mano

- **Resultado (✅/⚠️/❌), `base-v2-run1`:** v1 16/2/0, v2-nuevas 16/7/4, **total 32/9/4**. Es la referencia para los próximos experimentos; v1 queda igual que `exp-topk8` (mismas respuestas).
- **⚠️:** #1, #3, #19, #22, #23, #24, #29, #34, #40. **❌:** #27, #30, #33, #38.
- **Causa en v2-nuevas:** de las 11 filas sin ✅, 10 son las mismas a las que les falta una fuente en el top-8; la otra es #34 (tiene la fuente, pero no dice que el capítulo está derogado).
- **Lección 1, negativa falsa:** "los documentos no cubren" cuando el dato sí está en el corpus es un fallo, aunque suene prudente: ❌ si niega toda la respuesta, ⚠️ si niega solo una parte. Pasa en 9 de las 11. En la primera pasada tenían ✅; se corrigieron en la segunda contra `expected_answer`.
- **Lección 2, consistencia:** respuestas idénticas = misma nota. #1 y #3 vuelven a ⚠️, como en `exp-topk8`.
- **Métrica frente a mano:** todo lo que pasa los controles automáticos es ✅. De las 16 filas que fallan, 3 son ✅ a mano: #6 (`must_say`), #28 y #42 (cobertura).
- **Siguiente:** proponer el experimento del tope por documento (#30, #33, #40); no se lanza sin aprobación.

## 2026-12-10 · `exp-cap`: subir o quitar el tope por documento (no adoptado)

- **Qué:** tope 4 (actual), tope 6 y sin tope, con top-8 y reranker. Solo recuperación, sin LLM y fuera del repo.
- **Fuentes recuperadas:** 45/59 con las tres; v1 22 → 21 de 24, v2-nuevas 23 → 24 de 35. Ganancia neta 0.
- **Ganan (igual con 6 y sin tope):** #30, #33, #40. **Pierden:** #1 (RENATI art. 21; UTP vuelve a ocupar 6 de 8 lugares), #19 (RENATI 12.ª DCF) y #25 (Ley 3.ª DCF; hoy ✅). #15 conserva su fuente.
- **Ojo con el recall medio:** sube de 0,774 a 0,823 sin recuperar más fuentes, porque las filas que ganan tienen una sola fuente y las que pierden, varias.
- **Decisión:** no se adopta ni se hace la corrida con LLM; `MAX_PER_DOC = 4` sigue igual.
- **Corrección al piso de ruido:** la búsqueda varía levemente entre procesos. En 2 de 6 procesos completos, una fila cambió 1 de sus 8 fragmentos (#38 en uno, #22 en otro), sin cambiar fuentes recuperadas. El "0 de 45" vale para esas tres corridas, no siempre. Causa sin investigar.

## 2026-12-10 · `exp-extra`: top-8 actual + hasta 2 fragmentos que aporta el tope 6 (sin calificar)

- **Qué:** `eval.run --extra-cap 6` (apagado por defecto, `EXTRA_CAP = None`). El top-8 no cambia; los extras van al final (26 filas con 2, 6 con 1, 13 sin extras).
- **Contexto:** prompt más largo 6.087 tokens (#27) de `num_ctx` 8192, medido antes con `num_ctx` 16384: nada se trunca. Media 4.195 vs 3.738; tiempo medio ~4,1 s.
- **Automático, v1 / v2-nuevas / total (base 15 / 14 / 29):** todo ok 13 / 17 / 30. Fuentes 48/59 (base 45), sin perder ninguna.
- **Pasan a cumplir:** #30, #33, #40. **Dejan de cumplir:** #17 (lista causales de denegación en vez de decir "no cubren") y #13 (solo el texto del LLM: la nota del código sigue dando la vigencia). Los dos fallos se repiten 2 de 2 veces.
- **Riesgo de sobreajuste:** la idea salió de mirar estas mismas 45 filas, así que ganar #30, #33 y #40 era lo esperado y no prueba que generalice. Si se adopta, hay que confirmarlo con preguntas nuevas.
- **Siguiente:** calificar a mano las 22 filas con texto o controles distintos (`eval/results/2026-12-10_exp-extra.xlsx`). Se adopta solo con ganancia neta ≥3 filas.

## 2026-12-10 · `exp-extra` calificado: no adoptado, prometedor

- **Resultado (✅/⚠️/❌):** v1 15/2/1, v2-nuevas 19/6/2, **total 34/8/3** (base 32/9/4).
- **Ganancia neta +2:** mejoran #30 ❌ → ✅, #33 ❌ → ✅ y #40 ⚠️ → ✅; empeora #17 ✅ → ❌. No llega a la regla de ≥3.
- **Decisión:** no se adopta; `EXTRA_CAP = None` sigue igual y `--extra-cap 6` queda disponible.
- **Única pérdida, #17:** lista causales de denegación en vez de decir "no cubren". Es el mismo fallo de `exp-rules` y de las corridas anteriores a top-8: depende de la mejora 2 (detectar por código el "no cubren"), no de la búsqueda.
- **#13 sigue ✅ a mano:** falla `must_say(raw)` porque el modelo ya no explica la vigencia, pero la nota que agrega el código la da.
- **Calificación:** #1, #3, #19, #29 y #34 quedan en ⚠️ por tener el mismo defecto que en la base. Las 23 filas sin cambios conservan su nota.
- **Para retomarlo:** con la #17 resuelta daría justo +3, pero sobre las mismas 45 filas de las que salió la idea. Haría falta confirmarlo con preguntas nuevas.

## 2026-12-10 · Mejora 2: "no cubren" por código (`--names-guard`, apagada por defecto, falta el test)

- **Qué:** si la pregunta pide nombres de instituciones ("¿qué universidades…?"), tiene una sola parte y la respuesta no da ninguno de los que están en los fragmentos, el código responde "Los documentos no cubren esta pregunta" (`rag/names_guard.py`). No cuentan los nombres que ya vienen en la pregunta.
- **Set propio:** `eval/questions-names.csv`, 16 preguntas congeladas (`ff74695`), 8 `dev` y 8 `test`, porque en las 45 solo la #17 la ejercita.
- **Dev (8):** 4/4 negativas en "no cubren" y 4/4 positivas intactas, sin ajustar nada tras la primera corrida. La regla solo actuó en la #102; en #104, #105 y #107 el modelo ya decía "no cubren" por sí solo.
- **Regresión en las 45:** reaplicada sin LLM a 569 respuestas guardadas (12 corridas, con repeticiones), solo cambia la #17: todas sus respuestas malas pasan a "no cubren". En `base-v2` no cambia ninguna fila.
- **Límites:** borraría una respuesta correcta que describe sin nombrar ("¿qué universidades revalidan?" → "las licenciadas que…"); no actúa en preguntas de varias partes.
- **Siguiente:** una sola corrida de las 8 `test`, con aprobación. Se adopta si no borra ninguna correcta y al menos 3 de 4 negativas dicen "no cubren".

## 2026-12-10 · `--names-guard`: corrida única de las 8 `test`

- **Criterio cumplido:** ninguna respuesta correcta borrada (4/4 positivas intactas) y 4/4 negativas en "no cubren" (se pedían ≥3).
- **Qué no prueba:** la regla no actuó en ninguna de las 8; las cuatro negativas ya salían bien del modelo. El test muestra que no estorba, no que ayude. Las únicas preguntas donde ha actuado son #17 y #102 (`dev`).
- **Test no ciego:** quien ajusta la regla (Claude) también escribió las 16 preguntas y conocía las `test`. La regla no se tocó después de verlas correr.
- **Formas que no detecta:** #106 ("¿cuáles de sus escuelas…?") y #110 ("la lista de esas universidades"). Ampliar el patrón exige preguntas `test` nuevas.
- **Pendiente:** el caso "respuesta correcta descriptiva, sin nombres" ("¿qué universidades revalidan?" → "las licenciadas que ofrezcan el servicio"): la regla la borraría y ninguna pregunta lo prueba.
- **Siguiente:** corrida completa de las 45 con `--extra-cap 6 --names-guard`.

## 2026-12-10 · `exp-extra` + `--names-guard` en las 45 (sin calificar)

- **Qué:** `--extra-cap 6 --names-guard`, commit `2e3796a`. Los dos flags siguen apagados por defecto.
- **Frente a `exp-extra`:** solo cambia la #17, la única fila donde actuó la regla; vuelve a "no cubren", con el mismo texto que en la base. Las otras 44 respuestas son idénticas.
- **Frente a `base-v2-run1`:** cambian 22 filas, en texto o controles. Pasan a cumplir #30, #33 y #40. #13 y #17 fallan solo en el texto del LLM (en #13 también la cita); la respuesta completa cumple `must_say`.
- **Notas sugeridas:** las 22 filas ya tienen nota para ese mismo texto (21 de `exp-extra`, #17 de la base), en la columna `suggested`. Si se confirman: 35/8/2, **ganancia neta +3** (#30, #33, #40) y ninguna pérdida.
- **Cautela:** +3 es justo el mínimo de la regla, y las dos ideas salieron de mirar estas mismas filas.
- **Siguiente:** confirmar las notas en `eval/results/2026-12-10_exp-extra-guard.xlsx` y decidir.

## 2026-12-10 · Adoptados `EXTRA_CAP = 6` y `NAMES_GUARD = True` (35/8/2)

- **Resultado (✅/⚠️/❌), 45 filas:** v1 16/2/0, v2-nuevas 19/6/2, **total 35/8/2** (base v2 32/9/4). Notas confirmadas a mano; el xlsx trae ahora las 45 filas calificadas y es la referencia para los próximos experimentos.
- **Decisión:** los dos pasan a ser valores por defecto porque cumplen la regla fijada de antemano: +3 netas (#30, #33, #40) y 0 pérdidas. Se apagan con `eval.run --extra-cap 0 --no-names-guard`.
- **Advertencia de sobreajuste:** las dos ideas salieron de mirar estas 45 filas y la ganancia es justo el mínimo. La regla se cumple, pero no prueba que la mejora generalice.
- **Confirmación pendiente:** 12–15 preguntas nuevas que incluyan (a) respuestas correctas que describen sin dar nombres, que la regla borraría, y (b) las formas de pedir nombres que no detecta (#106 "¿cuáles de sus…?", #110 "la lista de esas…").
- **Ajustes al adoptar:** con `--rewrite` no se agregan extras (nunca se midió junto) y hay etiquetas de fragmento de la A a la Z, para que `--top-k` 9 o más no pierda los extras.

## 2026-12-10 · Preguntas de confirmación: redacción aislada (en curso)

- **Qué:** 15 preguntas nuevas para confirmar `EXTRA_CAP` y `NAMES_GUARD`: 5 de un artículo, 3 de dos documentos, 4 sin dato en el corpus (2 piden nombres) y 3 que piden "¿qué universidades…?" y se responden con una descripción.
- **Aislamiento:** las redacta otra sesión en una carpeta fuera del repo, que solo tiene el corpus y el encargo. La sesión que ajustó la regla no las escribe, porque conoce sus puntos débiles; tampoco basta una sesión nueva en el repo, donde los commits, `CLAUDE.md`, la memoria y `config.py` dan pistas.
- **Límite:** no es del todo ciega. El encargo orienta hacia el caso "respuesta descriptiva", a propósito, porque es el que falta probar; no dice cómo funciona la regla.
- **Al recibir el borrador:** anti-copia, fuentes y comprobación de que los datos "no está" de verdad falten. Los errores se señalan; las preguntas no se reescriben en esta sesión.

## 2026-12-10 · Borrador ciego recibido y revisado (15 preguntas, sin correr)

- **Entrega:** `eval/blind-draft.md`, traído sin cambios. Cumple el reparto pedido: 5 de un artículo, 3 de dos documentos, 4 "no está" y 3 descriptivas.
- **Indicios que reportó quien redactó:** el nombre de la carpeta (`preguntas-ciegas`), los campos de `chunks.jsonl` (parecen de un sistema de búsqueda) y la skill `eval-driven-rag` en su entorno, que no abrió. Pudo suponer que es una evaluación de un RAG; no vio la regla ni la configuración.
- **Controles:** 0 copias de 4 palabras o más contra todo el corpus; las 14 fuentes citadas existen y están vigentes; los 4 datos "no está" faltan de verdad.
- **Error señalado, #14:** no es solo descriptiva. La UTP (arts. 7 y 15) ofrece el PET, otra modalidad de titulación para quienes ingresaron antes del 10/07/2014: hay un nombre concreto en el corpus.
- **Solapes con el set v2:** fuertes, #9 = #17 (la fila de la que salió la regla) y #4 = #5 (también #20); de tema, #2 con #16, #5 con #19, #7 con #1, #11 con #43 y #13 con #42. Con el set de nombres: #15 con #102. No son evidencia independiente del todo.
- **Pendiente:** decidir qué se hace con #9, #4 y #14 antes de escribir respuestas esperadas y congelar.

## 2026-12-10 · Set ciego congelado (15 preguntas) y criterio de confirmación

- **Set:** `eval/questions-blind.csv` (201–215), aprobado fila por fila y sin correr. #4 y #9 del borrador se reemplazaron por solaparse casi del todo con #5 y #17: ahora son la 204 (reserva de matrícula) y la 209 (convenios con México).
- **Criterio, fijado antes de correr:** es de confirmación (no empeorar), no de adopción. Detalle en `eval/README.md`.
  - Regla de nombres: se apaga si borra una sola respuesta correcta.
  - Fragmentos extra: se quedan si no pierden más filas de las que ganan.
  - Se reporta el total y el resultado sin las 6 filas de solape alto o medio (#202, #205, #207, #211, #213, #215).
- **Límite:** las preguntas son de una sesión aislada, pero las respuestas esperadas las escribió la sesión que ajustó el sistema, con revisión humana.
- **Siguiente (2026-12-11):** una sola corrida de cada configuración, la anterior y la actual, en secuencia; luego, calificación a mano.

## 2026-12-11 · Mejora 1e: enriquecimiento v2 (`exp-enrich-v2`), solo recuperación

- **Qué:** gemma4:26b (temp 0, seed 42, `num_predict` 120) escribe 1–2 frases de contexto por chunk a partir de título + emisor + chunk (`ingest/enrich.py`, sin el set de eval); colección aparte `pe_regs_ctx_v2` con `context + texto`. Modos (`ENRICH_V2` / `eval.run --enrich`): `off`, `embed` (el reranker lee el original) y `embed_rerank`. El generador recibe siempre el original.
- **Costo:** 13,9 min de LLM (mediana 2,5 s por chunk) + 12 s de embedding. Con `num_predict` 80 se cortaron 9 contextos; se regeneraron con 120.
- **Tokens (tokenizer del reranker, límite 512):** 18 chunks ya lo pasan sin contexto; con contexto, 28 (10 solo por el prefijo; mediana del contexto: 53 tokens).
- **Recuperación (`--retrieval-only`, 45 preguntas, 59 fuentes en 39 filas):** fuentes en el top-8: off 45 · embed 44 · embed_rerank 43; filas con todas sus fuentes: 28 · 27 · 27.
- **embed:** casi igual que off; pierde #21 (Ley 30220 art. 47 sale de los 50 candidatos).
- **embed_rerank:** gana #23 (Tercera Disp. Compl. Final del 27.º al 1.º: el contexto nombra la ENAP) y #40 (del 9.º al 2.º); pierde #8 (RENATI art. 8 del 1.º al 10.º, como en v1; el chunk tiene 563 tokens y el prefijo saca el final de la ventana), #1 (RENATI art. 21) y #22 (UTP v13 art. 30).
- **Estado:** sin generar respuestas; `ENRICH_V2 = "off"` por defecto.

## 2026-12-11 · exp-enrich-v2: modo `embed_rerank_fit` y cierre (descartado)

- **Criterio (fijado antes de correr):** se adopta solo si gana a `off` por ≥ 2 fuentes en el top-8 y no rompe #8.
- **Qué:** como `embed_rerank`, pero el reranker lee `context + texto` solo si (pregunta + contexto + texto) cabe en 512 tokens de su tokenizer; si no, lee el original.
- **Recuperación (45 preguntas, 59 fuentes):** top-8 off 45 · embed_rerank_fit 43; filas completas 28 · 27; posición media en las 42 fuentes comunes 2,0 · 2,0.
- **#8:** intacta (RENATI art. 8 en el 1.º). Gana #23 (Tercera Disp. Compl. Final, del 27.º candidato al 1.º) y #27 (entra como extra). Pierde #1 (RENATI art. 21), #21 (Ley 30220 art. 47) y #22 (UTP v13 art. 30). Respecto a `embed_rerank`, pierde la mejora de #40.
- **Decisión:** no cumple (−2). `ENRICH_V2 = "off"`; los cuatro modos quedan como opción apagada (`eval.run --enrich`), con `pe_regs_ctx_v2` y la caché de contextos sin versionar. Experimento cerrado; no se generaron respuestas.
- **Comparador:** `scripts/compare_retrieval.py` compara corridas `--retrieval-only` (resumen y fuentes que cambian).

## 2026-12-11 · blind run - única

- **Qué:** `eval/questions-blind.csv` (15), commit `579688b` limpio, una corrida de cada configuración en secuencia (un solo proceso, `--repeats 0`): anterior (`--extra-cap 0 --no-names-guard`) y actual (`EXTRA_CAP` 6 + `NAMES_GUARD`). gemma4:26b, temp 0, seed 42, top-8, tope 4, reranker, `ENRICH_V2` off.
- **Notas a mano:** anterior 13 ✅ / 1 ⚠️ / 1 ❌; actual 12 / 1 / 2; actual antes de la regla 13 / 1 / 1. 10 respuestas idénticas (nota copiada con `eval.pair_verdicts`).
- **Sin las 6 filas de solape** (#202, #205, #207, #211, #213, #215): anterior 7 / 1 / 1; actual 6 / 1 / 2; actual antes de la regla 7 / 1 / 1.
- **Recuperación (top-8):** ciego 13/14 fuentes (93 %), 10/11 filas completas; desarrollo 45/59 (76 %), 28/39. Falta Ley 30220 art. 100 (#204, ❌ en ambas). Los extra no traen ninguna fuente esperada.
- **Fragmentos extra:** cambian el texto de #201, #206, #207, #208 y #214, sin cambiar ninguna nota antes de la regla (0 ganan, 0 pierden) → se quedan (`EXTRA_CAP = 6`).
- **Regla de nombres:** reemplaza #214 por "no cubren"; el texto previo era ✅ (cita Ley 30220 art. 45, universidades acreditadas) → se apaga (`NAMES_GUARD = False`), según el criterio fijado.
- **Configuración por defecto resultante:** la de `exp-extra` (en el set v2: 34 ✅ / 8 ⚠️ / 3 ❌). No se cambian preguntas ni criterio; el set ciego queda consumido.


## 2026-12-11 · Demo pública estática (`web/`, Next.js `output: 'export'`)

- **Qué:** `scripts/export_demo.py` responde las 45 de `eval/questions.csv` con la configuración adoptada (falla si `config.py` difiere: top-8, tope 4, extras 6, sin regla de nombres, `ENRICH_V2` off, temp 0, seed 42), en un solo proceso y en secuencia, y escribe `web/data/*.json` (versionados). Decisión en `docs/adr/0001-static-demo-with-pregenerated-answers.md`.
- **Notas:** se heredan solo si la respuesta es idéntica a la calificada (`exp-extra` para 22 filas, `base-v2-run1` para las 23 sin cambios: 34/8/3). Si difiere, queda "sin calificar" y el export la lista.
- **Nunca se publican** el set ciego ni el de nombres: un test busca sus textos en `web/data`. De la UTP solo se muestran extractos de 300 caracteres (su reglamento prohíbe la reproducción), con el enlace oficial (`DocSpec.url`).
- **Experimentos:** `eval/experiments.csv`, curado a mano; cada fila apunta a una entrada de este log y el exportador lo comprueba.
- **Set ciego:** quedó consumido el 2026-12-11. **El próximo vivirá fuera de git** (ni en el repo ni en su historial), para que hacer público el repo no lo contamine.
- **Estructura:** el `.gitignore` de Python ignoraba `lib/`, `build/`, `dist/`… en cualquier nivel (ocultaba `web/src/shared/lib/`); ahora están anclados a la raíz.
- **Pendiente en el kit (`mi-kit`, no tocado aquí):** (1) `cwd` opcional por regla en `kit.json` (onEdit / beforeDone): hoy los hooks solo miran la raíz y en `web/` se saltan prettier, eslint y typecheck sin avisar; (2) variante "static export" en la plantilla Next.js (sin server actions, i18n ni DB; `generateStaticParams` + `dynamicParams = false`).


## 2026-12-14 · Preparación para hacer público el repo

- **Revisión previa:** sin secretos ni PDF/índices en todo el historial; el reglamento de la UTP no trae datos personales (solo cargos), pero cada página dice "Prohibida la reproducción total o parcial".
- **Limpieza:** `.claude/` va al `.gitignore`; las rutas `D:\tmp\...` de los playbooks pasan a `<tmp>/preguntas-ciegas/`.
- **Licencia:** `LICENSE` y los README aclaran que los textos normativos son de sus emisores, no los cubre la MIT y se citan fragmentos con fines de evaluación, con su fuente.
- **Descarga del corpus:** `scripts/fetch_sources.py` baja los PDF oficiales a `data/` y verifica su sha256 (`DocSpec.download_url` y `sha256`). Con los PDF oficiales de la Ley 30220, el RENATI (enlace directo del CDN de gob.pe) y la UTP v13, el chunker da los mismos 177 + 52 + 81 chunks que las copias locales, que son re-guardados de Chrome (mismo texto, otro sha256). La RCD 0003-2026 sigue siendo manual.
- **Notas sin texto de las normas:** los `eval/results/*.xlsx` (hasta ~9.700 caracteres literales de la UTP cada uno) dejan de versionarse; siguen en el disco local. `eval/export_verdicts.py` genera `eval/results/verdicts.csv` (id, run, verdict, comment, checks_failed): 419 filas de las 17 corridas con hoja `results`; las 4 `--retrieval-only` no tienen notas. `scripts/export_demo.py` sigue leyendo los xlsx locales para heredar notas. Sacarlos también del historial (git filter-repo) queda pendiente de aprobación.
- **Cambio de decisión (mismo día):** los xlsx **vuelven a versionarse**, porque son la evidencia de la calificación manual; `verdicts.csv` se queda como resumen sin respuestas. No se reescribe el historial ni se toca GitHub (se descarta git filter-repo). `export_demo.py` sigue heredando las notas de los xlsx.
- **NOTICE:** la nota de textos de terceros pasa de `LICENSE` a `NOTICE`; `LICENSE` vuelve al texto MIT exacto para que GitHub lo detecte como MIT. Los README enlazan a `NOTICE`.

## 2026-12-14 · Cierre del proyecto

- **Estado final:** desarrollo 34 ✅ / 8 ⚠️ / 3 ❌ de 45 (v1 15/2/1, v2 19/6/2); set ciego 13 / 1 / 1 de 15, una corrida, sin la regla de nombres (7 / 1 / 1 sin las 6 de solape); 48 de 59 fuentes llegan al modelo.
- **Configuración por defecto:** la de `exp-extra` (top-8, tope 4, `EXTRA_CAP` 6, reranker, `NAMES_GUARD` y `ENRICH_V2` apagados, gemma4:26b, temp 0, seed 42).
- **Público:** repo `teran-ai/peru-university-regulations-rag` y demo en <https://rag-normativa-universitaria.vercel.app>, con el enlace a GitHub del pie activo (`repoPublic: true`, `bc818cc`).
- **Decisiones de hoy:** los `.xlsx` de las corridas siguen versionados como evidencia; no se reescribe el historial; `NOTICE` separa los textos de terceros de la `LICENSE` MIT.
- **Pasan a "next steps" (README):** #204 (vocabulario: "parar por chamba" vs "reserva de matrícula"), #208 (omite los metadatos), encabezados en inglés en los fragmentos del RNGT (requiere reindexar), UTP v05 no incluida, set ciego nuevo y fuera de git antes de cualquier ajuste, RCD 0003-2026 descargada a mano, `export_demo` depende de los `.xlsx` para heredar notas.
