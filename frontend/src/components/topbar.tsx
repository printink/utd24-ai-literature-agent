"use client";

import { AIChatLauncher } from "@/components/ai-chat-launcher";
import { WorkspaceIcon } from "@/components/workspace-icon";

export function Topbar() {
  return (
    <header className="workspace-topbar">
      <AIChatLauncher />

      <div className="workspace-topbar__actions">
        <button aria-label="通知与更新" className="workspace-icon-button" type="button">
          <WorkspaceIcon className="workspace-icon-button__icon" name="bell" />
        </button>
        <button aria-label="个人资料与设置" className="workspace-icon-button" type="button">
          <WorkspaceIcon className="workspace-icon-button__icon" name="profile" />
        </button>
      </div>
    </header>
  );
}
