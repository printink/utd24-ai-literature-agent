export type HomeEntry = {
  title: string;
  description: string;
  href: string;
};

export const homeEntries: HomeEntry[] = [
  {
    title: "浏览论文",
    description: "按期刊、年份与主题浏览已入库文献，快速定位感兴趣的研究。",
    href: "/articles",
  },
  {
    title: "每日推荐",
    description: "查看每日推荐入口，后续可用于发现值得优先阅读的经典与新作。",
    href: "/daily-picks",
  },
  {
    title: "更新文献库",
    description: "进入更新中心，后续可接入增量同步、抓取与本地刷新流程。",
    href: "/update-center",
  },
];
