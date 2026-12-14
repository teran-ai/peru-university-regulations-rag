# peru-university-regulations-rag

[English version](README.md)

RAG local sobre normas universitarias peruanas de grados académicos y títulos profesionales (Ley 30220,
reglamentos de SUNEDU, el reglamento propio de una universidad). Responde en español, cita la norma y la fecha
de su versión, avisa cuando una disposición está derogada y nunca presenta una regla de una sola universidad
como si fuera general. Funciona 100 % en local con Ollama: no usa APIs externas.

**[Demo en vivo](https://rag-normativa-universitaria.vercel.app)** · [Cómo funciona](#cómo-funciona) ·
[Evaluación](#evaluación) · [Instalación](#instalación) · [Uso](#uso) · [Sitio web](#sitio-web) · [Límites](#límites) ·
[Próximos pasos](#limitaciones-conocidas--próximos-pasos)

[![Página de inicio del sitio de la demo](docs/img/web-home.png)](https://rag-normativa-universitaria.vercel.app)

**Resultados hasta ahora**, calificados a mano: 34 de 45 preguntas de desarrollo correctas y 13 de 15 en un set ciego
corrido una sola vez. Detalle y salvedades en [Evaluación](#evaluación).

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

- **Fragmentos:** un artículo o disposición por fragmento (dividido por numeral si pasa de 600 tokens), con metadatos
  de documento, artículo, fecha de versión, si está vigente y una nota (por ejemplo, qué norma lo derogó).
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
superior, debe presentar ante la Dirección de Documentación e Información Universitaria y Registro de Grados y
Títulos, la solicitud de inscripción del grado o título según corresponda, dentro de los treinta (30) días
hábiles siguientes a la fecha de la expedición del diploma, bajo responsabilidad (RNGT art. 11, modificado por
RCD 0003-2026).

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
  [F] renati-0031      0.517  in force     -      (Reglamento RENATI, art. 20 — texto integrado 03/2023)
  [G] renati-0018      0.499  in force     -      (Reglamento RENATI, art. 8 — texto integrado 03/2023)
  [H] renati-0032      0.432  in force     -      (Reglamento RENATI, art. 21 — texto integrado 03/2023)

Times: search 0.70s · generation 3.86s · total 4.56s · prompt 4078 tokens
```

La salida del programa (etiquetas, cobertura, fuentes, tiempos) está en inglés, como el código; la respuesta,
en español.

## Evaluación

Cada respuesta se califica a mano contra el texto de las normas; los controles automáticos (fuentes recuperadas y
citadas, términos obligatorios) solo orientan la revisión. Resultados de la configuración actual por defecto:

| Set | Preguntas | Correctas | Parciales | Incorrectas |
|---|---:|---:|---:|---:|
| Desarrollo, v1 (usadas para ajustar el sistema) | 18 | 15 | 2 | 1 |
| Desarrollo, v2 (no vistas antes de congelar el set) | 27 | 19 | 6 | 2 |
| **Desarrollo, total** | **45** | **34** | **8** | **3** |
| **Set ciego, una sola corrida** | **15** | **13** | **1** | **1** |
| Set ciego, sin las 6 preguntas parecidas a las de otros sets | 9 | 7 | 1 | 1 |

- **La cifra de desarrollo se lee con cuidado:** algunos valores se eligieron mirando esas mismas preguntas, así que
  con preguntas nuevas cabe esperar resultados algo peores. El set ciego es pequeño y ya se usó: no sirve para confirmar
  cambios futuros.
- **Recuperación:** 48 de las 59 fuentes esperadas del set de desarrollo llegan al modelo.
- **Adoptado después de medir:** el reranker, el tope por documento, el top-8 en lugar del top-5 y los fragmentos extra.
- **Probado y no adoptado:** reescritura de la consulta, reglas extra en el prompt, un tope más amplio, enriquecimiento
  contextual de los fragmentos (ninguno de sus modos superó la línea base) y la regla de nombres. La reescritura, las
  reglas, el enriquecimiento v2 y la regla de nombres quedan como opciones apagadas.

Lo que descarté y por qué, en un [post breve de LinkedIn](https://www.linkedin.com/feed/update/urn:li:activity:7538257088913764352/):

<a href="https://www.linkedin.com/feed/update/urn:li:activity:7538257088913764352/"><img src="docs/img/linkedin-post.png" alt="Imagen del post de LinkedIn: lo que más me enseñó fue lo que descarté. 13 de 15 correctas en el set ciego y 34 de 45 en el de desarrollo; se conservan el reranker y el tope por documento; se descarta la reescritura de la consulta." width="360"></a>

Las preguntas y las reglas de calificación están en [`eval/README.md`](eval/README.md); cada experimento, con su antes
y después, en [`eval/experiments.csv`](eval/experiments.csv), y las corridas calificadas, en `eval/results/`. Para correr
la evaluación:

```bash
.venv/Scripts/python -m eval.run --rerank on --label mi-corrida                    # respuestas + controles automáticos (necesita Ollama)
.venv/Scripts/python -m eval.run --rerank on --retrieval-only --label mi-corrida   # solo búsqueda, sin LLM
```

Ambos escriben un `.xlsx` en `eval/results/`; el del primero trae la columna `verdict` vacía para la calificación manual.
Los `.xlsx` se versionan: son la evidencia de la calificación manual, con las respuestas completas.
`.venv/Scripts/python -m eval.export_verdicts` copia las notas de cada corrida (id, run, verdict, comment,
checks_failed) a [`eval/results/verdicts.csv`](eval/results/verdicts.csv), un resumen sin respuestas ni texto de las
normas. `scripts/export_demo.py` lee las notas de los `.xlsx` (no del CSV): una pregunta de la demo hereda una nota
solo si su respuesta es idéntica a la calificada.

## Instalación

Requisitos: Python 3.14 y [Ollama](https://ollama.com) 0.40 o superior. La GPU NVIDIA es opcional.
Los comandos usan Git Bash en Windows; en Linux o macOS, cambia `.venv/Scripts/python` por `.venv/bin/python`.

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
   está vigente. Los PDF no se versionan: descárgalos en `data/` y verifica su sha256 con

   ```bash
   .venv/Scripts/python -m scripts.fetch_sources   # PDF oficiales → data/, con sha256 verificado
   ```

   La RCD 0003-2026 es la única que se hace a mano (El Peruano la publica como página web): el script indica cómo.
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

## Sitio web

La [demo](https://rag-normativa-universitaria.vercel.app) es un sitio estático en Next.js, en [`web/`](web/). Muestra las
45 preguntas de desarrollo con la respuesta, sus citas, los fragmentos recuperados y la calificación manual, además de
la evaluación, todos los experimentos y el pipeline. **Las respuestas están pregeneradas con este sistema corriendo en
local**: el sitio no consulta ningún modelo ni tiene backend, así que no se pueden hacer preguntas propias.

```bash
cd web
pnpm install
pnpm dev          # http://localhost:3000
```

Se construye con los JSON versionados de `web/data/`, sin Python, modelos ni Ollama. Si cambia la configuración por
defecto, vuelve a exportar los datos desde la raíz del repo:

```bash
.venv/Scripts/python -m scripts.export_demo           # responde las 45 preguntas (necesita Ollama y el índice)
.venv/Scripts/python -m scripts.export_demo --check   # solo valida web/data/
```

Páginas, arquitectura, contrato de datos y despliegue: [`web/README.es.md`](web/README.es.md). Por qué es estático:
[ADR 0001](docs/adr/0001-static-demo-with-pregenerated-answers.md).

## Estructura del proyecto

```
ask.py        preguntas por línea de comandos
config.py     rutas, modelos y todos los ajustes de búsqueda y generación
ingest/       PDF → fragmentos → índice en Chroma
rag/          búsqueda, generación de respuestas, citas exactas
prompts/      prompts en español
eval/         sets de preguntas, controles automáticos, corridas calificadas, experimentos
scripts/      reportes, visor de fuentes, exportación de los datos de la demo
tests/        tests con pytest
web/          sitio estático de la demo (Next.js)
docs/         fuentes, bitácora, playbook, decisiones (ADR)
```

## Límites

- **Corpus pequeño:** 4 documentos (Ley 30220, Reglamento RENATI, RCD 0003-2026-SUNEDU-CD y el Reglamento de
  Grados y Títulos v13 de la UTP). No cubre los reglamentos de otras universidades.
- **Punto débil conocido:** las preguntas que necesitan varios documentos: 4 de 9 correctas en el set de desarrollo;
  las otras 5, parciales.
- **No es asesoría legal:** las respuestas son referenciales; verifica siempre el texto oficial vigente.

## Limitaciones conocidas / próximos pasos

El proyecto se cierra con las cifras de arriba. Estos son los huecos conocidos y lo que vendría después:

- **Desajuste de vocabulario (ciego #204, incorrecta):** "¿Cuántos años puedo parar por chamba?" nunca llega a la
  Ley 30220 art. 100, que habla de "reserva de matrícula" por razones de trabajo: ese artículo no está entre los 10
  fragmentos que ve el modelo, y responde "no cubren". Reescribir la consulta no ayudó en el set de desarrollo; lo siguiente a probar es un glosario de
  términos coloquiales o una búsqueda híbrida (BM25 + embeddings).
- **Respuesta incompleta (ciego #208, parcial):** da el embargo de 24 meses, pero omite que mientras tanto solo se ven
  los metadatos, dato que está en el RENATI art. 12. Es el mismo punto débil de las preguntas de varios documentos.
- **Encabezados en inglés en los fragmentos del RNGT:** el encabezado incrustado en el texto de los fragmentos de la
  RCD 0003-2026 dice "RNGT art. 11 (amended by RCD 0003-2026 art. 1)". Debería estar en español como el resto;
  corregirlo exige reindexar y volver a evaluar, por eso no se hizo después de la corrida ciega.
- **Reglamento v05 de la UTP no incluido:** el enlace oficial ahora entrega la v13 y no se encontró la v05 real, así
  que el corpus no tiene una versión derogada de la universidad con la que probar.
- **Un set ciego nuevo antes de cualquier ajuste futuro:** el actual ya está consumido. El próximo debe escribirlo una
  sesión aislada y quedar fuera de git, para que el repo público no lo filtre.
- **La RCD 0003-2026 se descarga a mano:** el PDF de El Peruano es una diagramación de diario de 4 páginas que el
  chunker no procesa, así que el documento es la página web impresa a PDF desde Chrome; `scripts.fetch_sources`
  explica cómo.
- **`scripts.export_demo` necesita los `.xlsx` de las corridas calificadas:** hereda las notas comparando el texto de
  la respuesta, que `verdicts.csv` no guarda. Los `.xlsx` están versionados, pero el export falla si faltan.

## Documentación

- [`docs/playbook.es.md`](docs/playbook.es.md): cómo se construyó este RAG, fase por fase, con los prompts de trabajo.
- [`docs/sources.md`](docs/sources.md): corpus, enlaces oficiales y vigencia.
- [`docs/log.md`](docs/log.md): decisiones, problemas y cifras; [`docs/bitacora.md`](docs/bitacora.md) es el resumen por
  día.
- [`docs/notes/playbook.md`](docs/notes/playbook.md): apuntes de estudio sobre los conceptos.
- [`docs/adr/`](docs/adr/): decisiones de arquitectura (en inglés).

## Licencia

Código bajo la [licencia MIT](LICENSE). Las normas pertenecen a sus emisores y no están cubiertas por la licencia MIT
([`NOTICE`](NOTICE)).
El repo cita fragmentos de ellas con fines de evaluación, cada uno con su fuente ([`docs/sources.md`](docs/sources.md)):
los PDF no se versionan y el sitio solo muestra extractos del reglamento de la UTP, que prohíbe su reproducción.
