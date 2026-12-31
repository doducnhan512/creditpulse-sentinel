"""Guard: every tool call goes through here. Calls outside the agent's allow-list are blocked and audited."""
import pathlib

import yaml

from tier2.audit import AuditLog


class ToolNotAllowed(PermissionError):
    pass


def load_registry(path="config/agents.yaml"):
    reg = yaml.safe_load(pathlib.Path(path).read_text())["agents"]
    for a, spec in reg.items():
        if spec["authority"] != "recommend-only":
            raise ValueError(f"agent {a}: only recommend-only authority is permitted")
    return reg


class Guard:
    def __init__(self, tools: dict, audit: AuditLog, registry=None):
        self.tools, self.audit, self.registry = tools, audit, registry or load_registry()

    def call(self, agent_id, tool, event_id=None, **args):
        spec = self.registry.get(agent_id)
        if spec is None or tool not in spec["allowed_tools"] or tool not in self.tools:
            self.audit.append(agent_id, tool, args, None, event_id, status="blocked")
            raise ToolNotAllowed(f"{agent_id!r} may not call {tool!r}")
        try:
            result = self.tools[tool](**args)
        except Exception as exc:
            self.audit.append(agent_id, tool, args, {"error_type": type(exc).__name__}, event_id, status="error")
            raise
        self.audit.append(agent_id, tool, args, result, event_id)
        return result
