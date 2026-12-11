# Set de evaluación

Preguntas con respuesta y fuentes verificadas a mano, para medir el RAG antes de ajustar la búsqueda o el prompt.
Archivo: `questions.csv`.

## Formato del archivo

- UTF-8 **con BOM** (para que Excel muestre bien las tildes). En Python se lee con `encoding="utf-8-sig"`; con
  `"utf-8"` la primera columna se llama `﻿id` en vez de `id`.
- Separador `;`. Un campo que contiene `;` va entre comillas dobles.
- No se edita ni se guarda desde Excel: al guardar puede cambiar el separador, quitar el BOM o romper las comillas.
  Se edita con el módulo `csv` de Python.

## Columnas

| Columna | Contenido |
|---|---|
| `id` | Número de fila |
| `question` | Pregunta en español |
| `type` | `ley`, `sunedu`, `utp`, `derogated`, `validity`, `cross_doc`, `out_of_scope` o `partial` |
| `expected_answer` | Respuesta esperada, en pocas líneas |
| `expected_sources` | Referencias separadas por `;`, en forma corta: `Ley 30220 art. 45`, `RENATI art. 20`, `RNGT art. 17-A`, `RCD 0003-2026 art. 3`, `UTP v13 art. 26`, `Ley 30220 Primera Disp. Compl. Final`. Si basta cualquiera de varias, se separan con ` / ` y cuentan como una sola fuente: `Ley 30220 art. 43 / Ley 30220 art. 45`. Vacío en `out_of_scope` |
| `must_say` | Términos que la respuesta debe contener, separados por ` \| ` |
| `must_not_say` | Términos que la respuesta no debe contener, separados por ` \| `; puede ir vacío |
| `verified` | Estado de la revisión manual (ver abajo) |

## Revisión manual

Cada fila se revisa contra el texto de sus fuentes:

```bash
.venv/Scripts/python -m scripts.show_source --eval 3
```

Resultado de la revisión, con la letra que se usa al revisar:

| Letra | `verified` | Significado |
|---|---|---|
| — | `pending` | Sin revisar |
| A | `approved` | Respuesta, fuentes y términos coinciden con el texto de las normas |
| B | `review` | Hay que volver a verla (por ejemplo, después de corregirla) |
| C | `error` | Algo está mal; si se conoce la corrección, se aplica y la fila pasa a `approved` o `review` |

Solo las filas `approved` cuentan para la línea base.

## Reglas del comparador

Reglas del comparador (`eval/compare.py`):

- **`must_say`:** cada término separado por ` | ` debe aparecer en la respuesta.
- **`must_not_say`:** ningún término debe aparecer.
- **Normalización antes de comparar:** sin distinguir mayúsculas ni tildes y con espacios colapsados.
- **Inicio de palabra:** un término debe empezar al inicio de una palabra (`dos` no se encuentra en "todos"),
  pero puede terminar dentro de una, para que una raíz como `cerrad` encuentre "cerrada" y "cerrado".
- **Términos con contexto:** se evitan los términos de una sola palabra corta o que ya están en la pregunta
  (`dos idiomas` en vez de `dos`; `de oficio` además de `nulidad`).
- **Cifras entre paréntesis** de los textos legales ("dos (2) semestres", "cuarenta y ocho (48) créditos"): cada
  término se busca en dos versiones de la respuesta y basta con que aparezca en una:
  1. sin la cifra: "dos semestres", "cuarenta y ocho créditos" → encuentra `dos semestres`;
  2. sin los paréntesis: "dos 2 semestres", "cuarenta y ocho 48 créditos" → encuentra `48 créditos`.

  La regla vale para todas las filas, para no tener que aflojar los términos fila por fila.
- **`expected_sources`:** se comparan con las fuentes citadas en la respuesta usando la misma resolución de
  referencias que `scripts/show_source.py`. Una fuente con alternativas (` / `) se cumple si se recupera o cita
  cualquiera de ellas, y cuenta como una sola en `retrieval_recall` y `citation_recall`.
- **Dos textos por respuesta:** `must_say` y `must_not_say` se revisan dos veces y el reporte muestra una
  columna para cada una:
  1. **respuesta completa**, tal como la ve el usuario (incluye las notas "Nota (…): …" y el aviso final que agrega
     el código);
  2. **solo el texto del LLM**, antes de que el código agregue notas y aviso.

  El aviso final fijo ("Información referencial basada en normas públicas; verifica el texto oficial vigente.")
  se excluye de las dos: es un texto constante y haría pasar siempre términos como `vigente` (fila 13).

  Así se distingue si un acierto lo logra el modelo o lo resuelve el código. Ejemplo: en la fila 11 la nota que
  agrega el código ya dice "derogado por el Artículo 6 de la RCD N° 174-2019…", así que la fila pasaría en (1)
  aunque el LLM no mencione la derogación; (2) mide si el modelo cumple la regla de decirlo.

## Set v2 (45 preguntas, congelado el 2026-12-10)

- **`v1`:** filas 1–18, sobre las que ya se ajustó el sistema. **`v2-nuevas`:** filas 19–45, que el sistema no había
  visto al congelar el set. La hoja `summary` de `eval.run` separa `v1`,
  `v2-nuevas` y total.
- **Regla:** desde el commit `freeze eval set v2 (45 questions)` solo se corrigen errores de verificación contra la
  norma. Nunca se reescribe una pregunta, una respuesta o un término porque el sistema falla.
- **Origen de las filas 19–45:** sorteo, ajustes y notas de revisión en `docs/eval-v2-sorteo.md`. El borrador
  (`questions-v2-draft.csv`, con las fuentes sorteadas) se borró al congelar; queda en el historial de git.
- **Autoría:** las preguntas v2 (19–45) y sus respuestas esperadas las redactó un LLM (Claude) a partir del texto de las
  normas, sin correr el RAG ni mirar qué recupera, con revisión humana fila por fila. Es un cambio respecto de
  `docs/plan-eval-v2.md`, que pedía que una persona escribiera las preguntas: el LLM vio los artículos al redactar, así
  que puede quedar algún sesgo de vocabulario que el chequeo de copia no detecta.

Chequeo de copia de vocabulario (avisa si una pregunta repite 4 o más palabras seguidas de un artículo fuente). La #4,
de `v1`, da un aviso conocido y no se toca:

```bash
.venv/Scripts/python -m eval.check_questions
```

## Set de nombres (16 preguntas, congelado el 2026-12-10)

`eval/questions-names.csv` prueba una sola cosa: la regla por código que responde "no cubren" cuando la pregunta
pide nombres ("¿qué universidades…?") y la respuesta no da ninguno. No forma parte del set v2 ni suma a sus
resultados.

- **8 negativas (101–108):** el nombre no está en el corpus, comprobado con búsqueda de texto.
- **8 positivas (109–116):** el nombre está en la Ley 30220; `expected_names` trae los nombres esperados.
- **División:** `split` = `dev` (para ajustar la regla) o `test` (una sola corrida final), 4 + 4 en cada mitad,
  sorteada con la semilla de `split_seed`.
- **Origen:** las redactó un LLM (Claude) sin correr el RAG y las revisó una persona. Quien ajusta la regla ya leyó
  las `test`, así que no son ciegas.
- **#110:** `must_say` reparte los 12 nombres en 3 grupos intercalados y pide uno de cada grupo, porque el formato
  no permite "3 cualesquiera de 12". Pasan 3 nombres seguidos de la lista; 3 del mismo grupo, no.
- **Criterio de adopción de la regla:** ninguna respuesta correcta borrada, al menos 3 de las 4 negativas `test` en
  "no cubren", y en las 45 filas del set v2 solo cambia la #17. Cumplido el 2026-12-10; la regla quedó activa por
  defecto (`--no-names-guard` la apaga). Las 8 `test` ya se usaron: ampliar la regla exige preguntas `test` nuevas.

## Set ciego (15 preguntas, congelado el 2026-12-10)

`eval/questions-blind.csv` (201–215) comprueba con preguntas nuevas los dos valores por defecto adoptados el
2026-12-10: `EXTRA_CAP` (fragmentos extra) y `NAMES_GUARD` (regla de nombres). No forma parte del set v2.

- **Origen:** las preguntas las redactó una sesión aislada que solo tenía el corpus (`eval/blind-draft.md`; la 204 y
  la 209 vienen de `eval/blind-draft-2.md`). Las respuestas esperadas las escribió, desde las normas, la sesión que
  ajustó el sistema, y las revisó una persona. El encargo orientaba hacia el caso "respuesta descriptiva".
- **`group`:** 5 de un artículo, 3 de dos documentos, 4 "no está" y 3 descriptivas. **#214** acepta dos respuestas.
- **`overlap`:** parecido con filas de otros sets. Alto o medio en 6: #202, #205, #207, #211, #213 y #215.

### Criterio (fijado antes de correr)

Es de **confirmación**: comprueba que los valores por defecto no empeoran. No sirve para adoptar nada nuevo.

- **Corridas:** una sola de cada configuración, en secuencia: la anterior (`--extra-cap 0 --no-names-guard`) y la
  actual. La actual guarda también el texto del modelo antes de la regla (`raw`), así que cada cambio se mide aparte.
- **Nota a mano** (✅ / ⚠️ / ❌); respuestas idénticas llevan la misma nota. Una fila gana o pierde si su nota sube o
  baja.
- **Regla de nombres:** se apaga si borra una sola respuesta correcta (✅ antes de la regla).
- **Fragmentos extra:** se quedan si no pierden más filas de las que ganan, comparando la configuración anterior con
  la actual antes de la regla.
- **Solapes:** se reporta el total y también el resultado sin las 6 filas de solape alto o medio.
- Después de correr no se cambian ni las preguntas ni el criterio.

**Resultado (2026-12-11, commit `579688b`, una corrida de cada configuración):** anterior 13 ✅ / 1 ⚠️ / 1 ❌; actual
12 / 1 / 2 (13 / 1 / 1 antes de la regla). Fragmentos extra: 0 filas ganan y 0 pierden → se quedan. Regla de nombres:
borra la #214 (✅ antes de la regla) → se apaga. Detalle en `docs/log.md` ("blind run - única").

## Tabla de experimentos (`experiments.csv`)

Resumen curado a mano de cada experimento, para la demo pública (`scripts/export_demo.py`). Mismo formato que
`questions.csv` (UTF-8 con BOM, separador `;`). Las cifras salen de `docs/log.md`, que sigue siendo la fuente de verdad.

| Columna | Contenido |
|---|---|
| `id` | Nombre corto (`exp-topk8`) |
| `date` | Fecha de la decisión |
| `name`, `change` | Qué se probó, en una línea |
| `questions` | Set sobre el que se midió |
| `metric`, `before`, `after` | Métrica y resultado antes y después |
| `decision` | `adopted`, `rejected`, `reverted` (adoptado y luego apagado), `reference` o `confirmation` |
| `log_heading` | Encabezado exacto de la entrada en `docs/log.md` (sin `## `); el exportador falla si no existe |

Solo cifras agregadas del set ciego: nunca sus preguntas, ids ni textos.
