"""Tools module — custom agent tools with Pydantic validation."""

from app.tools.base import BaseTool
from app.tools.weather import WeatherTool
from app.tools.web_search import WebSearchTool
from app.tools.calculator import CalculatorTool

# Registry of all available tools (keyed by name)
TOOL_REGISTRY: dict[str, BaseTool] = {
    "weather": WeatherTool(),
    "web_search": WebSearchTool(),
    "calculator": CalculatorTool(),
}

__all__ = [
    "BaseTool",
    "WeatherTool",
    "WebSearchTool",
    "CalculatorTool",
    "TOOL_REGISTRY",
]
