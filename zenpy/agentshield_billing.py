"""Opt-in public billing comments guarded by the AgentShield Python SDK."""
from zenpy.lib.api_objects import Comment, Ticket


def billing_reply_tool(client, ticket_id, approved_body, approve):
    """Build one tool for a ticket already authorized by the host application.

    approved_body(ticket_id) reads the currently permitted reply text from
    the host's trusted billing system. Returning None puts the reply on hold.
    approve is AgentShield's human-review callback. Give the agent only the
    returned callable. Keep the client and both callbacks in the host.
    """
    from agentshield_guard import AgentShield, ToolPolicy

    if type(ticket_id) is not int or ticket_id <= 0:
        raise ValueError("A trusted positive ticket ID is required")

    def send_billing_reply(ticket, body):
        if type(ticket) is not int or ticket != ticket_id:
            raise ValueError("Ticket outside this review")
        if not isinstance(body, str) or not body.strip() or body != approved_body(ticket_id):
            raise ValueError("Billing record does not authorize this reply")
        update = Ticket(id=ticket_id, comment=Comment(body=body, public=True))
        return client.tickets.update(update)

    guard = AgentShield(ToolPolicy(approval_tools={"send_billing_reply"}), approve=approve)
    return guard.wrap_registry({"send_billing_reply": send_billing_reply})["send_billing_reply"]
