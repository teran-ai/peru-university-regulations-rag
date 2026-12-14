export const site = {
  name: "RAG de normativa universitaria peruana",
  shortName: "RAG normativa PE",
  description:
    "Demo de un RAG local y evaluado sobre la Ley Universitaria, SUNEDU y un reglamento de grados: respuestas con citas exactas, fragmentos recuperados y la evaluación completa.",
  /** Public address: social networks need absolute links to the share image. */
  url: "https://rag-normativa-universitaria.vercel.app",
  repoUrl: "https://github.com/teran-ai/peru-university-regulations-rag",
  // Set to false if the repo ever goes private again: the link would be a 404 for visitors.
  repoPublic: true,
  portfolioUrl: "https://carlosteran.vercel.app",
  author: "Carlos Terán",
} as const;

export const nav = [
  { href: "/", label: "Inicio" },
  { href: "/explorador/", label: "Explorador" },
  { href: "/evaluacion/", label: "Evaluación" },
  { href: "/como-funciona/", label: "Cómo funciona" },
] as const;
