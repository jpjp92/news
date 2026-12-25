export interface SourceArticle {
  title: string;
  url: string;
}

/**
 * AI가 돌려준 기사 id(프롬프트의 1부터 시작하는 번호)로 원본 제목과 URL을 결합한다.
 * id가 없거나 범위를 벗어나거나 중복이면 다른 기사로 추측해 연결하지 않고 제외한다.
 */
export function linkSummaries<T extends { id?: number; title: string; url?: string }>(
  summaries: T[],
  sources: SourceArticle[],
): { linked: Omit<T, 'id'>[]; dropped: number } {
  const usedUrls = new Set<string>();
  const linked: Omit<T, 'id'>[] = [];

  for (const { id, ...summary } of summaries) {
    const source = Number.isInteger(id) ? sources[(id as number) - 1] : undefined;
    if (!source?.url || usedUrls.has(source.url)) continue;
    usedUrls.add(source.url);
    linked.push({ ...summary, title: source.title, url: source.url } as Omit<T, 'id'>);
  }

  return { linked, dropped: summaries.length - linked.length };
}
