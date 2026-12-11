import type { Metadata } from "next";

import { QuestionExplorer, toSummaries } from "@/features/questions";
import { getDemoData } from "@/shared/data";
import { PageHeader, PregeneratedNotice } from "@/shared/ui";
import { Page } from "@/shared/ui/PageTransition";

export const metadata: Metadata = {
  title: "Explorador",
  description: "Las 45 preguntas de evaluación con la respuesta del RAG, sus citas y los fragmentos recuperados.",
};

export default function ExplorerPage() {
  const data = getDemoData();
  const items = toSummaries(data);
  const docs = [...new Set(items.flatMap((q) => q.docs))].sort();
  return (
    <Page>
      <PageHeader
        title="Explorador de preguntas"
        lead="Las 45 preguntas del set de desarrollo, escritas como las haría un estudiante. Abre una para ver la respuesta, las citas y los fragmentos que recuperó el sistema."
      />
      <div className="mb-6">
        <PregeneratedNotice date={data.meta.generated_on} />
      </div>
      <QuestionExplorer items={items} docs={docs} />
    </Page>
  );
}
