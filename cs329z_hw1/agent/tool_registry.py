"""Tool registry with validation separated from execution."""

from jsonschema import Draft202012Validator

from cs329z_hw1.types import ToolResult, ToolSpec


class ToolRegistry:
    """Expose tool schemas and contain invalid calls or tool failures."""

    def __init__(self, tools: list[ToolSpec]):
        # The list preserves prompt order; the map makes execution lookup direct.
        self._tools = list(tools)
        self._by_name = {tool.name: tool for tool in tools}

    def schemas(self) -> list[dict]:
        # Functions and read_only are runtime details and must stay hidden from the LLM.
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
            }
            for tool in self._tools
        ]

    def validate(self, name: str, args: dict) -> ToolResult | None:
        tool = self._by_name.get(name)
        if tool is None:
            return ToolResult("unknown_tool", f"Unknown tool: {name}")

        # Validation is separate so later approval logic can reject bad calls first.
        try:
            Draft202012Validator(tool.parameters).validate(args)
        except Exception as exc:
            return ToolResult("invalid_args", f"Invalid arguments for {name}: {exc}")
        return None

    def execute(self, name: str, args: dict) -> ToolResult:
        # Invalid calls never reach the function, preventing accidental side effects.
        error = self.validate(name, args)
        if error is not None:
            return error

        tool = self._by_name[name]
        try:
            return ToolResult("ok", str(tool.fn(**args)))
        except Exception as exc:
            # Tool failures become model-readable results instead of breaking the agent loop.
            return ToolResult("tool_error", f"Tool {name} failed: {exc}")
