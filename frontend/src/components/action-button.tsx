import Link from "next/link";

type ActionButtonProps = {
  label: string;
  href?: string;
  variant?: "primary" | "secondary" | "ghost";
  disabled?: boolean;
  type?: "button" | "submit";
  target?: "_blank" | "_self";
  rel?: string;
  onClick?: () => void;
};

export function ActionButton({
  label,
  href,
  variant = "secondary",
  disabled = false,
  type = "button",
  target,
  rel,
  onClick,
}: ActionButtonProps) {
  const className = `action-button action-button--${variant} ${disabled ? "action-button--disabled" : ""}`.trim();

  if (href) {
    return (
      <Link className={className} href={href} rel={rel} target={target}>
        {label}
      </Link>
    );
  }

  return (
    <button className={className} disabled={disabled} onClick={onClick} type={type}>
      {label}
    </button>
  );
}

