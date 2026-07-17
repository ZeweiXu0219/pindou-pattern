#!/usr/bin/env bash
# 一键把 pindou-pattern skill 推送到 GitHub
# 用法：在终端里执行  bash ~/Desktop/claude_code/pindou-pattern/push.sh
set -e

REPO_NAME="pindou-pattern"
VISIBILITY="public"   # 想要私有就改成 private

# 切到脚本所在目录（也就是要推送的文件夹）
cd "$(dirname "$0")"
echo "==> 工作目录: $(pwd)"

# 1. 初始化 git（已初始化则跳过）
if [ ! -d .git ]; then
  git init
  git branch -M main
fi

# 2. 确保有提交身份（没设过全局身份就用本地默认值，避免 commit 失败）
if ! git config user.email >/dev/null 2>&1; then
  git config user.email "xuzewei0219@gmail.com"
  git config user.name "frankxu"
fi

# 3. 添加并提交
git add .
git commit -m "Add pindou-pattern skill: photo to perler bead pattern generator" || echo "（没有新改动可提交，继续）"

# 4. 创建远程仓库并推送
if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
  echo "==> 检测到已登录的 GitHub CLI，自动创建仓库并推送..."
  gh repo create "$REPO_NAME" --"$VISIBILITY" --source=. --remote=origin --push
  echo ""
  echo "✅ 完成！仓库地址："
  gh repo view --json url -q .url
else
  echo ""
  echo "⚠️  没检测到已登录的 gh CLI。请手动完成最后一步："
  echo "   1) 打开 https://github.com/new ，创建一个名为 $REPO_NAME 的【空】仓库"
  echo "      （不要勾选 Add README / .gitignore / license）"
  echo "   2) 回到终端，把下面两行里的 <你的用户名> 换成你的 GitHub 用户名后执行："
  echo ""
  echo "      git remote add origin https://github.com/<你的用户名>/$REPO_NAME.git"
  echo "      git push -u origin main"
  echo ""
fi
