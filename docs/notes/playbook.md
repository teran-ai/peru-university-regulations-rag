# Playbook: RAG local sobre normativa

Apuntes de estudio sobre cómo se construyó este RAG, fase por fase: qué se decidió, por qué, y qué falló en el
camino. Sirve para repasar los conceptos y para repetir el método en otro corpus. Las cifras son de este repo
(ver `docs/log.md`).

## 0. Idea general

Un RAG (*retrieval-augmented generation*) responde en dos pasos:

1. **Recuperar:** buscar en los documentos los fragmentos más parecidos a la pregunta.
2. **Generar:** darle al LLM solo esos fragmentos y pedirle que responda con ellos.

En normativa, lo que importa no es que la respuesta suene bien, sino que sea **verificable**: cada afirmación debe
apuntar a un artículo concreto de una norma concreta, en su versión vigente. Casi todas las decisiones de este
proyecto salen de ese principio.

**Regla de trabajo:** un experimento a la vez, y antes de cambiar algo, mirar los datos. Lo que no se adopta queda
como opción apagada y anotado en la bitácora.

## 1. Fuentes (fase 0)

- **Primero el inventario, luego el código.** `docs/sources.md` lista cada documento con su enlace oficial, su
  fecha de versión y si está vigente. Sin eso no hay forma de citar bien.
- **Verificar lo descargado, no confiar en el nombre.** La "v05" de la UTP resultó ser una copia de la v13 (el
  enlace oficial ya entrega la versión nueva). Se detectó comparando el texto, no el nombre del archivo.
- **Guardar también lo que ya no rige.** Un documento reemplazado sirve como trampa para evaluar: el RAG nunca
  debe citarlo como vigente.
- **No versionar los PDF** (`data/*.pdf` en `.gitignore`): son de terceros y pesan. Se documenta de dónde bajarlos.

## 2. Extracción del texto (fase 1)

Herramienta: **pdfplumber** (licencia MIT). PyMuPDF extrae mejor en algunos casos, pero es AGPL, lo que complica
un repo público.

Problemas que aparecieron y cómo se resolvieron:

| Problema | Síntoma | Solución |
|---|---|---|
| Páginas a dos columnas | Las líneas de ambas columnas salen mezcladas | Leer por franjas: lo que cruza el canal central (títulos) se lee a lo ancho; el resto, columna izquierda y luego derecha |
| Encabezados, pies y números de página | Basura repetida dentro de los artículos | Recortar el área útil (`body_box`) y reglas de descarte por documento |
| PDF impreso desde el navegador | Fecha, URL y "n/12" en cada página | Expresiones regulares de descarte específicas de ese documento |
| Letras verticales en los márgenes | Caracteres sueltos | Quedarse solo con caracteres en posición vertical normal (*upright*) |
| Texto después del final de la norma | Firmas, "Comuníquese…" | Un marcador de fin (`end_marker`) por documento |
| Palabras cortadas con guion | "autode- terminativa" | Unir solo si la primera parte nunca aparece como palabra suelta en el documento (así "económico-financiera" se conserva) |

**Lección:** cada PDF tiene su propia suciedad. Conviene una ficha por documento (`ingest/sources.py`) en lugar de
reglas globales, y un reporte que cuente la basura que sobrevive (`scripts/report_chunks.py`).

## 3. Fragmentación (fase 1)

- **Un fragmento por artículo o disposición.** Es la unidad que se cita, así que es la unidad natural. Si un
  artículo pasa de 600 tokens, se parte por párrafos; los muy cortos se revisan a mano.
- **Contar tokens con el tokenizador del modelo de embeddings** (bge-m3), no con uno genérico: es el límite que
  importa.
- **Las notas viajan con su artículo.** Un "(*) Artículo modificado por…" nunca abre un fragmento nuevo; se queda
  dentro del artículo al que se refiere.
- **Metadatos en cada fragmento:** archivo, documento, emisor, artículo, fecha de versión, vigencia (`in_force`),
  página y una nota. Con ellos el código arma la cita sin depender del LLM.
- **Lo derogado se indexa, marcado.** Un artículo derogado se guarda como fragmento corto con `in_force=false` y la
  norma derogatoria en `note`. Si se borrara, el RAG no podría responder "está derogado por…".
- **Normas que modifican otras normas.** La RCD 0003-2026 cita artículos del RNGT ya modificados. Se separan los
  artículos propios de la RCD de los del RNGT que trae adentro, y estos se indexan como `RNGT art. N`.
- **No dejar que el LLM calcule fechas.** La nota de vigencia de los arts. 9 y 11 del RNGT trae la fecha ya
  resuelta: aprox. mediados de abril de 2026, ya vigente.

Verificación: conteo por documento, cobertura de artículos esperados (100 %), muestras al azar y búsqueda de
basura. Se mira el dato antes de indexar.

## 4. Índice (fase 2)

- **Embeddings:** `BAAI/bge-m3` (multilingüe, entiende bien el español), normalizados, con similitud coseno.
- **Base vectorial:** Chroma en disco (`data/index/`), colección `pe_regs`, que se recrea en cada indexación.
- **Guardar en la colección qué modelo la creó** (nombre y dimensión). Si alguien cambia el modelo y no reindexa,
  el código falla con un error claro (`ModelMismatch`) en vez de devolver resultados sin sentido.
- **Orden de reindexación:** `ingest.chunker` → `ingest.index`.

## 5. Búsqueda (fase 3)

- **Dos etapas:** bge-m3 trae los 50 fragmentos más parecidos y un reranker (`bge-reranker-v2-m3`, un
  *cross-encoder*) los reordena leyendo pregunta y fragmento juntos; quedan los 5 mejores.
- **Por qué reranker:** los embeddings comparan vectores sueltos; el cross-encoder mira la pareja completa y suele
  ordenar mejor. Se puede apagar con `--no-rerank` para comparar.
- **Pero no es mágico.** En la pregunta de plagio, el reranker bajó el art. 20 del RENATI del puesto 4 al 6 porque
  los artículos de la UTP contienen la palabra literal "plagio". Antes de cambiar nada hace falta un set de
  evaluación que lo mida.

## 6. Generación (fase 3)

- **Modelo:** `gemma4:26b` en Ollama, temperatura 0, seed 42, contexto de 8192 tokens, sin *thinking*. Si el
  prompt llena el contexto, el código falla en vez de truncar en silencio.
- **El prompt** (`prompts/answer_es.txt`) entrega cada fragmento con su CITA, ÁMBITO (ley/SUNEDU o solo UTP),
  VIGENCIA y NOTA, y fija reglas: usar solo el contexto, citar cada afirmación, no calcular fechas, separar lo
  general de lo propio de la UTP, decir "está derogado por…", corregir premisas falsas.
- **Cobertura con frases fijas:**
  - nada relevante → exactamente "Los documentos no cubren esta pregunta.";
  - respuesta parcial → lo cubierto con citas y una línea "Los documentos no cubren: …".
  Así el código puede clasificar la respuesta (none / partial / full) sin interpretar texto libre.

### Lo que el código hace después del LLM

El LLM es bueno redactando, pero no es fiable copiando detalles exactos. Todo lo que debe salir idéntico siempre
lo pone el código:

1. **Normalizar citas.** Si el LLM escribe "(Reglamento GyT UTP v13, art. 13 — versión vigente)", se reemplaza por
   la cita exacta del contexto. Cuidado: tras el artículo solo puede venir un sufijo; "art. 17 y 18" se deja
   tal cual, para no perder el 18.
2. **Agregar las notas** de los fragmentos citados ("Nota (RNGT art. 11): …"). El LLM las omitía aunque el prompt
   lo pidiera.
3. **Agregar el aviso final** fijo.
4. **Detectar qué fuentes se citaron**, para mostrarlo en la salida y medirlo después.

## 7. Rendimiento

- **Medir por etapa:** búsqueda y generación por separado, y el tamaño del prompt en tokens.
- **Compartir la GPU.** Con embeddings y reranker en fp32 (5,1 GiB) junto al LLM, Windows pasó parte de la
  memoria a RAM compartida y cada respuesta tardaba 50–70 s. En fp16 (2,1 GiB), liberando la caché de torch tras
  buscar, bajó a 2,4–4,4 s con el mismo top-5.
- **Cómo se encontró:** el LLM solo tardaba 2–4 s; con los modelos de torch cargados, 60 s. Aislar cada pieza es
  más rápido que adivinar.

## 8. Pruebas y evaluación

- **Tests unitarios** (`tests/`): formatos de cita, cobertura, contexto, normalización y notas. No necesitan
  Ollama ni GPU.
- **Prueba de humo:** pocas preguntas variadas (ley, SUNEDU, UTP, derogado, fuera de alcance) para ver la salida
  completa. No reemplaza a la evaluación.
- **Temperatura 0 no garantiza el mismo texto.** Una respuesta cambió de redacción entre corridas. Evaluar el
  contenido (citas correctas, datos presentes, nada inventado), no el texto exacto.
- **Set de evaluación** (`eval/questions.csv`, separado por `;`, UTF-8 con BOM, se lee con `encoding="utf-8-sig"`):
  pregunta, tipo, respuesta esperada, fuentes esperadas, qué debe decir y qué no. Tipos: ley, sunedu, utp,
  derogated, validity, cross_doc, out_of_scope, partial.
- **Criterios ya anotados:** cada afirmación lleva cita; una pregunta general no puede responderse solo con
  reglas de la UTP.

## 9. Lista de control para un corpus nuevo

1. Inventario de fuentes con enlace oficial, versión y vigencia; verificar cada archivo descargado.
2. Extraer texto y revisar páginas reales: columnas, encabezados, pies, márgenes, cortes de palabra.
3. Fragmentar por la unidad que se cita; notas dentro de su unidad; metadatos completos; derogados marcados.
4. Reporte de fragmentos: conteos, cobertura, muestras, basura. Mirarlo antes de indexar.
5. Indexar guardando el modelo usado; reindexar si cambia.
6. Búsqueda en dos etapas y opción para apagar el reranker.
7. Prompt con reglas explícitas y frases fijas de cobertura.
8. Lo exacto (citas, notas, aviso) lo arma el código, no el LLM.
9. Medir tiempos por etapa; vigilar la memoria de la GPU.
10. Set de evaluación antes de ajustar cualquier cosa; un experimento a la vez.
