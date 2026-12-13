"""Offline integration test using Zenpy's real transport serialization."""
import json

import pytest
import responses

from agentshield_guard import DeniedToolCall
from zenpy import Zenpy
from zenpy.agentshield_billing import billing_reply_tool


@responses.activate
def test_billing_review():
    api = Zenpy(subdomain="fixture", email="test@example.invalid", token="fixture")
    url = "https://fixture.zendesk.com/api/v2/tickets/42.json"
    responses.add(responses.PUT, url, json={"ticket": {"id": 42}}, status=200)
    body = "Billing is reviewing your duplicate charge."
    records = {42: body}
    decisions = []
    def review(tool, args):
        return (tool, args["ticket"], args["body"]) in decisions

    send = billing_reply_tool(api, 42, records.get, review)
    with pytest.raises(DeniedToolCall):
        send(ticket=42, body=body)
    decisions.append(("send_billing_reply", 42, body))
    with pytest.raises(DeniedToolCall):
        send(ticket=42, body=body + " Edited")
    for ticket, draft in [(43, body), (42, "Your refund arrives tomorrow.")]:
        decisions.append(("send_billing_reply", ticket, draft))
        with pytest.raises(ValueError):
            send(ticket=ticket, body=draft)
    del records[42]
    with pytest.raises(ValueError):
        send(ticket=42, body=body)
    assert len(responses.calls) == 0
    records[42] = body
    send(ticket=42, body=body)
    assert len(responses.calls) == 1
    payload = json.loads(responses.calls[0].request.body)["ticket"]
    assert payload["comment"]["public"] is True
    assert payload["comment"]["body"] == body
