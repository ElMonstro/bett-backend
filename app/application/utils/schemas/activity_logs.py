def _id_property():
    return {
        "type": "string",
        "format": "uuid",
        "title": "The id Schema",
        "examples": ["3b26c193-aee2-427b-aa28-64339c5db791"],
    }


def _string_property(string="name"):
    return {
        "type": "string",
        "title": f"The {string} Schema",
        "examples": ["string"],
    }


def _type_property(enum_list):
    return {
        "type": "string",
        "enum": enum_list,
        "title": "The type Schema",
        "examples": ["string"],
    }


def _summary_property():
    return {
        "type": "string",
        "title": "The summary Schema",
        "examples": ["string"],
    }


ACTOR = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "activitylog.actor",
    "type": "object",
    "title": "Actor Schema",
    "required": ["id", "name", "type"],
    "additionalProperties": False,
    "properties": {
        "id": _id_property(),
        "name": _string_property(),
        "type": _type_property(["Person", "Service"]),
    },
    "examples": [
        {
            "id": "3b26c193-aee2-427b-aa28-64339c5db791",
            "name": "string",
            "type": "Person",
        },
    ],
}

OBJECT = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "activitylog.object",
    "type": "object",
    "title": "Object Schema",
    "required": ["id", "name", "type", "summary"],
    "additionalProperties": False,
    "properties": {
        "id": _id_property(),
        "name": _string_property(),
        "type": _type_property(["User"]),
        "summary": _summary_property(),
    },
    "examples": [
        {
            "id": "3b26c193-aee2-427b-aa28-64339c5db791",
            "name": "string",
            "type": "User",
            "summary": "An API User",
        },
    ],
}


ORIGIN = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "activitylog.origin",
    "type": "object",
    "title": "Origin Schema",
    "additionalProperties": False,
    "properties": {
        "id": _id_property(),
        "name": _string_property(),
        "type": _type_property(["User"]),
    },
    "examples": [
        {
            "id": "3b26c193-aee2-427b-aa28-64339c5db791",
            "name": "string",
            "type": "User",
        },
    ],
}

TARGET = ORIGIN.update(
    {
        "$id": "activitylog.target",
        "title": "Target Schema",
    },
)

RESULT = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "activitylog.result",
    "type": "object",
    "title": "Result Schema",
    "required": ["type", "message"],
    "additionalProperties": False,
    "properties": {
        "type": _type_property(["Success", "Failed"]),
        "message": _string_property("message"),
    },
    "examples": [
        {
            "message": "500 Internal Error",
            "type": "Failed",
        },
    ],
}

METADATA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "activitylog.metadata",
    "type": "object",
    "title": "Result Schema",
    "additionalProperties": True,
}
