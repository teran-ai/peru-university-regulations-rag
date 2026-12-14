# Sitio de la demo

[English version](README.md) · [README del proyecto](../README.es.md)

Sitio público del [RAG de normativa universitaria peruana](../README.es.md): las preguntas de evaluación con las
respuestas del sistema, sus citas, los fragmentos recuperados y la calificación manual.

**<https://rag-normativa-universitaria.vercel.app>**

[![Detalle de una pregunta: respuesta con su cita, calificación manual y fuentes](../docs/img/web-question.png)](https://rag-normativa-universitaria.vercel.app/explorador/30/)

El sitio es totalmente estático. Las respuestas se generaron antes, con el RAG corriendo en local: aquí no se consulta
ningún modelo y no hay backend, base de datos ni variables de entorno. El porqué está en el
[ADR 0001](../docs/adr/0001-static-demo-with-pregenerated-answers.md).

## Páginas

| Ruta                | Contenido                                                                                                    |
| ------------------- | ------------------------------------------------------------------------------------------------------------ |
| `/`                 | Cifras clave, el problema de vocabulario que resuelve el RAG, el stack y el corpus con sus enlaces oficiales |
| `/explorador/`      | Las 45 preguntas, con búsqueda y filtros por tipo, norma citada y calificación                               |
| `/explorador/[id]/` | Una pregunta: respuesta con citas enlazadas, fragmentos en orden, controles y respuesta esperada             |
| `/evaluacion/`      | Metodología, resultados y todos los experimentos, incluidos los descartados                                  |
| `/como-funciona/`   | El pipeline, de los PDF a la respuesta                                                                       |

## Inicio rápido

Requisitos: Node.js 24.15 o superior (o 22.22.2 o superior dentro de la 22) y pnpm 11. No hacen falta Python, Ollama ni
una GPU. El build descarga las tipografías de Google Fonts, así que necesita conexión a internet.

```bash
cd web
pnpm install
pnpm dev          # http://localhost:3000
```

| Comando          | Qué hace                                                              |
| ---------------- | --------------------------------------------------------------------- |
| `pnpm dev`       | Servidor de desarrollo                                                |
| `pnpm build`     | Valida `data/` y escribe el sitio estático en `out/`                  |
| `pnpm preview`   | Sirve `out/` en local (primero `pnpm build`)                          |
| `pnpm typecheck` | Genera los tipos de rutas y ejecuta TypeScript                        |
| `pnpm lint`      | ESLint                                                                |
| `pnpm test`      | Vitest; para un solo archivo: `pnpm test src/shared/lib/text.test.ts` |
| `pnpm format`    | Prettier                                                              |

## Stack

Next.js 16 (App Router, `output: 'export'`), React 19, TypeScript, Tailwind CSS 4, Zod 4, Vitest y Testing Library.

## Datos

```
RAG local ──► scripts/export_demo.py ──► web/data/*.json ──► validación con Zod ──► páginas estáticas
(Ollama)      (raíz del repo)            (versionados)       (en el build)          (out/)
```

| Archivo            | Contenido                                                                        |
| ------------------ | -------------------------------------------------------------------------------- |
| `meta.json`        | Fecha, commit, modelos y configuración de la exportación; corpus                 |
| `questions.json`   | Preguntas, respuestas, citas, fragmentos recuperados, controles y calificaciones |
| `chunks.json`      | Texto y metadatos de los fragmentos que usan las preguntas                       |
| `evaluation.json`  | Resultados por set y por tipo                                                    |
| `experiments.json` | Experimentos con su antes, después y decisión                                    |

**Nunca edites estos archivos a mano.** Se regeneran desde la raíz del repo, con Ollama activo y el índice construido:

```bash
.venv/Scripts/python -m scripts.export_demo           # responde las 45 preguntas, una por una
.venv/Scripts/python -m scripts.export_demo --check   # solo valida web/data/, sin Ollama
```

- **Contrato:** `src/shared/data/schema.ts` refleja lo que escribe el exportador; los dos se cambian juntos. Si un archivo
  no cumple el contrato o los datos no son coherentes entre sí, falla el build.
- **Calificaciones:** una respuesta conserva su calificación manual solo si es idéntica a la que se calificó; si no,
  aparece como pendiente de calificar.
- **Lo que nunca se publica:** las preguntas del set ciego y del set de nombres (lo comprueba
  `tests/test_export_demo.py`). Del reglamento de la UTP solo se muestran extractos, porque prohíbe su reproducción.

## Imagen al compartir e iconos

`src/app/opengraph-image.png`, `apple-icon.png` y `favicon.ico` son archivos generados. Si cambian el título, las fuentes
o el corpus, se vuelven a crear así (requiere Google Chrome y conexión para las fuentes web):

```bash
node scripts/brand-images.mjs
```

`brand/` guarda los archivos del logo TERÁN, copiados tal cual del portafolio.

## Arquitectura

```
src/
├── app/          rutas: páginas delgadas que cargan los datos y muestran una feature
├── features/     overview · questions · evaluation · pipeline
└── shared/
    ├── data/     esquemas Zod y carga; el único código que lee data/*.json
    ├── ui/       sistema de diseño: navegación, pie, tema, tarjetas, insignias
    ├── lib/      funciones puras
    └── config/   nombre del sitio, enlaces y navegación
```

- **Dependencias:** `app → features → shared`. Una feature se importa solo por su `index.ts`.
- **Componentes de servidor por defecto:** los datos se leen durante el build. Los componentes de cliente son solo para
  interacción y reciben únicamente los datos que necesitan.
- **Diseño:** los colores son tokens de `src/app/globals.css`. El tema oscuro es el predeterminado; si el visitante elige
  el claro, se guarda en su navegador.
- **Accesibilidad:** contraste AA, navegación con teclado, y ningún estado se comunica solo con color.
- **Idioma:** los textos del sitio están en español; el código, en inglés.

Las reglas completas para contribuir están en [`CLAUDE.md`](CLAUDE.md).

## Despliegue

El sitio está en Vercel, con **Root Directory = `web`** y sin variables de entorno. Como `out/` es HTML, CSS y JavaScript
estático, también funciona en cualquier hosting estático, servido desde la raíz del dominio.

El enlace a GitHub del pie de página está oculto mientras el repo sea privado; se activa con `repoPublic` en
`src/shared/config/site.ts`.

Antes de publicar un cambio: `pnpm typecheck`, `pnpm lint`, `pnpm test` y `pnpm build` deben pasar, y las páginas se
revisan a 390 px y 1280 px de ancho.

## Licencia

Código bajo la [licencia MIT](../LICENSE). Los textos normativos de `data/` pertenecen a sus emisores y no están
cubiertos por la licencia MIT ([`NOTICE`](../NOTICE)): son fragmentos citados con fines de evaluación, cada uno con su fuente.
