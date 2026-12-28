# Git 初始化脚本（安装 Git for Windows 后，在项目根目录运行）：
#   pwsh scripts/git_bootstrap.ps1
# 可通过环境变量指定提交身份：$env:GIT_NAME、$env:GIT_EMAIL

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "未检测到 Git，请先安装 Git for Windows 后再运行本脚本。"
}

$name = if ($env:GIT_NAME) { $env:GIT_NAME } else { "开发者" }
$email = if ($env:GIT_EMAIL) { $env:GIT_EMAIL } else { "dev@example.com" }

git init -b main
git config user.name $name
git config user.email $email

git checkout -b feature/agri-doctor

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

git checkout main
git merge feature/agri-doctor

Write-Output "Git 初始化完成，当前分支：$(git branch --show-current)"
Write-Output "后续关联远程：git remote add origin <仓库地址> && git push -u origin main"
