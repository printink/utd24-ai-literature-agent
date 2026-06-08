# UTD24 Daily 小白启动说明

这份文档适合第一次打开项目的人。你不需要先理解代码，只要按顺序启动后端和前端，就可以在浏览器里使用平台。

## 这个平台是做什么的

UTD24 Daily 是一个本地运行的 UTD 文献阅读平台。你可以用它：

- 更新 UTD24 期刊论文
- 浏览和筛选论文
- 收藏论文
- 查看论文详情和摘要
- 生成 AI 论文分析
- 使用顶部 AI 对话窗口提问
- 查看每日精选论文

## 使用前需要准备

请确认电脑里已经安装：

- Python 3.11 或更高版本
- Node.js 18.18 或更高版本

你可以在 PowerShell 里检查：

```powershell
python --version
node --version
npm --version
```

如果你的电脑里有多个 Python，请使用你实际安装依赖的那个 Python。

## 第一步：打开项目目录

打开 PowerShell，进入项目根目录。

如果你是从 GitHub clone 下来的项目，请进入你自己的项目目录，例如：

```powershell
cd UTDdaily
```

后面的命令都默认从项目根目录开始。

## 第二步：启动后端

打开第一个 PowerShell 窗口，执行：

```powershell
cd backend
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m app.db.init_db
python -m app.db.init_utd24_journals
python -m uvicorn app.main:app --reload
```

如果看到类似下面的内容，说明后端启动成功：

```text
Uvicorn running on http://127.0.0.1:8000
```

这个窗口不要关闭。

## 第三步：启动前端

再打开第二个 PowerShell 窗口，进入项目根目录，然后执行：

```powershell
cd frontend
npm install
npm run dev
```

如果看到类似下面的内容，说明前端启动成功：

```text
Local: http://localhost:3000
```

这个窗口也不要关闭。

## 第四步：浏览器打开这些地址

首页：

```text
http://localhost:3000
```

全部论文：

```text
http://localhost:3000/articles
```

每日精选：

```text
http://localhost:3000/daily-picks
```

更新中心：

```text
http://localhost:3000/update-center
```

设置页：

```text
http://localhost:3000/settings
```

后端健康检查：

```text
http://127.0.0.1:8000/health
```

如果健康检查能返回：

```json
{
  "status": "ok",
  "service": "utd24-backend"
}
```

说明后端正常。

## 推荐第一次怎么使用

第一次使用可以按这个流程：

1. 打开 `http://localhost:3000/update-center`
2. 选择 `MIS Quarterly`
3. 选择年份 `2025`
4. 选择 Volume `49`
5. 选择 Issue `1`
6. 点击开始更新
7. 打开 `http://localhost:3000/articles`
8. 点击任意论文进入详情页
9. 在详情页生成 AI 分析

## 如何使用 AI 功能

如果你想使用 AI 分析或 AI 对话，需要先打开设置页：

```text
http://localhost:3000/settings
```

在设置页填写：

- API Base URL
- API Key
- Model
- AI 分析 Prompt

保存后，就可以使用：

- 论文详情页的 AI 分析
- 论文列表页的标题翻译
- 顶部 AI 对话窗口

## 常见问题

### 前端打不开

检查第二个 PowerShell 窗口是否还在运行。

如果 `3000` 端口被占用，Next.js 可能会自动换成：

```text
http://localhost:3001
```

或：

```text
http://localhost:3002
```

请以终端里显示的地址为准。

### 后端打不开

检查第一个 PowerShell 窗口是否还在运行。

也可以打开：

```text
http://127.0.0.1:8000/health
```

确认后端是否正常。

### 更新中心失败

请先确认：

- 后端已经启动
- `http://127.0.0.1:8000/journals` 可以打开
- 网络可以访问 Crossref 和 OpenAlex

### AI 功能失败

请先确认：

- 设置页已经保存 API 配置
- API Key 没有填错
- 模型名称可用
- Base URL 是兼容 OpenAI Chat Completions 的接口地址

## 关闭项目

如果你想停止服务：

1. 回到后端 PowerShell 窗口，按 `Ctrl + C`
2. 回到前端 PowerShell 窗口，按 `Ctrl + C`

下次使用时，再重新启动后端和前端即可。

## 更完整的说明

完整功能、接口和项目结构请看：

- [README.md](README.md)
