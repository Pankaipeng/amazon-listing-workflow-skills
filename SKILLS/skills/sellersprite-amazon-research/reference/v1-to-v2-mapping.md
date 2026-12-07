# 卖家精灵 V1 到 V2 迁移对照

| 旧版能力 | V2 接口及主要差异 |
| --- | --- |
| `traffic_keyword` | `keyword.asin.list`，`asins` 数组，`dataRange: MONTH` 时可传 `month: yyyyMM`。词根筛选在采集后做 |
| `keyword_miner` | `keyword.related.list`，以 `seedKeyword` 扩词；批量补已知词的指标时用 `keyword.batch.info` |
| `keyword_order` | `keyword.conversion.analysis` 提供广告转化数据；它与 ASIN 出单词的口径有区别 |
| `asin_detail` | `asin.detail`，`asins` 数组 |
| Listing 五点 / Keepa 图片 | `asin.content.list`，字段为 `bullets` 与 `images`，区分 Keepa 图集与档案单张主图。价格和 BSR 趋势另用 `keepa.trend` |
| `asin_competitor` / `product_research` | `asin.list` 搜候选池，必要时用 `asin.related.list` 补行为关联并复核同形态。类目查询使用 `categoryId` |
| `review` | `asin.review.list`，`star` 数组，`offset` + `limit`，结果在 `reviews` |
| 旧市场及 ABA 工具 | 分别查 `category.*` 与 `keyword.aba.*` 的实时工具 schema |

仓库将 V2 的 `searchVolume` 与 `trafficShare` 映射到旧 CSV 的 `searches` 与 `trafficPercentage` 列。每次只传入一个 ASIN，`trafficShare` 保留接口原始 0–1 小数口径。原 V1 回放按原文处理，跨版本比较前应核对窗口和单位。

迁移参考见 [上游变更](https://github.com/liangdabiao/amazon-sorftime-research-MCP-skill/commit/95d9626937e29ef72537ad3bc3e9af359fa0eb02) 与 [官方 V2 接口](https://www.sellersprite.com/v3/knowledge/feature/mcp-interface-description)。
