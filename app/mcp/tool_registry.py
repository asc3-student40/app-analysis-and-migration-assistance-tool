from collections.abc import Callable
from typing import Any


class ToolRegistry:
    """Register and invoke named tool callables.

    Few-shot examples:
        >>> registry = ToolRegistry()
        >>> registry.register("echo", lambda text: text)
        >>> registry.invoke("echo", text="hello")
        'hello'
    """

    def __init__(self) -> None:
        self._tools: dict[str, Callable[..., Any]] = {}

    def register(self, name: str, fn: Callable[..., Any]) -> None:
        """Add a tool function to the registry under a public name."""
        if not name or not callable(fn):
            raise ValueError("Tool name and callable are required")
        self._tools[name] = fn

    def invoke(self, name: str, *args: Any, **kwargs: Any) -> Any:
        """Call a previously-registered tool by name."""
        tool = self._tools.get(name)
        if tool is None:
            raise KeyError(f"Tool not registered: {name}")
        return tool(*args, **kwargs)

    def has(self, name: str) -> bool:
        """Return True when the named tool exists in the registry."""
        return name in self._tools

    def names(self) -> list[str]:
        """Return all registered tool names in sorted order."""
        return sorted(self._tools.keys())
