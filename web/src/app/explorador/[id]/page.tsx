import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { QuestionDetail } from "@/features/questions";
import { getDemoData, getQuestion } from "@/shared/data";
import { Page } from "@/shared/ui/PageTransition";

export const dynamicParams = false; // static export: only the exported questions exist

export function generateStaticParams() {
  return getDemoData().questions.map((q) => ({ id: String(q.id) }));
}

export async function generateMetadata(props: PageProps<"/explorador/[id]">): Promise<Metadata> {
  const { id } = await props.params;
  const q = getQuestion(Number(id));
  return q ? { title: `Pregunta #${q.id}`, description: q.question } : {};
}

export default async function QuestionPage(props: PageProps<"/explorador/[id]">) {
  const { id } = await props.params;
  const data = getDemoData();
  const index = data.questions.findIndex((q) => q.id === Number(id));
  if (index < 0) notFound();
  return (
    <Page>
      <QuestionDetail
      question={data.questions[index]}
      chunks={data.chunks}
      corpus={data.meta.corpus}
      generatedOn={data.meta.generated_on}
      prevId={data.questions[index - 1]?.id}
      nextId={data.questions[index + 1]?.id}
      />
    </Page>
  );
}
