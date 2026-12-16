from dataclasses import dataclass
from typing import Callable, Dict, List


@dataclass(frozen=True)
class Tool:
    name: str
    task: str
    description: str
    run: Callable


_REGISTRY: Dict[str, Tool] = {}


def register(task: str, name: str, description: str):
    def wrapper(func):
        _REGISTRY[task] = Tool(name=name, task=task, description=description, run=func)
        return func

    return wrapper


def get_tool(task: str) -> Tool:
    if task not in _REGISTRY:
        raise KeyError(f"no tool registered for task '{task}'")
    return _REGISTRY[task]


def list_tools() -> List[dict]:
    return [
        {"task": tool.task, "name": tool.name, "description": tool.description}
        for tool in _REGISTRY.values()
    ]
