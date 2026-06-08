import { ActionButton } from "@/components/action-button";

type PageHeaderProps = {
  title: string;
  description: string;
  actionLabel?: string;
  actions?: React.ReactNode;
  eyebrow?: string;
};

export function PageHeader({
  title,
  description,
  actionLabel,
  actions,
  eyebrow = "研究工作台",
}: PageHeaderProps) {
  return (
    <div className="page-header">
      <div>
        <p className="page-header__eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {actions ? <div className="page-header__actions">{actions}</div> : null}
      {!actions && actionLabel ? <ActionButton label={actionLabel} variant="primary" /> : null}
    </div>
  );
}

