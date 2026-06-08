"use client";

import { useState, useTransition } from "react";
import { useRouter } from "next/navigation";

import { ApiError, saveArticle, unsaveArticle } from "@/lib/api";

type SaveArticleButtonProps = {
  articleId: number;
  initialSaved: boolean;
  variant?: "secondary" | "ghost";
  onSavedChange?: (saved: boolean) => void;
};

export function SaveArticleButton({
  articleId,
  initialSaved,
  variant = "ghost",
  onSavedChange,
}: SaveArticleButtonProps) {
  const router = useRouter();
  const [saved, setSaved] = useState(initialSaved);
  const [isPending, startTransition] = useTransition();

  return (
    <button
      className={`action-button action-button--${variant} ${saved ? "action-button--active" : ""}`}
      disabled={isPending}
      onClick={() => {
        startTransition(async () => {
          try {
            const response = saved ? await unsaveArticle(articleId) : await saveArticle(articleId);
            setSaved(response.saved);
            onSavedChange?.(response.saved);
            router.refresh();
          } catch (error) {
            if (error instanceof ApiError) {
              console.error(error.message);
              return;
            }
            console.error("Failed to update save state", error);
          }
        });
      }}
      type="button"
    >
      {isPending ? "保存中..." : saved ? "已收藏" : "收藏"}
    </button>
  );
}
