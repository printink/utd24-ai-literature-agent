import type { Metadata } from "next";

import { WorkspaceShell } from "@/components/workspace-shell";
import "katex/dist/katex.min.css";
import "./globals.css";

export const metadata: Metadata = {
  title: "UTD24 Daily",
  description: "UTD24 Daily 本地 AI 文献研究工作台，用于浏览论文、管理阅读流程与构建研究收藏。",
};

type RootLayoutProps = Readonly<{
  children: React.ReactNode;
}>;

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="zh-CN">
      <body>
        <WorkspaceShell>{children}</WorkspaceShell>
      </body>
    </html>
  );
}
