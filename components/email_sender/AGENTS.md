# email_sender: working notes

Details for using and changing this component. Start with [`README.md`](README.md).

## Dependencies

- **Install:** no extra needed
- **Packages:** none (`smtplib`, `email` and `ssl` from the standard library; `pydantic` for the
  models)
- **Components:** none
- **Env vars and services:** an SMTP account, in `SMTP_USERNAME` (also the sender, so it must be an
  email address) and `SMTP_PASSWORD`. The component does not read `.env`, so load them into the
  environment first. `host` and `port` must accept TLS from the start of the connection (usually
  port 465); STARTTLS on port 587 is not supported.

### Gmail app password

Gmail refuses your normal password over SMTP. Create an app password instead:

1. Turn on [2-Step Verification](https://myaccount.google.com/security) for the Google account.
2. Open [App passwords](https://myaccount.google.com/apppasswords), enter a name such as
   `workflow-factory`, and select **Create**.
3. Copy the 16-character password into `.env` as `SMTP_PASSWORD`, without the spaces, and set
   `SMTP_USERNAME` to the Gmail address.

The page isn't offered for some accounts, such as work or school accounts whose administrator
turned it off. You can revoke an app password on the same page at any time.

## Using it in LangGraph

A thin node: read from state, call the component, return a state update. Take the recipient from a
setting, never from scraped or generated content.

```python
from typing import TypedDict

from langgraph.graph import StateGraph

from components.email_sender import EmailSenderInput, email_sender


class State(TypedDict, total=False):
    recipient: str
    subject: str
    text: str
    send_error: str | None


def send_email(state: State) -> dict:
    sent = email_sender(
        EmailSenderInput(to=state["recipient"], subject=state["subject"], text=state["text"])
    ).output
    return {"send_error": sent.failure}


graph = StateGraph(State)
graph.add_node("send_email", send_email)
```

## Notes

An input that isn't one valid address, or has a line break in the subject, raises a pydantic
`ValidationError`.

### Tests

The integration test is disabled for now: remove its `skip` mark to run it. It sends one real email to `TEST_EMAIL_RECIPIENT`, and fails if that or either
credential is missing: `uv run pytest -m integration components/email_sender`.
