import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import type { QuestionSummary } from "../model";
import { QuestionExplorer } from "./QuestionExplorer";

const items: QuestionSummary[] = [
  { id: 9, question: "¿Cuántos idiomas pide la UTP?", type: "utp", segment: "v1", verdict: "ok", docs: ["UTP"] },
  { id: 30, question: "¿Puedo reclamar la nota de sustentación?", type: "utp", segment: "v2-nuevas", verdict: "fail", docs: ["UTP"] },
];

describe("QuestionExplorer", () => {
  it("filters the list as the user types and announces the count", async () => {
    render(<QuestionExplorer items={items} docs={["UTP"]} />);
    await userEvent.type(screen.getByRole("searchbox", { name: "Buscar" }), "sustentacion");
    expect(screen.getByText("1 de 2 preguntas")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /reclamar la nota/ })).toHaveAttribute("href", expect.stringMatching(/^\/explorador\/30\/?$/));
  });

  it("shows an empty state and clears the filters", async () => {
    render(<QuestionExplorer items={items} docs={["UTP"]} />);
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Calificación" }), "partial");
    expect(screen.getByText("Ninguna pregunta coincide con los filtros.")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Limpiar filtros" }));
    expect(screen.getAllByRole("link")).toHaveLength(2);
  });
});
