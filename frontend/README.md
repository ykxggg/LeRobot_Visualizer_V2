# LeRobot Visualizer V2 - 前端

LeRobot V3 数据集的视觉化工具前端，提供 Episode 任务列表、多相机同步视频帧、关节时序折线图、原始观测 JSON 面板等可视化功能。

## 技术栈

| 类别 | 选型 | 版本 |
|------|------|------|
| 框架核心 | Vue | 2.7 |
| 构建工具 | Vite | 5.x |
| 状态管理 | Vuex | 3.x |
| UI 组件库 | Element UI | 2.x |
| 图表可视化 | ECharts | 5.x |
| HTTP 客户端 | Axios | 1.x |
| 工具库 | Lodash | 4.x |

## 项目目录结构

```
frontend/
├── index.html              # Vite 入口 HTML
├── vite.config.js          # Vite 配置
├── package.json            # 依赖与脚本
├── src/
│   ├── main.js             # 应用入口，Element UI 全局注册
│   ├── App.vue             # 根组件（浏览器模拟栏 + 主布局）
│   ├── api/                # HTTP 接口层
│   │   ├── request.js      #   Axios 实例 + 拦截器
│   │   ├── dataset.js      #   Episode 相关 API
│   │   ├── frames.js       #   帧数据 API
│   │   └── analysis.js     #   数据分析 API
│   ├── store/              # Vuex 状态管理
│   │   ├── index.js        #   根 Store
│   │   └── modules/
│   │       ├── player.js   #   播放器状态（帧索引、播放、缓存）
│   │       ├── dataset.js  #   数据集状态（episode、帧、关节数据）
│   │       └── layout.js   #   布局状态（面板尺寸、折叠）
│   ├── components/
│   │   ├── layout/
│   │   │   └── AppLayout.vue      # 主布局（4 面板可拖拽 Splitter）
│   │   ├── episode/
│   │   │   └── EpisodeList.vue    # 左侧任务列表
│   │   ├── player/
│   │   │   ├── CameraView.vue     # 右上多相机视图
│   │   │   └── PlaybackControls.vue # 底部播放控制栏
│   │   ├── charts/
│   │   │   └── JointChart.vue     # 左下关节时序折线图
│   │   └── panels/
│   │       └── JsonPanel.vue      # 右下原始消息 JSON 面板
│   ├── constants/
│   │   └── index.js       # 全局常量
│   ├── utils/
│   │   ├── index.js       # 工具函数（时间格式化、节流防抖、Canvas 模拟帧）
│   │   └── echarts-config.js # ECharts 配置生成器
│   └── mock/
│       ├── index.js       # Mock 数据生成器（episode、帧、关节时序）
│       └── frames.js      # 帧数据批处理
└── public/
    └── favicon.ico
```

## 页面布局

页面采用 **左右 + 上下嵌套分割** 布局，由可拖拽分隔条切分为 4 个独立面板：

```
┌─────────────┬──────────────────────────────────────┐
│             │         相机视图 (Tabs: up/side)       │
│  任务列表    │                                      │
│  (左侧栏)    ├──────────────────────┬───────────────┤
│             │   折线图 (6 关节)     │  原始消息 JSON  │
│             │   ECharts 时序曲线    │  深色代码高亮   │
├─────────────┴──────────────────────┴───────────────┤
│              底部播放控制栏                          │
└────────────────────────────────────────────────────┘
```

- **左侧边栏**：任务列表 + 搜索筛选，点击切换 episode
- **右上区域**：相机同步视频帧（Tabs 切换 up/side 视角，Canvas 模拟帧）
- **左下区域**：ECharts 6 关节时序折线图（实线实际值 + 虚线参考值 + 红色时间游标）
- **右下区域**：原始观测 JSON 面板（语法高亮、复制、格式化）

所有面板支持拖拽调整尺寸和折叠，尺寸持久化到 localStorage。

## 核心特性

### 全局帧同步
所有视图绑定同一个 Vuex 状态 `currentFrameIndex`，一处操作全面板同步更新。

- 拖动进度条 → 双相机画面跳转、折线图红线移动、JSON 帧数据切换
- 点击任务列表 → 重置视图、加载完整数据集
- 播放/暂停/倍速 → 匀速刷新所有面板

### 播放控制
- 播放/暂停圆形按钮
- 倍速切换（0.5x / 1x / 1.5x / 2x）
- 进度条拖拽 + 时间显示 mm:ss.xx
- 帧计数（当前帧 / 总帧数）
- FPS 显示

### 数据可视化
- ECharts 5 渲染 6 条关节时序曲线（shoulder_pan / shoulder_lift / elbow_flex / wrist_flex / wrist_roll / gripper）
- 实线 = 实际轨迹，虚线 = 参考轨迹
- 红色竖线标记当前播放时间
- 支持缩放、框选、hover 显示全部关节数值

### Mock 数据
内置 Mock 数据生成器，无需后端即可运行：
- 15 种不同任务描述
- 每个 episode 300-499 帧
- 6 维关节位姿正弦波变化
- Canvas 绘制模拟视频帧（含机械臂动画 + 橙色目标框）

## 快速开始

```bash
# 安装依赖
npm install

# 启动开发服务器（默认 http://localhost:3000）
npm run dev

# 生产构建
npm run build

# 预览生产构建
npm run preview
```

## 开发说明

### 目录约定

- `src/api/` — 接口服务层，按数据源拆分模块
- `src/store/` — Vuex 状态管理，模块化拆分
- `src/components/` — UI 组件，按功能分组
- `src/constants/` — 全局常量
- `src/utils/` — 纯函数工具
- `src/mock/` — Mock 数据生成

### 状态管理

所有交互状态统一走 Vuex：

- **player 模块**：`currentFrameIndex`、`isPlaying`、`speed`、`frameCache`
- **dataset 模块**：`episodes`、`frames`、`jointData`、`refData`
- **layout 模块**：面板比例、折叠状态

### 与后端集成

`vite.config.js` 中已配置 `/api` 代理到 `http://localhost:8000`，按需修改目标地址。Mock 数据替换为真实 API 调用即可。
