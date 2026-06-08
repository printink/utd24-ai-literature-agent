"use client";

import { useState, useTransition } from "react";
import { useRouter } from "next/navigation";

import { ApiError, translateArticleTitle } from "@/lib/api";

type TranslateTitleButtonProps = {
  articleId: number;
  initialTranslatedTitle?: string | null;
};

const copy = {
  idle: "AI翻译标题",
  retry: "重新翻译标题",
  pending: "翻译中...",
};

export function TranslateTitleButton({ articleId, initialTranslatedTitle }: TranslateTitleButtonProps) {
  const router = useRouter();
  const [translatedTitle, setTranslatedTitle] = useState(initialTranslatedTitle ?? null);
  const [isPending, startTransition] = useTransition();

  return (
    <button
      className="paper-card__translate-button"
      disabled={isPending}
      onClick={() => {
        startTransition(async () => {
          try {
            const response = await translateArticleTitle(articleId);
            setTranslatedTitle(response.translated_title ?? null);
            router.refresh();
          } catch (error) {
            if (error instanceof ApiError) {
              console.error(error.message);
              return;
            }
            console.error("Failed to translate article title", error);
          }
        });
      }}
      type="button"
    >
      {isPending ? copy.pending : translatedTitle ? copy.retry : copy.idle}
    </button>
  );
}
