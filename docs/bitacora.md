# Bitácora por día

Resumen de cada día de trabajo: qué se hizo, qué se decidió y qué quedó pendiente. Las cifras y el detalle de cada
experimento están en [`log.md`](log.md); los prompts completos y las lecciones, en la sección 6 del
[playbook](playbook.es.md).

## Miércoles 9/12 (según el plan) · Escritura del set v2

**Fechas reales:** el plan ponía esta parte el miércoles. El sorteo de artículos se adelantó al martes 8/12; según git,
lo de abajo se hizo el jueves 10/12, de 07:42 a 07:57. No hay commits del 9/12.

- **Plantilla y chequeo:** `eval/questions-v2-draft.csv` con las 27 filas sorteadas y la pregunta vacía (`e07b1ac`), y
  `eval/check_questions.py`, que avisa si una pregunta copia 4 o más palabras seguidas de su fuente (`701d780`).
- **Redacción:** las 27 preguntas las escribió un LLM desde las normas, con voz de estudiante y evitando el vocabulario
  del artículo; las revisó una persona (`b4d3464`). Chequeo de copia: 0 avisos.
- **Cambio de plan:** las iba a escribir el autor del proyecto, pero no es especialista en derecho universitario. El
  costo es un posible sesgo de vocabulario, anotado en `eval/README.md`.
- **Ajustes de la revisión** (`e0ac675`; detalle en [`eval-v2-sorteo.md`](eval-v2-sorteo.md)):
  - #36: no probaba vigencia. Se aprobaron fuentes alternativas, pero enseguida se reescribió sobre la licencia
    permanente, con una sola fuente: Ley 30220 art. 13 (numeral 13.4, modificado por la Ley 32105);
  - #29 y #35: intercambian tipos; la #29 pasa a `validity` y la #35 a `sunedu`;
  - #34: acepta como alternativa la Única Disposición Complementaria Transitoria del RENATI;
  - #33: se queda, aunque el corpus no conserva el texto derogado y solo mide si el sistema dice que está derogado.

## Jueves 10/12 · Verificación, línea base y experimentos

- **Verificación:** respuestas esperadas escritas solo desde las normas y revisadas con A/B/C en dos lotes (19–31 y
  32–45). Se corrigieron la #19 (pregunta), la #20 (pregunta y respuesta) y la #33 (`must_say`).
- **Set v2 congelado** con 45 preguntas (`582c0da`), antes de que el sistema viera las nuevas. Desde ahí solo se corrige
  contra la norma.
- **Corrida base y ruido:** controles automáticos 15/18 en `v1`, 14/27 en `v2-nuevas` y 29/45 en total. Tres corridas
  idénticas: 0 filas cambian; con el prompt neutro, una fila cambia de resultado. De ahí la regla: adoptar solo con 3
  filas netas o más, confirmadas a mano.
- **Diagnóstico:** faltan 12 fuentes en 10 filas: 3 por el tope por documento, 4 cerca (puestos 9 a 20) y 5 lejos (una en
  el puesto 27 y 4 fuera de los 50 candidatos). La mezcla de tipos no explica la caída.
- **Base calificada a mano: 32/9/4** (✅/⚠️/❌). Dos criterios: "no cubren" cuando el dato sí está es un fallo, y
  respuestas idénticas llevan la misma nota.

| Experimento | Resultado | Decisión |
|---|---|---|
| `exp-cap` (tope 6 o sin tope) | 45 de 59 fuentes, igual que con tope 4 | Descartado sin usar el LLM |
| `exp-extra` (hasta 2 fragmentos más) | 34/8/3, +2 netas | No adoptado, prometedor |
| Regla de nombres (set propio de 16) | Dev 8/8, test 8/8 | Pasa a la corrida conjunta |
| `exp-extra` + regla de nombres | **35/8/2**, +3 netas, 0 pérdidas | **Adoptados por defecto** |

- **Advertencia de sobreajuste:** las dos ideas salieron de mirar estas 45 filas y la ganancia es justo la mínima.
- **Set ciego de 15 preguntas** (`eval/questions-blind.csv`, `1437b6c`): las escribió una sesión aislada. Dos se
  reemplazaron por repetir casi por completo filas del set v2 (ahora son la 204 y la 209).
- **Criterio fijado antes de correr:** es de confirmación (no empeorar), no de adopción. Detalle en `eval/README.md`.
- **Pendiente:** la corrida única del set ciego con la configuración anterior y la actual, prevista para el viernes
  11/12, y su calificación a mano.

## Lunes 14/12 · Publicación y cierre

- **Repo público:** antes se revisó el historial (sin secretos ni PDF) y los textos de terceros: el reglamento de la UTP
  prohíbe la reproducción y los `.xlsx` de las corridas lo citan.
- **Decisiones:** los `.xlsx` siguen versionados como evidencia de las notas (`verdicts.csv` queda como resumen sin
  texto); no se reescribe el historial; `LICENSE` queda con el texto MIT exacto y la nota de terceros pasa a `NOTICE`.
- **Corpus reproducible:** `scripts/fetch_sources.py` baja los PDF oficiales y verifica su sha256; la RCD 0003-2026
  sigue siendo manual.
- **Demo:** el enlace a GitHub del pie ya está activo; desplegada en Vercel y comprobada (el enlace responde 200).
- **Estado final:** desarrollo 34 ✅ / 8 ⚠️ / 3 ❌ de 45; set ciego 13 / 1 / 1 de 15 (una corrida, ya consumido).
- **Pasa a "next steps"** (sección nueva de los README): #204 (vocabulario), #208 (metadatos), encabezados en inglés del
  RNGT, UTP v05, set ciego nuevo fuera de git, descarga manual de la RCD y la dependencia de `export_demo` de los
  `.xlsx`.
- **Base para el próximo proyecto:** fase 16 agregada a [`base-proyectos-rag.md`](base-proyectos-rag.md).
