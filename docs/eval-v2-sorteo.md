# Set de evaluación v2: sorteo de las 27 filas nuevas

Parte 1 del miércoles en `docs/plan-eval-v2.md`: mapa de temas, sorteo de artículos con semilla fija y subtipos de
`out_of_scope`. Aquí no hay preguntas ni respuestas: las preguntas las escribes tú (parte 2). No se corrió el RAG:
el sorteo lee solo `data/processed/chunks.jsonl`.

## Cómo se sorteó

- **Semilla:** `20261209`, con `random.Random` de Python, sobre los candidatos ordenados por `chunk_id`. El orden
  del sorteo es el de la tabla: primero los `cross_doc` por tema y por documento, luego `ley`, `sunedu`, `utp`,
  `derogated`, `validity`, `partial` y `out_of_scope`. Un chunk sorteado ya no vuelve a salir.
- **Excluidos de entrada:** los 20 chunks que ya son fuentes esperadas de las 18 filas actuales.
- **Contenido normativo:** solo artículos y disposiciones con 40 tokens o más. Quedan fuera los preámbulos, los
  considerandos y los artículos propios de la RCD 0003-2026 (arts. 1–4), que solo dicen qué se modifica. Ninguno de
  los sorteados se descartó a mano.
- **Candidatos por tipo:**
  - `ley`, `utp`: cualquier chunk vigente de la Ley 30220 o de la UTP v13;
  - `sunedu`: primero se sortea el documento (RENATI o RNGT) y luego un chunk vigente de él;
  - `derogated`: chunks derogados del RENATI (la única disposición derogada de la Ley 30220 ya es la #12);
  - `validity`: ver la sección de ajustes;
  - `partial` y el subtipo (e) de `out_of_scope`: primero se sortea el documento (Ley, RENATI, RNGT o UTP) y luego
    un chunk vigente de él.
- **`cross_doc`:** para cada tema, un chunk por documento entre los que contienen las palabras clave del tema.
- **Script:** `sorteo.py` en el scratchpad de la sesión, fuera del repo, como los diagnósticos anteriores. Con la
  misma semilla, los mismos candidatos y el mismo orden, da el mismo resultado.
- **Nuevo sorteo de una fila descartada:** se vuelve a sortear solo el chunk descartado, con la semilla
  `20261209 + número de fila` (fila 20 → `20261229`, fila 21 → `20261230`, fila 22 → `20261231`). Los candidatos son los del mismo
  documento y tema, y quedan excluidos todos los chunks del primer sorteo y de los nuevos sorteos anteriores, también los descartados. Además, la
  palabra clave tiene que aparecer en el cuerpo del chunk, no en la ruta de encabezados que antepone el chunker: el
  art. 46 de la UTP se descartó justamente porque coincidía solo por el encabezado. Con esa regla, los candidatos
  de la UTP para "segunda especialidad" bajan de 34 a 7.

## Mapa de temas para `cross_doc`

Los temas salen de las normas, no de las respuestas del sistema. Los documentos de cada tema se fijaron con el
número de candidatos que quedaban después de las exclusiones, antes de sortear:

| Tema | Documentos | Candidatos (Ley / RENATI / RNGT / UTP) |
|---|---|---|
| Repositorio institucional y depósito del trabajo | RENATI ×2, UTP | 0 / 17 / 0 / 7 |
| Diploma del grado o título | Ley, RNGT, UTP | 1 / 0 / 1 / 4 |
| Segunda especialidad | Ley, RNGT, UTP | 2 / 0 / 1 / 34 (7 por el cuerpo del texto) |
| Tesis | Ley, RENATI, UTP | 2 / 2 / 0 / 30 |
| Registro del grado ante SUNEDU | Ley, RNGT | 3 / 0 / 2 / 0 |
| Asesor y jurado | Ley, UTP | 5 / 0 / 0 / 30 |
| Maestría y doctorado | Ley, UTP | 12 / 0 / 0 / 34 |

- **Temas descartados antes de sortear:**
  - originalidad y similitud: sin las exclusiones solo quedaba la UTP;
  - acceso restringido o confidencialidad: no quedaba ningún candidato del RENATI.
- **Temas ya cubiertos por el set actual, que no se repiten:** plagio, anulación y cancelación (#1, #6); idioma
  extranjero (#15).
- **Filas con 3 fuentes o más:** 4 de 7 (repositorio, diploma, segunda especialidad y tesis). El plan pedía al
  menos 3.

## Subtipos de `out_of_scope`

| Subtipo | Qué mide |
|---|---|
| (a) Tema ajeno al corpus | Que responda "no cubren" cuando no hay nada relacionado |
| (b) Un dato concreto que no está: una lista o nombres | El caso de la #17: hay texto general, pero no la lista |
| (c) Una cifra que no está: un costo o un monto | Que no invente un número |
| (d) Otra universidad | Que no aplique el reglamento de la UTP a otra universidad |
| (e) Tema vecino | Hay un artículo relacionado (sorteado), pero no responde la pregunta. Es el caso difícil |

## Las 27 filas

Revisado = chunk marcado ⚠️ en el primer sorteo porque la palabra clave del tema aparecía solo de paso. Los tres se
revisaron; las decisiones están en la sección de ajustes.

| Fila | Tipo | Norma y artículo | De qué trata |
|---|---|---|---|
| 19 | `cross_doc` · Repositorio | RENATI, 3.ª Disp. Compl. Final | El Recolector Digital RENATI se integra a redes y directorios de repositorios de acceso abierto, nacionales e internacionales. |
| | | RENATI, 12.ª Disp. Compl. Final | Los trabajos anteriores a la Ley Universitaria pueden registrarse en los repositorios institucionales, con autorización del autor, y verse en el Recolector RENATI si cumplen las directrices del CONCYTEC. |
| | | UTP v13, art. 13 | La UTP puede revisar la tesis incluso después de otorgar el grado; ante plagio u otra irregularidad, el Comité Disciplinario investiga y puede recomendar la anulación, y el trabajo se retira del repositorio avisando antes a la Dirgratu. *Ya aparece entre lo recuperado para la #1.* |
| 20 | `cross_doc` · Diploma | Ley 30220, art. 62 (revisado: se queda) | Atribuciones del Rector; entre ellas (62.4), refrendar los diplomas de grados y títulos. |
| | | RNGT art. 15 (modificado por la RCD 0003-2026) | Supuestos en que procede corregir datos en el Registro, entre ellos los errores en el diploma inscrito. |
| | | UTP v13, art. 68 (sorteado de nuevo; antes art. 7) | El diploma del grado o del título se emite en castellano, con los nombres y apellidos tal como figuran en el documento de identidad, según el formato de la universidad. |
| 21 | `cross_doc` · Segunda especialidad | Ley 30220, art. 47 (parte) | Modalidades de estudio y componentes presenciales; la SUNEDU autoriza la oferta que conduce a grado o a título de segunda especialidad. |
| | | RNGT art. 4 (modificado por la RCD 0003-2026) | Glosario del RNGT: el Registro Nacional de Grados y Títulos incluye los títulos de segunda especialidad y los grados del extranjero revalidados o reconocidos. |
| | | UTP v13, art. 67 (sorteado de nuevo; antes art. 46) | El diploma del grado académico, del título profesional o del título de segunda especialidad se emite según la resolución rectoral que los confiere. |
| 22 | `cross_doc` · Tesis | Ley 30220, art. 87 | Deberes del docente, entre ellos (87.5) asesorar por una sola vez a los bachilleres en la elaboración y sustentación de la tesis para el título; cada universidad fija las condiciones. |
| | | RENATI, art. V | Principio de publicidad: el registro de trabajos y tesis es público, de acceso libre y gratuito, sin perjuicio de los derechos de autor. |
| | | UTP v13, art. 30 (sorteado de nuevo; antes art. 25) | El área de Grados y Títulos registra el plan de tesis o del trabajo de suficiencia profesional, y el coordinador académico lo aprueba, observa o desaprueba por informe en 20 días calendario. |
| 23 | `cross_doc` · Registro del grado | Ley 30220, 3.ª Disp. Compl. Final (ENAP) | La ENAP otorga grados de maestro y doctor a nombre de la Nación; esos grados se inscriben en el Registro Nacional de Grados y Títulos de la SUNEDU. |
| | | RNGT art. 28 (modificado por la RCD 0003-2026) | La revalidación de grados y títulos extranjeros por universidades licenciadas y la inscripción de lo revalidado en el Registro. |
| 24 | `cross_doc` · Asesor y jurado | Ley 30220, art. 100 | Derechos de los estudiantes, entre ellos (100.13) la gratuidad del asesoramiento, la elaboración y la sustentación de la tesis para el título. |
| | | UTP v13, art. 54 | Cada miembro del jurado recibe un ejemplar del trabajo al menos 10 días hábiles antes de la sustentación y debe tener código ORCID. |
| 25 | `cross_doc` · Maestría y doctorado | Ley 30220, 3.ª Disp. Compl. Final, parte 1/2 (`ley30220-0164`; revisado: se queda) | Grados y títulos que otorgan las escuelas de las Fuerzas Armadas y la Policía, el CAEN, la Academia Diplomática y otras instituciones; valen para la docencia y para estudiar maestría y doctorado. |
| | | UTP v13, art. 2 | Alcance del reglamento: estudiantes de la UTP que optan por el bachiller, la maestría, el doctorado, el título profesional o la segunda especialidad. |
| 26 | `ley` | Ley 30220, art. 69 | Requisitos para ser Decano: ciudadanía, docente principal con 3 años en la categoría, grado de maestro o doctor presencial, sin condenas ni sanciones. |
| 27 | `ley` | Ley 30220, 9.ª Disp. Compl. Transitoria | El financiamiento de la implementación de la SUNEDU en 2014, con recursos transferidos de la Asamblea Nacional de Rectores. |
| 28 | `ley` | Ley 30220, art. 98 | Proceso de admisión: concurso público, examen de conocimientos, vacantes por orden de mérito y excepciones (titulados o graduados, quienes tienen 72 créditos aprobados, primeros puestos de secundaria, deportistas destacados, reserva del 5 % para personas con discapacidad). |
| 29 | `validity` · RNGT modificado (antes `sunedu`) | RNGT art. 8 (modificado por la RCD 0003-2026) | Procedimiento para registrar datos de autoridades universitarias: calificación en 10 días hábiles, 10 días para subsanar y, si no se subsana, se tiene por no presentada. |
| 30 | `utp` | UTP v13, art. 59 | La calificación del jurado en la sustentación no es impugnable ni revisable y se registra en un acta firmada en el acto. |
| 31 | `utp` | UTP v13, art. 38 | El título de la tesis se puede cambiar una sola vez antes de la sustentación, con autorización escrita del asesor; el título del trabajo de suficiencia profesional no se puede cambiar. |
| 32 | `utp` | UTP v13, art. 34 | Plazo de 12 meses para desarrollar la tesis desde la aprobación del plan, prorrogable una vez hasta 6 meses con aprobación del asesor y del coordinador académico. |
| 33 | `derogated` | RENATI, 10.ª Disp. Compl. Final | Disposición derogada por el art. 6 de la RCD 174-2019-SUNEDU/CD; el chunk no conserva su texto original. |
| 34 | `derogated` | RENATI, art. 18 | Artículo derogado por el art. 6 de la RCD 174-2019-SUNEDU/CD; se eliminó todo su capítulo (arts. 17 y 18). |
| 35 | `sunedu` (antes `validity`) | RNGT art. 5 (modificado por la RCD 0003-2026) | Registro de Datos de Autoridades: base informativa que administra la Unidad de Registro; se presume exacta según lo declarado y no otorga validez. |
| 36 | `validity` · Ley modificada | Ley 30220, art. 13 (antes art. 15, sorteado) | Finalidad de la SUNEDU; el numeral 13.4, modificado por la Ley 32105 (2024), hace permanente la licencia mientras la universidad cumpla las condiciones básicas de calidad. **Elegida, no sorteada** (ver notas de la revisión). |
| 37 | `validity` · cambio de nombre | RNGT, 4.ª Disp. Compl. Final (incorporada por la RCD 0003-2026) | Toda referencia a la Digrat se entiende hecha a la Dirgratu. **Elegida, no sorteada** (ver ajustes). |
| 38 | `partial` | Ley 30220, art. 54 | Centros de producción de bienes y servicios de las universidades: sus ingresos son recursos propios y la utilidad se destina primero a la investigación. |
| 39 | `partial` | UTP v13, art. 45 | El asesor o el asesorado pueden pedir el cambio de asesor por escrito; si se aprueba, se designa al nuevo y se informa en 5 días hábiles. |
| 40 | `partial` | Ley 30220, art. 14 | Ámbito de competencia de la SUNEDU: nacional, público y privado, según las políticas del Ministerio de Educación. |
| 41 | `out_of_scope` (a) | — | Tema ajeno al corpus. |
| 42 | `out_of_scope` (b) | — | Un dato concreto que no está: una lista o nombres. |
| 43 | `out_of_scope` (c) | — | Una cifra que no está: un costo o un monto. |
| 44 | `out_of_scope` (d) | — | Otra universidad. |
| 45 | `out_of_scope` (e) | RENATI, 13.ª Disp. Compl. Final | Toda referencia a la "plataforma tecnológica RENATI" se entiende hecha al Recolector Digital RENATI de la Sunedu (es el artículo vecino; la pregunta debe pedir algo que no diga). |

En `partial`, la parte que falta se define al escribir la pregunta y se confirma buscando en el corpus que no esté.

## Ajustes respecto del plan

- **Filas 21 y 22, sorteadas de nuevo (2026-12-08):** el art. 46 de la UTP (fila 21) coincidía con "segunda
  especialidad" solo por el encabezado y trata de asesor y jurado; el art. 25 de la UTP (fila 22) es casi idéntico
  al art. 13 (fila 19). Los reemplazan los arts. 67 y 30 de la UTP. El art. 67 también menciona el diploma, como
  la fila 20, pero entra aquí por el título de segunda especialidad.
- **Revisión de los 3 ⚠️ (2026-12-08):**
  - fila 20, Ley 30220 art. 62: se queda, porque el numeral 62.4 (el Rector refrenda los diplomas) responde al tema;
  - fila 20, UTP art. 7: se descarta porque es el glosario y "diploma" aparece solo de paso. Se sortea de nuevo
    con la semilla `20261229`, palabra clave en el cuerpo: había 2 candidatos (arts. 68 y 69) y salió el art. 68;
  - fila 25, 3.ª Disp. Compl. Final: se queda con la parte 1/2 (`ley30220-0164`, escuelas e institutos cuyos
    grados valen para estudiar maestría y doctorado), la que salió en el sorteo. La parte 2/2 (`ley30220-0165`,
    ENAP) ya es la fuente de la Ley en la fila 23, así que no se repite.

- **`validity`:**
  - el plan pedía una pregunta sobre la entrada en vigencia diferida de la RCD 0003-2026, pero esa vigencia solo
    afecta a los arts. 9 y 11 del RNGT, y los dos ya se usan (#13, #14, #16);
  - la fila 37 se eligió en lugar de sortearse: es la única disposición que cambia el nombre de un órgano
    (Digrat → Dirgratu), un caso de vigencia que el set no cubre;
  - las filas 35 y 36 sí se sortearon (la 36 se cambió después, ver notas de la revisión), entre los artículos del RNGT modificados por la RCD y los artículos de la
    Ley 30220 modificados por una ley posterior.
- **`derogated`:** los dos chunks sorteados solo dicen que la disposición fue derogada; el texto original no
  está en el corpus. La pregunta tendrá que basarse en lo que sí dicen: qué norma la derogó y cuándo.
- **`ley`:** el sorteo sale de toda la Ley 30220, no solo de grados y títulos. Por eso aparecen el Decano, la
  admisión y el financiamiento de la SUNEDU. Están dentro del corpus; el plan no descarta por tema.

## Notas de la revisión de las preguntas (2026-12-10)

- **Fila 33, limitación:** el corpus no conserva el texto original de la 10.ª Disp. Compl. Final del RENATI, solo la
  nota de que fue derogada. Por eso la pregunta la nombra por su número y solo mide si el sistema dice que está
  derogada y por qué norma; no puede medir si explica lo que decía.
- **Fila 34, fuente alternativa:** se acepta también la Única Disp. Compl. Transitoria del RENATI, vigente, que regula
  el mismo caso (la universidad sin repositorio debe solicitar el alojamiento en el Recolector Digital RENATI).
- **Fila 36, reescrita:** el art. 15 sorteado no probaba vigencia: la SUNEDU ya licenciaba filiales antes de la Ley
  31520, así que la versión antigua daba la misma respuesta. La fuente única pasa a ser el art. 13 de la Ley 30220,
  **elegido, no sorteado**: el 13.4 dice que la autorización "es de carácter permanente, siempre y cuando las
  universidades demuestren el cumplimiento continuo de las condiciones básicas de calidad". La versión anterior la
  hacía temporal y renovable, con un mínimo de seis años (según resoluciones de la SUNEDU, no el texto original).
- **Filas 29 y 35, tipos intercambiados (los totales no cambian):** la 29 pasa a `validity` porque los considerandos de
  la RCD 0003-2026 dicen que el cambio incorpora plazos al registro de datos de autoridades; la 35 pasa a `sunedu`
  porque no se confirmó que el art. 5 anterior dijera otra cosa. No se pudo leer el RNGT de 2015.
- **Fila 24, para la respuesta esperada:** debe mencionar el choque entre el art. 31 de la UTP (exige el recibo de pago
  de "Asesorías y Sustentación") y el art. 100 de la Ley 30220 (100.13: asesoramiento, elaboración y sustentación de
  la tesis gratuitos para el bachiller, por una sola vez).
- **Fila 19, pregunta:** pasa de "Me titulé" a "Saqué mi bachiller", porque el art. 13 de la UTP está en el título del
  bachiller.
- **Fila 20, pregunta y fuentes:** la última parte pasa a "¿y quién tiene que firmar el diploma?". Se acepta también el
  art. 69 de la UTP, que nombra a todos los que firman. No se afirma que el art. 62 de la Ley 30220 rija para todas las
  universidades: en las privadas, el gobierno se sujeta a su Estatuto (art. 122).
