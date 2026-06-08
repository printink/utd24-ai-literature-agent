import { Sidebar } from "@/components/sidebar";
import { Topbar } from "@/components/topbar";

type WorkspaceShellProps = {
  children: React.ReactNode;
};

export function WorkspaceShell({ children }: WorkspaceShellProps) {
  return (
    <div className="workspace-shell">
      <Sidebar />
      <div className="workspace-main">
        <Topbar />
        <div className="workspace-content">{children}</div>
      </div>
    </div>
  );
}
