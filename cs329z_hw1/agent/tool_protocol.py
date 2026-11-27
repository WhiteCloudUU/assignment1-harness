"""Plain-text protocol between the LLM and the agent runtime."""

import json

from cs329z_hw1.types import ParsedResponse, ToolCall, ToolResult


CALL_OPEN = "```tool_call\n"
CALL_CLOSE = "\n```"


def render_tools(schemas: list[dict]) -> str:
    """Describe available tools and the exact call format for the LLM."""
    tools = json.dumps(schemas, ensure_ascii=False, indent=2)
    return f"""Available tools:
        {tools}

        To call a tool, write at most one block in exactly this format:
        ```tool_call
        {{"name":"tool_name","args":{{"parameter_name":"value"}}}}
        ```

        Use valid JSON, an exact tool name, and an args object matching its parameters schema.
        You may write brief text before the block. If no tool is needed, answer with plain text.
        Never write more than one tool call in a reply."""


def format_tool_call(text: str, call: ToolCall) -> str:
    """Serialize a call without changing its JSON value types. 仅服务于非live test，模拟llm的reply, text + tool call"""
    payload = json.dumps(
        {"name": call.name, "args": call.args},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    prefix = text.strip()
    block = f"{CALL_OPEN}{payload}{CALL_CLOSE}"
    return f"{prefix}\n\n{block}" if prefix else block


def parse_response(text: str) -> ParsedResponse:
    """Extract one complete call; report malformed calls instead of raising."""
    start = text.find(CALL_OPEN)
    if start == -1:
        return ParsedResponse(text=text.strip())

    payload_start = start + len(CALL_OPEN)
    try:
        # raw_decode finds the JSON boundary without mistaking nested JSON or
        # call-shaped strings inside args for a second outer tool call.
        payload, payload_end = json.JSONDecoder().raw_decode(text[payload_start:])
        payload_end += payload_start

        if set(payload) != {"name", "args"}:
            raise ValueError("tool call must contain exactly 'name' and 'args'")
        if not isinstance(payload["name"], str) or not isinstance(payload["args"], dict):
            raise ValueError("tool name must be a string and args must be an object")

        # Only whitespace may appear between the JSON payload and closing fence.
        close_start = payload_end
        while close_start < len(text) and text[close_start] in " \t\r":
            close_start += 1
        if not text.startswith(CALL_CLOSE, close_start):
            raise ValueError("tool call is missing its closing fence")

        close_end = close_start + len(CALL_CLOSE)
        remaining = text[close_end:]
        if CALL_OPEN in remaining:
            raise ValueError("a reply may contain at most one tool call")

        reply_text = (text[:start] + remaining).strip()
        call = ToolCall(name=payload["name"], args=payload["args"])
        return ParsedResponse(text=reply_text, tool_call=call)
    except Exception as exc:
        # A partial or malformed call must never be mistaken for a final answer.
        return ParsedResponse(text=text.strip(), error=f"Invalid tool call: {exc}")


def format_tool_result(name: str, result: ToolResult) -> str:
    """Frame a result while preserving its content verbatim for the LLM."""
    return (
        "[Tool Result]\n"
        f"Tool: {name}\n"
        f"Status: {result.status}\n"
        "Content:\n"
        f"{result.content}"
    )
