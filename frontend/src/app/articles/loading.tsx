export default function ArticlesLoadingPage() {
  return (
    <main className="workspace-page">
      <section className="page-header">
        <div>
          <p className="page-header__eyebrow">研究工作台</p>
          <h1>研究文献库</h1>
          <p>正在加载文献浏览器，请稍候。</p>
        </div>
      </section>

      <section className="library-layout">
        <aside className="library-filter-panel">
          <div className="library-filter-panel__header">
            <p className="library-filter-panel__eyebrow">筛选控制台</p>
            <h2>正在准备筛选器...</h2>
            <p>工作台正在载入论文筛选和结果面板。</p>
          </div>
        </aside>

        <div className="library-results">
          <div className="workspace-empty-state">
            <h3>正在加载论文结果</h3>
            <p>系统正在获取最新的文章列表、分页信息和筛选结果。</p>
          </div>
        </div>
      </section>
    </main>
  );
}

