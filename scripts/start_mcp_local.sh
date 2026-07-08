#!/bin/bash
# 在指定目录启动 xiaohongshu-mcp（macOS 本地 Chrome 图形界面，最稳姿势）
# 用法: start_mcp_local.sh [workdir] [port]
# 建议用 Bash 工具的 run_in_background=true 运行本脚本，使 MCP 常驻。
set -e

WORKDIR="${1:-$PWD}"
PORT="${2:-18060}"
MCP_BIN="$HOME/.local/bin/xiaohongshu-mcp"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

if [ ! -x "$MCP_BIN" ]; then
  echo "❌ 未找到 $MCP_BIN"
  echo "请先安装: 从 https://github.com/xpzouying/xiaohongshu-mcp/releases 下载 darwin-amd64 包解压到 ~/.local/bin/"
  exit 1
fi
if [ ! -d "$WORKDIR" ]; then
  echo "❌ workdir 不存在: $WORKDIR"
  exit 1
fi
if [ ! -x "$CHROME" ]; then
  echo "⚠️ 未找到本地 Chrome: $CHROME，请安装或用 -bin 指定其他浏览器"
fi

# cookies.json 必须在该目录，MCP 才能读到登录态
if [ ! -f "$WORKDIR/cookies.json" ]; then
  echo "⚠️ $WORKDIR/cookies.json 不存在，将尝试无登录态启动（发布前需先登录）"
fi

cd "$WORKDIR"
echo "🚀 在 $WORKDIR 启动 MCP（本地 Chrome 图形界面, 端口 $PORT）"
# exec 前台运行；由调用方（run_in_background）负责常驻
exec "$MCP_BIN" -bin "$CHROME" -headless=false -port ":$PORT"
