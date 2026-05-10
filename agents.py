import json
import os
from pathlib import Path

from groq import Groq
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=False)
load_dotenv(BASE_DIR / ".env.example", override=False)

client = None

PARSER_SYSTEM_PROMPT = (
    "You are an HR event parser for an identity management system. Given a raw HR event JSON, "
    "extract and return a JSON object with these fields: event_type (must be exactly one of Joiner, "
    "Mover, or Leaver based on the event field — new_hire=Joiner, transfer=Mover, termination=Leaver), "
    "name, email, department, role, manager_email, effective_date, missing_fields (list any fields that "
    "are null or missing as strings)."
)

ACCESS_SYSTEM_PROMPT = (
    "You are an access provisioning agent for an IAM platform. Given a parsed HR event and an app "
    "policy mapping (department to app list), return a JSON object with: apps_to_provision (list of app "
    "names to grant — use policy lookup for Joiner, new apps for Mover), apps_to_revoke (list of app "
    "names to remove — all apps for Leaver, old apps for Mover), requires_manual (list of apps that need "
    "a human admin to action because they are not in the standard policy), risk_flags (list of string "
    "warnings for issues like missing manager, null department, or unknown department not in policy)."
)

TICKET_SYSTEM_PROMPT = (
    "You are an ITSM ticket generator for ServiceNow. Given a parsed HR event and access decisions, "
    "return a JSON object with: ticket_id (a realistic INC number like INC0042381), priority (P1 if there "
    "are risk_flags or missing_fields, P2 for Leaver, P3 for standard Joiner), summary (one-line ticket "
    "title mentioning the person name and event type), description (3 to 5 sentence professional ticket "
    "body explaining what happened and what actions were taken), automated_actions (list of strings "
    "describing what the system handled automatically), manual_tasks (list of strings as a checklist of "
    "what a human IT admin still needs to do manually)."
)


def call(system, user):
    global client

    if client is None:
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to your environment or a .env file before running the agents."
            )
        client = Groq(api_key=api_key)

    r = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0.1,
        max_tokens=1000,
        response_format={"type": "json_object"},
    )
    return r.choices[0].message.content


def parser_agent(raw_event: dict) -> dict:
    result = call(PARSER_SYSTEM_PROMPT, json.dumps(raw_event))
    return json.loads(result)


def access_agent(parsed: dict, policy: dict) -> dict:
    result = call(
        ACCESS_SYSTEM_PROMPT,
        f"Event:\n{json.dumps(parsed)}\n\nPolicy:\n{json.dumps(policy)}",
    )
    return json.loads(result)


def ticket_agent(parsed: dict, access: dict) -> dict:
    result = call(
        TICKET_SYSTEM_PROMPT,
        f"Event:\n{json.dumps(parsed)}\n\nAccess decisions:\n{json.dumps(access)}",
    )
    return json.loads(result)
