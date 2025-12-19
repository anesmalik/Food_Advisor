from typing import Optional


class InstructionLoader:
    """Loads and manages Agents Instruction"""

    def __init__(self, path: str = "instruction path") -> None:
        self.path: str = path
        self.content: Optional[str] = None

    def load(self) -> str:
        """Load the instruction from file"""
        with open(self.path, 'r', encoding='utf-8') as f:
            self.content = f.read()
        return self.content