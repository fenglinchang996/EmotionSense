import inspect
import json

from pydantic import BaseModel
from pydantic.json_schema import GenerateJsonSchema, JsonSchemaMode, models_json_schema

from . import schemas


class _NoFieldTitleSchema(GenerateJsonSchema):
    def field_title_should_be_set(self, schema) -> bool:
        return False


def main() -> None:
    models: list[tuple[type[BaseModel], JsonSchemaMode]] = [
        (obj, "validation")
        for _, obj in inspect.getmembers(schemas, inspect.isclass)
        if issubclass(obj, BaseModel) and obj.__module__ == schemas.__name__
    ]
    _, top_level = models_json_schema(models, schema_generator=_NoFieldTitleSchema)
    output = {"$defs": top_level["$defs"]}
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
