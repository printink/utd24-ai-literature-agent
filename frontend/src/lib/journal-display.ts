export type FieldTone =
  | "field-accounting"
  | "field-finance"
  | "field-information-systems"
  | "field-marketing"
  | "field-management"
  | "field-operations"
  | "field-general"
  | "field-general-strategy";

export function getFieldBadgeTone(field: string | null | undefined): FieldTone | "muted" {
  switch ((field ?? "").trim()) {
    case "Accounting":
      return "field-accounting";
    case "Finance":
      return "field-finance";
    case "Information Systems":
      return "field-information-systems";
    case "Marketing":
      return "field-marketing";
    case "Management":
      return "field-management";
    case "Operations":
      return "field-operations";
    case "General":
      return "field-general";
    case "General/Strategy":
      return "field-general-strategy";
    default:
      return "muted";
  }
}

export function getJournalFieldTags(primary?: string | null, secondary?: string | null): string[] {
  return [primary, secondary].filter((value): value is string => Boolean(value && value.trim()));
}

export function formatJournalIssueBadge(year?: number | null, volume?: string | null, issue?: string | null): string {
  const yearLabel = year ? String(year) : "年份待补充";
  const volumeLabel = volume ? `卷 ${volume}` : "卷待补充";
  const issueLabel = issue ? `期 ${issue}` : "期待补充";
  return `${yearLabel} ${volumeLabel} / ${issueLabel}`;
}
