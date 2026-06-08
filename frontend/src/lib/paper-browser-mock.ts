export const researchFieldOptions = [
  "",
  "Accounting",
  "Finance",
  "Information Systems",
  "Marketing",
  "Management",
  "Operations",
  "General",
  "General/Strategy",
];

export const sortOptions = [
  { value: "latest", label: "最新发布" },
  { value: "saved", label: "已收藏优先" },
] as const;

export function getArticleSort(sort: string | undefined): string {
  return sortOptions.some((item) => item.value === sort) ? (sort as string) : "latest";
}

export function buildFilterResetHref(filters: Record<string, string | undefined>, basePath: string, preserveSavedOnly = false): string {
  const params = new URLSearchParams();

  if (filters.page_size) {
    params.set("page_size", filters.page_size);
  }
  if (preserveSavedOnly && filters.saved_only) {
    params.set("saved_only", filters.saved_only);
  }

  return params.toString() ? `${basePath}?${params.toString()}` : basePath;
}
