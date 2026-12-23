# Marina Realty · WhatsApp to GoHighLevel

A local n8n demo for a fictional Dubai property agency. The workflow runs in real n8n. WhatsApp, AI extraction, GoHighLevel and the sales queue are simulated locally. No account, token or paid API is required to run the demo.

## Try it in your browser

[Open the interactive demo](https://kamranfarrukh004-dev.github.io/n8n-whatsapp-ghl-demo/) and press **Run demo**. Select another example or type your own replies. **Show workflow** opens the nine-step diagram. Replaying a sample replaces that sample’s simulated conversation. Refresh the page to clear the session.

The public version runs entirely in your tab and simulates the webhook and CRM. The local version below runs the actual n8n workflow.

## Run on this Mac

Double-click **Start.command** in Finder, or run `bash Start.command` from this directory. Open [the lead desk](http://127.0.0.1:8787) and keep the Terminal window open. Control+C stops both processes. If the launcher says the demo is already running, use the open page.

The launcher uses Python 3 and Node 22 with npm. On a fresh machine the first launch downloads n8n 1.123.112. It creates a separate .local folder for n8n and uses demo.sqlite for simulated CRM records. No external webhook or public tunnel is needed. Use fictional data only.

## Show the workflow

Click **Show workflow** above the chat for a nine-step diagram without a login. **Open n8n canvas** opens the actual local workflow in the editor. Sign in with your local n8n owner account if requested. The dashboard already calls the active webhook, so there is no need to click Execute Workflow. If you downloaded the files from GitHub, run `bash Start.command` in the project folder on macOS.

## One-minute interview demo

1. For a fresh five-message run use **Reset demo** first if you are happy to clear the previous local examples. For an existing lead the button sends one combined update. Choose Ahmed and click **Run demo**. Each buyer message starts a separate n8n execution. Watch the same contact gain a budget, location, timeline and callback preference. The last reply queues a priority callback.
2. Type **No calls**. The score falls from 100 to 80 and the queue switches to a sales alert without a call. Contact and opportunity counts stay unchanged.
3. Run Sara and Ali. The CRM now has three contacts and three opportunities. Select a name to revisit the saved chat. **Reset demo** clears these local records after confirmation.

| Sample | Budget | Area | Timeline | Call | Result |
|---|---|---|---|---|---|
| Ahmed | AED 1,500,000 | Dubai Marina | 30 days | Yes | 100 · Hot |
| Sara | AED 1,200,000 | Downtown Dubai | 90 days | No | 50 · Warm |
| Ali | AED 80,000 | JVC | 90 days | No | 20 · Cold |

For a manual demo start with a fresh contact. Send “Hello”, “Buy”, “1.5 million AED”, “Dubai Marina”, “30 days” and “Yes” one at a time. The mock extractor uses English patterns, with limited support for spelling variants. It does not use a language model.

Open **Inspect workflow & latest response** below the chat to show all nine nodes and the JSON returned by n8n.

## What runs where

The simulator posts a WhatsApp-shaped text event to `POST http://127.0.0.1:5679/webhook/marina-leads`. The response is the last node’s JSON. Open **workflow.json** via n8n’s import from file on a separate local instance if needed. Start.command already imports and activates it in the bundled environment. The [optional editor](http://127.0.0.1:5679) may ask you to set up a local owner before viewing the canvas. No n8n Cloud account is used.

| n8n step | Work performed |
|---|---|
| WhatsApp webhook → Read message | Extract the first text message, sender, name, message ID and real execution ID |
| Load conversation → Extract fields | Retrieve saved fields by phone and merge recognized answers |
| Score and qualify | Add 30 for budget above AED 1M, 30 for a timeline of 1–30 days, 20 for area and 20 for a callback request |
| Upsert GHL contact → Update opportunity | Store one record of each kind per phone. Hot starts at 80 and Warm at 50. Incomplete profiles remain in Qualifying |
| Queue next action → Send mock reply | Record a pending action after qualification and append the response to local chat |

The simulator serializes submissions, checks completed message IDs and skips duplicate deliveries before calling n8n. HTTP nodes retry failures up to three attempts. Individual API writes are separate, so a failed run may leave a partial contact. The queue stores pending work only. It does not send alerts, schedule calls or run delayed campaigns.

## Verify

With the demo running and its database empty, run `python3 test_demo.py`. This creates all three example conversations and replays a message for each. Use Reset demo afterward. For debugging, inspect .local/n8n.log and .local/mock.log. The optional editor uses a local HTTP cookie. Keep this test system on loopback only.

To edit the workflow source, change build.py and run `python3 build.py`. Reimport the resulting workflow JSON through the editor and activate the updated version. The launcher skips import once .local/installed exists.

## Interview pitch

“I built a local n8n proof of concept for qualifying property leads. The webhook triggers one workflow per message. I keep conversation state by phone, extract structured fields with a mock service, and use a transparent scoring rule. The workflow updates one CRM opportunity per person and records a next action. I can demonstrate duplicate handling by replaying the same message ID.”

For a live deployment, replace the simulators with authenticated provider APIs, verify webhook signatures, enforce opt-in and opt-out rules, add per-contact locking and durable job processing, and review privacy and retention before using customer data.
