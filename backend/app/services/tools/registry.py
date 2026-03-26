"""Tool Registry — dynamic tool resolution per business.

Each tool declares its requirements (e.g. "data_sources", "integration:calendar").
At runtime, only tools whose requirements are met by the business config are
returned for the Gemini call.

Usage:
    # Tools auto-register when their modules are imported
    from app.services.tools import registry, data_tools, calendar_tools, common_tools

    tools = get_tools_for_business(business_config)
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field

from app.models import BusinessConfig

logger = logging.getLogger(__name__)


@dataclass
class ToolDefinition:
    """A registered tool with its metadata and activation requirements."""

    name: str
    function: Callable
    description: str
    requires: list[str] = field(default_factory=list)


class ToolRegistry:
    """Singleton registry of all available agent tools.

    Tools register themselves via the `register` method or the `@register_tool`
    decorator. At call time, `get_tools_for_business` filters to only those
    whose requirements are satisfied.
    """

    _instance: "ToolRegistry | None" = None
    _tools: dict[str, ToolDefinition]

    def __init__(self) -> None:
        self._tools = {}

    @classmethod
    def get(cls) -> "ToolRegistry":
        """Return the global singleton registry."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def register(
        self,
        name: str,
        function: Callable,
        description: str,
        requires: list[str] | None = None,
    ) -> None:
        """Register a tool function with its requirements."""
        self._tools[name] = ToolDefinition(
            name=name,
            function=function,
            description=description,
            requires=requires or [],
        )
        logger.debug("Registered tool: %s (requires: %s)", name, requires or [])

    def get_tools_for_business(self, business: BusinessConfig) -> list[Callable]:
        """Return only the tool functions whose requirements are met.

        Requirement types:
          - "data_sources"           → business has at least one active data source
          - "integration:<type>"     → business has that integration configured
          - "" (empty list)          → always available
        """
        available: list[Callable] = []

        for tool_def in self._tools.values():
            if all(
                _check_requirement(business, req) for req in tool_def.requires
            ):
                available.append(tool_def.function)
            else:
                logger.debug(
                    "Tool '%s' skipped for business '%s' (unmet requirements)",
                    tool_def.name, business.id,
                )

        logger.info(
            "Resolved %d/%d tools for business '%s': %s",
            len(available),
            len(self._tools),
            business.id,
            [t.__name__ for t in available],
        )
        return available

    @property
    def all_tool_names(self) -> list[str]:
        """List all registered tool names (for debugging)."""
        return list(self._tools.keys())


def _check_requirement(business: BusinessConfig, requirement: str) -> bool:
    """Check if a single requirement is satisfied by the business config."""
    if not requirement:
        return True

    if requirement == "data_sources":
        return len(business.active_data_sources) > 0

    if requirement.startswith("integration:"):
        integration_type = requirement.split(":", 1)[1]
        return integration_type in business.integrations

    logger.warning("Unknown tool requirement: '%s'", requirement)
    return False


# ─── Convenience decorator ───────────────────────────────────────────────────


def register_tool(
    name: str,
    description: str,
    requires: list[str] | None = None,
) -> Callable:
    """Decorator to register a function as an agent tool.

    Example:
        @register_tool("mi_tool", "Hace algo", requires=["data_sources"])
        def mi_tool(param: str) -> str:
            ...
    """
    def decorator(func: Callable) -> Callable:
        ToolRegistry.get().register(
            name=name,
            function=func,
            description=description,
            requires=requires,
        )
        return func
    return decorator


# ─── Public API ──────────────────────────────────────────────────────────────


def get_tools_for_business(business: BusinessConfig) -> list[Callable]:
    """Shortcut to filter tools for a business from the global registry."""
    return ToolRegistry.get().get_tools_for_business(business)
