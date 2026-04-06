from typing import Any, Type

from pydantic import BaseModel, ValidationError


# pydantic validate; returns ok + dict or error string
def validate_agent_json(data: dict[str, Any], model: Type[BaseModel]) -> tuple[bool, dict[str, Any] | None, str | None]:
    try:
        parsed = model.model_validate(data)
        return True, parsed.model_dump(), None
    except ValidationError as e:
        return False, None, str(e)
