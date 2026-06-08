import { EmptyState } from "@/components/empty-state";
import { UpdateCenterWorkspace } from "@/components/update-center-workspace";
import { fetchJournals } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function UpdateCenterPage() {
  try {
    const response = await fetchJournals();
    return <UpdateCenterWorkspace journals={response.items} />;
  } catch {
    return (
      <main className="workspace-page">
        <EmptyState
          title="暂时无法加载更新中心"
          description="请确认后端服务已启动，并且 /journals 接口可以正常访问。"
        />
      </main>
    );
  }
}

