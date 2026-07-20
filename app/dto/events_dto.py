import json
import dataclasses
from dataclasses import dataclass, asdict, field
from uuid import UUID, uuid4
from datetime import datetime

@dataclass
class EventsDto:
    customer: str = field(
        metadata={"description": "Fictitious name of the client or service that generated the error"}
    )
    long_text: str = field(
        metadata={"description": "Customer feedback on their experience"}
    )

    timestamp: datetime = field(
        default_factory=lambda: datetime.now().isoformat(sep=" ", timespec="seconds"), 
        metadata={"exclude": True}
    )
    id: UUID = field(
        default_factory=uuid4, 
        metadata={"exclude": True}
    )

    def to_json_string(self) -> dict:
        return json.dumps(asdict(self), default=str)

def dataclass_to_json_schema(cls) -> dict:
    if not dataclasses.is_dataclass(cls):
        raise TypeError("A classe fornecida não é um dataclass.")

    type_map = {
        str: "string",
        int: "integer",
        float: "number",
        bool: "boolean",
        list: "array",
        dict: "object"
    }

    schema = {
        "title": cls.__name__,
        "type": "object",
        "properties": {},
        "required": []
    }

    for f in dataclasses.fields(cls):
        if f.metadata.get("exclude"):
            continue

        field_type = type_map.get(f.type, "string")
        property_schema = {"type": field_type}
        
        if "description" in f.metadata:
            property_schema["description"] = f.metadata["description"]
            
        schema["properties"][f.name] = property_schema

        if f.default == dataclasses.MISSING and f.default_factory == dataclasses.MISSING:
            schema["required"].append(f.name)

    return schema
