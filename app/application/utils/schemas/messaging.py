MESSAGE_PAYLOAD = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "title": "Event Payload Schema",
    "required": [
        "event_name",
        "message_id",
        "worker",
        "source",
        "payload",
        "request_user",
        "timestamp",
    ],
    "properties": {
        "event_name": {"type": "string", "title": "The event_name Schema"},
        "message_id": {"type": "string", "title": "The message_id Schema"},
        "worker": {"type": "string", "title": "The worker Schema"},
        "source": {"type": "string", "title": "The source Schema"},
        "request_user": {"type": "string", "title": "The request_user Schema"},
        "timestamp": {"type": "string", "title": "The timestamp Schema"},
        "payload": {
            "type": "object",
            "title": "The payload Schema",
            "additionalProperties": {
                "type": [
                    "integer",
                    "string",
                    "boolean",
                    "object",
                    "array",
                    "number",
                    "null",
                ],
                "title": "Additional Properties",
                "description": "Allows for properties with varying types.",
            },
        },
    },
    "examples": [
        {
            "event_name": "DEPOSIT",
            "message_id": "01HA6SN6YGPVR6T87AFQ4KRNHG",
            "worker": "deposit.submitted",
            "source": "deposit",
            "payload": {
                "id": "7a6a0866-9abf-4f5b-bf94-2faeb4e45e50",
            },
            "request_user": "7a6a0866-9abf-4f5b-bf94-2faeb4e45e50",
            "timestamp": "2023-09-12 12:43:14.824173+00:00",
        },
    ],
}
