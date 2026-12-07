# SellerSprite Amazon Research Skill

卖家精灵 MCP V2 的市场、流量词、评论和竞品调研入口。运行方式和工具选择见 [Skill](skill.md)，历史工作流里的工具名和数据口径见 [迁移对照](reference/v1-to-v2-mapping.md)。

`scripts/mcp_call.py` 是 V2 通用调用入口。其他早期报告脚本保留为历史案例，沿用当时的 V1 数据形状和本地目录，正式采集使用仓库的 [分页采集器](../../scripts/collect_sellersprite.py)。
