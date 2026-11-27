# Part 2 Summary

## Takeaway

核心：Part 2 的本质是构建一个小型 `Agent Runtime`：把不确定的 LLM 放进确定、可观察、可限制的系统边界中。-- LLM 是 `Planner`，Python Agent Harness 是 `Control Plane`。LLM 提出下一步，代码负责验证、执行、限制和记录。

```mermaid
flowchart TD
    U["用户请求<br/>User Request"] --> A["Agent Loop"]
    A --> L["LLM 决策<br/>Decision"]
    L -->|"直接回答 Final Answer"| U
    L -->|"调用工具 Tool Call"| P["协议解析<br/>Protocol Parser"]
    P --> V["Registry 验证工具和参数"]
    V --> G{"Guardrail / Approval"}
    G -->|"允许 Allowed"| T["执行工具<br/>Tool Execution"]
    G -->|"拒绝 Denied"| A
    T --> R["工具结果<br/>Tool Result"]
    R --> C["Transcript + Context"]
    C --> A
    M["Memory<br/>持久记忆"] -.-> A
    X["Compaction<br/>上下文压缩"] -.-> C
    S["Steering<br/>用户中途指令"] -.-> A
```

### Tasks
```text
Registry → Protocol → Agent Loop
         → Toolset → Docs / Terminal
         → Compaction / Memory
         → Interactive / Guardrails
         → Sim Eval
```
| Task | Core | Purpose |
|---|---|---|
| 2.1 Tool Registry | Register, validate, execute | 统一管理工具 |
| 2.2 Tool Protocol | Parse and format tool calls | 建立 LLM 与代码的通信协议 |
| 2.3 Agent Loop | LLM → tool → LLM | 运行 Agent 主循环 |
| 2.4 Cardinal Toolset | Register ten tools | 接入邮件、文档、终端和记忆 |
| 2.5 Search Docs | BM25 retrieval | 搜索和读取公司文档 |
| 2.6 Terminal | Sandboxed commands | 安全执行终端命令 |
| 2.7 Compaction | Context compression | 控制 context budget |
| 2.8 Memory | Persistent storage | 跨 session 保存信息 |
| 2.9 Interactive | Approval and `ask_user` | 保留用户控制权 |
| 2.10 Guardrails | Deny rules | 阻止危险操作和 prompt injection |
| 2.11 Sim Eval | End-to-end evaluation | 验证完整 Agent 行为 |

## 2.1 Tool Registry

Registry 保存 `ToolSpec`，只向 LLM 暴露工具名称、描述和参数 schema。调用前先验证，避免无效参数触发工具或副作用；工具异常统一转换为 `ToolResult`。

```mermaid
flowchart LR
    A["Tool Call<br/>name + args"] --> B{"Tool Exists?"}
    B -->|"No"| U["unknown_tool"]
    B -->|"Yes"| V{"JSON Schema Valid?"}
    V -->|"No"| I["invalid_args"]
    V -->|"Yes"| E["Execute fn kwargs"]
    E -->|"Return"| O["ok + str result"]
    E -->|"Exception"| F["tool_error"]
```

核心边界：`validate()` 只检查，不执行；`execute()` 先验证，再执行，并且始终返回 `ToolResult`。

## 2.2 Tool Protocol

LLM 用 `Fenced JSON` 请求工具调用，Python 将其解析成 `ToolCall`。工具执行结果不需要机器解析，因此使用带标签的 plain text，并原样保留 `ToolResult.content`。

```mermaid
flowchart LR
    L1["LLM Reply"] --> J["Fenced JSON<br/>name + args"]
    J --> P["Python Parser"]
    P --> C["ToolCall"]
    C --> E["Tool Execution"]
    E --> R["Labeled Plain Text<br/>Tool Result"]
    R --> L2["Next LLM Call"]
```

协议边界：Tool Call 必须可被 Python 严格解析；Tool Result 只需让 LLM 清楚阅读，并保持原始内容不变。
