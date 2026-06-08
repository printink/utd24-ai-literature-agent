import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { SettingsForm } from "@/components/settings-form";
import { fetchAISettings } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function SettingsPage() {
  try {
    const settings = await fetchAISettings();

    return (
      <main className="workspace-page">
        <PageHeader
          title="AI 设置"
          description="配置硅基流动 API 与分析 Prompt，统一控制标题翻译和论文结构化分析。"
        />
        <SettingsForm initialSettings={settings} />
      </main>
    );
  } catch {
    return (
      <main className="workspace-page">
        <PageHeader
          title="AI 设置"
          description="配置硅基流动 API 与分析 Prompt，统一控制标题翻译和论文结构化分析。"
        />
        <EmptyState
          title="暂时无法加载 AI 设置"
          description="请确认后端服务已启动，并检查 /settings/ai 接口是否可访问。"
        />
      </main>
    );
  }
}
