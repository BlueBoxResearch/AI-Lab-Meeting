# AI Lab Meeting · Connect Gemini, Grok Bot and Claude

[中文](agents.md) · [Installation and meeting guide](usage.en.md) · [English home](../README.en.md)

Open your local copy of [AI-Lab-Meeting](https://github.com/BlueBoxResearch/AI-Lab-Meeting) in Codex and send this request.

> Install lab-meeting in this project and keep my existing customizations. Chair the meeting. Use the official local Antigravity CLI to invite Gemini and Claude separately. Check whether an authorized tool can reach my Grok Bot. Tell me if I need to sign in. Start with a dry run of the paper plane example. Show me how each agent connects, what’s missing, and exactly what each would receive. Don’t send anything or make any paid model calls yet.

Once everything is connected, stay in the same chat. Try asking a question like this.

> Call a lab meeting. B flew 70 cm farther. Should we switch the entire next batch to fold B? Ask everyone to form an independent judgment first, then debate how many independent samples we have in 20 throws. Which flight test should we run tomorrow?

Codex extracts the evidence you can share from the current project, dispatches separate tasks, follows up on disagreements and checks the replies against the original records. You see who replied, which points remain disputed and how to test them. Codex handles the handoffs so you can leave the other chat windows closed.

## Check who can join

1. Follow the [installation guide](usage.en.md) to install the skill. Install the official CLI and sign in using [Antigravity’s setup guide](https://antigravity.google/docs/getting-started/?tab=cli). Check [available models and quota](https://antigravity.google/docs/cli/reference/) in the environment where Codex runs commands.

   ```sh
   agy models
   agy usage
   ```

2. Set these environment variables in the session running the meeting script. Configure only the agents you can reach. If you start a fresh shell, make sure the script can still read them.

   | Agent | Variable | Value |
   | --- | --- | --- |
   | Gemini | `LAB_AGY_GEMINI_MODEL` | An exact model ID starting with `gemini-` from the list |
   | Claude | `LAB_AGY_CLAUDE_MODEL` | An exact model ID starting with `claude-` from the list |
   | Grok Bot | `LAB_GROK_BOT_ALIAS` | A non-sensitive alias your authorized Codex tool recognizes, such as `reviewer` |

   Claude and Gemini each run a separate task inside the official `agy` runtime. Availability depends on your account. The [official FAQ](https://antigravity.google/docs/faq/) permits calling the unmodified CLI as a subagent through supported interfaces. Keep credentials inside the official runtime. Never export sign-in tokens, share accounts or turn the CLI into a raw model proxy.

   Grok Bot needs an existing Codex subagent or tool that can dispatch a task to the selected Bot and retrieve its answer. The alias just identifies the recipient. A standard xAI API call won’t reach your personal Bot. A [deep link](https://docs.grok.com/grok-bot/deep-links) fills in a draft for you to send manually. If you have no connector, omit `grok` from both `--seats` lists below and skip the Bot step. Omit any other unavailable agents too.

3. Check the local setup from the repository root. This offline command checks only `PATH` and environment variables. It can’t verify sign-in, quota or Bot connectivity.

   ```sh
   python -B -X utf8 skills/lab-meeting/scripts/meeting.py doctor
   ```

## Say hello first

> Run a lab meeting. Ask the connected agents to say hello without sharing project details.

Codex can use a fresh private directory outside the repository as `ROOM`. This offline command prepares a greeting. Follow the preview, dispatch and reply steps below, then show the actual replies and stop. Skip cross-review and use a new room for research.

```sh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py hello ROOM --lang en
```

## Follow the chair through one round

Codex runs the steps below. Copy the [paper plane example](../examples/paper-planes-en/brief.json) to a private directory outside the repository as `brief.json`. Replace `ROOM` with that directory’s path. Quote paths containing spaces.

**Preview locally.** Check the recipients and each prompt. Save the returned `approval` value. It checks the request contents. Sending still requires permission.

```sh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview ROOM --team --seats claude gemini grok
```

**Going live uses quota and may incur charges.** Once authorized, replace `HASH` with the `approval` from that preview. Preview again if the recipients, models or evidence change.

```sh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py convene ROOM --seats claude gemini grok --approve HASH
```

The script starts the selected `agy` tasks in parallel. If you invited Grok Bot, it also hands Codex a `task_id`, `bot` and `prompt`, with the task marked `pending`. The script hasn’t sent anything to the Bot at this point.

**Collect the Bot’s reply.** Codex sends the `prompt` to the named `bot` through the authorized connector and maps the `task_id` to the connector’s job locally. After verifying the job, replying Bot and complete response, Codex passes a UTF-8 JSON object to the following command on standard input. Replace the example values with the actual task ID, alias and reply.

```json
{"task_id":"TASK_ID","bot":"reviewer","text":"Complete reply"}
```

```sh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py record-bot ROOM
```

Keep an active job `pending` and avoid sending it twice. If a check confirms that no valid reply can be recovered, append `--unconfirmed` to `record-bot ROOM` and pass only the original `task_id` and `bot` on standard input.

**Cross-review and close.** With at least two valid replies, follow the [meeting guide](usage.en.md) to prepare anonymous arguments with `review`. Invite only the participating reviewers. Add `--cross` to `preview`, `convene` and, if needed, `record-bot`. Use the new preview’s `approval` and the new Bot task ID. Once the group distinguishes ten throws of one plane from ten independently folded planes, Codex can record which test to run next.
