"""web_research: see ``README.md``."""

from clients.llm import Source
from components.web_research.component_signature import WebResearchInput, WebResearchOutput
from components.web_research.web_research import web_research

# Exactly one function (the entry point), plus Pydantic models and exceptions.
__all__ = ["Source", "WebResearchInput", "WebResearchOutput", "web_research"]
