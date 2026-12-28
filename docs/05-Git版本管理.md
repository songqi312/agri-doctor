# Git 版本管理说明（对应评分项 3）

## 1. 仓库规范（已落实）

- `.gitignore` 已忽略：`.env`（真实 Key/密码）、`__pycache__/`、运行时音频与上传文件、本地数据库文件、IDE 配置；
- `README.md` 说明项目用途与启动方式；
- 真实密钥只存在于 `.env`，代码与文档中不出现真实 Key；
- 敏感配置通过环境变量读取（`app/config.py`）。

## 2. 分支与协作流程

```
main（稳定可演示分支）
  └── feature/agri-doctor（功能开发分支）
        ├── feat: 数据模型与种子数据
        ├── feat: 对话智能体与工具调用
        ├── feat: 图片识别与语音链路
        ├── feat: 前端交互页面
        └── docs: SDD 文档与部署说明
```

- 开发在 `feature` 分支进行，完成后合并回 `main`；
- **2 人组**：各自建 `feature/xxx` 分支，推送远程后发起 Pull / Merge Request，经代码评审后合并；保留评审记录；
- 建议分工：一人负责后端 + 智能体（模型、工具、数据库），一人负责前端 + 语音/视觉交互。

## 3. 提交信息规范

格式：`<类型>(<范围>): <中文描述>`

类型：`feat` 新功能、`fix` 修复、`docs` 文档、`refactor` 重构、`chore` 工程配置。

示例：
- `feat(consult): 文本多轮问诊与流式响应`
- `feat(vision): 叶片病害识别与诊断入库`
- `feat(audio): 语音识别与方案朗读`
- `docs(sdd): 规格说明书与技术设计文档`

## 4. 初始化步骤（安装 Git 后执行）

> 本机当前未安装 Git；安装后在项目根目录执行 `scripts/git_bootstrap.ps1`，或手动按下面命令操作。

```bash
# 1. 初始化仓库
git init -b main

# 2. 配置提交身份（替换为自己的姓名/邮箱）
git config user.name "你的姓名"
git config user.email "你的邮箱"

# 3. 建功能分支
git checkout -b feature/agri-doctor

# 4. 按任务分组提交（示例，可按实际文件调整）
git add README.md .gitignore requirements.txt
git commit -m "chore: 工程骨架与仓库规范"

git add app/models.py app/database.py app/schemas.py data/ scripts/init_data.py
git commit -m "feat(db): 数据表模型与种子数据"

git add app/config.py app/tools.py app/knowledge.py app/llm.py app/audio.py app/routers/
git commit -m "feat(agent): 对话编排、工具调用、识图与语音封装"

git add app/templates/ app/static/
git commit -m "feat(web): 问诊页面、图片上传与语音朗读交互"

git add app/main.py docs/
git commit -m "docs: 应用组装与 SDD/部署文档"

# 5. 合并回 main
git checkout main
git merge feature/agri-doctor
```

## 5. 关联远程仓库（Gitee / GitHub）

```bash
git remote add origin <远程仓库地址>
git push -u origin main
git push origin feature/agri-doctor
# 然后在远程平台发起 PR/MR，评审通过后合并
```

> 注意：推送前确认 `.env` 未被跟踪（`git status` 中不应出现 `.env`），避免泄露密钥。
