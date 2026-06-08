import Link from "next/link";

import { EmptyState } from "@/components/empty-state";

export default function ArticleNotFoundPage() {
  return (
    <main className="workspace-page">
      <div className="detail-main-column">
        <Link className="back-link" href="/articles">
          返回论文列表
        </Link>

        <EmptyState
          title="未找到这篇论文"
          description="你访问的文章不存在，或者已经不在当前本地文献库中。"
        />
      </div>
    </main>
  );
}

