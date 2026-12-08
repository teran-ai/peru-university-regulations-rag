# Plan: set de evaluación v2 (de 18 a 45 preguntas)

Propuesta, sin implementar. Objetivo: que las decisiones de los experimentos dejen de depender de 1–2 filas.
Con 18 preguntas, un cambio de prompt de 5 líneas movió la #17 de ✅ a ❌ y de vuelta (exp-rules), y no se pudo
separar el efecto del ruido.

## 1. Distribución por tipo

| Tipo | Hoy | v2 | Nuevas | Por qué |
|---|---|---|---|---|
| `ley` | 2 | 5 | +3 | Requisitos y definiciones de la Ley 30220 que hoy no se miden (doctorado, segunda especialidad, títulos). Son la parte que el sistema ya hace bien: sirven de control para detectar regresiones. |
| `sunedu` | 6 | 7 | +1 | Ya es el tipo más cubierto. Solo se agrega un caso del RENATI fuera de los artículos 8, 12 y 20–22. |
| `utp` | 2 | 5 | +3 | Tres temas de la UTP sin cubrir (sustentación, jurado, plazos internos). Además miden que la UTP no se presente como regla general. |
| `cross_doc` | 2 | **9** | **+7** | Es donde fallamos (#1: 2 de 4 fuentes). Se cubren combinaciones distintas: ley + UTP, SUNEDU + UTP, ley + SUNEDU y tres documentos. Al menos 3 preguntas necesitan 3 o más fuentes, para medir el top-8. |
| `derogated` | 2 | 4 | +2 | Dos de las 9 disposiciones derogadas del RENATI que aún no se usan (la única derogada de la Ley 30220 ya es la #12). Una se pregunta por número y otra por tema, sin nombrar el artículo. Prueban la regla 8 del prompt y la nota que agrega el código. |
| `validity` | 2 | 5 | +3 | Artículos del RNGT modificados por la RCD 0003-2026: una pregunta que da por vigente el texto anterior, una sobre su entrada en vigencia diferida y otra sobre un artículo que la RCD no tocó. El documento trampa (UTP v05) no está ingerido, porque no se encontró la v05 real (`docs/sources.md`); sus preguntas se agregan solo si aparece. |
| `out_of_scope` | 1 | **6** | **+5** | Es el otro punto débil (#17), y una sola fila no mide nada. Son cinco subtipos, uno por fila: (a) tema ajeno al corpus; (b) un dato concreto que no está (una lista o nombres); (c) una cifra que no está (un costo o un monto); (d) otra universidad; (e) un tema vecino con texto relacionado en el corpus, pero que no responde la pregunta, que es el caso difícil. |
| `partial` | 1 | 4 | +3 | Mide la regla 4 (responder una parte y decir qué falta) y que la regla de "no cubren" no se coma las respuestas parciales. |
| **Total** | **18** | **45** | **+27** | |

- `cross_doc` + `out_of_scope` pasan de 3 a 15 filas, un tercio del set.
- Ningún tipo queda con una sola fila.

## 2. Método de verificación (el mismo de las 18)

1. Por cada fila nueva, Claude redacta `expected_answer`, `expected_sources`, `must_say` y `must_not_say` **solo a
   partir del texto de la norma** (`scripts.show_source`), sin correr el RAG. Las filas entran con
   `verified=pending`.
2. Tú revisas fila por fila con:
   ```bash
   .venv/Scripts/python -m scripts.show_source --eval N
   ```
   y respondes "N A / N B / N C" (A = `approved`, B = `review`, C = `error`, con la corrección si la tienes).
   Claude escribe el CSV con el módulo `csv` (BOM, `;`); nunca desde Excel. Un commit por lote de unas 10 filas.
3. Lista de chequeo por fila:
   - cada dato de `expected_answer` está en el texto de alguna fuente esperada;
   - las fuentes están vigentes (salvo en `derogated` y `validity`, donde la vigencia es justamente lo que se
     pregunta);
   - cada término de `must_say` aparece en la fuente (o en su variante de cifras) y **no** en la pregunta, y la
     pregunta realmente lo pide (lección de la #6: un término no debe exigir más que la pregunta);
   - en `out_of_scope`, Claude busca las palabras clave en `data/processed/chunks.jsonl` y te muestra que no
     están (o que solo hay texto vecino, en el subtipo (e));
   - en `partial`, la parte que falta se confirma con la misma búsqueda.
4. Antes de congelar el set, un chequeo sin LLM: todas las `expected_sources` resuelven a chunks
   (`eval/compare.check` falla si alguna no existe).

## 3. Cómo evitar el sesgo

- **El set se escribe antes de mirar el sistema.** Mientras se escribe y verifica el set v2, no se corre `ask.py`
  ni `eval.run` sobre las preguntas nuevas. Se congela con un commit (`eval v2 frozen`); después de ese commit
  solo se corrigen errores de verificación, nunca se reescribe una pregunta porque el sistema falla.
- **Artículos elegidos al azar, no a mano.** Para `ley`, `sunedu`, `utp`, `derogated` y `partial`, un script fuera
  del repo sortea artículos candidatos (semilla fija) dentro de cada documento. Se descartan solo los que no tienen
  contenido normativo. Así no se eligen, sin querer, los artículos que el sistema encuentra fácil.
- **Para `cross_doc`:** primero un mapa de temas que atraviesan documentos (requisitos de grado, registro,
  repositorio, nulidad y cancelación, plazos, idioma), escrito desde las normas. Luego una pregunta por tema.
- **Las preguntas las escribes tú**, en lenguaje de estudiante o egresado, no con el vocabulario del artículo: el
  problema real del sistema es la distancia de vocabulario (#1). Chequeo automático: ninguna pregunta copia una
  secuencia de 4 o más palabras del artículo que responde.
- **La distribución es esta, fijada antes de escribir.** No se agregan filas después para "cubrir" un fallo que
  apareció en una corrida.
- **Dos subconjuntos en todos los reportes:** `v1` (las 18, sobre las que ya ajustamos el sistema) y `v2-nuevas`
  (las 27 que el sistema nunca vio). Si una mejora solo aparece en `v1`, es sobreajuste.

## 4. Repeticiones y tiempo

- **Lo que sabemos:** con temperatura 0 y seed 42 en un solo proceso, casi todas las repeticiones salen idénticas,
  pero no todas (#1 cambió de texto en las repeticiones de exp-topk8 y exp-rules). El ruido grande no es el
  muestreo: es la **sensibilidad a la redacción** del prompt (exp-rules).
- **Propuesta: un piso de ruido medido una vez,** sobre la línea base (top-8):
  1. **3 corridas completas** con la configuración por defecto: miden la variación entre corridas iguales;
  2. **1 corrida con el prompt perturbado de forma neutra** (por ejemplo, la regla 11 reescrita con otras palabras,
     sin cambiar su sentido): mide cuántas filas cambian solo por la redacción.
- **Las corridas van siempre en secuencia, nunca en paralelo:** una sola corrida contra Ollama a la vez. Con
  peticiones concurrentes Ollama pierde el determinismo (exp-enrich: 17 chunks distintos con temperatura 0 y la
  misma seed), y el piso de ruido mediría eso en vez de la variación real.
- **Regla de decisión:** un experimento cuenta como mejora si cambia más filas, y en la dirección buena, que el
  piso de ruido, y si la calificación manual lo confirma.
- **Experimentos normales:** 1 corrida + las 2 repeticiones automáticas en las filas que fallan (como hoy).
- **Tiempo de máquina** (medido en exp-topk8: 160 s de pared para 18 preguntas, ~9 s por pregunta con carga del
  modelo y repeticiones):
  - una corrida de 45: **~7 min**;
  - piso de ruido (3 corridas + 1 perturbada): **~25 min**.
- **Tiempo de calificación manual** (el costo real): ~1,5 min por fila, así que las 45 la primera vez son **~70
  min**. Después, solo las filas cambiadas. `--suggest-from` sirve cuando k no cambia (con otro k no sugiere nada).

## 5. Plan por días

Bloques de Foco IA: 7:30–10:15 y 11:00–14:00 (mar–vie), más 16:30–17:30 jueves y viernes. Lo que no entre en un
bloque pasa al siguiente; importa más el orden que la hora.

| Día | Bloque | Qué | Quién | Sale |
|---|---|---|---|---|
| **Mié 9/12** | 7:30–10:15 | Mapa de temas para `cross_doc`; sorteo de artículos candidatos por tipo; lista de subtipos de `out_of_scope` | Claude propone, tú eliges | Lista de 27 temas o artículos |
| | 11:00–14:00 | Escribes las 27 preguntas (solo la pregunta y el tipo) | Tú | 27 preguntas en borrador |
| **Jue 10/12** | 7:30–10:15 | Claude redacta respuestas, fuentes y términos desde la norma (~30 min); tú verificas las filas 19–32 (A/B/C) | Claude + tú | Lote 1 verificado, commit |
| | 11:00–14:00 | Verificas las filas 33–45 y corriges las C | Tú + Claude | Lote 2 verificado, commit |
| | 16:30–17:30 | Chequeo de referencias y de copia de vocabulario; margen para las B pendientes. **Set congelado** | Claude + tú | `eval v2 frozen`, commit |
| **Vie 11/12** | 7:30–7:40 | Corrida base (~7 min), sola | Claude | Corrida base lista para calificar |
| | 7:40–10:15 | Calificas la corrida base (~70 min, 45 filas). Mientras, las 3 corridas restantes (2 iguales y la perturbada) corren **una tras otra, nunca en paralelo** (~20 min) | Tú calificas; Claude corre | Calificación terminada; piso de ruido listo hacia las 8:00 |
| | 11:00–13:40 | Revisión de las filas dudosas; Claude compara contra el piso de ruido y prepara la entrada en `docs/log.md` (totales por tipo, piso de ruido, `v1` vs `v2-nuevas`) y los cambios en `eval/README.md` y el playbook. **Calificación cerrada antes de las 13:40** | Tú + Claude | Línea base v2, commits |
| | 13:40–14:00 y 16:30–17:30 | Tarjetas de Anki e informe semanal de prompts (fuera de este plan) | Tú | — |

Mientras dure el plan no se corre ningún experimento. El siguiente de la lista ("no cubren" por código, #17) se
mide ya sobre las 45 preguntas.
