"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { ApiError, deleteArticle, updateArticleMetadata } from "@/lib/api";
import type { ArticleDetail } from "@/lib/types";

type ArticleManagementPanelProps = {
  article: ArticleDetail;
};

const copy = {
  updated: "论文元数据已更新，页面内容已同步刷新。",
  saveError: "保存失败，请稍后重试。",
  deleteError: "删除失败，请稍后重试。",
  deleteConfirm: "确认删除这篇论文吗？删除后将从本地数据库中移除。\n\n此操作不可撤销。",
  abstractLabel: "手动补全摘要",
  abstractPlaceholder: "如果外部元数据没有提供摘要，可以在这里手动补充。",
  saving: "保存中...",
  save: "保存修改",
  deleting: "删除中...",
  delete: "删除论文",
};

export function ArticleManagementPanel({ article }: ArticleManagementPanelProps) {
  const router = useRouter();
  const [abstract, setAbstract] = useState(article.abstract ?? "");
  const [isSaving, setIsSaving] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [message, setMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");

  async function handleSave() {
    setIsSaving(true);
    setErrorMessage("");
    setMessage("");
    try {
      await updateArticleMetadata(article.article_id, {
        abstract,
      });
      setMessage(copy.updated);
      router.refresh();
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorMessage(error.message);
      } else {
        setErrorMessage(copy.saveError);
      }
    } finally {
      setIsSaving(false);
    }
  }

  async function handleDelete() {
    const confirmed = window.confirm(copy.deleteConfirm);
    if (!confirmed) {
      return;
    }

    setIsDeleting(true);
    setErrorMessage("");
    setMessage("");
    try {
      await deleteArticle(article.article_id);
      router.push("/articles");
      router.refresh();
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorMessage(error.message);
      } else {
        setErrorMessage(copy.deleteError);
      }
      setIsDeleting(false);
    }
  }

  return (
    <div className="article-editor-panel">
      <div className="article-editor-panel__field">
        <label htmlFor="manual-abstract">{copy.abstractLabel}</label>
        <textarea
          id="manual-abstract"
          onChange={(event) => setAbstract(event.target.value)}
          placeholder={copy.abstractPlaceholder}
          rows={8}
          value={abstract}
        />
      </div>

      <div className="article-editor-panel__actions">
        <button className="action-button action-button--primary" disabled={isSaving || isDeleting} onClick={handleSave} type="button">
          {isSaving ? copy.saving : copy.save}
        </button>
        <button className="action-button action-button--ghost" disabled={isSaving || isDeleting} onClick={handleDelete} type="button">
          {isDeleting ? copy.deleting : copy.delete}
        </button>
      </div>

      {message ? <p className="update-status update-status--success">{message}</p> : null}
      {errorMessage ? <p className="update-status update-status--error">{errorMessage}</p> : null}
    </div>
  );
}
