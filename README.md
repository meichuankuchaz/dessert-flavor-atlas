# 甜品风味星球：环球甜品风味与宿舍复刻可视分析系统

基于 TheMealDB 真实开放食谱数据（原始 168 条 → 清洗审计得 167 道跨 44 个国家/地区、覆盖六大洲的全球甜品）构建的交互式多视图可视分析系统。系统围绕「全球甜品风味搭配规律与交叉集群」「风味地域分布特征」及「学生宿舍低门槛可复刻甜品筛选对比」三大核心分析问题展开，完整打通从真实数据抓取、ETL 清洗审计、网络关联统计检验、MDS 保距降维、后端聚合接口到五视图联动前端的全流程证据链。

---

## 1. 目录结构

```text
实验6_环球甜品风味可视分析/
├── README.md                          # 项目说明与运行指南
├── requirements.txt                   # Python 运行与测试依赖
├── start_app.bat                      # Windows 一键启动入口
├── launch.ps1                         # 本地服务启动与浏览器拉起脚本 (28866端口)
├── data/
│   ├── raw/
│   │   ├── themealdb_desserts_raw.json # TheMealDB 抓取原始 168 道甜品全量食谱
│   │   └── world-110m.json             # world-atlas@2.0.2 1:110m 世界地图 TopoJSON
│   └── processed/
│       ├── desserts.json               # 清洗后 167 道甜品特征、步骤与 MDS 坐标
│       ├── cleaning_audit.json         # 异常剔除、缺失产地修复与覆盖率审计日志
│       ├── flavor_network.json         # 12 类风味与 16 类核心食材共现网络 (Raw/Lift/PMI/Fisher)
│       ├── planet_layout.json          # MDS + 防重叠松弛后的星球平面坐标
│       └── validation_report.json      # 4 项定量验证指标与 3 个 AI Failure Case 结构化记录
├── scripts/
│   ├── 01_fetch_raw_data.py            # 拉取 TheMealDB 甜品与 npm 地图依赖
│   ├── 02_etl_and_features.py          # 数据清洗、ISO 校验、风味证据提取与宿舍设备分类
│   ├── 03_analytics_and_validation.py  # 共现统计检验、MDS 降维与 4 项定量验证
│   └── 04_verify_app.py                # Edge/Chromium + Playwright 端到端验收与截图脚本
├── backend/
│   ├── analytics_engine.py             # 内存多维聚合、动态重算网络与双品对比引擎
│   └── app.py                          # Starlette REST API 与静态资源托管
├── frontend/
│   ├── index.html                      # 单页主入口
│   ├── css/styles.css                  # 法式暖烘手账设计系统样式
│   ├── lib/{d3.min.js, topojson-client.min.js}
│   └── js/                             # Web Audio 音效、手绘 SVG、状态管理、5 大界面与验证抽屉
├── tests/
│   └── test_backend_api.py             # 后端 API 与筛选联动单元测试
├── screenshots/                        # 7 张 1440×900 端到端实测截图
└── report/
    ├── Final_Project_Report.md         # 完整可视分析结题报告
    └── ai_failure_cases.md             # 3 个关键 AI 协作故障案例实录
```

---

## 2. 环境准备与快速启动

### 2.1 安装依赖

```bash
pip install -r requirements.txt
```

### 2.2 启动系统（推荐方式）

在项目根目录 `d:\可视化实验\实验6_环球甜品风味可视分析` 下执行：

```bash
python -m uvicorn backend.app:app --host 127.0.0.1 --port 28866
```

或直接双击根目录 `start_app.bat`（内部调用 `launch.ps1`），等待就绪后自动打开 `http://127.0.0.1:28866`。

### 2.3 重跑完整数据流水线与自动化测试

```bash
python scripts/01_fetch_raw_data.py
python scripts/02_etl_and_features.py
python scripts/03_analytics_and_validation.py
python -m pytest tests/test_backend_api.py -v
python scripts/04_verify_app.py
```

---

## 3. 核心视图与功能亮点

1. **界面 1｜圣诞甜品手账引导页**：手绘线稿甜品与圣诞元素结合轻量飘雪画布，点击「开启甜品环球之旅」后由 Web Audio API 实时合成《Jingle Bells》八音盒短乐句并平滑进入主视图。
2. **界面 2｜世界甜品地图 × 风味/食材关联网络（62% : 38%）**：支持 NaturalEarth1 地图缩放平移、面积正比国家圆点与微岛屿精确落点、国家悬浮代表甜品卡；右侧支持「风味 (12 类) / 食材 (16 种)」与「关联强度 (Lift) / 原始共现 (Raw)」双切换，与地图实现全双向筛选及双甜品交集高亮。
3. **界面 3｜数据分析仪表盘**：自动继承并回传全局筛选条件，提供大洲双层分布条形图、带防重叠微抖动与「低糖易做区」2D 框选联动的甜度×难度散点图、词云/精确条形双模切换、动态洞察摘要与可排序甜品明细表。
4. **界面 4｜MDS 甜品风味星球 × 双甜品对比**：基于 Jaccard 风味距离矩阵的 Metric MDS 保距星图（支持按主导风味大类/所属大洲切换着色与宿舍可复刻开关）；下方左右对齐 7 维对照表 + 内嵌三列式「双甜品风味交集迷你网络图」与宿舍复刻结论。
5. **界面 5｜宿舍食谱筛选专属页**：按免烤箱/免明火/小煮锅、制作难度、冷藏需求、偏好风味与节庆属性过滤，卡片直接呈现基于真实食材定制的 3–4 步简明实操步骤。
6. **验证与反思抽屉**：点击顶栏「验证与反思」可随时查阅数据清洗审计、Raw vs. Lift 交叉验证、MDS 距离保真度对比、20 道人工黄金基准评估及 3 个 AI Failure Cases 完整记录。
