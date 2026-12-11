# peru-university-regulations-rag

[English version](README.md)

RAG local sobre normas universitarias peruanas de grados académicos y títulos profesionales (Ley 30220,
reglamentos de SUNEDU, el reglamento propio de una universidad). Responde en español, cita la norma y la fecha
de su versión, avisa cuando una disposición está derogada y nunca presenta una regla de una sola universidad
como si fuera general. Funciona 100 % en local con Ollama: no usa APIs externas.

**Estado:** ingesta, índice y respuestas con citas por línea de comandos, medidas con un set congelado de 45
preguntas verificadas (`eval/questions.csv`). Configuración actual, calificada a mano: 34 correctas, 8 parciales y
3 incorrectas. Algunos valores se eligieron mirando estas mismas preguntas, así que con preguntas nuevas cabe
esperar resultados algo peores. En un set ciego congelado de 15 preguntas nuevas, corrido una sola vez: 13 correctas,
1 parcial y 1 incorrecta.
Enriquecimiento contextual probado en 4 modos (solo recuperación, 45 preguntas): ninguno superó la línea base; apagado por defecto.

## Demo en vivo

**<https://rag-normativa-universitaria.vercel.app>**

Un sitio estático en [`web/`](web/) muestra las 45 preguntas de evaluación con la respuesta, las citas, los
fragmentos recuperados y la calificación manual, además de la evaluación y todos los experimentos (adoptados y
descartados). **Las respuestas están pregeneradas con este sistema corriendo en local**: el sitio no consulta ningún
modelo ni tiene backend.

- **Datos:** `.venv/Scripts/python -m scripts.export_demo` (necesita Ollama; un solo proceso, en secuencia) escribe
  `web/data/*.json`; `--check` solo los valida. Solo se exporta `eval/questions.csv`, nunca los sets ciegos.
- **Sitio:** Next.js con `output: 'export'`; `cd web && pnpm install && pnpm build` deja el sitio estático en
  `web/out/`. Se despliega en Vercel con Root Directory = `web`.
- **Por qué estático:** [`docs/adr/0001-static-demo-with-pregenerated-answers.md`](docs/adr/0001-static-demo-with-pregenerated-answers.md).

## Cómo funciona

```
PDFs ──► un fragmento por artículo ──► embeddings bge-m3 ──► Chroma
                                                               │
pregunta ──► bge-m3 top-50 ──► bge-reranker-v2-m3 top-8 ◄──────┘
                                         │
                                         ▼
                          gemma4:26b (Ollama, temperatura 0)
                                         │
                                         ▼
     código: citas exactas + notas de los fragmentos citados + aviso fijo
```

- **Fragmentos:** un artículo o disposición por fragmento, con metadatos de documento, artículo, fecha de
  versión, si está vigente y una nota (por ejemplo, qué norma lo derogó).
- **Búsqueda:** 50 candidatos por embeddings, reordenados por el reranker; el top-8 lleva como máximo 4
  fragmentos de un mismo documento (`MAX_PER_DOC` en `config.py`), para que una pregunta sobre la ley no se
  responda solo con el reglamento de una universidad. Al final se agregan hasta 2 fragmentos más que el tope dejó
  fuera (`EXTRA_CAP`).
- **Prompt:** el modelo solo ve esos 8 a 10 fragmentos. Cada uno llega con su cita, su ámbito (ley/SUNEDU
  o solo de la universidad), su vigencia y su nota.
- **Después de generar:** el código reemplaza cualquier cita que el modelo haya alterado por la exacta, agrega
  las notas de los fragmentos citados y el aviso final, así que esas partes nunca dependen del modelo. Si la
  pregunta pide nombres ("¿qué universidades…?") y la respuesta no da ninguno, el código puede responder "no cubren"
  (`NAMES_GUARD`, apagado por defecto desde la corrida ciega: borró una respuesta correcta).

## Ejemplo

```text
$ .venv/Scripts/python ask.py "¿En cuánto tiempo debe la universidad pedir a SUNEDU la inscripción de un grado después de expedir el diploma?"

El Secretario General o quien haga sus veces de las universidades, instituciones y escuelas de educación
superior, debe presentar la solicitud de inscripción del grado o título ante la Dirección de Documentación e
Información Universitaria y Registro de Grados y Títulos dentro de los treinta (30) días hábiles siguientes a
la fecha de la expedición del diploma, bajo responsabilidad (RNGT art. 11, modificado por RCD 0003-2026).

Nota (RNGT art. 11): La modificación entró en vigencia a más tardar a los 60 días hábiles contados desde el
17/01/2026 (RCD 0003-2026, art. 3), aprox. mediados de abril de 2026; ya está vigente.

Información referencial basada en normas públicas; verifica el texto oficial vigente.

Coverage: full

Retrieved sources (rerank score):
  [A] rcd0003-0011     0.997  in force     cited  (RNGT art. 11, modificado por RCD 0003-2026)
  [B] rcd0003-0010     0.997  in force     -      (RNGT art. 9, modificado por RCD 0003-2026)
  [C] rcd0003-0012     0.937  in force     -      (RNGT art. 12, modificado por RCD 0003-2026)
  [D] renati-0033      0.723  in force     -      (Reglamento RENATI, art. 22 — texto integrado 03/2023)
  [E] rcd0003-0001     0.682  in force     -      (RCD 0003-2026, considerandos)

Times: search 0.50s · generation 3.39s · total 3.89s · prompt 2552 tokens
```

La salida del programa (etiquetas, cobertura, fuentes, tiempos) está en inglés, como el código; la respuesta,
en español.

## Instalación

Requisitos: Python 3.14 y [Ollama](https://ollama.com) 0.40 o superior. La GPU NVIDIA es opcional.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
ollama pull gemma4:26b          # ~18 GB
```

**torch: GPU o CPU.** `requirements.txt` instala torch desde PyPI, que en Windows trae la versión solo para CPU
(`torch.__version__` termina en `+cpu`). Esa versión funciona: todo corre en CPU, solo que los embeddings tardan
más. Para una GPU NVIDIA, reemplázala por la versión CUDA del índice de PyTorch. No basta con fijar
`torch==2.15.0`: pip considera que la `+cpu` ya instalada cumple esa versión y no la cambia.

```bash
.venv/Scripts/python -m pip install "torch==2.15.0+cu134" --index-url https://download.pytorch.org/whl/cu134
.venv/Scripts/python -c "import torch; print(torch.__version__, torch.cuda.is_available())"   # 2.15.0+cu134 True
```

`config.embedding_device()` usa `cuda` si está disponible y, si no, `cpu`; no hay ninguna opción que cambiar.
En GPU, el modelo de embeddings y el reranker se cargan en fp16 para que quepan junto al LLM (en fp32, Windows
pasaba parte a la memoria compartida y cada respuesta tardaba unos 60 s en vez de unos 3 s).

Si la descarga de `BAAI/bge-m3` se cuelga, define `HF_HUB_DISABLE_XET=1` (`ingest.chunker`, `ingest.index` y
`rag/search.py` ya lo definen por defecto).

## Uso

1. **Corpus.** [`docs/sources.md`](docs/sources.md) lista los documentos, sus enlaces oficiales y si cada uno
   está vigente. Los PDF no se versionan: descárgalos en `data/` con los nombres que aparecen ahí.
2. **Construir el índice:**

   ```bash
   .venv/Scripts/python -m ingest.chunker         # PDFs → data/processed/chunks.jsonl
   .venv/Scripts/python -m ingest.index           # embeddings (BAAI/bge-m3) → Chroma en data/index/
   .venv/Scripts/python -m scripts.report_chunks  # reporte de la ingesta: conteos, muestras, anomalías, basura
   ```

3. **Preguntar:**

   ```bash
   .venv/Scripts/python ask.py "¿Qué requisitos pide la Ley 30220 para obtener el grado de bachiller?"
   .venv/Scripts/python ask.py --no-rerank "..."   # solo embeddings, sin el reranker
   ```

4. **Revisar una fuente a mano** (texto completo del fragmento y sus metadatos, sin cargar modelos):

   ```bash
   .venv/Scripts/python -m scripts.show_source "RENATI art. 20" "RNGT art. 17; RNGT art. 17-A"
   .venv/Scripts/python -m scripts.show_source --eval 6   # expected_sources de la fila 6 de eval/questions.csv
   ```

5. **Tests:** `.venv/Scripts/python -m pytest -q tests` (no necesitan Ollama ni GPU).

## Límites

- **Corpus pequeño:** 4 documentos (Ley 30220, Reglamento RENATI, RCD 0003-2026-SUNEDU-CD y el Reglamento de
  Grados y Títulos v13 de la UTP). No cubre los reglamentos de otras universidades.
- **Pendiente:** el reglamento v05 de la UTP (el enlace oficial ahora entrega la v13).
- **Punto débil conocido:** una pregunta general puede recuperar solo fragmentos de la universidad (ver
  `docs/log.md`).
- **No es asesoría legal:** las respuestas son referenciales; verifica siempre el texto oficial vigente.

## Apuntes y bitácora

Los apuntes de estudio y la bitácora están en español: [`docs/log.md`](docs/log.md) (decisiones, problemas,
cifras), [`docs/bitacora.md`](docs/bitacora.md) (resumen por día) y
[`docs/notes/playbook.md`](docs/notes/playbook.md) (cómo se construye este RAG, paso a paso).
