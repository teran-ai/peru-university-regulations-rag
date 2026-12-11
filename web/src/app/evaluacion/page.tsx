import type { Metadata } from "next";

import { Evaluation } from "@/features/evaluation";
import { getDemoData } from "@/shared/data";
import { PageHeader } from "@/shared/ui";
import { Page } from "@/shared/ui/PageTransition";

export const metadata: Metadata = {
  title: "Evaluación",
  description: "Metodología, resultados y experimentos del RAG, incluidos los descartados.",
};

export default function EvaluationPage() {
  return (
    <Page>
      <PageHeader
        eyebrow="Metodología · resultados · experimentos"
        title={
          <>
            Evaluado <em>a mano</em>
          </>
        }
        lead="Cómo se midió el sistema, qué resultado da la configuración actual y qué se probó en el camino, también lo que no funcionó."
      />
      <Evaluation data={getDemoData()} />
    </Page>
  );
}
