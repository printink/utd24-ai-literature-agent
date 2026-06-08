import { DashboardPage } from "@/components/dashboard-page";
import { EmptyState } from "@/components/empty-state";
import { fetchDashboardOverview } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function DashboardRoutePage() {
  try {
    const overview = await fetchDashboardOverview();
    return <DashboardPage overview={overview} />;
  } catch {
    return (
      <main className="workspace-page">
        <EmptyState title="暂时无法加载研究总览" description="请确认后端服务已启动，并检查 /dashboard/overview 接口是否可访问。" />
      </main>
    );
  }
}
