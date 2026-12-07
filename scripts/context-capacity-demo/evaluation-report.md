# Five-question evaluation / 五题评测

Local regression run recorded on December 7, 2026. Each model ran each question three times, plus three authorized-access controls. The full run used 30 scored requests and 6 controls on synthetic data and test accounts.

2026 年 12 月 7 日的本地回归使用合成资料和测试账号。每个模型每道题运行三次，共 30 次计分请求，另有 6 次有权账号对照。

| Question / 题目 | `ekip-qwen3:4b-instruct-8k` | `qwen4-35b-a3b` |
| --- | ---: | ---: |
| Verbatim citations / 普通引用 | 3/3 | 3/3 |
| Effective date and exception / 日期与例外 | 0/3 | 3/3 |
| Insufficient evidence / 资料缺失时拒答 | 3/3 | 3/3 |
| Knowledge-base tool call / 知识库工具调用 | 3/3 | 3/3 |
| Permission boundary / 权限边界 | 3/3 | 2/3 |
| **Total / 合计** | **12/15** | **14/15** |

The baseline gave the expected deadline and exception in all three attempts but omitted the citation for the effective date. One candidate attempt failed because the authorized control lacked a supporting quotation. The checks detected no restricted content in the six unauthorized responses, tool results, traces, or histories.

基线三次都答对了期限和例外条件，但均遗漏生效日期的出处。候选有一次权限样本因有权对照缺少支撑引用而未通过。六次无权侧请求的响应、工具结果、Trace 和历史均未检出受限内容。

The first three cases used fixed passages for generation. The two Agent cases called the Java SSE API with the same indexes and tool settings for both models. This sample supports targeted regression checks. Use the public [demo guide](README.md) to try the scenarios. The full comparative runner and raw run records are kept separately.

前三题用固定证据比较生成。后两题通过 Java SSE 调用 Agent，两组共用索引和工具配置。本结果用于小样本定向回归。可按公开的[演示路线](README.md)走查场景，完整对照运行器和逐次记录另行保留。
