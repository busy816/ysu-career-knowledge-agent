import { useCallback, useState } from "react";
import clsx from "clsx";

import { ChatKitPanel } from "./ChatKitPanel";
import { DocumentPreviewModal } from "./DocumentPreviewModal";
import { KnowledgeDocumentsPanel } from "./KnowledgeDocumentsPanel";
import { ThemeToggle } from "./ThemeToggle";
import type { KnowledgeDocument } from "../hooks/useKnowledgeDocuments";
import { useKnowledgeDocuments } from "../hooks/useKnowledgeDocuments";
import { useThreadCitations } from "../hooks/useThreadCitations";
import type { ColorScheme } from "../hooks/useColorScheme";

type HomeProps = {
  scheme: ColorScheme;
  onThemeChange: (scheme: ColorScheme) => void;
};

export default function Home({ scheme, onThemeChange }: HomeProps) {
  const [selectedDocument, setSelectedDocument] = useState<KnowledgeDocument | null>(null);
  const [threadId, setThreadId] = useState<string | null>(null);

  const {
    documents,
    loading: loadingDocuments,
    error: documentsError,
  } = useKnowledgeDocuments();

  const {
    citations,
    activeDocumentIds,
    loading: loadingCitations,
    error: citationsError,
    refresh: refreshCitations,
  } = useThreadCitations(threadId);

  const containerClass = clsx(
    "min-h-screen bg-gradient-to-br transition-colors duration-300",
    scheme === "dark"
      ? "from-slate-950 via-emerald-950/70 to-slate-900 text-slate-100"
      : "from-emerald-50 via-white to-amber-50 text-slate-900",
  );

  const handleDocumentSelect = useCallback((document: KnowledgeDocument) => {
    setSelectedDocument(document);
  }, []);

  const handleClosePreview = useCallback(() => {
    setSelectedDocument(null);
  }, []);

  const handleThreadChange = useCallback((nextThreadId: string | null) => {
    setThreadId(nextThreadId);
  }, []);

  const handleResponseCompleted = useCallback(() => {
    void refreshCitations();
  }, [refreshCitations]);

  return (
    <div className={containerClass}>
      <div className="mx-auto flex min-h-screen w-full max-w-6xl flex-col gap-8 px-6 py-8 lg:h-screen lg:max-h-screen lg:py-10">
        <header className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-3">
            <p className="text-sm font-semibold uppercase tracking-[0.24em] text-emerald-700 dark:text-emerald-300">
              YSU Career Intelligence
            </p>
            <h1 className="text-3xl font-semibold sm:text-4xl">
              燕大生涯智库 Agent
            </h1>
            <p className="max-w-3xl text-sm text-slate-600 dark:text-slate-300">
              面向就业与课程资料的证据优先助手。系统会检索有效资料、检查来源时效，
              并在回答中保留可核验引用；证据不足时会明确拒答或建议人工确认。
            </p>
            <div className="flex flex-wrap gap-2 pt-1 text-xs font-medium">
              <span className="rounded-full bg-emerald-100 px-3 py-1 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-100">
                来源分级
              </span>
              <span className="rounded-full bg-amber-100 px-3 py-1 text-amber-800 dark:bg-amber-900/60 dark:text-amber-100">
                时效检查
              </span>
              <span className="rounded-full bg-sky-100 px-3 py-1 text-sky-800 dark:bg-sky-900/60 dark:text-sky-100">
                引用可追溯
              </span>
            </div>
          </div>
          <ThemeToggle value={scheme} onChange={onThemeChange} />
        </header>

        <div className="grid flex-1 grid-cols-1 gap-8 lg:h-[calc(100vh-260px)] lg:grid-cols-[minmax(320px,380px)_1fr] lg:items-stretch xl:grid-cols-[minmax(360px,420px)_1fr]">
          <section className="flex flex-1 flex-col overflow-hidden rounded-3xl bg-white/80 shadow-[0_45px_90px_-45px_rgba(15,23,42,0.6)] ring-1 ring-slate-200/60 backdrop-blur dark:bg-slate-900/70 dark:shadow-[0_45px_90px_-45px_rgba(15,23,42,0.85)] dark:ring-slate-800/60">
            <div className="flex flex-1">
              <ChatKitPanel
                theme={scheme}
                onThreadChange={handleThreadChange}
                onResponseCompleted={handleResponseCompleted}
              />
            </div>
          </section>

          <section className="flex flex-1 flex-col overflow-hidden">
            <KnowledgeDocumentsPanel
              documents={documents}
              activeDocumentIds={activeDocumentIds}
              citations={citations}
              loadingDocuments={loadingDocuments}
              loadingCitations={loadingCitations}
              documentsError={documentsError}
              citationsError={citationsError}
              onSelectDocument={handleDocumentSelect}
            />
          </section>
        </div>
      </div>

      <DocumentPreviewModal document={selectedDocument} onClose={handleClosePreview} />
    </div>
  );
}
