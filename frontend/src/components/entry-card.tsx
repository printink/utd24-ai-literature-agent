import Link from "next/link";

type EntryCardProps = {
  title: string;
  description: string;
  href?: string;
};

export function EntryCard({ title, description, href = "#" }: EntryCardProps) {
  return (
    <Link className="entry-card" href={href}>
      <div>
        <span className="entry-card__label">快捷入口</span>
        <h2>{title}</h2>
        <p>{description}</p>
      </div>
      <div className="entry-card__footer">进入页面</div>
    </Link>
  );
}
