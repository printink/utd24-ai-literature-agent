export default function ArticleDetailLoading() {
  return (
    <main className="workspace-page">
      <div className="detail-workspace">
        <section className="detail-main-column">
          <div className="detail-breadcrumbs">
            <span className="back-link">返回论文列表</span>
            <span className="detail-breadcrumbs__divider">/</span>
            <span className="detail-breadcrumbs__current">论文详情</span>
          </div>

          <div className="detail-hero-card">
            <div className="detail-hero-card__title">
              <h1>正在加载论文详情...</h1>
              <p>正在读取原始文献信息和研究助手面板内容，请稍候。</p>
            </div>
          </div>
        </section>

        <aside className="insight-panel">
          <div className="workspace-empty-state">
            <h3>正在准备 AI Insight Panel</h3>
            <p>系统正在获取摘要、元数据以及可用的 AI 分析结果。</p>
          </div>
        </aside>
      </div>
    </main>
  );
}

