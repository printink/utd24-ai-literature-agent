export const dashboardMock = {
  stats: [
    {
      label: "已跟踪期刊",
      value: "24",
      note: "核心 UTD24 期刊集已接入，适合持续浏览与课程研究。",
    },
    {
      label: "库内论文",
      value: "6",
      note: "当前库内保留真实抓取文献，后续可继续通过更新中心增量补充。",
    },
    {
      label: "本周新增",
      value: "6",
      note: "最新一次更新已写入 MIS Quarterly 2025 年第 1 期真实文献。",
    },
    {
      label: "AI 分析结果",
      value: "0",
      note: "结构化 AI 分析区域已预留，等待后续真实分析能力接入。",
    },
  ],
  highlight: {
    title: "The Critical Challenge of using Large-Scale Digital Experiment Platforms for Scientific Discovery",
    journal: "MIS Quarterly",
    year: "2025",
    abstractPreview:
      "这是一篇关注大规模数字实验平台如何影响科学发现有效性的论文，适合作为数字平台实验设计与方法论阅读入口。",
    reason:
      "今天值得优先阅读，因为它同时连接了数字实验、平台治理和研究设计有效性，适合管理学与信息系统研究生做方法意识训练。",
    primaryHref: "/articles/7",
  },
  quickActions: [
    {
      label: "浏览",
      title: "查看全部论文",
      description: "进入完整文献库，按期刊、年份与主题检索，并打开论文详情页。",
      href: "/articles",
    },
    {
      label: "推荐",
      title: "查看每日精选",
      description: "进入每日精选入口，后续可承接推荐逻辑与重点阅读清单。",
      href: "/daily-picks",
    },
    {
      label: "同步",
      title: "更新文献库",
      description: "打开更新中心，按期刊期次抓取真实文献并写入本地数据库。",
      href: "/update-center",
    },
  ],
  recentActivity: [
    {
      title: "MIS Quarterly 2025 Volume 49 Issue 1 已完成更新",
      detail: "本地数据库已写入 6 篇真实文献，并完成去重处理。",
      time: "刚刚",
    },
    {
      title: "更新中心已接入真实抓取链路",
      detail: "现在可以在前端选择期刊、年份、Volume 和 Issue 发起更新。",
      time: "今天",
    },
    {
      title: "列表页只保留真实文献",
      detail: "此前的 mock 文献已从本地数据库中清理。",
      time: "今天",
    },
    {
      title: "AI 分析面板仍为占位结构",
      detail: "界面结构已经准备好，等待后续接入真实分析接口。",
      time: "待办",
    },
  ],
} as const;

