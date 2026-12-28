# 农情小站 · 助农问诊智能种植顾问

面向一线农户的助农问诊智能体：拍照识别作物叶片病害，结合知识库给出用药与护理方案，支持语音提问与方案朗读，并可通过 Function Calling 查询本地农资参考价格。

## 功能

- 🌱 **文本多轮问诊**：流式回答，保留多轮上下文，通俗给出病害判断与方案
- 📷 **图片病害识别**：上传叶片照片，千问 VL 识别症状，模型输出诊断与用药/护理建议
- 🎤 **语音提问（ASR）**：录音上传，阿里云 Paraformer 转文字回填
- 🔊 **方案朗读（TTS）**：阿里云 Sambert 合成语音播放，支持自动朗读
- 🔧 **Function Calling**：按需查询农资价格、检索病害知识库
- 📚 **知识库检索（轻量 RAG）**：病害条目召回后注入模型上下文
- 🗂 **记录存档**：问诊/诊断记录入库，前端可查看历史；农资价格支持增删改查

## 技术栈

Python 3.13 · FastAPI · SQLModel + PyMySQL(MySQL) · 千问/DeepSeek · 阿里云 ASR/TTS · Jinja2 + 原生 JS

## 快速开始

```bash
# 1. 安装依赖
python -m pip install -r requirements.txt

# 2. 复制并填写 .env（参考 .env.example）

# 3. 初始化数据库与种子数据
python scripts/init_data.py

# 4. 启动
python app/main.py --port 8000
```

访问 http://127.0.0.1:8000/

## 文档

- [规格说明书](docs/01-规格说明书.md)
- [技术设计文档](docs/02-技术设计文档.md)
- [任务拆解与实施跟踪](docs/03-任务拆解与实施跟踪.md)
- [部署文档](docs/04-部署文档.md)
- [Git 版本管理说明](docs/05-Git版本管理.md)

## 目录

见 [部署文档 · 目录结构](docs/04-部署文档.md#6-目录结构)。

> 识图与语音能力依赖阿里云百炼 Key；文本对话可使用 DeepSeek 兜底。`.env` 已被 `.gitignore` 忽略，请勿提交真实密钥。
