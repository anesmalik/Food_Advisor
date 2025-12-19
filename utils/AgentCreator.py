from typing import Any, Optional
from agents import Agent


class AgentCreator:
    """Creates OpenAI Agents"""

    def __init__(self, api_key: Optional[str] = None) -> None:
        self.api_key = api_key

    def create_from_template(
        self,
        name: str,
        instructions: str,
        model: str = "gpt-4o-mini",
        **kwargs: Any
    ) -> Agent:
        """
        Create an Agent with custom name and instructions

        Args:
            name: The name of the Agent
            instructions: The system instructions for the Agent
            model: The model to use (default: gpt-4o-mini)
            **kwargs: Additional parameters like output_type, tools, etc.

        Returns:
            Agent object from agents library
        """
        return Agent(
            name=name,
            instructions=instructions,
            model=model,
            **kwargs
        )