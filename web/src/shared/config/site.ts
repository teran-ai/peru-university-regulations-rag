export const site = {
  name: "RAG de normativa universitaria peruana",
  shortName: "RAG normativa PE",
  description:
    "Demo de un RAG local y evaluado sobre la Ley Universitaria, SUNEDU y un reglamento de grados: respuestas con citas exactas, fragmentos recuperados y la evaluación completa.",
  repoUrl: "https://github.com/teran-ai/peru-university-regulations-rag",
  portfolioUrl: "https://carlosteran.vercel.app",
  author: "Carlos Terán",
} as const;

export const nav = [
  { href: "/", label: "Inicio" },
  { href: "/explorador/", label: "Explorador" },
  { href: "/evaluacion/", label: "Evaluación" },
  { href: "/como-funciona/", label: "Cómo funciona" },
] as const;
