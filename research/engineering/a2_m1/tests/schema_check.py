"""A small JSON-schema validator for the keywords m1_report.v2.schema.json uses (standard library only): type, enum, const, required, properties,
additionalProperties, items, minItems, maxItems, uniqueItems, minLength, maxLength, minimum, maximum, pattern, $ref into #/$defs."""
import json, os, re

SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "experiments", "m1_discovery", "m1_report.v2.schema.json")


SCHEMA_V1 = os.path.join(os.path.dirname(SCHEMA), "m1_report.schema.json")


def load(path=None):
    return json.load(open(path or SCHEMA))


def _type_ok(v, t):
    return {"object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str), "boolean": isinstance(v, bool),
            "integer": isinstance(v, int) and not isinstance(v, bool), "number": isinstance(v, (int, float)) and not isinstance(v, bool), "null": v is None}[t]


def validate(v, s, root, path="$"):
    """Returns a list of error strings (empty when v satisfies s)."""
    errs = []
    if "$ref" in s:
        return validate(v, root["$defs"][s["$ref"].split("/")[-1]], root, path)
    t = s.get("type")
    if t and not (any(_type_ok(v, x) for x in t) if isinstance(t, list) else _type_ok(v, t)):
        return ["%s: type %s expected" % (path, t)]
    if "const" in s and v != s["const"]:
        errs.append("%s: const %r" % (path, s["const"]))
    if "enum" in s and v not in s["enum"]:
        errs.append("%s: %r not in enum" % (path, v))
    if isinstance(v, str):
        if "minLength" in s and len(v) < s["minLength"]:
            errs.append("%s: too short" % path)
        if "maxLength" in s and len(v) > s["maxLength"]:
            errs.append("%s: too long" % path)
        if "pattern" in s and not re.search(s["pattern"], v):
            errs.append("%s: pattern %s" % (path, s["pattern"]))
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if "minimum" in s and v < s["minimum"]:
            errs.append("%s: below minimum" % path)
        if "maximum" in s and v > s["maximum"]:
            errs.append("%s: above maximum" % path)
    if isinstance(v, list):
        if "minItems" in s and len(v) < s["minItems"]:
            errs.append("%s: too few items" % path)
        if "maxItems" in s and len(v) > s["maxItems"]:
            errs.append("%s: too many items" % path)
        if s.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in v}) != len(v):
            errs.append("%s: items not unique" % path)
        if "items" in s:
            for i, x in enumerate(v):
                errs += validate(x, s["items"], root, "%s[%d]" % (path, i))
    if isinstance(v, dict):
        for r in s.get("required", []):
            if r not in v:
                errs.append("%s: missing %s" % (path, r))
        props = s.get("properties", {})
        for k, x in v.items():
            if k in props:
                errs += validate(x, props[k], root, "%s.%s" % (path, k))
            elif s.get("additionalProperties") is False:
                errs.append("%s: unexpected property %s" % (path, k))
    return errs


def check_report(rep):
    """A report/2 against m1_report.v2.schema.json."""
    root = load()
    return validate(rep, root, root)


def check_report_v1(rep):
    """A0's report/1 against m1_report.schema.json."""
    root = load(SCHEMA_V1)
    return validate(rep, root, root)
