type BadgeTone =
  | "default"
  | "accent"
  | "muted"
  | "field-accounting"
  | "field-finance"
  | "field-information-systems"
  | "field-marketing"
  | "field-management"
  | "field-operations"
  | "field-general"
  | "field-general-strategy";

type BadgeProps = {
  children: React.ReactNode;
  tone?: BadgeTone;
  className?: string;
};

export function Badge({ children, tone = "default", className = "" }: BadgeProps) {
  return <span className={`workspace-badge workspace-badge--${tone} ${className}`.trim()}>{children}</span>;
}
