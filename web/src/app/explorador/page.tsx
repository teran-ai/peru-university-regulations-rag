import type { Metadata } from "next";

import { QuestionExplorer, toSummaries } from "@/features/questions";
import { getDemoData } from "@/shared/data";
import { PageHeader, PregeneratedNotice, VerdictBar } from "@/shared/ui";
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
        eyebrow="Set de desarrollo · 45 preguntas"
        title={
          <>
            Explorador de <em>preguntas</em>
          </>
        }
        lead="Escritas como las haría un estudiante. Abre una para ver la respuesta, sus citas resaltadas y el ranking de fragmentos que recuperó el sistema."
      />
      <div className="mb-8 grid gap-6">
        <VerdictBar label="Calificación manual de las 45" tally={data.evaluation.development} emphasis />
        <PregeneratedNotice date={data.meta.generated_on} />
      </div>
      <QuestionExplorer items={items} docs={docs} />
    </Page>
  );
}
