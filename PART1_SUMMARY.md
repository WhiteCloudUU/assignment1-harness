# Part 1 Summary

## Staff Engineer Takeaway

> Put probabilistic intelligence inside deterministic system boundaries.

```mermaid
flowchart LR
    A["Deterministic Retrieval<br/>BM25"] --> B["Probabilistic Reasoning<br/>LLM"]
    B --> C["Deterministic Control<br/>Python Loop"]
    C --> D["Validation<br/>Budget + Support + Tests"]
```

最重要的不是“会调用 LLM”，而是明确：

- 哪些判断交给 LLM。
- 哪些规则必须由代码强制执行。
- LLM 与代码使用什么 contract 通信。
- 模型出错时，系统如何限制影响。

对应到 Part 1：

| Component | Responsibility |
|---|---|
| BM25 | Deterministic retrieval |
| LLM | Classification, reasoning, writing |
| JSON protocol | Interface contract |
| Python loop | Control plane and hop budget |
| Support filtering | Output validation |
| Tests and cache | Reliability and cost control |

## 1.1 Email Priority

一次 LLM call 将邮件分类为 `urgent`、`normal` 或 `ignore`；回复没有明确标签时返回 `unknown`。

```mermaid
flowchart LR
    A["Email"] --> B["Priority Rubric<br/>Prompt"]
    B --> C["Single LLM Call"]
    C --> D["Parse Label"]
    D --> E["category + reason"]
    D -->|"No Clear Label"| F["unknown"]
```

核心边界：LLM 负责分类判断，Python 负责验证输出格式。

## 1.2 Daily Digest

并发分类当天邮件，删除 `ignore`，按 thread 去重，将 `urgent` 排在前面，再调用一次 LLM 写摘要。

```mermaid
flowchart LR
    A["Daily Emails"] --> B["Concurrent<br/>Classification"]
    B --> C["Filter ignore"]
    C --> D["Thread<br/>Deduplication"]
    D --> E["Urgent First"]
    E --> F["LLM Summary"]
    F --> G["Digest <= 300 words"]
```

核心边界：Python 决定哪些邮件进入摘要，LLM 只负责组织语言。

## 1.3 BM25 Retrieval

使用课程 tokenizer 建立 Inverted Index。搜索时只读取 query terms 对应的 postings，然后计算 BM25 score 并返回 Top K。

```mermaid
flowchart LR
    A["Documents"] --> B["Tokenize"]
    B --> C["Term Frequency"]
    C --> D["Inverted Index"]
    Q["Query"] --> T["Distinct Terms"]
    T --> D
    D --> S["BM25 Score"]
    S --> R["Rank + Top K"]
```

BM25 mental model：稀有词更重要，重复出现会加分但逐渐饱和，相同词频下短文档得分更高。

- `K1`：关键词重复出现的影响。
- `B`：文档长度惩罚的强度。
- `k`：返回多少个搜索结果，与 `K1` 无关。

## 1.4 Multi-hop Email QA

BM25 提供证据，LLM 判断证据是否足够。证据不足时，LLM 通过 JSON 生成下一条 query；Python 强制最多三次搜索并过滤 support ids。

```mermaid
flowchart LR
    A["Question"] --> B["BM25 Search"]
    B --> C["Retrieved Emails"]
    C --> D{"Enough Evidence?"}
    D -->|"Yes"| E["Answer + Support IDs"]
    D -->|"No"| F["LLM Generates<br/>Next Query"]
    F -->|"Max 3 Hops"| B
    D -->|"Not Found"| G["answer = None"]
```

LLM 与代码通过简单 JSON protocol 通信：

```json
{"action":"answer","answer":"...","support":["em-..."]}
```

或：

```json
{"action":"search","query":"next query"}
```

