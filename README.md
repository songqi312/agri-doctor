# 农情小站 · 助农问诊智能种植顾问

面向一线农户的助农问诊智能体：拍照识别作物叶片病害，结合知识库给出用药与护理方案，支持语音提问与方案朗读，并可通过 Function Calling 查询本地农资参考价格。

## 已实现功能

- **文本多轮问诊**：流式回答，保留多轮上下文，通俗给出病害判断与方案
- **图片病害识别**：上传叶片照片，千问 VL 识别症状，文本模型输出诊断与用药/护理建议
- **语音提问（ASR）**：录音上传，后端自动转换 WebM/Opus 为 16k 单声道 WAV，阿里云 Paraformer 转文字并回填输入框
- **方案朗读（TTS）**：阿里云 Sambert 合成语音播放，支持手动朗读与自动朗读开关
- **Function Calling**：按需查询农资价格、检索病害知识库
- **轻量 RAG**：病害条目按关键词召回后注入模型上下文
- **记录存档**：问诊/诊断记录入库，前端查看历史；农资价格支持增删改查

## 技术栈

Python 3.13 · FastAPI · SQLModel + PyMySQL（MySQL）· 阿里云百炼千问文本/VL · Paraformer ASR · Sambert TTS · imageio-ffmpeg 音频转码 · Jinja2 + 原生 HTML/CSS/JS

## 目录结构

```text
agri-doctor/
├── app/
│   ├── main.py              # FastAPI 入口、静态资源与健康检查
│   ├── config.py            # 密钥、模型名、数据库连接与模型客户端工厂
│   ├── database.py          # 引擎、会话工厂、建库建表
│   ├── models.py            # SQLModel 表定义
│   ├── schemas.py           # Pydantic 请求模型
│   ├── knowledge.py         # 病害知识库关键词召回
│   ├── tools.py             # Function Calling 工具声明与实现
│   ├── llm.py               # 千问 VL 识图封装
│   ├── audio.py             # ASR/TTS 封装
│   ├── routers/
│   │   ├── chat.py          # 文本多轮对话、工具调用循环、问诊入库
│   │   ├── vision.py        # 图片上传、VL 识别、诊断记录入库
│   │   ├── audio.py         # ASR/TTS 接口
│   │   └── records.py       # 问诊记录与农资价格 CRUD
│   ├── static/              # 前端脚本、样式、音频与上传文件
│   └── templates/index.html # 问诊主页
├── data/                    # 知识库与农资价格种子数据
├── scripts/init_data.py     # 初始化数据库与种子数据
├── docs/                    # SDD 规格、技术设计、任务清单、部署与 Git 说明
├── requirements.txt
├── .env.example
└── README.md
```

## 部署运行

### 1. 环境要求

- Windows 10/11 或 Linux/macOS
- Python 3.13
- MySQL 8.x，本机 `127.0.0.1:3306`
- Chrome / Edge（录音与语音播放需要现代浏览器）
- 无需单独安装系统 FFmpeg；`requirements.txt` 中的 `imageio-ffmpeg` 会提供录音转码所需的 FFmpeg 二进制

### 2. 安装依赖

在项目根目录打开终端：

```bash
python -m pip install -r requirements.txt
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env`，填入真实配置：

```ini
Dashscope_API_Key=你的百炼Key
DeepSeek_API_Key=备用文本Key（未填百炼Key时兜底）

DB_USER=root
DB_PASSWORD=123456
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=agri_doctor
```

> `.env` 已被 `.gitignore` 忽略，不要提交真实 Key 或数据库密码。

### 4. 初始化数据库与种子数据

```bash
python scripts/init_data.py
```

首次运行会创建 `agri_doctor` 库和四张表，并写入 8 条病害知识、12 条农资价格；已有数据时不会重复写入。

### 5. 启动服务

```bash
python app/main.py --host 127.0.0.1 --port 8002
```

浏览器访问：<http://127.0.0.1:8002/>

健康检查：`GET /health`，返回 `status=ok` 且 `vision=true`、`audio=true` 表示识图与语音配置可用。

## 演示路径

1. **文本问诊**：输入作物与症状，查看流式诊断与方案；
2. **拍照问诊**：上传叶片图片，查看识别症状、诊断方案与朗读按钮；
3. **语音提问**：点击「语音提问」录音，停止后自动回填文字；
4. **方案朗读**：点击「朗读」或开启自动朗读收听语音；
5. **价格查询**：询问某农药/化肥价格，观察 Function Calling 返回参考价；
6. **历史记录**：在侧栏查看过往问诊记录。

## 文档

- [规格说明书](docs/01-规格说明书.md)
- [技术设计文档](docs/02-技术设计文档.md)
- [任务拆解与实施跟踪](docs/03-任务拆解与实施跟踪.md)
- [部署文档](docs/04-部署文档.md)
- [Git 版本管理说明](docs/05-Git版本管理.md)

## 主要接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/` | 问诊主页 |
| GET | `/health` | 服务与模型可用性检查 |
| POST | `/stream` | 文本多轮问诊（流式） |
| POST | `/diagnose` | 图片病害识别与诊断 |
| POST | `/asr` | 语音转文字 |
| POST | `/tts` | 文本合成语音 |
| GET | `/api/consults` | 问诊历史记录 |
| GET | `/api/prices` | 农资价格列表 |
| POST/PUT/DELETE | `/api/prices/{id}` | 农资价格维护 |
