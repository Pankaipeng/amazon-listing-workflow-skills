---
name: sellersprite-amazon-research
description: 使用卖家精灵 MCP V2 做 Amazon 市场、竞品、流量词、评论和 Listing 调研。用于按 ASIN、类目或关键词取数及核对数据覆盖。
---

# 卖家精灵 Amazon 调研（MCP V2）

已有 V2 客户端时从工具目录选择工具。仓库脚本使用 `https://mcp.sellersprite.com/v2/mcp`，从 `SELLERSPRITE_API_KEY` 或 `SELLERSPRITE_SECRET_KEY` 读原有密钥。直连先初始化会话，再发送 initialized 通知。直接用 JSON-RPC 时使用官方点分工具名，Codex MCP 的工具名可能显示为下划线形式。

```bash
python SKILLS/skills/sellersprite-amazon-research/scripts/mcp_call.py asin.detail '{"marketplace":"US","asins":["B07N7KFHVH"]}'
```

| 需要的数据 | V2 工具和口径 |
| --- | --- |
| ASIN 档案 / 五点和图片 | `asin.detail` 用 `asins` 数组。`asin.content.list` 用单个 `asin`，读 `bullets` 和 `images` |
| 类目与候选竞品 | `category.search` 查类目，`category.report.detail` 查类目概况，`asin.list` 查商品池。按规格和形态人工复核 |
| 竞品流量词 | `keyword.asin.list` 用 `asins`，近 30 天与归档月分别标注。按 `page.nextCursor` 分页，检查是否截断和 ASIN 是否已分析 |
| 扩词 / 搜索趋势 / ABA | `keyword.related.list`、`keyword.trend`、`keyword.aba.list`。保留搜索量与 ABA 的独立口径 |
| 评论 | `asin.review.list` 返回父体评论，按 `star` 过滤、以 `offset` 和 `limit` 分页。记录父 ASIN、覆盖期和采集状态 |
| 站内关联 / 广告洞察 | `asin.related.list`、`ads.insights.lookup`。行为关联需复核相关性 |

项目正式采集从仓库根目录运行 `SKILLS/scripts/collect_sellersprite.py`。流量词和评论的 CLI 入口、下游文件格式与 V1 历史回放仍可用。V2 流量词不接受词根筛选，先采集、后筛词。星级筛选后的评论总数未知时，保留未知值和分页停止依据。每次调用按返回的 `billing` 报告扣次及可用余额。

`comprehensive/`、`tactical/` 和 `reference/` 中保留历史策略与 V1 样本。执行旧策略时先用 [迁移对照](reference/v1-to-v2-mapping.md) 和 [官方接口文档](https://www.sellersprite.com/v3/knowledge/feature/mcp-interface-description) 核对现行工具、参数和计费。历史案例脚本仍可用作报告或数据结构参考，其 V1 网络调用应改用上面的 V2 入口。
