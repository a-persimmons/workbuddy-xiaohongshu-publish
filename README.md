# 小红书图文一键发布技能（xiaohongshu-publish）

把笔记 / 内容一键渲染成小红书竖版卡片并发布。**macOS 优先用本地 Chrome 图形界面**，全程可视化、最稳，登录态稳定。

> 适用平台：macOS（本地 Chrome 驱动网页版小红书）。基于 [xiaohongshu-mcp](https://github.com/xpzouying/xiaohongshu-mcp)（Go 二进制 + rod/本地 Chrome）。

## 一键安装（提示词）

在 WorkBuddy 对话里直接发这句话，即可自动把技能克隆安装到 `~/.workbuddy/skills/`：

```
帮我把 GitHub 上的 xiaohongshu-publish 技能安装到我的 WorkBuddy：https://github.com/a-persimmons/workbuddy-xiaohongshu-publish
```

> 安装完成后，下次直接说「把 XXX 发到小红书」就会自动调用本技能。

## 它能做什么

- 从带分节注释的 HTML（如官方《10 个上手技巧》）**自动提取文案并保留官方配图**
- 渲染成 1080×1920 竖版卡片（封面 + N 张技巧卡）
- 用本地 Chrome 图形界面登录小红书并一键发布图文笔记
- 固化了 macOS 上最稳的发布姿势，避开大量常见坑（见下文）

## 安装

### 1. 二进制依赖（一次性）

把 `xiaohongshu-mcp` 和 `xiaohongshu-login` 放到 `~/.local/bin/`：

```bash
TAG="v2026.06.12.1403-5c43e3d"   # 以 https://github.com/xpzouying/xiaohongshu-mcp/releases 最新为准
curl -sSL -o /tmp/xhs.tar.gz \
  "https://github.com/xpzouying/xiaohongshu-mcp/releases/download/${TAG}/xiaohongshu-mcp-darwin-amd64.tar.gz"
mkdir -p ~/.local/bin && tar -xzf /tmp/xhs.tar.gz -C ~/.local/bin
mv -f ~/.local/bin/xiaohongshu-mcp-darwin-amd64 ~/.local/bin/xiaohongshu-mcp
mv -f ~/.local/bin/xiaohongshu-login-darwin-amd64 ~/.local/bin/xiaohongshu-login
chmod +x ~/.local/bin/xiaohongshu-mcp ~/.local/bin/xiaohongshu-login
```

还需要 `jq`、`python3` 以及本地 Chrome（`/Applications/Google Chrome.app`）。

### 2. 部署技能

把本仓库放到 WorkBuddy 的 skills 目录（用户级）：

```bash
cp -r xiaohongshu-publish ~/.workbuddy/skills/
```

## 使用流程

```bash
# ① 从 HTML 提取文案 + 配图 → content.json
python3 scripts/extract_xhs.py \
  --html /path/to/WorkBuddy十大技巧实战案例.html \
  --out  /path/to/outputs/xhs

# ② 渲染竖版卡片（含官方配图）
python3 scripts/render_cards.py \
  --content /path/to/outputs/xhs/content.json \
  --out /path/to/outputs/xhs
# 产出：cover.png + tip1.png … tipN.png（1080×1920）

# ③ 登录（首次 / cookies 过期）：在 workdir 运行，扫码生成 cookies.json
cd /your/workdir && ~/.local/bin/xiaohongshu-login

# ④ 启动 MCP（本地 Chrome 图形界面，请后台常驻运行）
bash scripts/start_mcp_local.sh /your/workdir

# ⑤ 发布（裁剪后建议先给用户预览确认，再执行）
bash scripts/publish.sh \
  /your/workdir \
  "WorkBuddy 10个上手技巧" \
  /path/to/body.txt \
  /path/to/outputs/xhs \
  "WorkBuddy,AI工具,效率提升,提示词,职场干货"
```

纯文字 / 现成图片内容可跳过 `extract_xhs.py`，直接用 `scripts/sample_content.json` 改文案后交给 `render_cards.py`。

## 参数约束（小红书限制）

- 标题 ≤ 20 字符
- 正文 ≤ 1000 字符
- 图片至少 1 张（本地绝对路径或 HTTP URL）
- 日发布 ≤ 50 条

## 踩坑清单（务必遵守）

1. **macOS 不要 Xvfb**：直接用 `start_mcp_local.sh`（本地 Chrome + `-headless=false`）。
2. **cookies.json 位置 = MCP 启动目录**：务必 `cd` 到含该文件的 workdir 再启动 MCP。
3. **图片按数字排序**：本技能 `publish.sh` 已处理，封面始终第一，避免 `tip10` 排在 `tip2` 前。
4. **后台常驻用 `run_in_background`** 直接跑 MCP；不要用 `nohup ... &`（会被回收）。
5. **配图别丢**：从 HTML 裁剪必须保留 `<img>`（用 `extract_xhs.py`），否则卡片变纯文字、视觉上像「没更新」。
6. **`file://` 必须绝对路径**：否则 Chrome 报「无法访问此网站」、图片加载失败。
7. **发布前先确认**：MCP 只有发新帖接口、无编辑/删除能力，裁剪完先预览给用户确认再发。

## 许可证

[MIT-0](LICENSE) —— 不保留任何权利，可自由使用、修改、分发。
