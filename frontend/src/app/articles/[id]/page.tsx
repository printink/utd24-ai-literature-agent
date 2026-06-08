import { notFound } from "next/navigation";

import { ArticleDetailView } from "@/components/article-detail-view";
import { EmptyState } from "@/components/empty-state";
import { ApiError, fetchArticleDetail } from "@/lib/api";

export const dynamic = "force-dynamic";

type ArticleDetailPageProps = {
  params: Promise<{
    id: string;
  }>;
};

export default async function ArticleDetailPage({ params }: ArticleDetailPageProps) {
  const { id } = await params;

  try {
    const article = await fetchArticleDetail(id);

    return (
      <main className="workspace-page">
        <ArticleDetailView article={article} />
      </main>
    );
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      notFound();
    }

    return (
      <main className="workspace-page">
        <EmptyState
          title="暂时无法加载论文详情"
          description="请确认后端服务已启动，并检查当前文章记录是否存在。"
        />
      </main>
    );
  }
}

