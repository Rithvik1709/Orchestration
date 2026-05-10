import json
from pathlib import Path

from agents import (
    ACCESS_SYSTEM_PROMPT,
    PARSER_SYSTEM_PROMPT,
    TICKET_SYSTEM_PROMPT,
    access_agent,
    call,
    parser_agent,
    ticket_agent,
)


BASE_DIR = Path(__file__).resolve().parent
EVENTS_PATH = BASE_DIR / "data" / "events.json"
POLICY_PATH = BASE_DIR / "data" / "policy.json"


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def print_raw_response(stage: str, raw_event: dict, parsed=None, access=None):
    if stage == "parser":
        raw_response = call(PARSER_SYSTEM_PROMPT, json.dumps(raw_event))
    elif stage == "access":
        raw_response = call(
            ACCESS_SYSTEM_PROMPT,
            f"Event:\n{json.dumps(parsed)}\n\nPolicy:\n{json.dumps(load_json(POLICY_PATH))}",
        )
    else:
        raw_response = call(
            TICKET_SYSTEM_PROMPT,
            f"Event:\n{json.dumps(parsed)}\n\nAccess decisions:\n{json.dumps(access)}",
        )
    print("Raw response:")
    print(raw_response)


def main():
    events = load_json(EVENTS_PATH)
    policy = load_json(POLICY_PATH)

    for raw_event in events:
        print("\n" + "=" * 72)
        print(raw_event.get("name", "Unknown"))

        parsed = None
        access = None

        try:
            parsed = parser_agent(raw_event)
            print(f"event_type: {parsed.get('event_type')}")
            print(f"name: {parsed.get('name')}")
        except json.JSONDecodeError:
            print_raw_response("parser", raw_event)
            continue

        try:
            access = access_agent(parsed, policy)
            print(f"apps_to_provision: {access.get('apps_to_provision')}")
            print(f"apps_to_revoke: {access.get('apps_to_revoke')}")
        except json.JSONDecodeError:
            print_raw_response("access", raw_event, parsed=parsed)
            continue

        try:
            ticket = ticket_agent(parsed, access)
            print(f"ticket_id: {ticket.get('ticket_id')}")
            print(f"priority: {ticket.get('priority')}")
            print(f"summary: {ticket.get('summary')}")
        except json.JSONDecodeError:
            print_raw_response("ticket", raw_event, parsed=parsed, access=access)
            continue


if __name__ == "__main__":
    main()
