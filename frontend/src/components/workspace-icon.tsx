type WorkspaceIconProps = {
  name:
    | "dashboard"
    | "papers"
    | "bookmark"
    | "collections"
    | "history"
    | "spark"
    | "calendar"
    | "sync"
    | "settings"
    | "search"
    | "bell"
    | "profile";
  className?: string;
};

function StrokeIcon({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth="1.8"
      viewBox="0 0 24 24"
    >
      {children}
    </svg>
  );
}

export function WorkspaceIcon({ name, className }: WorkspaceIconProps) {
  switch (name) {
    case "dashboard":
      return (
        <StrokeIcon className={className}>
          <rect height="8" rx="2" width="8" x="3" y="3" />
          <rect height="5" rx="2" width="8" x="13" y="3" />
          <rect height="11" rx="2" width="8" x="13" y="10" />
          <rect height="8" rx="2" width="8" x="3" y="13" />
        </StrokeIcon>
      );
    case "papers":
      return (
        <StrokeIcon className={className}>
          <path d="M7 3h8l4 4v14H7z" />
          <path d="M15 3v4h4" />
          <path d="M10 12h6" />
          <path d="M10 16h6" />
        </StrokeIcon>
      );
    case "bookmark":
      return (
        <StrokeIcon className={className}>
          <path d="M6 4h12v16l-6-4-6 4z" />
        </StrokeIcon>
      );
    case "collections":
      return (
        <StrokeIcon className={className}>
          <path d="M4 7h16" />
          <path d="M4 12h16" />
          <path d="M4 17h10" />
          <rect height="16" rx="3" width="18" x="3" y="4" />
        </StrokeIcon>
      );
    case "history":
      return (
        <StrokeIcon className={className}>
          <path d="M4 12a8 8 0 1 0 2.3-5.7" />
          <path d="M4 4v5h5" />
          <path d="M12 8v5l3 2" />
        </StrokeIcon>
      );
    case "spark":
      return (
        <StrokeIcon className={className}>
          <path d="m12 3 1.7 4.8L18 9.5l-4.3 1.7L12 16l-1.7-4.8L6 9.5l4.3-1.7z" />
        </StrokeIcon>
      );
    case "calendar":
      return (
        <StrokeIcon className={className}>
          <rect height="16" rx="3" width="18" x="3" y="5" />
          <path d="M8 3v4" />
          <path d="M16 3v4" />
          <path d="M3 10h18" />
        </StrokeIcon>
      );
    case "sync":
      return (
        <StrokeIcon className={className}>
          <path d="M20 6v5h-5" />
          <path d="M4 18v-5h5" />
          <path d="M7 7a7 7 0 0 1 11-1" />
          <path d="M17 17a7 7 0 0 1-11 1" />
        </StrokeIcon>
      );
    case "settings":
      return (
        <StrokeIcon className={className}>
          <path d="M12 3v3" />
          <path d="M12 18v3" />
          <path d="M3 12h3" />
          <path d="M18 12h3" />
          <circle cx="12" cy="12" r="4" />
        </StrokeIcon>
      );
    case "search":
      return (
        <StrokeIcon className={className}>
          <circle cx="11" cy="11" r="6" />
          <path d="m20 20-3.5-3.5" />
        </StrokeIcon>
      );
    case "bell":
      return (
        <StrokeIcon className={className}>
          <path d="M15 17H5.5a1.5 1.5 0 0 1-1.2-2.4l1.2-1.6V9a6.5 6.5 0 1 1 13 0v4l1.2 1.6A1.5 1.5 0 0 1 18.5 17H17" />
          <path d="M10 20a2 2 0 0 0 4 0" />
        </StrokeIcon>
      );
    case "profile":
      return (
        <StrokeIcon className={className}>
          <circle cx="12" cy="8" r="4" />
          <path d="M4 20a8 8 0 0 1 16 0" />
        </StrokeIcon>
      );
    default:
      return null;
  }
}
