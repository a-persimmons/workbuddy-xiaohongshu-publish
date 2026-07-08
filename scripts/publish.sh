#!/bin/bash
# 一键发布图文笔记到小红书（本地 Chrome 图形界面）
# 用法: publish.sh <workdir> <标题> <正文文件> <图片目录> <标签,逗号分隔> [port]
#   <workdir>      含 cookies.json 的目录（MCP 启动目录），发布参数也在此构造
#   <标题>         小红书笔记标题（≤20字）
#   <正文文件>     正文文本文件路径（≤1000字）
#   <图片目录>     含封面 cover.png + 其他 *.png/*.jpg 的目录
#   <标签>         逗号分隔，如 WorkBuddy,AI工具,效率提升
set -e

WORKDIR="$1"
TITLE="$2"
BODY_FILE="$3"
IMG_DIR="$4"
TAGS_CSV="$5"
PORT="${6:-18060}"
MCP_URL="http://localhost:$PORT/mcp"

if [ -z "$WORKDIR" ] || [ -z "$TITLE" ] || [ -z "$BODY_FILE" ] || [ -z "$IMG_DIR" ]; then
  echo "用法: publish.sh <workdir> <标题> <正文文件> <图片目录> <标签,逗号分隔> [port]"
  exit 1
fi
cd "$WORKDIR"

# 1) 收集图片：封面(cover)优先，其余按文件名内数字排序（避免 tip10 在 tip2 前）
python3 - "$IMG_DIR" <<'PY' > /tmp/xhs_imgs.json
import json, glob, os, sys, re
d = sys.argv[1]
files = glob.glob(os.path.join(d, '*.png')) + glob.glob(os.path.join(d, '*.jpg'))
def key(p):
    b = os.path.basename(p).lower()
    if 'cover' in b:
        return (0, 0)
    m = re.search(r'(\d+)', b)
    return (1, int(m.group(1)) if m else 999)
files.sort(key=key)
print(json.dumps(files, ensure_ascii=False))
PY
IMAGES=$(cat /tmp/xhs_imgs.json)
echo "📤 图片顺序:"
echo "$IMAGES" | python3 -c "import sys,json,os; [print('  ',i+1,os.path.basename(p)) for i,p in enumerate(json.load(sys.stdin))]"

# 2) 构造 payload（用 python 从文件读取，避免 shell 注入 / 特殊字符问题）
python3 - "$TITLE" "$BODY_FILE" "$IMAGES" "$TAGS_CSV" <<'PY' > /tmp/xhs_payload.json
import json, sys
title = sys.argv[1]
body = open(sys.argv[2], encoding='utf-8').read()
images = json.loads(sys.argv[3])
tags = [t.strip() for t in sys.argv[4].split(',') if t.strip()]
payload = {
    "title": title,
    "content": body,
    "images": images,
    "tags": tags,
    "is_original": True,
}
print(json.dumps(payload, ensure_ascii=False))
PY
echo "标题: $TITLE"

# 3) MCP 调用：initialize -> initialized -> publish_content
INIT=$(curl --noproxy '*' -s -i -X POST "$MCP_URL" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"c","version":"1"}}}')
SID=$(echo "$INIT" | grep -i "Mcp-Session-Id" | awk '{print $2}' | tr -d '\r\n')
if [ -z "$SID" ]; then
  echo "❌ 无法获取 MCP Session ID，请确认 MCP 已启动（start_mcp_local.sh）"
  exit 1
fi
curl --noproxy '*' -s -X POST "$MCP_URL" \
  -H "Content-Type: application/json" -H "Mcp-Session-Id: $SID" \
  -d '{"jsonrpc":"2.0","method":"notifications/initialized"}' >/dev/null

CALL=$(jq -n --arg name publish_content --argjson args "$(cat /tmp/xhs_payload.json)" \
  '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":$name,"arguments":$args}}')

echo "⏳ 正在发布（本地 Chrome 会弹出窗口自动填表/上传，请留意是否有滑块验证）..."
RESULT=$(curl --noproxy '*' -s --max-time 280 -X POST "$MCP_URL" \
  -H "Content-Type: application/json" -H "Mcp-Session-Id: $SID" -d "$CALL")
echo "=== 发布结果 ==="
echo "$RESULT" | python3 -c "import sys,json;d=json.load(sys.stdin);print(json.dumps(d,ensure_ascii=False,indent=2))"
