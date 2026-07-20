# LeRobot Visualizer V2

一款针对 **LeRobot** 格式数据集的可视化分析工具。加载本地 LeRobot 数据集，浏览 Episode 列表、播放多相机同步视频、查看轨迹折线图（暂未加载数据）、审查原始观测 JSON 数据，以及运行数据集健康诊断（暂未添加前端接口）。

## 项目视频演示
<video src="./demo.mp4" controls></video>


## 功能特性

- **📂 本地数据集加载** — 通过顶部导航栏的"浏览"按钮打开任意本地 LeRobot V3 数据集文件夹；后端自动读取 `meta/info.json`、`data/file-*.parquet` 和视频文件
- **📋 Episode 列表** — 左侧边栏展示数据集中所有 Episode 及其任务名称；点击切换 Episode，支持搜索筛选
- **🎥 多相机同步视频播放** — 支持多个相机视角，基于 HTTP Range 字节流视频传输，支持即时拖拽跳转；多相机画面同步播放
- **📈 轨迹折线图（暂未加载数据）** — 基于 ECharts 的时间序列折线图
- **📄 原始观测 JSON 面板** — 以格式化 JSON 形式展示帧级观测数据（`action`、`observation.state`、`timestamp`、`episode_index`、`frame_index` 等）
- **▶️ 播放控制** — 播放/暂停、倍速切换（0.5x–2x）、进度条拖拽、帧计数器和 FPS 显示
- **🩺 数据集诊断（未集成前端）** — 集成 `lerobot-doctor`，对数据集进行健康检查（元数据验证、目录结构检查、Episode 完整性等）
- **🎛️ 可拖拽面板** — 全部 4 个面板（Episode 列表、相机视图、折线图、JSON 面板）均支持拖拽调整大小和折叠，布局通过 `localStorage` 持久化

## 系统架构

本应用采用 **前后端分离** 架构：

```
┌─────────────────────────────────────────────────────────┐
│                    前端 (Vite + Vue 2.7)                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │ Episode  │  │ 相机视图  │  │  折线图  │  │ JSON  │ │
│  │ 列表     │  │          │  │          │  │ 面板   │ │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └───┬────┘ │
│       └──────────────┴──────────────┴────────────┘     │
│                        │ HTTP (Axios)                   │
└────────────────────────┼────────────────────────────────┘
                         │
┌────────────────────────┼────────────────────────────────┐
│                 后端 (FastAPI, 端口 7861)                │
│  ┌──────────────────────────────────────────────────┐   │
│  │  /api/parse    — 解析数据集，构建元数据            │   │
│  │  /api/video/   — 支持 Range 头的视频流传输        │   │
│  │  /api/doctor   — 运行 lerobot-doctor 诊断        │   │
│  │  /api/health   — 健康检查                        │   │
│  └──────────────────────────────────────────────────┘   │
│                    │ 读取磁盘文件                        │
│           ┌────────┴────────┐                            │
│           │  LeRobot V3     │                            │
│           │  数据集文件夹   │                            │
│           └─────────────────┘                            │
└──────────────────────────────────────────────────────────┘
```

- **后端**：FastAPI 服务，从本地文件系统读取 LeRobot V3 数据集，通过 HTTP Range 请求提供视频流，并提供数据分析和诊断 API
- **前端**：基于 Vue 2.7 + Element UI 的单页应用，通过 Axios 与后端通信

## 技术栈

| 层级 | 技术 | 版本 |
|-------|-----------|---------|
| 后端框架 | FastAPI | 0.139.x |
| 后端服务器 | Uvicorn | 0.51.x |
| 数据处理 | pandas, pyarrow, orjson | — |
| 视频处理 | av (PyAV) | 15.x |
| 数据集诊断 | lerobot-doctor+Python | 0.2.x |
| 前端框架 | Vue | 2.7 |
| 构建工具 | Vite | 5.x |
| 状态管理 | Vuex | 3.x |
| UI 组件库 | Element UI | 2.x |
| 图表库 | ECharts | 5.x |
| HTTP 客户端 | Axios | 1.x |

## 项目目录结构

```
LeRobot_Visualizer_V2/
├── backend/
│   ├── app.py              # FastAPI 应用：路由、数据模型、中间件
│   ├── utils.py            # 工具函数：数据集解析与 doctor 检查
│   ├── test.py             # 测试入口（占位）
│   └── requirements.txt    # Python 依赖
├── frontend/
│   ├── index.html           # Vite 入口 HTML
│   ├── vite.config.js       # Vite 配置（端口 3000，代理后端 :7861）
│   ├── package.json         # 依赖与脚本
│   ├── src/
│   │   ├── main.js          # 应用入口：注册 Element UI，挂载 Vue
│   │   ├── App.vue          # 根组件：顶部导航栏、全局加载遮罩
│   │   ├── api/             # HTTP 接口层
│   │   │   ├── request.js   #   Axios 实例与拦截器
│   │   │   ├── dataset.js   #   数据集 & Episode API
│   │   │   ├── frames.js    #   帧图片 & 数据 API
│   │   │   ├── analysis.js  #   时序 & 统计 API
│   │   │   └── doctor.js    #   诊断（lerobot-doctor）API
│   │   ├── store/           # Vuex 状态管理
│   │   │   ├── index.js     #   根 Store
│   │   │   ├── cache/       #   数据集缓存（LRU）
│   │   │   └── modules/
│   │   │       ├── player.js    # 播放器状态（帧索引、倍速、缓存）
│   │   │       ├── dataset.js   # 数据集状态（episode、帧、关节数据）
│   │   │       └── layout.js    # 布局状态（面板尺寸、折叠）
│   │   ├── components/
│   │   │   ├── layout/
│   │   │   │   └── AppLayout.vue          # 4 面板可拖拽布局
│   │   │   ├── episode/
│   │   │   │   └── EpisodeList.vue        # 左侧 Episode 任务列表
│   │   │   ├── player/
│   │   │   │   ├── CameraView.vue         # 多相机同步视频视图
│   │   │   │   └── PlaybackControls.vue   # 底部播放控制栏
│   │   │   ├── charts/
│   │   │   │   └── JointChart.vue         # 轨迹 ECharts 折线图
│   │   │   ├── panels/
│   │   │   │   └── JsonPanel.vue          # 原始观测 JSON 查看器
│   │   │   └── validator/
│   │   │       └── ValidatorView.vue      # 数据集诊断 UI
│   │   ├── constants/
│   │   │   └── index.js   # 常量
│   │   ├── utils/
│   │   │   ├── index.js               # 时间格式化工具
│   │   │   └── echarts-config.js      # ECharts 主题与图表配置
│   │   └── mock/
│   │       ├── frames.js              # 开发用 Mock 帧数据
│   │       └── index.js               # Mock 入口
│   └── .gitignore
├── report/
│   ├── LeRobot_Data_Analysis_Report.pdf  # 数据分析报告
│   └── final_check.json                  # 最终检查结果
├── .gitignore
└── README.md
```

## 快速开始

### 环境要求

- Python 3.12.10
- Node.js v22.22
- 本地磁盘上的 LeRobot V3 格式数据集

### 后端启动

```bash
cd backend

# 创建虚拟环境（推荐）
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
# source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动后端服务（默认 http://127.0.0.1:7861）
python -m uvicorn app:app --host 127.0.0.1 --port 7861
```

### 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器（默认 http://localhost:3000）
npm run dev

```

Vite 开发服务器会将 `/api` 请求代理到 `http://127.0.0.1:7861`（配置在 `vite.config.js` 中）。

### 使用说明

1. 确保后端和前端都已启动
2. 在浏览器中打开 `http://localhost:3000`
3. 点击顶部导航栏的 **浏览** 按钮
4. 输入 LeRobot V3 数据集文件夹的绝对路径
5. 浏览 Episode、播放视频、审查原始观测数据

### 设计取舍
1. 使用Web前端，更好的渲染视频，控制时间轴和json信息。
2. 前端不能访问服务器文件，所以添加一个FastAPI的简易后端。后端会把数据和视频传送给前端。
3. Vibe Coding使用DeepSeek V4 Flash模型
4. 数据报告由[NanoAgent](https://github.com/ykxggg/NanoAgent)生成，原材料是LeRobot V3数据集的json文件和report目录下的final_check.json文件。

### 已知限制
1. 目前只支持提供的文件格式，不支持v2，v3等其他版本。
2. 前端打开的文件路径，是服务器的路径，暂时没有处理上传文件的情况。

### 数据集诊断（未完整实现）

如需使用诊断功能，配置环境变量：

```bash
# Windows (Command Prompt)
set VITE_DOCTOR_BACKEND_URL=http://127.0.0.1:7861

# Windows (PowerShell)
$env:VITE_DOCTOR_BACKEND_URL="http://127.0.0.1:7861"

# macOS/Linux
export VITE_DOCTOR_BACKEND_URL=http://127.0.0.1:7861
```

然后点击顶部导航栏的 **检查** 按钮，对当前加载的数据集运行 `lerobot-doctor` 健康检查。

## API 接口

| 方法 | 路径 | 说明 |
|--------|------|-------------|
| POST | `/api/parse` | 解析本地路径的 LeRobot 数据集，返回 Episode 元数据 |
| GET | `/api/video/{episode_id}` | 播放指定 Episode 的视频（支持 HTTP Range 实现拖拽跳转）；查询参数 `camera`（默认 `up`） |
| GET | `/api/health` | 健康检查 |
| POST | `/api/doctor` | 对数据集运行 lerobot-doctor 诊断检查 |

## 界面布局

页面分为 4 个可拖拽调整大小的面板：

1. **左侧 — Episodes**：任务列表，支持搜索筛选
2. **右上 — 相机视图**：多相机同步视频播放
3. **左下 — 折线图**：关节位置时间序列折线图（ECharts）
4. **右下 — 原始消息**：帧级观测数据的格式化 JSON 展示