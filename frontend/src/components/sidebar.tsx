"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { WorkspaceIcon } from "@/components/workspace-icon";
import { workspaceNavItems } from "@/lib/workspace-navigation";

function isActive(pathname: string, href: string): boolean {
  if (href === "/") {
    return pathname === "/" || pathname === "/dashboard";
  }

  return pathname === href || pathname.startsWith(`${href}/`);
}

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="workspace-sidebar">
      <div className="workspace-sidebar__brand">
        <div className="workspace-sidebar__logo">U</div>
        <div>
          <p className="workspace-sidebar__name">UTD24 Daily</p>
          <p className="workspace-sidebar__caption">UTD文献阅读平台</p>
        </div>
      </div>

      <nav aria-label="研究工作流导航" className="workspace-sidebar__nav">
        {workspaceNavItems.map((item) => {
          const active = isActive(pathname, item.href);

          return (
            <Link
              key={item.href}
              className={`workspace-sidebar__link ${active ? "workspace-sidebar__link--active" : ""}`}
              href={item.href}
            >
              <WorkspaceIcon className="workspace-sidebar__icon" name={item.icon} />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="workspace-sidebar__footer">
        <div className="workspace-sidebar__agent">
          <div className="workspace-sidebar__agent-avatar">AI</div>
          <div>
            <p className="workspace-sidebar__agent-name">研究 Agent</p>
            <p className="workspace-sidebar__agent-status">UTD24 Daily</p>
          </div>
        </div>
        <Link className="workspace-sidebar__settings" href="/settings">
          <WorkspaceIcon className="workspace-sidebar__icon" name="settings" />
          <span>工作台设置</span>
        </Link>
      </div>
    </aside>
  );
}

