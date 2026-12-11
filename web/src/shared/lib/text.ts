/** Lowercase, without accents and with collapsed spaces: "Sustentación" and "sustentacion" match. */
export function normalize(text: string): string {
  return text
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .trim();
}

/** True when every word of the query appears in the text (accent and case insensitive). */
export function matchesQuery(text: string, query: string): boolean {
  const words = normalize(query).split(" ").filter(Boolean);
  const haystack = normalize(text);
  return words.every((w) => haystack.includes(w));
}

export type AnswerBlock = { kind: "paragraph"; text: string } | { kind: "list"; items: string[] };

/** Splits an answer into paragraphs and bullet lists ("* item" lines). Plain text only: no HTML is ever rendered. */
export function answerBlocks(answer: string): AnswerBlock[] {
  const blocks: AnswerBlock[] = [];
  for (const part of answer.split(/\n\s*\n/)) {
    const lines = part.split("\n").map((l) => l.trim()).filter(Boolean);
    let list: string[] = [];
    const flush = () => {
      if (list.length) blocks.push({ kind: "list", items: list });
      list = [];
    };
    for (const line of lines) {
      const bullet = line.match(/^[*-]\s+(.*)$/);
      if (bullet) {
        list.push(bullet[1]);
      } else {
        flush();
        blocks.push({ kind: "paragraph", text: line });
      }
    }
    flush();
  }
  return blocks;
}

export function percent(part: number, total: number): string {
  return total ? `${Math.round((part / total) * 100)} %` : "—";
}

export type CitedSpan = { text: string; chunkId?: string };

const stripParens = (citation: string) => citation.replace(/^\(|\)$/g, "");

/**
 * Splits an answer line around its citations so each one can link to its fragment. `refs` are the retrieved
 * fragments in rank order: when two parts of one article share a citation, the best ranked wins.
 * Handles a single citation "(Ley 30220, art. 13)" (returned without its parentheses), a group "(A; B)", an
 * abbreviated group "(Reglamento X, art. 13; art. 25)" and a path before the citation "(RCD … > RNGT art. 28)".
 * Parentheses that name no retrieved fragment stay as plain text.
 */
export function splitCitations(line: string, refs: { citation: string; chunk_id: string }[]): CitedSpan[] {
  const byCitation = new Map<string, string>();
  for (const ref of refs) {
    const key = stripParens(ref.citation);
    if (!byCitation.has(key)) byCitation.set(key, ref.chunk_id);
  }

  const spans: CitedSpan[] = [];
  const plain = (text: string) => {
    const last = spans.at(-1);
    if (last && !last.chunkId) last.text += text;
    else if (text) spans.push({ text });
  };

  for (const piece of line.split(/(\([^()]+\))/)) {
    if (!/^\(.+\)$/.test(piece)) {
      plain(piece);
      continue;
    }
    let norm = ""; // "Reglamento X" of the previous part, for "art. 25" alone
    const parts = stripParens(piece)
      .split("; ")
      .map((text) => {
        const full = text.startsWith("art. ") && norm ? `${norm}, ${text}` : text;
        norm = full.split(", art. ")[0];
        return { text, chunkId: byCitation.get(full) ?? byCitation.get(full.split(" > ").at(-1)!) };
      });
    if (parts.length === 1 && parts[0].chunkId) {
      spans.push(parts[0]);
    } else if (parts.some((p) => p.chunkId)) {
      plain("(");
      parts.forEach((p, i) => {
        if (i) plain("; ");
        if (p.chunkId) spans.push(p);
        else plain(p.text);
      });
      plain(")");
    } else {
      plain(piece);
    }
  }
  return spans;
}
