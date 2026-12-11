import type { Metadata } from "next";

import { Pipeline } from "@/features/pipeline";
import { getDemoData } from "@/shared/data";
import { PageHeader } from "@/shared/ui";
import { Page } from "@/shared/ui/PageTransition";

export const metadata: Metadata = {
  title: "Cómo funciona",
  description: "El pipeline del RAG: ingesta, embeddings, top-8, reranker, tope por documento, LLM y citas.",
};

export default function HowItWorksPage() {
  return (
    <Page>
      <PageHeader
        eyebrow="Pipeline · 100 % local"
        title={
          <>
            Cómo <em>funciona</em>
          </>
        }
        lead="De los PDF oficiales a una respuesta con citas exactas, todo en una computadora local."
      />
      <Pipeline meta={getDemoData().meta} />
    </Page>
  );
}
