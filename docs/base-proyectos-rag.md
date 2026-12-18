# Base para proyectos RAG

Todo lo aprendido construyendo dos RAG locales entre el 28/11 y el 14/12 de 2026, ordenado por fases para repetirlo en el
próximo: decisiones y su porqué, errores y su arreglo, prompts y checklists.

- **Parte I (28/11 – 05/12):** primer RAG, privado, sobre manuales en Word. Aquí va solo el método, sin nombres ni contenido.
- **Parte II (07/12 – 14/12):** este repo, sobre normas en PDF. Los números `#N` son filas de `eval/questions.csv`.
- **Detalle:** [`log.md`](log.md) (cada experimento), [`playbook.es.md`](playbook.es.md) (método),
  [ADR 0001](adr/0001-static-demo-with-pregenerated-answers.md) (demo estática).
- **Siguiente RAG (PDF escaneados, columnas y tablas):**
  [playbook de sunat-hard-pdfs-rag](https://github.com/teran-ai/sunat-hard-pdfs-rag/blob/main/docs/playbook.es.md) (repo privado).

**Sobre los prompts.** Son el texto literal que se envió, erratas incluidas, sacado de las sesiones de trabajo. Lo que
va entre `‹ ›` sustituye nombres o datos que no se publican, o resume un fragmento omitido. Los pocos que no se conservan
van marcados como *reconstruidos*. No están las respuestas de una línea ("sí", "3 A") ni los prompts que solo piden
commits, traducciones o retoques de textos.

## Contenido

1. [Reglas que valieron en todas las fases](#1-reglas-que-valieron-en-todas-las-fases)
2. [Línea de tiempo](#2-línea-de-tiempo)
3. [Parte I · Primer RAG](#3-parte-i--primer-rag-2811--0512): fases 0 a 6
4. [Parte II · RAG de normativa](#4-parte-ii--rag-de-normativa-0712--1412): fases 7 a 16
5. [Checklists](#5-checklists): datos personales, chunking, evaluación, set ciego, deploy
6. [Configuración de partida](#6-configuración-de-partida)
7. [Qué quedó abierto](#7-qué-quedó-abierto)

---

## 1. Reglas que valieron en todas las fases

1. **Primero la evaluación, después el código.** Sin un set verificado no se sabe si el sistema funciona o solo lo parece.
2. **"Antes de cambiar nada, muéstrame…"** Se miran los datos reales antes de pedir código.
3. **La IA propone, una persona verifica** contra el documento: citas, respuestas esperadas y notas.
4. **Un experimento a la vez,** detrás de un flag apagado y contra una línea base fija. Lo que no se adopta queda apagado y
   registrado, también si empeora.
5. **El criterio de adopción se escribe antes de ver los resultados.**
6. **Lo que debe ser exacto lo escribe el código,** nunca el LLM: citas, notas de vigencia, fechas, avisos.
7. **Diagnosticar la capa antes de tocar el prompt:** documento, ingesta, búsqueda o generación. Un prompt no arregla un
   fragmento que nunca llegó.
8. **Un commit por cambio; el push lo hace una persona.** En GitHub, rama y PR desde el primer commit.

`CLAUDE.md` mínimo para arrancar (los valores entre `[ ]` cambian por proyecto):

```text
- Commits en inglés, uno por cambio. Push solo cuando lo pida.
- Nunca subir documentos, data/, índices ni csv/xlsx con texto de los documentos.
- Un experimento a la vez, en su propia colección o variante; lo por defecto no
  cambia sin mi OK. Lo que no se adopta queda como opción apagada.
- Entradas de bitácora de máximo 10 líneas.
- Orden de reindexación: [chunker → index].
- Antes de cambiar algo, inspecciona y muéstrame los datos.
```

## 2. Línea de tiempo

| Fase | Fecha | Qué salió | Cifra de cierre |
|---|---|---|---|
| 0 · Problema y set | sáb 28/11 | 15 preguntas (13 + 2 trampa) con cita literal | Citas verificadas a mano |
| 1 · Carga de documentos | lun 30/11 | Cargador de 26 .docx con anonimización | 4 DNI anonimizados, 0 alertas |
| 2 · Chunking | lun 30/11 | 834 fragmentos y chequeo de cobertura | 11 OK, 2 MULTI, 0 no encontradas |
| 3 · Búsqueda | 30/11 – 02/12 | Embeddings, reranker y GPU | hit@5 46 % → 83 % |
| 4 · Respuesta con cita | mié 02/12 | Prompt con citas y "No está" | 18/20, 0 inventos |
| 5 · Evaluación | jue 03/12 | Notas a mano y 3 corridas por pregunta | 34/39; usuario real 6/9 |
| 6 · Cierre y demo | 04 – 05/12 | v1.0 reproducible y chat local | Clon limpio: 39/39 idénticas |
| 7 · Corpus e ingesta | lun 07/12 | 4 normas en PDF, índice por artículo | 331 fragmentos, cobertura 100 % |
| 8 · Respuesta | lun 07/12 | Citas, notas y aviso por código | 50–70 s → 2,4–4,4 s |
| 9 · Set, comparador y base | lun 07/12 | 18 preguntas verificadas | 16 ✅ / 0 ⚠️ / 2 ❌ |
| 10 · Primeros experimentos | 07 – 08/12 | 2 adoptados, 3 descartados | 16 / 2 / 0 |
| 11 · Set v2 y ruido | 08 – 10/12 | 45 preguntas congeladas, regla de ≥3 filas | 32 / 9 / 4 |
| 12 · Mejoras con regla previa | jue 10/12 | Fragmentos extra y regla de nombres | 35 / 8 / 2 |
| 13 · Set ciego | 10 – 11/12 | Una corrida; apagó la regla de nombres | 13 / 1 / 1 (anterior a la regla) |
| 14 · Enriquecimiento v2 | vie 11/12 | 4 modos medidos, ninguno adoptado | 43–45 de 59 fuentes |
| 15 · Demo y deploy | vie 11/12 | Sitio estático en Vercel | 34 / 8 / 3 publicado |
| 16 · Publicación del repo | lun 14/12 | Repo público, `NOTICE`, corpus descargable | Historial sin reescribir; enlace del pie 200 |

---

## 3. Parte I · Primer RAG (28/11 – 05/12)

### Fase 0 · Problema y set de evaluación (sáb 28/11)

**Decisiones y porqué**

- **El problema en una frase** (qué responde, para quién, con qué documentos) antes de cualquier código.
- **15 preguntas:** 8 fáciles, 5 que combinan dos partes y 2 trampas escritas a mano cuya respuesta no está. Las trampas
  miden si el sistema sabe decir que no sabe.
- **Cada respuesta lleva su cita literal,** comprobada por script y abierta a mano en el documento.
- **Repo privado y `.gitignore` antes del primer commit:** documentos, `data/`, índices y `.env`.

**Errores → solución**

- Una pregunta mezclaba dos datos → una pregunta, una respuesta.
- `grep` no lee .docx porque son zip → el verificador usa python-docx.
- Una palabra clave de trampa coincidió dentro de otra palabra → se lee el contexto de cada coincidencia, no solo el conteo.

<details><summary><b>Prompts (reconstruidos: las sesiones del 28/11 no se conservan)</b></summary>

```text
Lee los documentos de [carpeta] y propónme 13 preguntas de evaluación:
8 fáciles (la respuesta está literal en una sola sección) y 5 medias (la
respuesta combina dos secciones o dos documentos). Una pregunta, una
respuesta: sin preguntas que mezclen dos temas. Guárdalas en
eval/preguntas.csv con columnas: pregunta, respuesta_correcta,
documento_fuente. No uses conocimiento propio, solo el texto.
```

```text
Crea eval/verificar.py que lea los .docx de [carpeta] (párrafos y tablas),
normalice espacios y comillas, y para cada fila de eval/preguntas.csv
confirme que la cita_textual aparece literal en algún documento (acepta
varias partes separadas por "|"). Imprime OK o REVISAR por pregunta y el
total N/N. Al final cuenta las coincidencias de las palabras clave de las
trampas en todos los documentos: deben ser 0.
```

</details>

### Fase 1 · Carga de documentos y datos personales (lun 30/11)

**Decisiones y porqué**

- **Leer solo el cuerpo, en su orden real:** encabezados y pies quedan fuera sin reglas extra.
- **Cada bloque lleva su ruta** (`DOCUMENTO > H1 > H2 > H3`): permite medir por sección.
- **Cada fila de tabla es una línea autocontenida** (`Campo: valor | …`). Las celdas combinadas repiten su valor.
- **Anonimizar el dato, no borrar la sección:** las secciones con datos personales también responden preguntas.
- **Red de seguridad que alerta y no borra:** cualquier otro número de 8 dígitos se revisa a mano.

**Errores → solución**

- Se supusieron estilos de título y de código, pero todo estaba en "Normal" → el prompt de inspección lo mostró, y se
  detectan por fuente y tamaño.
- 10 alertas de DNI: 6 eran hashes de commit (excepción escrita con su motivo) y 4 eran DNI en JSON de ejemplo
  (anonimizados).

<details><summary><b>Prompts exactos</b></summary>

**Cargador** · 30/11 08:22

```text
Contexto: estoy construyendo un RAG con evaluación sobre la documentación de
‹el producto›. Hoy (lunes) solo toca CARGAR y DIVIDIR documentos. No hagas
embeddings ni nada más.

Documentos: 26 archivos .docx en data/raw/ (‹tipos de documento, varios con la misma plantilla›).
Tienen títulos H1/H2/H3, tablas de hasta 2 páginas y encabezados/pies de
página repetidos con número de página.

Tarea: crea ingest/cargar.py con python-docx.
- Lee solo el cuerpo (doc.element.body) recorriendo párrafos y tablas EN EL
  ORDEN REAL en que aparecen. No leas headers/footers.
- Devuelve por documento una lista de bloques:
  {tipo: "titulo"|"parrafo"|"tabla", nivel (1-3 para títulos), texto}.
- Títulos: detectar por estilo Heading 1/2/3 (y "Título 1/2/3" en español).
- Tablas: cada fila como "Encabezado: valor | Encabezado: valor", usando la
  primera fila como encabezados. Manejar celdas combinadas sin duplicar texto.
- Ignorar párrafos vacíos y normalizar espacios.
- Agrega categoria según el nombre: ‹5 categorías›.
- Al ejecutar `python ingest/cargar.py` imprime una tabla resumen por
  documento: categoría, nº títulos (H1/H2/H3), nº párrafos, nº tablas,
  y los primeros 200 caracteres del cuerpo.
- Asegúrate de que data/ esté en .gitignore (contenido privado ‹del cliente›).

No escribas todavía el chunker. Explícame en 5 líneas cómo funciona el código.
```

**Inspeccionar antes de cambiar (final de un mensaje de ajustes)** · 30/11 08:42

```text
Antes de cambiar nada, dime qué estilos de párrafo existen en
‹un documento›.docx y cuántos párrafos tiene cada uno.
```

**Revisar las alertas de datos personales** · 30/11 08:51

```text
Antes de decidir, muéstrame el contexto de cada alerta: 60 caracteres antes
y después del número (con el número enmascarado como ahora), para ver si es
DNI, código de ejemplo, ticket u otra cosa.
```

**Anonimizar** · 30/11 08:51

```text
Agrega una función de anonimización: cuando un número de 8 dígitos esté
cerca de "DNI", "Responsable", "Elaborado por", "Revisado por" o un nombre de
persona, reemplázalo por "[DNI omitido]" en el texto. Las demás alertas quedan
como excepciones documentadas en una lista EXCEPCIONES_DNI.
Vuelve a correr y confirma 0 alertas.
```

</details>

### Fase 2 · Chunking y cobertura (lun 30/11)

**Decisiones y porqué**

- **Cortar por el título más profundo, con la ruta al inicio:** la sección sola no dice de qué documento viene.
- **Punto de partida 600 / 80 / 100 / 300 tokens** (máximo, overlap, mínimo para unir, tabla aparte). Se ajusta con datos.
- **Chequeo de cobertura:** porcentaje de palabras clave de la respuesta que hay en el mejor fragmento. OK desde 80 %;
  MULTI si hacen falta hasta 3. Las MULTI fijan el top-k.

**Errores → solución**

- 1103 fragmentos con mínimos de 9 tokens → unir secciones cortas con la siguiente de cualquier nivel: 834, mínimo 40.
- 0 fragmentos de código → no se perdían, iban junto a su explicación. Un 0 se investiga antes de forzar la regla.
- El verificador de todo o nada daba 8/13 por palabras de relleno → stopwords y cobertura.

<details><summary><b>Prompts exactos</b></summary>

**Chunker** · 30/11 08:54

```text
Ahora sí, crea ingest/chunker.py usando la salida de cargar.py. Estrategia:
- Cortar por el título más profundo (H3; si no hay, H2 o H1).
- Anteponer a cada fragmento su ruta ("‹DOCUMENTO› > ... > ...:") y
  guardarla en "seccion".
- Contar tokens con tiktoken (cl100k_base).
- Sección > 600 tokens: dividir ENTRE bloques con overlap de ~80 tokens.
  Nunca cortar a mitad de párrafo.
- Sección < 100 tokens: unirla con la siguiente del mismo nivel.
- Tablas: fragmentos aparte, por grupos de filas hasta ~600 tokens, cada fila
  autocontenida. Nunca cortar una fila. Ruta de su sección + "(tabla, parte N)".
- Bloques "codigo": nunca se parten ni se mezclan con tablas; si pasan de 600
  tokens van solos en su propio fragmento.
- Guardar en data/processed/chunks.jsonl, uno por línea: chunk_id
  (documento_slug-0001), documento, categoria, seccion, tipo
  (texto|tabla|codigo), texto, n_tokens.
- Al final imprime: total de fragmentos y por tipo, promedio/mín/máx de tokens,
  y los 3 más largos y 3 más cortos (ruta + n_tokens).
- Agrega pruebas en tests/test_chunker.py para: overlap, no cortar filas,
  no partir código, unión de secciones cortas.
```

**Ajustar con la salida real** · 30/11 09:06

```text
Revisé la salida del chunker y hay 3 ajustes:
1. No aparece ningún fragmento tipo "codigo" (cargar.py detecta 93 bloques).
   Revisa si se están etiquetando como texto o perdiendo. Un fragmento que
   contiene solo código debe ser tipo "codigo"; si mezcla texto y código
   pequeño, tipo "texto".
2. Secciones < 100 tokens: unirlas con la sección SIGUIENTE del mismo
   documento, sin importar el nivel (‹ejemplo›). La ruta del
   fragmento resultante es la de la sección más general.
3. Tablas < 300 tokens: van dentro del fragmento de su sección, junto al
   texto, sin separarlas (respetando el máximo de 600). Solo las tablas
   >= 300 tokens van aparte en partes.
Actualiza tests/test_chunker.py con casos para los 3 ajustes, corre las
pruebas y vuelve a correr el chunker con el mismo resumen, agregando el
conteo por tipo incluyendo codigo.
```

**Cobertura, primera versión** · 30/11 09:13

```text
Crea eval/check_chunks.py: para cada pregunta de eval/preguntas.csv (excepto
las trampa, que tienen documento_fuente vacío), busca en
data/processed/chunks.jsonl los fragmentos del documento_fuente que contienen
la respuesta_correcta (coincidencia por palabras clave, ignorando mayúsculas
y tildes). Para cada pregunta imprime:
- OK si la respuesta completa está en UN solo fragmento (muestra chunk_id y
  ruta),
- PARTIDA si está repartida entre fragmentos (muestra cuáles),
- NO ENCONTRADA si no aparece.
Al final: X/13 OK.
```

**Cobertura, versión que quedó** · 30/11 09:17

```text
Mejora eval/check_chunks.py:
1. Quita de las claves las palabras genéricas (stopwords en español y verbos
   comunes como muestra, poner, viene, valor, real, sirve, deben).
2. En vez de todo-o-nada, calcula cobertura: % de claves presentes en el
   mejor fragmento. OK si >= 80%.
3. Para PARTIDA, muestra la cobertura combinada de los fragmentos y marca
   "MULTI" si juntos superan el 80% (respuesta que combina secciones).
4. Al final: X OK · Y MULTI · Z NO ENCONTRADA, y cobertura promedio.
```

</details>

### Fase 3 · Embeddings, búsqueda y reranker (30/11 – 02/12)

**Decisiones y porqué**

- **`BAAI/bge-m3` local:** gratis, bueno en español, y los documentos no salen de la máquina.
- **El índice guarda el nombre y la dimensión del modelo,** y la búsqueda falla si no coinciden: mezclar modelos no da
  error, solo malos resultados.
- **Medir con hit@k y MRR, no a ojo.** La prueba manual con 2 preguntas parecía buena; la métrica dio 46 %.

| Cambio | hit@5 | Decisión |
|---|---|---|
| Solo embeddings (13 preguntas) | 46 % | Línea base |
| No indexar secciones de resumen | 54 % | Adoptado: ninguna respuesta vivía ahí |
| No indexar copias entre documentos | 62 % | Adoptado: ocupaban 2 de 5 puestos |
| Reranker sobre 20 candidatos, `max_length` 512 | 77 % | Adoptado |
| Set ampliado a 18 preguntas | 78 % | Línea base nueva |
| torch con CUDA | Igual; 10 s → 0,53 s | Adoptado |
| Reformular la pregunta con un LLM | Sin ganancia | Descartado |
| doc2query / multi-vector | 72 % / 61 % | Descartados |
| 50 candidatos | 78 % | Adoptado: arregló una respuesta |
| Quitar pies de figura al cargar | 83 % | Adoptado: rindió más que cualquier truco de búsqueda |

**Errores → solución**

- La descarga del modelo se colgaba (protocolo xet) → `HF_HUB_DISABLE_XET=1`.
- PyPI en Windows instala torch `+cpu`, y `pip install torch==X` la da por buena → instalar `torch==X+cuNNN` desde el
  índice de PyTorch.
- Un reranker pedía `trust_remote_code` y tenía licencia no comercial → licencia y código remoto se revisan antes de
  descargar.
- Aceptar fuentes alternativas subió el MRR sin que el sistema cambiara → los cambios del set se registran aparte, y un set
  nuevo reinicia la línea base.

<details><summary><b>Prompts exactos</b></summary>

**Indexar y buscar** · 30/11 11:24

```text
Bloque de hoy: embeddings + Chroma. Nada de generación todavía.
Crea ingest/indexar.py:
- Lee data/processed/chunks.jsonl.
- Genera embeddings con sentence-transformers, modelo BAAI/bge-m3
  (configurable en una constante MODELO), normalizados, en lotes, con barra
  de progreso.
- Guarda en Chroma persistente en data/index/ (colección "‹colección›",
  distancia coseno), con id = chunk_id y metadatos: documento, categoria,
  seccion, tipo, n_tokens.
- Si la colección ya existe, la recrea desde cero (indexación reproducible).
- Al final imprime: fragmentos indexados, dimensión del vector, tiempo total.
Crea también rag/buscar.py con una función buscar(pregunta, k=5) que devuelva
los k fragmentos más cercanos (chunk_id, seccion, puntaje de similitud,
primeros 150 caracteres), y un modo de línea de comandos:
  python rag/buscar.py "mi pregunta"
Confirma que data/index/ queda ignorado por git.
```

**Métrica de búsqueda** · 30/11 11:37

```text
Crea eval/eval_busqueda.py: para cada pregunta de eval/preguntas.csv (sin las
trampa), usa buscar(pregunta, k=5) y marca como acierto si algún fragmento
del top-5 pertenece al documento_fuente esperado y tiene cobertura >= 80% de
la respuesta (reusa la lógica de check_chunks.py). Calcula hit rate@5 y MRR,
imprime una tabla por pregunta (posición del acierto o "—") y el total.
Guarda el resultado en eval/resultados/busqueda_v1.txt.
Aprovecha y quita la ruta duplicada al imprimir en rag/buscar.py.
```

**Plantilla de experimento: condición, cambio, tabla comparativa** · 30/11 11:42

```text
Experimento 1 (un solo cambio): secciones de resumen.
1. Primero verifica: ¿alguna respuesta de eval/preguntas.csv está en
   secciones ‹4 secciones de resumen›? Muéstrame cuáles.
2. Si ninguna se responde ahí, exclúyelas del índice con una lista
   configurable SECCIONES_NO_INDEXAR en indexar.py (no del chunker: los
   fragmentos siguen existiendo en chunks.jsonl).
3. Reindexa, corre eval/eval_busqueda.py y guarda en
   eval/resultados/busqueda_v2a.txt.
4. Muéstrame tabla: v1 vs v2a (hit rate@5, MRR y qué preguntas cambiaron).
```

**Reranker** · 30/11 12:13

```text
Experimento 3 (un solo cambio, sobre v2d): reranker.
- En rag/buscar.py agrega rerank opcional: trae k_candidatos=20 con la
  búsqueda actual y los reordena con CrossEncoder BAAI/bge-reranker-v2-m3
  (local, configurable en config.py). Devuelve el top-5 reordenado.
- Evalúa como v3 (con rerank) y muestra tabla v1→v3, posición de #10 y #11,
  y el tiempo promedio por pregunta con y sin rerank.
- Registra en la bitácora.
```

**Revisar el dispositivo antes de optimizar** · 01/12 11:57

```text
Antes del experimento de candidatos, revisa el dispositivo del reranker:
1. ¿En qué dispositivo corre el modelo del reranker (cpu o cuda)?
   Muestra torch.__version__, torch.cuda.is_available() y el nombre
   de la GPU que detecta.
2. Si corre en CPU, explícame por qué y qué habría que instalar para
   usar la RTX 5090. NO instales nada sin mi aprobación.
3. Si ya está en GPU, explícame entonces por qué tarda ~10 s con 20
   candidatos (perfila: carga del modelo vs inferencia).

Después (o en paralelo si no hay que instalar nada), experimento de
candidatos con rerank, sin reformular, sobre las 18 preguntas:
K_CANDIDATOS = 20, 50 y 75. Para cada valor dame hit rate @1/@3/@5,
MRR, tiempo por pregunta, y la posición de #2, #6 y #17.
Indica también si alguna pregunta EMPEORA al subir los candidatos.
No cambies el valor por defecto todavía ni hagas commit.
```

**Controles antes de usar un LLM en la búsqueda** · 01/12 11:30

```text
Antes de escribir reformular.py, confirma:
1. Índice reducido a títulos únicos de capítulo/sección principal
   (no los 779), y cuántos tokens queda.
2. num_ctx fijado con margen para ese tamaño, y verificación con
   prompt_eval_count de que el prompt no se trunca.
3. temperature 0 y caché en disco de las reformulaciones.
4. Modelo y URL de Ollama en config.py.
5. Mide el tiempo de una reformulación. Si el modelo no entra
   completo en la GPU con ese contexto (revisa `ollama ps`: debe decir
   100% GPU), avísame antes de seguir.
En eval_busqueda.py solo el flag --reformular, sin tocar el criterio.
Muéstrame el prompt de reformulación antes de correr nada.
```

**Enriquecer el índice sin fuga del set** · 01/12 12:09

```text
Experimento doc2query (en una colección NUEVA, sin tocar ‹colección›):
1. Crea ingest/doc2query.py: para cada fragmento, gemma4:26b (Ollama,
   temperature 0, caché en disco) genera 4 preguntas que un usuario
   haría para llegar a ese contenido, en español, mezclando lenguaje
   formal y coloquial. Prompt GENERAL, sin referencias a las preguntas
   de prueba. Muéstramelo antes de correr.
2. Indexa en una colección ‹colección›_d2q donde el texto embebido de
   cada fragmento sea: ruta + preguntas generadas + cuerpo. El texto
   que ve el reranker y el que se devuelve sigue siendo el original.
3. Mide modo B (rerank, K=20) sobre las 18 preguntas en ‹colección› vs
   ‹colección›_d2q: hit rate @1/@3/@5, MRR, posición de #2, #6, #17,
   y preguntas que empeoran.
4. Muéstrame las 4 preguntas generadas para los fragmentos de #2, #6
   y #17.
No cambies la colección por defecto ni hagas commit.
```

</details>

### Fase 4 · Respuesta con cita (mié 02/12)

**Decisiones y porqué**

- **LLM local en Ollama (`gemma4:26b`), sin dependencias nuevas.** El LLM recibe el fragmento completo, no la vista previa.
- **Frase fija para "no está",** detectable por código. Primero por igualdad exacta; después por prefijo, porque el modelo a
  veces agrega texto.
- **Tiempos de búsqueda y de generación por separado,** con los modelos ya cargados: en frío, la primera tardó 30 s.

**Errores → solución**

- Una respuesta bien citada era incorrecta: el fragmento correcto no llegaba al top-5. Se arregló con 50 candidatos, no con
  el prompt. **Una cita fiel no garantiza una respuesta correcta.**
- Una regla de respuesta parcial no tuvo efecto: el LLM no sabe qué le falta → revertida y registrada.
- Un CSV con respuestas parafraseadas de documentos privados llegó al remoto → se sacó y se ignoró el patrón. Al repo solo
  van métricas.

<details><summary><b>Prompts exactos</b></summary>

**Generador** · 02/12 08:42

```text
Crea rag/responder.py:
- Función responder(pregunta) que use la búsqueda actual (top-5) y arme el
  prompt con la plantilla de prompts/rag_es.txt (te la paso abajo).
- Etiqueta cada fragmento [A]..[E] con documento > sección, en orden de
  relevancia.
- Llama al LLM local de Ollama (modelo configurable en config.py,
  temperature baja, ~0.1).
- Devuelve: respuesta, fuentes usadas, si fue "No está en los documentos"
  (detección exacta con if) y tiempo de búsqueda + tiempo de generación.
- Agrega un CLI: python -m rag.responder "pregunta".
- Pruébalo con 2 preguntas normales y 2 trampa, muéstrame las salidas.
- Registra en docs/bitacora.md.

Plantilla:
[pega aquí la plantilla de arriba]
```

**Plantilla del prompt de respuesta** · 02/12 08:44

```text
Confirmo las tres cosas:

1. Plantilla: créala en prompts/rag_es.txt con este contenido exacto
   (los marcadores son {contexto} y {pregunta}):

# INSTRUCCIONES
Responde la pregunta del usuario usando SOLO los fragmentos de contexto.
Sigue estas reglas sin excepción:

1. Basa cada afirmación en los fragmentos del contexto.
2. Después de cada afirmación, cita su fuente con la etiqueta del
   fragmento, por ejemplo [A].
3. Si el contexto no contiene la respuesta, responde exactamente:
   No está en los documentos.
4. Nunca mezcles el contexto con conocimiento propio.
5. Si dos fragmentos se contradicen, dilo y cita ambos.
6. Responde en español, de forma breve y directa.

# CONTEXTO
{contexto}

# PREGUNTA
{pregunta}

   {contexto} se arma con cada fragmento así:
   [A] documento > sección:
   "texto completo del fragmento"

2. Búsqueda: sí, v5 con rerank por defecto y flag --sin-rerank.
   Mide por separado el tiempo de búsqueda y el de generación; si el
   total pasa de 15 s, anótalo en la bitácora y seguimos.

3. Sí al parámetro buscar(..., texto_completo=False). Que el CLI y eval/
   no cambien.

Lo demás está aprobado: gemma4:26b configurable, temperatura 0.1,
urllib, sin dependencias nuevas, las 2 normales y las 2 trampa del csv.
Al final muéstrame las 4 salidas con sus tiempos y registra en la bitácora.
```

**Experimento de prompt con trampas como control** · 02/12 08:49

```text
Bien. Dos pasos:

1. Haz commit de lo actual: "feat: responder con citas y 'no está' (v1)".

2. Experimento (un solo cambio): agrega a prompts/rag_es.txt la regla 7:
   "7. Si el contexto responde solo una parte de la pregunta, responde
   esa parte con su cita y luego escribe: 'Los documentos no detallan
   el resto.'"
   Vuelve a correr las 4 preguntas y compara con v1, sobre todo la #2.
   Confirma que las trampas siguen dando exactamente
   "No está en los documentos.". Registra el resultado en la bitácora
   como prompt v2 (también si empeora).
```

**Respuestas para revisar a mano** · 02/12 09:02

```text
Bien, de acuerdo con K=50. Haz push.

Ahora corre responder con las 20 preguntas de eval/preguntas.csv y
guarda eval/respuestas_v1.csv con estas columnas:
id, pregunta, respuesta_esperada, respuesta_rag, fuentes, no_esta,
t_busqueda, t_generacion, t_total,
y tres columnas vacías para que yo las llene a mano:
correcta (si/no/parcial), cita_bien (si/no), invento (si/no).

Al final muéstrame un resumen: cuántas trampas dieron exactamente
"No está en los documentos.", el tiempo promedio y el máximo, y las
respuestas que a tu juicio debería revisar primero (sin marcarlas tú).
Registra en la bitácora y haz commit.
```

**Sacar del remoto algo privado** · 02/12 09:08

```text
Saca eval/respuestas_*.csv del commit y del remoto, y agrégalo a
.gitignore. El archivo queda solo en local. En el repo versionamos
solo los resúmenes con métricas, sin texto de los documentos.
Haz commit y push.
```

</details>

### Fase 5 · Evaluación de respuestas (jue 03/12)

**Decisiones y porqué**

- **Nota a mano ✅/⚠️/❌ contra lo que la pregunta pide,** con el criterio escrito antes de calificar. Omitir un dato no pedido
  es ✅; contradecir el documento es ⚠️ o ❌.
- **3 corridas intercaladas y barajadas:** con temperatura 0 y seed fija, una pregunta dio 4 variantes en 6 corridas.
  Repetirla seguida reutiliza la caché y esconde la variación.
- **Ampliar el set cuando se satura:** tras un 20/20 se pasó a 30 y luego a 39 preguntas. Las 9 escritas sin
  mirar los documentos dieron 6/9 y mostraron los fallos reales.
- **Una línea de contexto del documento en cada fragmento:** hit@3 de 72 % a 78 %. Adoptada.

**Errores → solución**

- Una frase de contexto repetida en muchos documentos actuó como palabra clave falsa → dejar solo lo que distingue a cada uno.
- Una pregunta fallaba porque el documento era ambiguo → se corrigió la fuente; ni el chunking ni el prompt la arreglaban.
- La regla de "corregir la premisa" sirvió de permiso para rendirse con adorno → no adoptada. Otras dos variantes que
  tocaban la regla 1 empeoraron respuestas no relacionadas → no adoptadas.

<details><summary><b>Prompts exactos</b></summary>

**Corrida para calificar** · 03/12 07:39

```text
Crea eval/run_eval.py que lea las 15 preguntas de [tu archivo de preguntas], las pase por el pipeline actual del RAG y guarde en eval/resultados_v1.csv por cada pregunta: id, pregunta, respuesta esperada, respuesta del RAG, top-k chunks recuperados (texto corto + fuente) y una columna vacía veredicto para que yo la llene a mano. No cambies nada del pipeline, solo evalúa.
```

**Método de estabilidad** · 03/12 09:57

```text
Luego corre cada una de las 20 preguntas 3 veces con esta configuración. En resultados_v3.xlsx deja la primera corrida para mis veredictos y agrega una columna estabilidad (estable / varía en redacción / varía de fondo). Para las que varían de fondo, agrega una hoja con las 3 respuestas lado a lado. A partir de ahora, ese es el método para comparar versiones.
```

**Ampliar un set saturado** · 03/12 11:28

```text
Necesito ampliar el set de evaluación porque las 20 preguntas actuales ya están saturadas (20/20). Lee directamente los documentos fuente de data/ (no uses el pipeline del RAG) y propónme 15 preguntas candidatas nuevas, distintas de las de eval/preguntas.csv. No las agregues todavía.

Distribución:

3 multi-documento: la respuesta completa necesita datos de dos documentos distintos.
3 con matiz: un dato limita o condiciona a otro ‹ejemplo›.
3 coloquiales: escritas como las haría un usuario real, sin los términos del manual ‹ejemplo›.
3 de flujos confundibles: dos pantallas o procesos con reglas parecidas, donde es fácil mezclar ‹ejemplo›.
3 trampa: suenan plausibles para ‹el producto› pero la respuesta no está en los documentos; respuesta esperada: "No está en los documentos". Verifica buscando en todos los documentos que de verdad no esté.

Para cada una, dame en una tabla: id propuesto (21–35) | tipo | pregunta | respuesta esperada (corta y precisa) | fuente (documento > sección) | cita textual breve de la fuente que la respalda.

Reglas: respuestas esperadas verificables solo con el texto de los documentos, sin deducciones tuyas. Evita preguntas cuya respuesta sea solo un número sacado de una tabla. No repitas temas que ya cubren las 20 actuales. Al final indica cuáles 10 recomiendas y por qué.
```

**Preguntas de usuario real** · 03/12 13:01

```text
Tengo 9 preguntas de usuario real, escritas por mí sin mirar los documentos. Agrégalas como ids 31–39 (tipo usuario_real), pero primero búscales la respuesta en los documentos fuente leyendo los .docx directamente, sin usar el pipeline:

‹9 preguntas›

Para cada una, dame: respuesta esperada (completa pero breve, cubriendo cada parte de la pregunta), fuentes (documento > sección), citas textuales breves, y una marca: completa (todo está en los docs), parcial (qué parte no está) o no está (premisa falsa o no documentada, ‹ejemplo›). Para la 39, que es abierta, propón un criterio de calificación en lugar de una respuesta única. No agregues nada a preguntas.csv hasta que yo apruebe.
```

**Probar una regla de prompt con criterio previo** · 03/12 17:02

```text
Hagamos el paso 2 ahora, tal como está en el plan de la bitácora:

Crea prompts/rag_es_v5.txt = v1 + regla 7 con el final ajustado. El prompt por defecto no cambia.
En rag/responder.py, no_esta pasa a ser verdadero si la respuesta empieza con "No está en los documentos.".
Corre con --corridas 3 y el prompt v5: #34, #39, las trampas #19, #20, #30 y los controles #13, #27, #29. Compara cada una con su respuesta de la v5.
Repórtame en una tabla: pregunta | respuesta v5 | respuesta con regla 7 | ¿mejora, igual o empeora? | estabilidad. Aplica el criterio de adopción de la bitácora, pero no cambies el prompt por defecto: la decisión la tomo yo.

Commit: experiment: add prompt rule 7 (premise correction) and prefix-based no_esta detection.
```

</details>

### Fase 6 · Cierre de versión y demo (04 – 05/12)

**Decisiones y porqué**

- **Comprobar que el último cambio no altera lo que está por defecto** antes de etiquetar: 7/7 respuestas idénticas.
- **Instalar en un clon limpio siguiendo el README:** el repo de trabajo ya tiene índice y modelos, y esconde pasos. El clon
  reprodujo 39/39 respuestas.
- **`CHANGELOG` con puntaje y limitaciones conocidas.**
- **Chat en Streamlit sobre el mismo pipeline,** sin duplicar lógica y con vistas previas de 150 caracteres.

**Errores → solución**

- Al README le faltaba un paso de indexación y tenía un conteo viejo → lo mostró el clon limpio.
- La primera pregunta de la demo tardó 313 s en frío → calentar los modelos antes de grabar (en caliente, 5–14 s).
- Streamlit reejecuta el script con cada clic y dejaba preguntas sin respuesta → guardar el par al final y desactivar
  controles mientras genera.
- La bitácora tenía extractos de documentos → se redactaron, pero siguen en el historial: **si el repo se hace público, va en
  un repo nuevo con historial limpio.**

<details><summary><b>Prompts exactos</b></summary>

**Verificar lo que está por defecto** · 04/12 08:00

```text
Antes de cerrar la v1, verifica que el cambio en rag/responder.py (detección de no_esta por prefijo y nuevo cálculo de fuentes) no altera la configuración por defecto. Corre con el prompt por defecto y --corridas 1 las preguntas #13, #19, #20, #27, #29, #30 y #34, y compara cada respuesta y su no_esta con resultados_v5. Repórtame en una tabla: pregunta | igual / distinto | detalle. Si algo cambió, no lo arregles: propónme la corrección y espera mi decisión.
```

**Preparar la versión** · 04/12 08:06

```text
Ahora sigue con el cierre de la v1:

En el README agrega una sección "Cómo correrlo" con los requisitos (Python, Ollama y el modelo exacto), la instalación y un solo comando para preguntar y otro para correr la evaluación. Pruébalos tú desde cero.
Crea demo.py que haga 3 preguntas: una normal (#1), una trampa (#19) y una de usuario real (#33). Debe mostrar la respuesta, las fuentes y el tiempo de respuesta. No debe imprimir texto largo de los documentos ‹del cliente›.
Crea CHANGELOG.md con la v1.0: qué hace, el puntaje (34/39 estricto, 6/9 usuario real) y las limitaciones conocidas (los 3 patrones de la v5).

Commit: release: prepare v1.0 (run instructions, demo, changelog). Después crea el tag anotado v1.0 con el mensaje "v1.0: RAG with evaluation (34/39 strict, 6/9 real-user)".
```

**Chat sobre el pipeline existente** · 04/12 11:18

```text
Streamlit ya está instalado en el .venv. Crea app.py, una interfaz de chat con Streamlit para el RAG completo (búsqueda + respuesta del LLM local con Ollama, sin API externa):

Reutiliza las funciones de rag/responder.py (y rag/buscar.py si hace falta). No dupliques lógica. Usa la misma configuración por defecto que demo.py.
Chat con historial (st.chat_message). Cada respuesta muestra el tiempo de respuesta y sus fuentes (documento y sección) dentro de un st.expander.
Si la respuesta es no_esta, muestra "No está en los documentos" sin fuentes.
Carga el modelo de embeddings y el índice una sola vez con st.cache_resource.
No muestres texto largo de los documentos ‹del cliente›: como máximo los primeros 150 caracteres de cada fragmento.
En la barra lateral, 3 botones con las preguntas de ejemplo de demo.py (#1, #19 y #33).
Agrega streamlit a requirements.txt y, en la sección "Cómo correrlo" del README, el comando streamlit run app.py. Cuando termines, dime qué funciones reutilizaste y no la ejecutes: yo la pruebo.
```

**Preguntas huérfanas** · 04/12 11:49

```text
En app.py, si el usuario toca un control (interruptor o botón) mientras se genera una respuesta, Streamlit reinicia la ejecución y la pregunta queda en el historial sin respuesta. Arréglalo así:

Guarda la pregunta y la respuesta en el historial juntas, solo cuando la respuesta termine. Mientras tanto, muestra la pregunta en pantalla pero no la guardes.
Mientras se genera, desactiva los botones de ejemplo y el interruptor (disabled=True) con un estado generando en st.session_state.
No cambies nada más. Dime cómo lo probaste.
```

**Limpiar la bitácora** · 04/12 16:29

```text
Reemplaza esos pasajes de la bitácora por descripciones genéricas que conserven la decisión, el problema y el resultado. Cambia el apellido del nombre de la organización por "[organización]". No reescribas el historial de git. Agrega al final de la bitácora una nota: "Si el repo se hace público, publicar en un repo nuevo con historial limpio desde la versión actual."
El commit 6f964d1 se queda como está.
Commit: docs: redact document excerpts from log. Luego dime el comando de push.
```

**Escribir el playbook** · 05/12 08:15

```text
Revisa todo el historial de este proyecto (docs/bitacora.md, commits, código y evaluación) y escribe docs/playbook.md como base reutilizable para futuros proyectos RAG. Divídelo por fases, desde el 28/11 hasta la v1 del 4/12. Para cada fase pon: objetivo, el prompt exacto que usé (o reconstruido lo más fiel posible), qué decisión se tomó y por qué, los errores que salieron y cómo se resolvieron, y las alertas que aparecieron (datos personales, chunking, verificación de las 15 preguntas, LLM local con Ollama). Al final agrega un checklist de "cómo arrancar el próximo RAG". Que sea preciso y sin relleno.
```

</details>

---

## 4. Parte II · RAG de normativa (07/12 – 14/12)

### Fase 7 · Corpus, ingesta e índice (lun 07/12)

**Decisiones y porqué**

- **Un solo tema con jerarquía** (ley > regulador > universidad), una norma que modifica a otra y un documento sustituido
  como trampa: el corpus mismo permite probar ámbito y vigencia.
- **Inventario antes que código:** cada fuente con enlace oficial, versión y vigencia en [`sources.md`](sources.md).
- **pdfplumber (MIT) y no PyMuPDF (AGPL),** porque el repo se pensó para ser público. Los PDF son de terceros: fuera de git.
- **Una ficha por documento** (`ingest/sources.py`): cada PDF trae su propio ruido (impresión de navegador, dos columnas,
  exposición de motivos).
- **Un artículo = un fragmento,** porque es lo que se cita. Sobre 600 tokens se divide por numerales. Los tokens se cuentan
  con el tokenizador del modelo de embeddings.
- **Lo derogado se indexa** con `in_force=false` y la norma que lo derogó. Si se borra, el sistema no puede decir "está
  derogado".
- **Las fechas se resuelven al indexar,** en una nota factual en el idioma de la respuesta. El LLM no calcula fechas.

**Errores → solución**

| Síntoma | Causa | Arreglo |
|---|---|---|
| La "v05" descargada era la v13 | El enlace oficial sirve la versión nueva | Comparar el contenido, no el nombre; `available=False` |
| Título de capítulo dentro de un artículo | Una línea centrada se partía entre columnas | Ancho completo si el hueco central es < 8 pt (el canal entre columnas mide ≥ 11,3 pt) |
| "10 de julio de 20143" | Llamada a nota pegada a la palabra | Dígito ≤ 0,75 del tamaño de su línea → `[nota N]` |
| "autode- terminativa" | Corte de palabra en el PDF | Unir solo si la primera parte nunca aparece como palabra suelta |
| Nota partida entre fragmentos | "8.1, 8.2 y 8.3 del…" leído como numeral | Un numeral abre párrafo solo si le sigue mayúscula |

Cada arreglo siguió el mismo orden: buscar el patrón en todo el corpus, agregar un chequeo permanente si aplica
(`scripts/report_chunks.py`), reindexar y confirmar que las fuentes del set siguen encontrándose.

<details><summary><b>Prompts exactos</b></summary>

**Encargo inicial: reglas de ingesta y plan antes del código** · 07/12 08:20

```text
Contexto: este es mi segundo RAG. El primero (privado) está documentado en docs/playbook.md
y docs/prompts.md. Este es PÚBLICO: normativa universitaria peruana sobre grados y títulos.
Todo 100% local con Ollama, sin API externas.

Idioma del repo: código, README, nombres de archivos, docs y commits en INGLÉS.
Las preguntas de evaluación y las respuestas del RAG en ESPAÑOL (los documentos están en español).
Usa docs/sources.md y docs/log.md (bitácora).

Los PDFs de data/ NO se versionan: agrega data/*.pdf al .gitignore.

Paso 1: crea docs/sources.md con esta tabla (en inglés) y el enlace oficial de cada documento:
‹tabla de las 5 fuentes con enlace, versión y vigencia: ver docs/sources.md›

Paso 2: lee docs/playbook.md y docs/sources.md. Hoy SOLO fases 0–2:
entorno, ingesta + limpieza + chunking, e índice. Nada de generación de respuestas todavía.

Reglas de ingesta (obligatorias):
1. sunedu_renati_texto-integrado_2023.pdf: indexar solo páginas 1–27. Excluir 28–48
   (exposición de motivos, repite artículos).
2. sunedu_rcd-0003-2026.pdf: es impresión del navegador. Eliminar en cada página la
   línea de fecha/hora + título, la URL de busquedas.elperuano.pe con "n/12", la barra de
   búsqueda de la página 1 y el pie "Buscador El Peruano" de la última.
3. Chunking por artículo (o numeral si el artículo es muy largo). Las notas
   "(*) Artículo modificado por..." quedan dentro del chunk de su artículo, nunca sueltas.
   Los encabezados de página repetidos ("MARZO 2023", "REGLAMENTO DEL REGISTRO...",
   números de página) se eliminan.
4. Metadatos por chunk: file, document, issuer, article, version_date, in_force
   (true/false según docs/sources.md), page. utp_ggtt_v05_2022.pdf => in_force=false.
5. Reutiliza el modelo de embeddings y el vector store del playbook salvo que haya motivo
   para cambiar; si cambias algo, explícame por qué.

Antes de escribir código: dame el plan (estructura de carpetas, librerías, cómo detectas
artículos en cada documento) y espera mi OK.

Al terminar: reporte con nº de chunks por documento, 2 chunks de ejemplo por documento
(primeros 300 caracteres + metadatos), chunks anómalos (muy cortos, muy largos, sin
artículo detectado) y basura de limpieza que haya sobrevivido.
Luego actualiza docs/log.md y propón el mensaje de commit. No hagas push.

 estos de descargas son los documentos base para ello. [Image #3] colocalos en data/ y en vase al playbook, considera esto:

Paso 2: lee el playbook de mi RAG anterior en ‹ruta del proyecto anterior›/docs/playbook.md
(y docs\prompts.md de esa misma carpeta) como referencia de método. NO copies ese archivo ni
menciones ‹el proyecto anterior› en este repo. Luego lee docs/sources.md. Hoy SOLO fases 0–2:
entorno, ingesta + limpieza + chunking, e índice. Nada de generación de respuestas todavía.
```

**Aprobar el plan con correcciones** · 07/12 08:28

```text
OK al plan con estos ajustes:
1. pdfplumber.
2. Seguimos sin v05: ingiere los 4 documentos. Marca v05 en sources.md como "pending: real
   v05 not found (official URL now serves v13)". Lo agregamos después.
3. Sí al metadato note.
4. RENATI: arts. 4, 7, 17, 18 y 23 (y el Capítulo VI) están DEROGADOS, no es fallo de la
   regex. Crea un chunk corto por cada artículo derogado con in_force=false y note indicando
   qué RCD lo derogó, para que el RAG pueda responder "está derogado".
5. RCD 0003-2026: el Artículo 3 (plazo de adecuación) va como chunk propio. Los chunks de
   RNGT art. 9 y art. 11 llevan note: "in force within max 60 business days from 2026-01-17
   (RCD 0003-2026 art. 3)".
6. Cuenta tokens con el tokenizer de BAAI/bge-m3 en vez de tiktoken (quita tiktoken).
7. Sí a ignorar data/processed/ y data/index/.
Adelante con fases 0–2.
```

**Revisión antes del primer commit** · 07/12 08:50

```text
Buen trabajo. Acepto los 3 extras (derogados en disposiciones, nota del capítulo, sin firmas).
Antes del commit:
1. En los ejemplos, el 2º chunk de cada documento no muestra version_date. Cuenta cuántos
   chunks tienen version_date vacío y corrígelo si hay alguno.
2. Corrige "autode-terminativa": une palabras cortadas solo cuando es guion + salto de línea
   + minúscula. No toques guiones como 42-A o 17-A. Agrega un test.
3. README (inglés): cómo instalar torch con CUDA y que funciona en CPU; config.py usa cuda
   si está disponible y si no cpu.
4. Verifica que no haya rastro del proyecto anterior: git grep -i -E "‹nombres del proyecto anterior›"
   debe salir vacío.
Luego reindexa, vuelve a correr los tests y haz el commit con el mensaje propuesto.
```

**Arreglar un defecto en todos sus casos** · 07/12 11:22

```text
Sí, arréglalo ahora, antes de la línea base:
1. Corrige el caso de RENATI art. 20 (resto del título del capítulo en el cuerpo y ruta de
   sección duplicada "...(*) EN EL RECOLECTOR").
2. Busca el mismo patrón en todo el corpus: fragmentos en MAYÚSCULAS de títulos de
   CAPÍTULO/TÍTULO dentro del cuerpo de un artículo, y rutas de sección con texto repetido.
   Agrégalo como chequeo permanente en scripts/report_chunks.py.
3. Regenera chunks, reindexa, corre los tests y dame: cuántos chunks cambiaron y cuáles.
4. Confirma que las 18 fuentes esperadas del CSV siguen encontrándose.
Commit aparte (fix(ingest): ...), sin push. No toques eval/questions.csv.
```

**Cerrar pendientes de ingesta antes de medir** · 07/12 12:24

```text
Antes del plan de la línea base:
1. Arregla los 3 pendientes de ingesta en un solo commit fix(ingest):
   - salto de línea antes de "Observado" (RENATI art. 20),
   - nota (**) partida del art. 8 de RENATI,
   - note de RNGT arts. 9 y 11 en ESPAÑOL (la ve el usuario en la respuesta):
     "La modificación entró en vigencia a más tardar a los 60 días hábiles contados desde
     el 17/01/2026 (RCD 0003-2026, art. 3), aprox. mediados de abril de 2026; ya está vigente."
   Regenera, reindexa, tests, y confirma que las fuentes del CSV siguen encontrándose.
2. Luego preséntame el plan de la línea base (comparador según eval/README.md, campo raw en
   Answer, corrida con y sin reranker). Espera mi OK antes de tocar nada de eso.
```

</details>

### Fase 8 · Respuesta con citas por código (lun 07/12)

**Decisiones y porqué**

- **Cada fragmento llega con CITA, ÁMBITO, VIGENCIA y NOTA** armados desde los metadatos. El LLM copia la cita; no la
  construye.
- **Después de generar, el código** repone la cita exacta si el modelo la alteró, agrega las notas de los fragmentos citados
  y pone el aviso final. Pedírselo al LLM no bastó.
- **Dos frases fijas de cobertura:** "Los documentos no cubren esta pregunta." si no hay nada relevante, y "Los documentos
  no cubren: …" para la parte que falta. Así el código clasifica la respuesta sin interpretarla.
- **`num_ctx` 8192 y fallo explícito** si el prompt lo alcanza, en vez de truncar en silencio.

**Errores → solución**

- 50–70 s por respuesta → al medir por etapas, el LLM tardaba 2–4 s; embeddings y reranker en fp32 desbordaban la GPU. Con
  fp16 y `empty_cache`: de 5,1 a 2,1 GiB y 2,4–4,4 s, con el mismo top-5.
- La normalización podía recortar "art. 17 y 18" a "art. 17" → tras el núcleo de la cita solo se acepta un sufijo, con test.
- Las citas agrupadas "(A; B)" no contaban como citadas → se compara el núcleo de la cita.

El prompt de respuesta vigente está en [`prompts/answer_es.txt`](../prompts/answer_es.txt).

<details><summary><b>Prompts exactos</b></summary>

**Generación y prueba de humo** · 07/12 08:59

```text
Fase 3: generación de respuestas. Reutiliza el responder y las reglas del prompt v5 del
playbook anterior (misma ruta de referencia, sin copiar nada de ese proyecto), adaptados a
normativa. Modelo: el mismo LLM local de Ollama del playbook.

Reglas de respuesta (en español):
1. Responde solo con lo que está en los chunks recuperados. Si no está, di que los documentos
   no lo cubren. No inventes plazos, montos ni requisitos.
2. Cita cada afirmación así: (Ley 30220, art. 45 — versión 02/07/2026) /
   (RNGT art. 11, modificado por RCD 0003-2026) / (Reglamento GyT UTP v13, art. 26).
3. Jerarquía: distingue lo que exige la ley o SUNEDU (aplica a todas las universidades) de lo
   que exige la UTP (solo aplica a la UTP). Nunca presentes una regla de la UTP como general.
4. Si un chunk recuperado tiene in_force=false, dilo explícitamente ("está derogado por…") y
   no lo uses como norma vigente.
5. Si el chunk tiene note (p. ej. vigencia diferida), inclúyela en la respuesta.
6. Al final, una línea fija: "Información referencial basada en normas públicas; verifica el
   texto oficial vigente."

Hoy solo CLI: ask.py "pregunta" → respuesta + fuentes recuperadas (id, artículo, score) +
tiempos. Sin Streamlit todavía.

Prueba de humo (no es el set de evaluación) con estas 6 preguntas y muéstrame respuesta,
fuentes y tiempos de cada una:
1. ¿Qué requisitos pide la Ley 30220 para obtener el grado de bachiller?
2. ¿En cuánto tiempo debe la universidad pedir a SUNEDU la inscripción de un grado después
   de expedir el diploma?
3. ¿Qué dice el artículo 17 del Reglamento RENATI?
4. ¿Qué necesito para optar al grado de doctor en la UTP?
5. ¿Qué pasa si una universidad detecta plagio en una tesis que ya está registrada?
6. ¿Cuánto cuesta el trámite de bachiller en la UTP?

Antes de codear, dame el plan corto y espera mi OK. Al final: actualiza docs/log.md y
propón commit. No hagas push.
```

**Cobertura total, parcial o nula** · 07/12 09:07

```text
Tienes razón, me confundí: base v1 + mis reglas, y de la v5 solo la corrección de premisa
acotada, sin la cláusula de "información relacionada". OK al reranker (con --no-rerank) y a
los formatos de cita, incluidos los de RENATI y disposiciones.

Dos ajustes:
1. La frase fija "Los documentos no cubren esta pregunta." solo cuando NO haya nada relevante
   en el contexto. Si la pregunta tiene una parte cubierta y otra no, responde la parte
   cubierta con su cita y luego di explícitamente qué parte no cubren los documentos.
   Agrega un test que distinga ambos casos.
2. Cambia el note de RNGT art. 9 y art. 11 a algo factual:
   "Amendment took effect within max 60 business days counted from 2026-01-17
   (RCD 0003-2026 art. 3), i.e. by approx. mid-April 2026; already in force."
   El LLM no debe calcular fechas. Reindexa después del cambio.

Adelante con la fase 3 y la prueba de humo de las 6 preguntas.
```

**Pasar a código lo que el LLM omitía** · 07/12 09:25

```text
Decisiones:
1. Sí: el código agrega la NOTA de cada chunk citado que tenga note, después de la
   respuesta y antes del aviso final. Formato: "Nota (RNGT art. 11): ...". Test incluido.
2. Reranker: no se toca hasta tener el set de evaluación. Anota en docs/log.md el caso #5
   (RENATI art. 20 cae a #6 con rerank; la UTP gana por la palabra "plagio") como
   pregunta difícil para el set.
3. Sí: normaliza citas en código; si una cita coincide con una CITA del contexto salvo un
   sufijo/variación, reemplázala por la CITA exacta. Test incluido.
4. Anota en docs/log.md como criterio de evaluación: "cada afirmación lleva cita"
   (en #1 dos requisitos quedaron sin cita).

Sí a separar en dos commits como propones (ingest/sources.py por partes). Los cambios 1 y 3
van en un tercer commit aparte. Corre los tests al final. No hagas push.
```

**Prueba de humo en una tabla** · 07/12 09:39

```text
Corre la prueba de humo de las 6 preguntas una vez más y dame solo una tabla:
pregunta | ✅/⚠️ | citas detectadas | notas agregadas | tiempo. Si todo sale igual o mejor, listo.
```

</details>

### Fase 9 · Set de 18 preguntas, comparador y línea base (lun 07/12)

**Decisiones y porqué**

- **Set por tipos:** ley, regulador, universidad, derogada, vigencia, varios documentos, fuera de alcance y parcial. Cada
  fila trae respuesta y fuentes esperadas, `must_say` y `must_not_say`.
- **Verificación con una letra:** se lee la fuente (`scripts.show_source --eval N`) y se responde "N A" (aprobada), "N B"
  (revisar) o "N C" (error). El CSV lo escribe Claude con el módulo `csv`, nunca Excel.
- **Los controles automáticos miden; una persona califica** en un xlsx con la columna `verdict` vacía.
- **Cada texto se revisa dos veces,** completo y solo lo que escribió el LLM, para saber qué aportó el código.
- **Si una pregunta falla, se repite en la misma configuración.** La diferencia entre configuraciones es la medición, no
  ruido.

**Errores → solución**

- 8 de 18 filas necesitaron corrección; en una, la respuesta esperada estaba mal → nada cuenta hasta verificarlo.
- "dos (2) semestres" no coincidía con `dos semestres`, y quitar la cifra rompía `48 créditos` → se compara en las dos
  formas.
- El aviso final contiene "vigente" y hacía pasar ese término siempre → se excluye de la comparación.
- Un Excel calificado llegó sin guardar → antes del commit se cuentan los veredictos y se comparan con los totales dichos.
- El control marcó fallos en respuestas correctas (#3, #6, #15) → alternativas con ` / ` y prioridad a la nota manual.

**Resultado:** con reranker 16 ✅ / 0 ⚠️ / 2 ❌; sin reranker 15 / 1 / 2.

<details><summary><b>Prompts exactos</b></summary>

**Crear el archivo del set** · 07/12 09:40

```text
Crea eval/questions.csv (separador ;) con columnas:
id;question;type;expected_answer;expected_sources;must_say;must_not_say;verified
type ∈ {ley, sunedu, utp, derogated, validity, cross_doc, out_of_scope, partial}.
Agrega como fila 1 el caso de plagio (#5 de la prueba de humo, type=cross_doc,
expected_sources=RENATI art. 20; RENATI art. 21; RNGT art. 17-A, verified=pending).
No llenes más filas: las escribo yo. Commit aparte, sin push.
```

**Origen de los códigos A/B/C** · 07/12 11:30

```text
donde lo paso , es excel .xlsx=? o como puedo ir cambiando? tu lo puedes hacer en todo caso si te digo "A" significa aprobado. "B" para evaluacion , "C" error
```

**Corrida, Excel y regla del ruido** · 07/12 12:29

```text
OK al plan, con 3 ajustes:
1. eval/run.py además exporta eval/results/<YYYY-MM-DD>_<label>.xlsx (hoja results + hoja
   summary) con todas las métricas, la respuesta completa, las citas, los fragmentos
   recuperados (id + score) y dos columnas vacías para mí: verdict (✅/⚠️/❌) y comment.
   No calcules ningún verdict. eval/results/ SÍ se versiona; eval/runs/*.jsonl no.
2. Ruido: si una pregunta falla, repite esa pregunta en la MISMA configuración para ver si
   es variación del LLM. Las diferencias entre rerank on/off no son ruido, son la medición.
3. Labels: baseline-rerank y baseline-norerank.
Adelante con los pasos 1 a 4. El paso 5 (docs) después de que yo califique.
```

**Aflojar una regla sin volver a correr el LLM** · 07/12 12:44

```text
1. Comparador: must_say y must_not_say aceptan alternativas con " / " dentro de un término
   (ej. "2 años / dos años"). Cambia la fila 6 a usar eso. Test incluido.
   Re-evalúa las dos corridas desde eval/runs/*.jsonl SIN volver a llamar al LLM y regenera
   los dos Excel (conservando columnas vacías de verdict/comment).
2. Anota en docs/log.md como pendiente de ingesta: marcadores de nota ("[nota N]") que el
   LLM copia en la respuesta o en las citas (#1 rerank, #15 sin rerank).
Commit, sin push. No cambies nada más.
```

**Registrar la base y ordenar las mejoras** · 07/12 13:23

```text
Califiqué los dos Excel de eval/results/. Haz commit de ambos (chore(eval): add graded
baseline). Luego agrega a docs/log.md la línea base calificada a mano (totales ✅/⚠️/❌ de
cada config) y estas 5 mejoras pendientes, en orden:
1. búsqueda: diversidad por documento en top-5 (caso #1, reranker trae solo UTP),
2. prompt: si piden algo concreto (lista, nombres) y no está, "no cubre" (#17),
3. prompt: el LLM no escribe las notas, las agrega el código (nota repetida en #13 y #16),
4. ingesta: quitar marcadores [nota N] (#1),
5. eval: alternativas " / " en expected_sources (#3: art. 43 / art. 45) y must_say de #15
   ("todas / general").
Commit aparte, sin push.
```

</details>

### Fase 10 · Primeros experimentos (07/12 – 08/12)

Notas en el orden ✅/⚠️/❌. Los descartados no se calificaron a mano: bastaron los controles automáticos o la recuperación.

| Experimento | Resultado (18 preguntas) | Decisión y porqué |
|---|---|---|
| Tope de 4 fragmentos por documento | 16/1/1 (base 16/0/2) | **Adoptado.** N se eligió simulando sobre los 50 candidatos |
| Reescribir la consulta (3 variantes + RRF) | Controles 12/18 vs 16/18; 9,15 s vs 3,97 s | Descartado: las variantes pierden las referencias explícitas ("art. 4") |
| Enriquecer fragmentos (contexto + 3 preguntas) | 21/24 fuentes, igual que la base; 19/24 si el reranker lee el texto enriquecido | Descartado: el reranker decide el top-5 |
| Top-8 en lugar de top-5 | 16/2/0; +43 % de tokens | **Adoptado:** elimina el único ❌ |
| Dos reglas más en el prompt | Controles 15/18 vs 15/18 | Descartado: una regla rompió la fila que debía arreglar |

**Errores → solución**

- Dos procesos a la vez contra Ollama dieron 17 fragmentos distintos con temperatura 0 → las corridas van en un solo proceso,
  en secuencia, y con caché reanudable.
- El reranker corta en 512 tokens: un prefijo largo saca "Artículo N" de la ventana → medir todo prefijo contra ese límite.
- Con otro top-k no se puede copiar ninguna nota anterior → planear la calificación de todas las filas.

**Lecciones:** diseñar primero con una sola pregunta y fuera del repo; medir solo la recuperación antes de gastar LLM; con 18
preguntas, un cambio pequeño de prompt es ruido.

<details><summary><b>Prompts exactos</b></summary>

**Experimento autónomo con límites** · 07/12 13:35

```text
Ejecuta la mejora 1 sin esperar mi OK, con estos límites:
- Experimento aparte: flag --diversity (máx. N chunks por documento en el top-5; elige N
  y justifícalo con los datos de #1 y #15). El default NO cambia.
- Tests para la lógica de diversidad.
- Corre las 18 preguntas con --label exp-diversity (con reranker + diversidad), mismas
  repeticiones que la línea base.
- Genera el Excel con verdict/comment vacíos y precalifica en una columna aparte
  "suggested" SOLO las filas idénticas a la línea base rerank (copia mi veredicto).
  Las filas que cambien déjalas para mí.
- Reporte en docs/log.md: tabla línea base vs experimento por pregunta, qué filas cambiaron.
- Commits sin push. Si algo falla o necesitas decidir algo importante, detente y déjalo
  escrito en el log en vez de improvisar.
```

**Escribir el playbook por fases** · 07/12 13:37

```text
Cuando termines la mejora 1, documenta lo aprendido hoy (después del experimento, no antes).

Crea docs/playbook.md para ESTE repo (en inglés, público, sin mencionar proyectos anteriores).
Preciso, sin relleno. Estructura por fases:

0. Corpus selection: un solo tema, jerarquía normativa (ley > SUNEDU > universidad),
   documentos que prueben vigencia (modificatoria + documento trampa), solo fuentes públicas;
   verificar que cada descarga sea la versión que dice ser (v05 resultó ser v13); evitar
   escaneos en el pipeline base; licencias (pdfplumber MIT vs PyMuPDF AGPL; PDFs fuera de git).
1. Ingestion & cleaning: impresión de navegador, exposición de motivos excluida, lectura a
   2 columnas y el umbral de 8 pt, unión de palabras cortadas (compuesto vs corte), comillas y
   numerales que no abren párrafo, chequeos permanentes en report_chunks.py.
2. Chunking & metadata: un artículo = un chunk, notas (*) pegadas, artículos derogados como
   chunks in_force=false, note factual para vigencia diferida (el LLM nunca calcula fechas).
3. Answering: citas, notas y aviso armados por el código; normalización de citas; regla de
   cobertura parcial vs "no cubre"; jerarquía ley/UTP; fp16 + liberar memoria GPU.
4. Evaluation: set por tipos verificado a mano contra la norma; must_say con alternativas;
   Ollama no es determinista → evaluar contenido; métricas automáticas vs calificación
   manual (dónde discreparon: #3, #15, #16); utf-8-sig/BOM para Excel.
5. Results log: línea base (rerank 16/0/2, norerank 15/1/2) y el resultado de la mejora 1.

Para cada fase incluye:
- Decisiones tomadas y por qué.
- Errores encontrados y cómo se resolvieron.
- Los prompts que te di hoy en esta sesión, resumidos y generalizados (reutilizables en otro
  RAG, sin datos de este corpus donde no hagan falta).
- Checklist "next RAG" al final: pasos en orden para replicar el proceso.

Verifica que git grep -i -E "‹nombres del proyecto anterior›" siga vacío. Commit aparte, sin push.
```

**Adoptar tras calificar** · 08/12 08:19

```text
Ya califiqué eval/results/2026-12-07_exp-diversity.xlsx (lo guardé en el repo).
Totales manuales: 16 ✅ · 1 ⚠️ · 1 ❌ (línea base rerank: 16/0/2).
- #1: ❌ → ⚠️ (recupera RENATI art. 20; faltan arts. 21, 22 y RNGT 17-A)
- #17: ❌ (sigue sin decir "no cubre")
- Discrepancias con métricas automáticas: #1, #3 (cita art. 45 correcta, el set exige 43), #15.

Decisión: adoptar max_per_doc=4 (--diversity 4) como configuración por defecto.

Haz esto:
1. Lee el Excel y verifica que los totales del summary coincidan con lo que te paso.
2. Cambia el default de diversidad a 4 en el código y en la config/README donde aparezca.
3. Ajusta el set de evaluación de la #3: expected_sources acepta Ley 30220 art. 43 O art. 45.
   No vuelvas a correr la evaluación completa; solo deja el cambio.
4. Entrada en docs/bitacora.md: resultado del experimento, totales manuales vs línea base,
   decisión y por qué, discrepancias métrica/manual.
5. Actualiza docs/playbook.md si cambia algo del proceso (ej.: "calificar solo filas cambiadas").
6. Verifica que git grep -i -E "‹nombres del proyecto anterior›" siga vacío.
7. Commits separados, mensajes en inglés, sin push. Muéstrame el diff antes de commitear.
```

**Diseñar antes de implementar** · 08/12 09:39

```text
Siguiente experimento: reescritura de consulta (multi-query) para el problema de vocabulario de la #1.

Paso 1, solo diseño, no implementes todavía:
1. Propón el prompt para que el LLM local genere 3 variantes de la pregunta usando
   vocabulario normativo (ej.: plagio → nulidad, anulación, cancelación de inscripción,
   retiro del repositorio), sin inventar artículos.
2. Corre ese prompt solo con la pregunta #1 y muéstrame las 3 variantes.
3. Con cada variante, busca (bge-m3 + reranker, tope 4 por doc) y dime en qué posición
   quedan RENATI art. 21, art. 22 y RNGT art. 17-A.
4. Propón cómo fusionar los resultados (RRF u otro) y cuánto tiempo agrega por pregunta.

Script de diagnóstico fuera del repo, como hiciste con BM25. No cambies nada del repo.
```

**Implementar un experimento ya diseñado** · 08/12 09:55

```text
Implementa el multi-query tal como lo propusiste:
- Flag --rewrite (apagado por defecto), prompt en un archivo aparte, RRF k=60 sobre
  original + 3 variantes, tope de 4 por documento sobre la lista fusionada.
- Guarda las variantes generadas en el Excel de resultados (columna nueva).
- Tests para la fusión RRF.
- Corre las 18 preguntas con --rewrite y --suggest-from 2026-12-07_exp-diversity.
- Reporte: filas que cambiaron, métricas vs la línea base, tiempo medio, y atención especial
  a #1, #15 y #17.
- Entrada en docs/log.md y actualiza playbook.md + playbook.es.md.
- Commits separados en inglés, sin push. Muéstrame el diff antes.
```

**Cerrar como descartado** · 08/12 10:10

```text
De acuerdo, no se adopta; --rewrite queda apagado.
Confirmé las regresiones en #11 y #13. El xlsx queda sin calificar a propósito: anótalo en
docs/log.md ("rechazado por métricas automáticas; regresiones confirmadas a mano en #11 y #13;
no se calificó el resto").
Haz los 4 commits en ese orden, luego git log --oneline -6 y status limpio. Sin push.
```

**Diagnóstico fuera del repo, sin fuga de datos** · 08/12 11:11

```text
Siguiente experimento: enriquecimiento de chunks (estilo Contextual Retrieval / Doc2Query)
para el problema de vocabulario. Paso 1, solo diagnóstico, fuera del repo, no cambies nada.

1. Prompt de enriquecimiento: para cada chunk, el LLM local (gemma4:26b, temp 0, seed 42) escribe:
   - 1–2 frases de contexto: de qué norma es y de qué trata el artículo.
   - 3 preguntas que haría un estudiante o egresado en lenguaje cotidiano, que ese chunk responde.
   Reglas: no inventar datos, no responder fuera del chunk. NO uses ninguna pregunta ni
   vocabulario de eval/questions.csv en el prompt (fuga de datos).
2. Muéstrame primero el prompt y el resultado en 3 chunks: RENATI art. 22, RNGT art. 17-A y
   un artículo de la UTP. Espera mi OK antes de correr los 331.
3. Con mi OK: enriquece los 331 chunks, guarda el resultado en un jsonl (cache reutilizable) y
   arma una colección Chroma temporal: embedding de (contexto + preguntas + texto original).
   El texto original queda intacto (las referencias como "art. 4" se conservan).
4. Solo recuperación, sin generar respuestas: para las 18 preguntas, compara contra exp-diversity
   (bge-m3 + reranker, tope 4 por doc, top-5): recall de recuperación por fila y posición de las
   fuentes esperadas. Atención especial a #1, #11–#14 (las que rompió el rewrite) y #17.
5. Prueba dos variantes del reranker: que lea el chunk enriquecido vs solo el original.
6. Reporta: tiempo total de enriquecimiento, tiempo extra por pregunta (debería ser ~0), tabla de
   filas que mejoran/empeoran, y tu recomendación.
```

**Un solo cambio** · 08/12 11:53

```text
Siguiente experimento, un solo cambio: top_k = 8 (tope 4 por doc se mantiene).
- Si top_k ya es un flag, úsalo; si no, agrégalo sin cambiar el default.
- Corre las 18 preguntas con --suggest-from 2026-12-07_exp-diversity.
- Reporta: recall, filas que cambian, prompt_tokens y tiempo medio vs la línea base,
  y atención a #1, #15 y #17 (más contexto puede facilitar que el modelo no diga "no cubren").
- Commits separados en inglés, sin push. Muéstrame el diff antes.
```

**Reglas de prompt redactadas en general** · 08/12 12:32

```text
Siguiente experimento sobre la nueva línea base (top_k = 8): reglas en el prompt de respuesta.
Paso 1, propuesta antes de implementar:
1. Muéstrame el prompt de respuesta actual y propón 2 reglas, redactadas de forma GENERAL
   (sin mencionar licencias, maestrías ni nada de las preguntas del set):
   - Si la pregunta pide algo concreto (una lista, nombres, cifras) y los fragmentos no lo
     contienen, responder "Los documentos no cubren esta pregunta", aunque haya texto relacionado.
   - No omitir cifras, plazos ni requisitos que estén en los fragmentos citados y que la
     pregunta pida.
2. Espera mi OK. Luego: flag para activar las reglas (default apagado), corre las 18 preguntas
   con --suggest-from 2026-12-08_exp-topk8, y reporta filas cambiadas, #3, #17 y regresiones.
```

**Registrar un resultado negativo** · 08/12 12:56

```text
No se adoptan las reglas 12 y 13; el flag queda apagado.
1. Entrada en docs/log.md: resultado de las tres corridas, aislamiento (#17 la rompe la regla 12;
   #13 la rompe la 13 sola), y la conclusión: con gemma y 18 preguntas los cambios de prompt
   pequeños son ruido. Agrega una nota a la entrada de exp-topk8: el "no cubren" de la #17
   es frágil; top-8 se mantiene por su ganancia de recuperación (22/24).
2. Playbook (en y es): las lecciones y las dos mejoras nuevas: #17 por código (detectar
   "¿qué/cuáles X?" sin X en la respuesta) y #3 a la mejora 4 (formato del texto del art. 45).
3. Commits separados en inglés, luego git push origin main.
```

</details>

### Fase 11 · Set v2, piso de ruido y base nueva (08/12 – 10/12)

**Decisiones y porqué**

- **De 18 a 45 preguntas,** con más peso donde fallaba (varios documentos, fuera de alcance): ninguna decisión debe depender
  de 1 o 2 filas.
- **Artículos sorteados con semilla fija,** antes de escribir: nadie elige los que el sistema encuentra fácil.
- **Voz de estudiante y chequeo anti-copia:** avisa si una pregunta repite 4 o más palabras seguidas de su fuente.
- **Las redactó un LLM con revisión humana,** porque el autor no es especialista en derecho universitario. El costo, un
  posible sesgo de vocabulario, quedó escrito.
- **Congelar con un commit antes de la primera corrida.** Después solo se corrige contra la norma.
- **Reportar por separado** lo que sirvió para ajustar (`v1`) y lo que el sistema no había visto (`v2-nuevas`).
- **Piso de ruido y después la regla:** 3 corridas idénticas (0 filas cambian) y una con el prompt reescrito sin cambiar su
  sentido (1 fila). De ahí: **adoptar solo con ganancia neta ≥ 3 filas, confirmada a mano.**

**Errores → solución**

- Una pregunta de vigencia se respondía igual con la ley antigua (#36) → por cada una, decir qué respondería mal la versión
  vieja; si nada, se reescribe.
- "Los documentos no cubren" recibió ✅ cuando el dato sí estaba → es un fallo: ❌ si niega todo, ⚠️ si niega una parte.
- Respuestas idénticas tenían notas distintas → misma respuesta, misma nota, también entre corridas.
- El ruido no siempre es 0: en 2 de 6 procesos, la búsqueda cambió 1 de 8 fragmentos en una fila → corregido en el log; causa
  sin investigar.

**Resultado:** `v1` 16/2/0, `v2-nuevas` 16/7/4, total **32/9/4**. Faltaban 12 fuentes en 10 filas: 3 por el tope por
documento, 4 entre los puestos 9 y 20, 1 en el 27 y 4 fuera de los 50 candidatos.

<details><summary><b>Prompts exactos</b></summary>

**Plan del set** · 08/12 12:58

```text
Propuesta, sin implementar: ampliar eval/questions.csv de 18 a ~45 preguntas.
1. Distribución por tipo (ley, sunedu, utp, cross_doc, derogated, validity, out_of_scope,
   partial): cuántas de cada una y por qué. Más cross_doc y out_of_scope, que es donde fallamos.
2. Método para que yo verifique cada respuesta esperada contra la norma (como hicimos con las 18).
3. Cómo evitar sesgo: las preguntas nuevas no se escriben mirando qué recupera el sistema.
4. Cuántas repeticiones por pregunta para separar señal de ruido, y cuánto tardaría una corrida.
5. Plan por días: miércoles a viernes, en mis bloques de Foco IA.
Solo el plan, en un archivo docs/plan-eval-v2.md. Commit en inglés, sin push.
```

**Corridas en secuencia** · 08/12 13:12

```text
Un ajuste en el viernes: las corridas del piso de ruido deben ir en secuencia, nunca en paralelo
(hoy vimos que Ollama con peticiones concurrentes rompe el determinismo). Corrida base primero;
mientras califico, las 3 restantes corren una tras otra. Déjalo explícito en el plan, amend, sin push.
```

**Sorteo de artículos** · 08/12 13:13

```text
Adelanta la parte 1 del miércoles del plan eval v2: temas, sorteo de artículos (semilla fija)
y subtipos de out_of_scope. Deja el resultado en docs/eval-v2-sorteo.md con, por cada una
de las 27 filas nuevas: tipo, norma y artículo(s) sorteados, y una línea de qué trata el
artículo (sin redactar preguntas ni respuestas). No corras el RAG. Commit en inglés, sin push.
```

**Plantilla vacía y anti-copia** · 10/12 07:41

```text
Crea eval/questions-v2-draft.csv con las 27 filas nuevas de docs/eval-v2-sorteo.md:
id, tipo, fuente(s) sorteada(s), pregunta (vacía). No escribas preguntas ni respuestas.
Agrega también el chequeo del plan: avisar si alguna pregunta copia 4 o más palabras
seguidas del artículo fuente. Commit en inglés, sin push.
```

**Redactar preguntas sin sesgo** · 10/12 07:47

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

**Exigir que cada pregunta pruebe lo que dice probar** · 10/12 07:52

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

**Respuestas esperadas solo desde la norma** · 10/12 07:55

```text
Luego, lote 1 (filas 19–31): redacta la respuesta esperada de cada fila con el mismo método
de las 18. Solo desde el texto de las normas, sin correr el RAG:
- expected_answer breve, expected_sources (alternativas con /) y must_say.
- En la 24, menciona el choque entre UTP art. 31 y Ley art. 100.
- Si una pregunta no se puede responder bien con sus fuentes, márcala; no la fuerces.
Muéstramelas fila por fila para revisarlas con show_source --eval N. Sin commit hasta mi OK.
```

**Congelar** · 10/12 08:05

```text
Luego congela el set: une las 45 filas en eval/questions.csv, borra o archiva el draft,
corre check_questions y los tests, y haz el commit "freeze eval set v2 (45 questions)"
ANTES de correr el sistema sobre las preguntas nuevas. Sin push; lo hago yo.
```

**Segmentos y piso de ruido** · 10/12 08:08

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

**Corrida con el prompt neutro** · 10/12 08:11

```text
Aprobado el prompt neutro tal cual. Va en archivo aparte con la opción apagada por defecto.
Lánzala como corrida 4 apenas terminen la 1, 2 y 3, en secuencia. Commit en inglés, sin push.
Al final: métricas por corrida y por segmento, filas que cambian entre 1-2-3 (ruido)
y filas que cambian en la 4 respecto de las tres (sensibilidad al prompt).
```

**Diagnóstico por tipo y por fuente faltante** · 10/12 08:43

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

**Cerrar la calificación** · 10/12 11:21

```text
Sí: 1 y 3 a ⚠️ (consistencia con exp-topk8). Commit del Excel calificado y entrada en
docs/log.md con la línea base v2: v1 16/2/0, v2-nuevas 16/7/4, total 32/9/4. Anota la
lección de calificación: "no cubren" cuando el dato sí está = fallo (negativa falsa), y
respuestas idénticas = misma nota. Commit en inglés, sin push.
```

</details>

### Fase 12 · Mejoras con la regla fijada de antemano (jue 10/12)

| Experimento | Resultado (45 preguntas) | Decisión |
|---|---|---|
| Tope de 6, o sin tope | 45/59 fuentes en los tres casos | Descartado sin usar el LLM |
| Top-8 intacto + hasta 2 fragmentos extra | 34/8/3, +2 netas | No llega a la regla: prometedor |
| Regla de nombres por código (16 preguntas propias) | Dev 8/8, test 8/8 en una corrida | Pasa a la corrida conjunta |
| Extra + regla de nombres | **35/8/2,** +3 netas, 0 pérdidas | **Adoptados** (la regla se apagó al día siguiente, fase 13) |

**Decisiones y porqué**

- **Agregar en vez de reemplazar:** cambiar unos fragmentos por otros traslada las pérdidas; sumarlos al final conserva lo
  que ya funcionaba.
- **Comprobar que el prompt más largo cabe antes de correr:** 6.087 de 8.192 tokens.
- **Set propio para una regla que activa una sola fila:** 16 preguntas, 8 para ajustar y 8 para una única corrida.

**Errores → solución**

- El recall medio subió de 0,774 a 0,823 sin recuperar más fuentes → contar también las fuentes.
- En el test, la regla no actuó en ninguna fila: probó que no estorba, no que ayuda → quedó escrito como límite.
- Las dos ideas salieron de mirar esas 45 filas y la ganancia era la mínima → hizo falta un set ciego.

<details><summary><b>Prompts exactos</b></summary>

**Recuperación primero, LLM solo si gana** · 10/12 11:21

```text
Experimento exp-cap: tope por documento. Paso 1, solo recuperación (sin LLM), fuera del repo:
- Compara tope 4 (actual), 6 y sin tope, todos con top-8 y reranker.
- Para las 45 filas: recall de fuentes por fila, qué filas ganan y cuáles pierden fuentes.
- Atención a #1 y #15 (por ellas se adoptó el tope) y a #30, #33, #40.
Paso 2, con mi OK: corrida completa de la mejor variante solo si su ganancia neta de
fuentes es positiva. Luego califico a mano solo las filas que cambien.
Regla: se adopta solo con ganancia neta ≥3 filas confirmada a mano.
```

**Agregar contexto sin truncar** · 10/12 11:32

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

**Cerrar y pedir una propuesta que no sobreajuste** · 10/12 11:59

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

**Set propio con dev y test** · 10/12 12:03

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

**Implementar mirando solo dev** · 10/12 12:08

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

**Una sola corrida de test** · 10/12 12:15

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

**Adoptar con su advertencia** · 10/12 12:23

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

</details>

### Fase 13 · Set ciego (10/12 – 11/12)

**Decisiones y porqué**

- **Lo redacta una sesión aislada,** en una carpeta fuera del repo que solo tiene el corpus y el encargo. Una sesión nueva en
  el mismo repo no basta: commits, `CLAUDE.md`, memoria y `config.py` dan pistas.
- **Quien ajustó el sistema señala errores del borrador, pero no reescribe** las preguntas.
- **Criterio escrito antes de correr, y de confirmación** (no empeorar), no de adopción: la regla de nombres se apaga si borra
  una sola respuesta correcta; los fragmentos extra se quedan si no pierden más filas de las que ganan.
- **Una corrida por configuración,** con código y prompts congelados en un commit. No se proponen arreglos mirando sus fallos.
- **Se reporta con y sin las 6 filas parecidas** a otras ya usadas.

**Errores → solución**

- 2 de 15 preguntas repetían casi por completo filas del set v2 → la sesión aislada escribió los reemplazos sin saber el
  motivo.
- Una pregunta tenía dos respuestas defendibles → se aceptan las dos.
- El aislamiento no fue total: el nombre de la carpeta y los campos del corpus daban pistas, y las respuestas esperadas las
  escribió la sesión que ajustó el sistema → las dos cosas quedaron escritas como límite.

| Corrida (✅/⚠️/❌) | Total (15) | Sin solapes (9) |
|---|---|---|
| Anterior (sin extras ni regla) | 13/1/1 | 7/1/1 |
| Actual, antes de la regla de nombres | 13/1/1 | 7/1/1 |
| Actual, con la regla | 12/1/2 | 6/1/2 |

**Decisión:** los extras se quedan (0 ganan, 0 pierden). La regla de nombres **se apaga**: borró una respuesta correcta que
describía sin nombrar. Ese es el valor del set ciego: revirtió un cambio que el set de desarrollo había aprobado sin pérdidas.

<details><summary><b>Prompts exactos</b></summary>

**Primer encargo (no se ejecutó: esa sesión ya conocía la regla)** · 10/12 12:35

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

**Aislar en una carpeta** · 10/12 12:36

```text
Sí, crea <tmp>/preguntas-ciegas/ con chunks.jsonl y TAREA.md. Anota en el log el límite
(el encargo orienta hacia el caso "respuesta descriptiva").
Cuando traigas el borrador: anti-copia, fuentes y verificación de los "no está"; señala
errores sin reescribir.
```

**Revisar sin reescribir** · 10/12 12:42

```text
Terminó. Trae <tmp>/preguntas-ciegas/blind-draft.md a eval/blind-draft.md y haz tu
revisión (anti-copia, fuentes, "no está" verificados, descriptivas sin nombres concretos).
Señala errores sin reescribir. Marca solapes con el set v2 (ej. duplicado del diploma = #43).
Anota en el log los indicios que reportó el redactor: nombre de la carpeta, campos de
chunks.jsonl y la skill eval-driven-rag en su entorno (no la abrió).
```

**Armar el set** · 10/12 12:45

```text
Terminó. Trae blind-draft-2.md: las 2 reemplazan a la #4 y la #9. Haz tu revisión
(anti-copia, fuente, "no está" verificado). Si pasan: arma el set ciego de 15
(eval/questions-blind.csv), redacta las respuestas esperadas solo desde las normas (#14 con
las dos respuestas aceptadas) y muéstramelas para A/B/C. Marca los solapes con el set v2.
Sin commit hasta mi OK. No corras el sistema.
```

**Congelar con criterio** · 10/12 12:49

```text
Criterio aprobado, escrito en el archivo y en el log ANTES de correr: es de confirmación
(no empeorar), no de adopción.
Congela el set con commit en inglés. No lo corras hoy: la corrida única es mañana.
```

**Corrida única** · 11/12 08:59

```text
Corrida única del set ciego (eval/questions-blind.csv).

Reglas:
- Configuración congelada: la adoptada actual (top-8, tope 4 por doc,
  reranker, ENRICH_V2="off"), temperatura 0, seed fija. No cambies
  NADA de código ni prompts antes ni durante.
- Una sola corrida, con generación completa, un solo proceso, sin
  peticiones paralelas a Ollama.
- No me propongas arreglos basados en sus fallos.

Entrégame:
1. El xlsx de resultados listo para que yo califique a mano
   (acierto/parcial/fallo), con respuesta, citas y fuentes recuperadas
   vs esperadas.
2. Métrica de recuperación (fuentes en top-8) del set ciego vs la del
   set de desarrollo (45), lado a lado.
3. Commit hash con el que se corrió.

Después de mi calificación: registrar en docs/log.md como
"blind run - única", con fecha, commit y resultado, y commit en inglés.
```

**Misma respuesta, misma nota** · 11/12 09:01

```text
En el xlsx de la actual, agrega una columna "igual_a_anterior" (sí/no)
y ordena primero las filas que difieren. Las idénticas, una vez que
califique la anterior, cópiales la nota automáticamente.
```

El encargo que leyó la sesión aislada (`TAREA.md`, redactado por Claude a partir del primero):

```text
# Tarea: redactar 15 preguntas

Tarea aislada. Lee SOLO `chunks.jsonl`, en esta carpeta: son textos de normas universitarias peruanas, un artículo o
disposición por línea. No leas nada fuera de esta carpeta, ni otros proyectos, ni memorias, ni historiales de git.
No debes saber para qué sistema son las preguntas ni cómo se evalúan; si algo de eso llega a tu contexto, dilo al
entregar.

Campos útiles de cada línea: `document` (norma), `article` (artículo o disposición), `in_force` (si está vigente),
`note` (aclaraciones, por ejemplo qué norma lo derogó) y `text` (el texto).

## Qué redactar

15 preguntas que haría un estudiante o egresado peruano sobre grados, títulos, tesis y universidades, en lenguaje
cotidiano, sin copiar frases de las normas:

- 5 que se responden con un solo artículo.
- 3 que necesitan juntar 2 documentos distintos.
- 4 cuyo dato NO está en `chunks.jsonl` (verifícalo buscando), de las cuales 2 piden nombres ("¿qué/cuáles
  universidades…", "lista de…") y 2 piden otra cosa.
- 3 donde la respuesta correcta es una descripción, aunque la pregunta pida "¿qué universidades…?" (por ejemplo, un
  tipo de universidad, no nombres concretos).

Usa formas variadas de preguntar.

## Entrega

Guarda en esta carpeta un archivo nuevo, `blind-draft.md`, con una tabla:

| pregunta | tipo | fuente(s) o "no está" |

En las fuentes escribe la norma y el artículo tal como aparecen en `document` y `article`. No hagas commit.
```

</details>

### Fase 14 · Enriquecimiento contextual v2 (vie 11/12)

**Qué:** el LLM local escribe 1–2 frases de contexto por fragmento, en una colección aparte. El LLM que responde siempre
recibe el texto original, para no cambiar dos variables a la vez.

| Modo | Fuentes en el top-8 (de 59) |
|---|---|
| `off` | **45** |
| `embed`: contexto solo en el embedding | 44 |
| `embed_rerank`: también en el reranker | 43 (rompe #8) |
| `embed_rerank_fit`: en el reranker solo si cabe en 512 tokens | 43 (#8 intacta) |

**Decisión:** descartado. El criterio, fijado antes de la última corrida, pedía +2 fuentes sin romper #8.

**Errores → solución**

- Con `num_predict` 80 se cortaron 9 contextos a media frase → 120, y regenerar solo esos.
- #8 se rompía porque su fragmento ya tenía 563 tokens y cualquier prefijo sacaba el final de la ventana → el modo `fit`.

**Lecciones:** el contexto ayuda si nombra lo que nombra la pregunta y estorba si resume con otras palabras. Medir solo
recuperación costó ~14 min de LLM una vez y ninguna calificación.

<details><summary><b>Prompts exactos</b></summary>

**Encargo** · 11/12 08:00

```text
Experimento: enriquecimiento de chunks v2 (Contextual Retrieval completo).

Contexto: el enriquecimiento v1 se descartó porque el reranker leía el chunk
SIN el contexto y deshacía la ganancia. Ahora el contexto debe llegar a
ambos lados.

Haz esto, sin tocar nada más (top-8, tope 4 por documento, prompt del
sistema y modelo quedan igual):

1. Ubica el código de enriquecimiento v1 y el del reranker. Muéstrame
   las rutas antes de editar.
2. Para cada chunk, genera con el LLM local (Ollama, temperatura 0) 1–2
   frases de contexto: qué norma es, qué artículo/sección y de qué trata.
   Prompt de contexto: solo recibe el documento y el chunk. PROHIBIDO
   usar o leer el set de evaluación (fuga de datos).
3. Guarda el contexto en un campo aparte `context` (no sobrescribas el
   texto original del chunk).
4. Usa `context + "\n\n" + text` para el embedding Y para el texto que
   recibe el reranker. Al LLM generador pásale el chunk original
   (sin contexto) para no cambiar dos variables a la vez.
5. Deja todo detrás de un flag (ej. ENRICH_V2=true) para poder comparar
   con y sin, sin borrar código.
6. Reindexa con el flag activo en un índice separado (no pises el
   índice actual).
7. Al final imprime 3 chunks al azar con su `context` y el tiempo total
   de indexado.

No corras la evaluación todavía.
```

**Separar las variantes** · 11/12 08:08

```text
Sí, sigue con el plan, con estos ajustes:

1. ENRICH_V2 no es booleano, son 3 modos:
   - "off": base actual
   - "embed": contexto solo en el embedding; el reranker lee el original
   - "embed_rerank": contexto en embedding y reranker
   Las dos variantes usan la misma colección pe_regs_ctx_v2 y la misma
   caché de contextos; solo cambia lo que recibe el reranker.

2. Para el LLM de contexto: título + emisor (metadata) + el chunk. De
   acuerdo. Pide máximo 2 frases y que empiece nombrando norma y
   artículo ("RENATI, art. 8: ..."). Limita la salida (num_predict ~80).

3. El conteo de >512 tokens hazlo para ambos casos: chunks originales y
   context + text. Repórtame cuántos y cuáles pasan el límite solo
   por culpa del prefijo.

4. Al final: 3 chunks al azar con su context + tiempo total + el conteo.
   No corras la evaluación todavía.
```

**Medir solo recuperación** · 11/12 08:37

```text
Sí:
1. num_predict a 120, regenera solo esos 9 contextos y reindexa
   pe_regs_ctx_v2. Verifica que ninguno termine a media frase.
2. Agrega --enrich {off,embed,embed_rerank} a eval.run (que no haya
   que editar config.py). Guarda el modo en el nombre del archivo de
   resultados.
3. Primero mide SOLO recuperación (sin generar respuestas) en los 3
   modos con las 45 preguntas: fuentes esperadas recuperadas en top-8
   y posición de la fuente correcta. Dame una tabla por modo y la
   lista de preguntas que cambian respecto a "off".
4. No corras la evaluación completa con generación todavía.
```

**Último intento con criterio previo** · 11/12 08:47

```text
Último intento del enriquecimiento, luego decidimos.

1. Nuevo modo --enrich embed_rerank_fit: el reranker recibe
   context + text SOLO si (pregunta + context + text) cabe en 512
   tokens del tokenizer del reranker; si no cabe, recibe el original.
   El embedding usa la colección pe_regs_ctx_v2.
2. Corre --retrieval-only con las 45 preguntas y compáralo con off,
   con la misma tabla de antes.
3. Mueve diff_modes.py del scratchpad a scripts/ para que quede
   reproducible.

Criterio fijado ANTES de ver resultados:
- Se queda solo si gana a off por >= 2 fuentes en top-8 y no rompe #8.
- Si no, ENRICH_V2 queda en "off", se documenta como descartado
  y cerramos el experimento.
```

Prompt de contexto ([`prompts/context_es.txt`](../prompts/context_es.txt); temperatura 0, seed 42, `num_predict` 120):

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

</details>

### Fase 15 · Demo pública y deploy (vie 11/12)

**Decisión principal ([ADR 0001](adr/0001-static-demo-with-pregenerated-answers.md)):** sitio estático con respuestas
pregeneradas.

| Opción | Por qué sí o no |
|---|---|
| **Estático, respuestas pregeneradas en local** | Elegida: sin costo de ejecución, nada que proteger, y se publica exactamente lo que se calificó |
| LLM en la nube | Otro modelo, otras respuestas, costo y abuso; rompe la regla de 100 % local |
| GPU propia en un servidor | Mismo sistema, pero hay que pagarlo, protegerlo y mantenerlo |

Costo asumido: el visitante no puede hacer sus propias preguntas, y la página lo dice.

**Otras decisiones**

- **El export se niega a correr si la configuración no es la adoptada,** y registra fecha, commit y modelos.
- **Una nota se hereda solo si la respuesta es idéntica a la calificada.** Resultado: 45/45 idénticas, 34/8/3.
- **JSON versionado y validado con zod en el build:** un dato malo rompe el build, no la página.
- **Un test busca los textos del set ciego y del de nombres** en lo que se publica.
- **Un documento que prohíbe su reproducción** se muestra solo en extractos de 300 caracteres, con enlace al original.

**Errores → solución**

- El `.gitignore` de Python ocultaba `web/src/shared/lib/` sin avisar → patrones anclados a la raíz (`/lib/`, `/build/`,
  `/dist/`).
- El sitio decía que el modelo "no puede inventar una cita" → falso: el código solo corrige las que coinciden con un
  fragmento. Se corrigió el texto. **Cada afirmación del sitio se contrasta con el código.**
- 48/59 se presentaba como fuentes del top-8 → incluye los fragmentos extra; se aclaró.
- Algunas citas agrupadas no enlazaban, y otras llevaban al fragmento equivocado → corregido tras repasarlas todas.
- Los commits de la demo fueron directo a `main` → se movieron a ramas y PR antes del push.
- El export registra su commit → ese PR se integra con *merge commit*; squash o rebase borrarían ese commit de `main`.
- El enlace a GitHub daría 404 con el repo privado → oculto tras `repoPublic` en `web/src/shared/config/site.ts`.

<details><summary><b>Prompts exactos</b></summary>

**Encargo: plan y verificaciones antes del código** · 11/12 09:03

```text
Nueva tarea: demo pública estática del RAG para mi portafolio.
Primero dame el plan y la estructura; NO escribas código hasta que lo apruebe.

Decisión tomada:
- Opción estática: respuestas PREGENERADAS por el sistema local
  (Ollama). Sin backend ni LLM en la nube.
- Mismo repo, sin mover nada existente:
  - scripts/export_demo.py: exporta los datos de la demo a web/data/*.json
  - web/: app Next.js (App Router, TypeScript, Tailwind),
    output: 'export', desplegable en Vercel con Root Directory = web

Antes de nada, verifica y repórtame:
1. Que todos los documentos del corpus sean públicos (Ley 30220,
   RENATI, RNGT, reglamento UTP, etc.): lista cada uno con su URL
   oficial de origen si está en metadata.
2. Que no haya nada de ‹el proyecto anterior› en el repo ni en el historial
   de git visible.
3. Qué preguntas son del set ciego: esas NO se publican nunca (si se
   publican, contaminan evaluaciones futuras). Solo se exportan las de
   eval/questions.csv.

export_demo.py debe:
- Usar la configuración actual adoptada (top-8, tope 4 por doc,
  reranker, ENRICH_V2="off"), temperatura 0, seed fija.
- Por pregunta exportar: pregunta, categoría, respuesta generada,
  citas (norma + artículo, armadas por el código), chunks recuperados
  con su posición, y si es acierto/parcial/fallo según mi última
  calificación manual.
- Exportar también: tabla de resultados de evaluación, los
  experimentos (adoptados y descartados con sus números) desde
  docs/log.md, y metadata: fecha, modelo, commit hash.
- Correr en un solo proceso, sin peticiones paralelas a Ollama.

Páginas de la web:
1. Inicio: qué es, el problema (desajuste de vocabulario), stack,
   métricas clave y un aviso claro: "Respuestas pregeneradas con el
   sistema corriendo localmente".
2. Explorador: buscar/filtrar las preguntas; al abrir una se ve la
   respuesta, las citas y los chunks recuperados.
3. Evaluación: metodología (set sin sesgo, piso de ruido, calificación
   manual) + tabla de experimentos con los descartados.
4. Cómo funciona: diagrama del pipeline (ingesta → embeddings →
   top-8 → reranker → tope por doc → LLM → citas).
Diseño sobrio, responsive, accesible, en español. Enlace al repo y a
carlosteran.vercel.app.

Al final: entradas en docs/log.md y README (sección "Live demo"),
commits en inglés y pasos para desplegar en Vercel.
```

**Aprobar con correcciones** · 11/12 09:31

```text
Apruebo el plan con D1–D4 recomendadas. Correcciones antes de empezar:

0. La "otra sesión" ya terminó: lee git log (c75c0d3, 260b040, af5a386)
   y la entrada "blind run - única" de docs/log.md. Cambió la config:
   NAMES_GUARD = False, EXTRA_CAP = 6. Resultado oficial en las 45:
   34 ✅ / 8 ⚠️ / 3 ❌.
1. export_demo.py debe validar contra esa config (NAMES_GUARD False),
   no contra la de exp-extra-guard. Las notas se heredan del xlsx que
   corresponde a la config actual (sin regla de nombres); si no
   existe uno exacto, aplica D3: hereda solo si la respuesta es
   idéntica y lístame las que debo calificar.
2. D1: el set ciego ya está consumido (corrida única hecha hoy), así
   que queda quemado sin costo. El repo sigue privado por ahora. El
   próximo set ciego vivirá fuera de git; anótalo en docs/log.md.
   Mantén el test "nunca un texto del set ciego en web/data".
3. En la página de Evaluación: desarrollo 34/8/3 (45) y set ciego
   7/1/1 sobre 9 sin solapes (13/1/1 total), solo cifras agregadas.
4. D5: no toques mi-kit. Adapta web/ a mano y anota las dos mejoras
   del kit en docs/log.md como pendiente.
5. D6: no borres docs/notes/playbook.md en esta tarea.

Sigue el orden de commits propuesto, sin push, y avísame cuando
el export necesite correr Ollama.
```

**Repo aún privado** · 11/12 09:54

```text
Oculta el enlace a GitHub del pie tras un flag en config/site.ts
(desactivado hasta que el repo sea público). Commit en inglés y push.
```

**Rediseño por etapas con aprobación** · 11/12 11:14

```text
Rediseño visual de la demo (web/). Hoy se ve como HTML plano; quiero
que sea de nivel portafolio: hermosa, moderna, con identidad.

Referencias (ya sabes dónde están): mi portafolio
carlosteran.vercel.app y el proyecto Portón Gaucho. Estúdialos y
toma de ahí lenguaje visual, calidad de acabado y mi marca TERÁN
("del diseño al deploy"). No copies: adapta a un producto de IA legal.

Identidad Perú (sutil, con buen gusto):
- Acento rojo/blanco inspirado en la bandera, no la bandera literal.
- Patrones geométricos andinos y/o silueta del Perú en SVG propio.
- PROHIBIDO usar logos o escudos de SUNEDU, UTP, Congreso u otras
  instituciones, ni el escudo nacional.

Lo que espero:
- Sistema de diseño: tokens de color (modo oscuro y claro), tipografía
  con carácter (una display + una de lectura), espaciado, radios,
  sombras. Contraste AA en ambos modos.
- Inicio con hero memorable, métricas con count-up, sección "el
  problema" con un antes/después visual (pregunta del estudiante vs
  texto de la norma).
- Explorador: tarjetas con hover cuidado, filtros fluidos, badges de
  calificación (✅ ⚠️ ❌) bien diseñados.
- Detalle de pregunta: respuesta con las citas resaltadas y enlazadas
  a sus fragmentos; fragmentos recuperados como ranking visual.
- Evaluación: gráficos limpios (barras/tabla) de 34/8/3, set ciego y
  experimentos adoptados vs descartados como línea de tiempo.
- Cómo funciona: diagrama del pipeline animado paso a paso al hacer
  scroll.
- Movimiento: transiciones entre páginas (View Transitions), reveals
  al hacer scroll, microinteracciones. Todo respeta
  prefers-reduced-motion.

Restricciones:
- Sigue siendo output: 'export' (estático), sin backend.
- Rendimiento: Lighthouse >= 90 en performance y accesibilidad;
  animaciones con CSS o una librería ligera (motion), nada pesado.
- No romper los tests ni el contrato de datos; el test de fugas del
  set ciego sigue pasando.

Proceso:
1. Primero proponme 2 direcciones visuales (paleta, tipografías,
   estilo de componentes, ejemplo de motivo peruano) en texto breve.
   Espera que elija.
2. Implementa solo Inicio con la dirección elegida y mándame
   capturas a 1280 y 390 px, modo claro y oscuro.
3. Con mi visto bueno, aplica al resto de páginas.
Commits en inglés, uno por paso, sin push hasta que apruebe.
```

</details>

### Fase 16 · Publicación del repo (lun 14/12)

**Qué:** revisar el repo y su historial antes de hacerlo público, publicarlo y activar el enlace a GitHub de la demo.

**Decisiones y porqué**

- **Revisar los textos de terceros, no solo los secretos:** sin secretos ni PDF en el historial, pero el reglamento de la
  UTP dice en cada página "Prohibida la reproducción total o parcial" y los `.xlsx` de las corridas citan hasta ~9.700
  caracteres literales de él.
- **Los `.xlsx` se versionan:** son la evidencia de la calificación manual. Primero se sacaron de git a favor de
  `eval/results/verdicts.csv` (id, corrida, nota, comentario, chequeos; 419 filas de 17 corridas), y el mismo día se
  volvió atrás. `verdicts.csv` se queda como resumen sin respuestas ni texto de las normas.
- **No se reescribe el historial** (se descarta `git filter-repo`): con los `.xlsx` versionados otra vez, sacarlos del
  historial ya no tenía sentido, y reescribirlo habría cambiado los hashes, incluido el commit que registra el export.
- **`NOTICE` aparte de `LICENSE`:** `LICENSE` queda con el texto MIT exacto para que GitHub lo detecte; la aclaración de
  que las normas son de sus emisores y no las cubre la MIT va en `NOTICE`, enlazado desde los README.
- **Corpus reproducible sin versionar los PDF:** `scripts/fetch_sources.py` baja los oficiales y verifica su sha256. Con
  ellos el chunker da los mismos 177 + 52 + 81 fragmentos que las copias locales. La RCD 0003-2026 sigue siendo manual.
- **Limpieza:** `.claude/` al `.gitignore` y rutas locales de los playbooks reemplazadas por `<tmp>/preguntas-ciegas/`.
- **Orden:** PR con *merge commit* → repo público → comprobar sin sesión que abre → `repoPublic: true`, tests, build y
  deploy → comprobar que el enlace del pie responde 200.

**Errores → solución**

- La nota de textos de terceros dentro de `LICENSE` impedía que GitHub lo reconociera como MIT → se pasó a `NOTICE`.
- Sacar los `.xlsx` de git dejaba sin evidencia las notas manuales y a `export_demo.py` sin de dónde heredarlas →
  vuelven a versionarse.

<details><summary><b>Prompts exactos</b></summary>

*Los prompts de la revisión previa (textos de terceros, `.xlsx`, `NOTICE`, historial) no se conservan en esta sesión.*

**Activar el enlace al repo y desplegar** · 14/12

```text
Contexto: el repo teran-ai/peru-university-regulations-rag acaba de
hacerse público. La demo está en web/ (Next.js estático) y se
despliega con la CLI de Vercel desde web/.

Tarea:
1. Pon repoPublic: true en web/src/shared/config/site.ts.
2. Corre pnpm test y pnpm build en web/.
3. Commit en inglés en main y push.
4. Despliega con pnpm dlx vercel --prod desde web/.
5. Confirma que el enlace a GitHub del pie de
   https://rag-normativa-universitaria.vercel.app/ abre el repo sin 404.
```

</details>

---

## 5. Checklists

### Datos personales y confidencialidad

- [ ] Saber de quién es cada documento, si es público y si permite su reproducción. Ante la duda, tratarlo como confidencial.
- [ ] `.gitignore` antes del primer commit: documentos, `data/`, índices, `.env` y los csv/xlsx con texto de documentos
      privados.
- [ ] Buscar DNI, correos, teléfonos y nombres en el texto extraído, también en ejemplos de código y JSON.
- [ ] Anonimizar con pistas de contexto (`[DNI omitido]`), sin borrar la sección. Lo dudoso alerta; no se borra solo.
- [ ] Cada excepción, escrita con su motivo. Cierre: 0 alertas sin revisar.
- [ ] Preguntar al dueño si los datos de ejemplo son ficticios; si no lo son, corregir el documento de origen.
- [ ] LLM, embeddings y cachés en local. Las cachés llevan texto derivado de los documentos: no se versionan.
- [ ] Revisar licencia y `trust_remote_code` de cada modelo antes de descargarlo.
- [ ] Bitácora y README con métricas y decisiones, nunca extractos de documentos privados ni datos personales.
- [ ] Si algo privado llegó al remoto: sacarlo, ignorar el patrón y recordar que un commit nuevo **no lo borra del historial.**
- [ ] Antes de hacer público un repo: buscar nombres prohibidos y secretos en archivos, historial y mensajes de commit. Si hay
      algo, repo nuevo con historial limpio.
- [ ] Buscar también texto literal de terceros (resultados, Excel, fixtures) y si su fuente prohíbe reproducirlo.
- [ ] `LICENSE` con el texto exacto de la licencia; las aclaraciones sobre textos de terceros, en `NOTICE`.
- [ ] Borrar clones de prueba y copias temporales de documentos privados.

### Chunking

- [ ] Verificar por contenido que cada archivo es la versión que dice ser.
- [ ] Mirar páginas reales antes de programar: estilos, columnas, encabezados, notas al pie, guiones de corte, duplicados.
- [ ] Una ficha por documento (páginas útiles, ruido a descartar, marcador de fin), no reglas globales.
- [ ] Cortar por la unidad que se cita (artículo o sección), con su ruta o encabezado al inicio.
- [ ] Contar tokens con el tokenizador del modelo de embeddings, y comprobar también el límite del reranker (512).
- [ ] No partir filas de tabla ni bloques de código, ni separar las notas de su unidad.
- [ ] Metadatos: archivo, documento, emisor, unidad, versión, vigencia, página, nota.
- [ ] Lo derogado, indexado y marcado. Las fechas, resueltas en la nota.
- [ ] Reporte permanente: conteos, cobertura 100 %, muy cortos y muy largos, basura 0, fugas de maquetación 0.
- [ ] Leer fragmentos al azar. Un 0 inesperado se investiga.
- [ ] Cada respuesta del set cabe en los fragmentos (0 no encontradas); las que necesitan varios orientan el top-k.
- [ ] Tras cada cambio: rehacer fragmentos → reindexar → tests → confirmar las fuentes del set.

### Evaluación

- [ ] Set por tipos, con preguntas fuera de alcance, parciales y de varios documentos; ningún tipo con una sola fila.
- [ ] Fuentes sorteadas con semilla antes de escribir. Preguntas en la voz del usuario, con chequeo anti-copia.
- [ ] Preguntas de usuarios reales, escritas sin mirar los documentos.
- [ ] Respuesta esperada escrita desde la fuente, nunca desde el RAG, y verificada fila por fila.
- [ ] Cada pregunta prueba lo que dice su tipo: en vigencia, qué respondería mal la versión antigua.
- [ ] Congelar con un commit antes de la primera corrida. Después solo se corrige contra la fuente.
- [ ] Criterio ✅/⚠️/❌ escrito antes de calificar. "No cubren" cuando el dato está es un fallo.
- [ ] Corridas en secuencia, un solo proceso, temperatura 0 y seed fija.
- [ ] Medir el ruido (3 corridas idénticas + 1 con el prompt reescrito) y fijar la ganancia mínima por encima.
- [ ] Reportar por separado las preguntas usadas para ajustar y las no vistas.
- [ ] Ubicar dónde se pierde cada fuente (tope, cerca, lejos) antes de elegir la mejora.
- [ ] Medir primero solo la recuperación, contando fuentes además del recall medio.
- [ ] Calificar solo lo que cambió; misma respuesta, misma nota. Contar los veredictos del archivo antes del commit.
- [ ] Si una regla la activa una sola fila, set propio con dev y test.
- [ ] Registrar también lo descartado, con su número y su porqué.

### Set ciego

- [ ] Guardarlo **fuera de git** (ni en el repo ni en su historial) si el repo puede hacerse público.
- [ ] Lo redacta alguien que no ajustó el sistema. Si es un LLM, en una carpeta aislada con solo el corpus y el encargo, con un
      nombre de carpeta que no delate nada.
- [ ] El encargo no dice para qué sistema es ni cómo se evalúa, y pide reportar cualquier pista.
- [ ] Incluir el caso que la regla nueva podría romper.
- [ ] Revisar anti-copia, fuentes, "no está" verificados y solapes con otros sets. Señalar errores, no reescribir.
- [ ] Los reemplazos los escribe la misma sesión aislada, sin decirle el motivo.
- [ ] Escribir antes de correr el criterio, si es para adoptar o para confirmar, y qué filas se reportan aparte.
- [ ] Congelar set, código y prompts, y anotar el commit.
- [ ] Una sola corrida por configuración. Guardar el texto antes y después de cada regla de código.
- [ ] Aplicar el criterio tal como se escribió, aunque apague algo que gustaba.
- [ ] No corregir mirando sus fallos. Ya corrido, está consumido: el próximo ajuste pide un set nuevo.

### Deploy

- [ ] Decidir y registrar en un ADR: estático pregenerado, LLM en la nube o servidor propio.
- [ ] El export valida la configuración adoptada, corre en un solo proceso y guarda commit, fecha y modelos.
- [ ] Las notas se heredan solo con respuestas idénticas; el resto sale "sin calificar".
- [ ] Contrato de datos validado en el build, y test de fugas para lo que nunca se publica.
- [ ] Derechos de cada documento: enlace oficial, y extractos donde se prohíbe reproducir.
- [ ] Contrastar cada afirmación y cifra del sitio con el código y el log. Decir que las respuestas son pregeneradas.
- [ ] `git check-ignore -v` sobre las carpetas nuevas: un `.gitignore` sin anclar las oculta en silencio.
- [ ] Tipos, lint, tests y build en verde; revisar a 390 y 1280 px, contraste AA y `prefers-reduced-motion`.
- [ ] Vercel: **Root Directory** = carpeta de la app (aquí `web`), sin variables de entorno.
- [ ] Decidir cómo se publica: Vercel conectado a GitHub (cada merge a `main`) o deploy manual, siempre desde `main`.
- [ ] Rama y PR desde el primer commit. *Merge commit* si los datos guardan el commit del que salieron.
- [ ] Ocultar el enlace al repo mientras sea privado.
- [ ] Tras publicar: abrir el sitio sin sesión iniciada y anotar la URL en los README.
- [ ] Si se distribuye el código: instalar en un clon limpio siguiendo el README y comparar con la última evaluación.

## 6. Configuración de partida

Valores por defecto al 11/12 ([`config.py`](../config.py)). Son un punto de partida: se vuelven a medir en cada corpus.

| Pieza | Valor | De dónde sale |
|---|---|---|
| Embeddings | `BAAI/bge-m3`, normalizados, coseno, Chroma | Fase 3 |
| Reranker | `BAAI/bge-reranker-v2-m3`, 50 candidatos, 512 tokens, fp16 | Fases 3 y 8 |
| Contexto | Top-8, máx. 4 por documento, hasta 2 extra con tope 6 | Fases 10 y 12; los extras pasaron la 13 |
| Fragmento | Una unidad citable, máx. 600 tokens | Fase 7 |
| LLM | `gemma4:26b` en Ollama, temperatura 0, seed 42, `num_ctx` 8192, sin *thinking* | Fases 5 y 8 |
| Apagado | Reescritura de consulta, reglas 12–13, enriquecimiento, regla de nombres | Fases 10, 13 y 14 |

**Comparando los dos proyectos:**

- Fallaron en ambos: reformular la pregunta con un LLM, generar preguntas por fragmento (doc2query) y sumar reglas al prompt.
- Funcionó en ambos: el reranker, aunque en el segundo por poco (16 frente a 15 aciertos).
- Dependió del corpus: la línea de contexto por fragmento ayudó con los manuales y no con las normas.

## 7. Qué quedó abierto

- **Vocabulario:** la pregunta ciega 204 no usa el término de la norma y su artículo no se recupera en ninguna configuración.
- **Varios documentos:** es el punto débil conocido (4 de 9 correctas).
- **Ingesta:** notas al pie a mitad de frase en los saltos de página, y marcadores `[nota N]` que el LLM copia.
- **Próximo ajuste:** necesita un set ciego nuevo, fuera de git.
- **Método:** un juez LLM calibrado contra las notas manuales se planificó en el primer RAG y nunca se probó.
