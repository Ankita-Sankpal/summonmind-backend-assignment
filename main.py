from fastapi import FastAPI, HTTPException
from typing import Dict, Any, List
import re

app = FastAPI()

MAX_DEPTH = 5


def validate_schema(schema: Dict, data: Dict):
    errors = []
    for field, ftype in schema.get("fields", {}).items():
        if field not in data:
            errors.append(f"Missing field: {field}")
            continue

        value = data[field]
        if ftype == "string" and not isinstance(value, str):
            errors.append(f"{field} must be string")
        elif ftype == "number" and not isinstance(value, (int, float)):
            errors.append(f"{field} must be number")
        elif ftype == "boolean" and not isinstance(value, bool):
            errors.append(f"{field} must be boolean")

    return errors


def apply_computed_fields(schema: Dict, data: Dict):
    computed = schema.get("computed", {})
    for field, template in computed.items():
        def replacer(match):
            key = match.group(1)
            return str(data.get(key, ""))

        value = re.sub(r"\{\{(.*?)\}\}", replacer, template)
        data[field] = value

    return data


def evaluate_condition(condition: str, value: Any):
    try:
        return eval(condition, {"value": value})
    except Exception:
        return False


def execute_rules(rules: List[Dict], data: Dict, depth=0):
    if depth > MAX_DEPTH:
        return ["Max evaluation depth reached"]

    errors = []
    for rule in rules:
        if rule["level"] == "field":
            field = rule["field"]
            if field not in data:
                continue

            if not evaluate_condition(rule["condition"], data[field]):
                errors.append(
                    f"Rule {rule['id']} failed on field '{field}'"
                )

    return errors


@app.post("/validate")
def validate(payload: Dict[str, Any]):
    schema = payload.get("schema")
    rules = payload.get("rules", [])
    data = payload.get("data")

    if not schema or not data:
        raise HTTPException(status_code=400, detail="Invalid request")

    errors = validate_schema(schema, data)
    if errors:
        return {"errors": errors}

    data = apply_computed_fields(schema, data)

    rule_errors = execute_rules(rules, data)
    if rule_errors:
        return {"errors": rule_errors}

    return {"validatedData": data}
