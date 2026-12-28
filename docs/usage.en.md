# AI Lab Meeting · User guide

[English home](../README.en.md) · [中文指南](usage.md) · [Chair instructions](../skills/lab-meeting/SKILL.md)

The repository is `AI-Lab-Meeting`. Keep the installed folder name `lab-meeting` and ask Codex to “run a lab meeting” or type `$lab-meeting`.

## 1. Try it without an account

Use Python 3.10 or newer. From the source tree, run the demo, then inspect exactly what a first round would share. Both commands run locally.

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py demo --lang en
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview examples/paper-planes-en
```

The demo uses fictional replies to go through independent review, cross-review, minutes and a follow-up draft. It removes its temporary folder on exit. The preview returns three prompts and an `approval` value. Neither command contacts reviewers.

**Six-run challenge.** Open [assets/light-or-heat.html](../skills/lab-meeting/assets/light-or-heat.html) from the installed skill in a browser. Design an experiment before seeing the edited cross-review. The page calls no models. Save its `brief.json` in a fresh private folder to run your own discussion without leaking the answers. The repository includes [case notes](../examples/light-or-heat/README.en.md) and this offline preview.

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview examples/light-or-heat/en --seats claude grok
```

With the standalone skill archive, run `python -B -X utf8 scripts/meeting.py demo --lang en` inside the extracted `lab-meeting/` folder. The separate example files come with the source tree. For other commands below, shorten the path to `scripts/meeting.py` if working inside the skill folder.

## 2. Install in Codex

Copy the entire [lab-meeting](../skills/lab-meeting) directory to one location. Preserve its internal structure. If you already have a customized version, compare the two before replacing anything.

| Scope | Expected entry point |
| --- | --- |
| One project | `<project>/.agents/skills/lab-meeting/SKILL.md` |
| Your account | `$HOME/.agents/skills/lab-meeting/SKILL.md` |

In a fresh Codex conversation, try **$lab-meeting Run a local dry run. Show me the brief before sharing anything.** The chair should show a specific question and the evidence it would use. If your client has a custom skills directory, follow its configuration. Installation does not set up provider accounts.

For regular use, ask Codex to run or resume a meeting. The following commands let a chair inspect and manage each step.

## 3. Prepare a brief

Create a fresh, private folder outside version control. Replace `ROOM` below with its path, quoting paths that contain spaces. Copy the [fictional brief](../examples/paper-planes-en/brief.json) to `ROOM/brief.json` as UTF-8 and replace its contents.

| Field | What belongs here |
| --- | --- |
| `revision` | A short ID such as `planes-01`. Start with a letter or digit and use letters, digits, underscores or hyphens. |
| `question` | One decision the group can make. |
| `progress` | An array of completed work and results from the last meeting. An empty array is fine. |
| `withdrawn` | An array of claims to disregard, including corrected assumptions. It may be empty. |
| `evidence` | At least one observation with a unique `id` and a factual `text` value. |

Keep the mapping from evidence IDs to raw files local. Put only facts that every selected reviewer may see in the brief and cross-review. Check for private identifiers, file paths and sensitive research details. The approval hash binds the prompt, mode and selection. It cannot determine whether sharing is authorized.

## 4. Choose how to collect replies

### Invite Gemini, Claude and Grok Bot from Codex

[Connect your agents](agents.en.md) explains how to set up the official Antigravity CLI and an authorized Bot tool. Check recipients and content with `preview ROOM --team`. Then `convene` calls the CLI. Codex contacts the Bot separately and uses `record-bot` for its reply. The following two routes are alternatives.

### Relay through tools you already use

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview ROOM
```

Inspect each `requests` entry. Give the exact `prompt` to its authorized reviewer in a fresh context with no workspace access or other first-round answers. Check the model identity in the response metadata. Record one complete verified reply at a time as UTF-8 on standard input. Replace `ACTUAL` with the reported model ID and `HASH` with the preview's `approval` value.

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py record ROOM --seat claude --model ACTUAL --approve HASH
```

Change `--seat` and the actual model for each respondent. If the preview used a subset such as `--seats claude gemini`, repeat the same full subset on every record command. The chair verifies the source of a relayed answer. Leave missing or unverifiable replies unrecorded.

### Optional direct API calls

Direct calls may incur charges. Use the provider's exact model ID and supply credentials through the environment. Keep keys out of commands, briefs, logs and source files.

| Reviewer | Key variable | Model variable | Interface |
| --- | --- | --- | --- |
| Claude | `ANTHROPIC_API_KEY` | `LAB_CLAUDE_MODEL` | [Messages](https://platform.claude.com/docs/en/api/messages/create) |
| Gemini | `GEMINI_API_KEY` | `LAB_GEMINI_MODEL` | [GenerateContent](https://aistudio.google.com/api-reference/generate-content) |
| Grok | `XAI_API_KEY` | `LAB_GROK_MODEL` | [Responses](https://docs.grok.com/developers/rest-api-reference/inference/responses) |

This example selects two reviewers. Preview locally first.

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview ROOM --api --seats claude gemini
```

**This sends real requests and may incur charges.** Check the text, recipients, sharing permissions and cost. Replace `API_HASH` with the `approval` value from the API preview.

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py send ROOM --seats claude gemini --approve API_HASH
```

Omitting `--seats` selects all eligible reviewers. Three reviewers across two full rounds can make six requests. In API mode, `send` contacts providers. Calling the xAI API does not reach a particular Grok Bot. There are no automatic retries. Avoid relaying a request you already sent.

## 5. Check attendance and challenge an argument

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py status ROOM
python -B -X utf8 skills/lab-meeting/scripts/meeting.py review ROOM --seats claude gemini
```

Use `status` at any time. Run `review` once after checking at least two valid first replies in `receipts/<revision>/first/`. With one respondent, skip cross-review. In the generated `review.json`, fill in the dispute under `focus` and summarize each position under `points`. Remove identifying details. Preserve the seat keys, `revision` and `first_sha256`.

Add `--cross` to the preview and each dispatch or recording command in your chosen route. Use the fresh hash. Each reviewer sees the brief, their own earlier position and the other reviewers' anonymized points. Check whether they actually addressed an objection.

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview ROOM --cross --seats claude gemini
python -B -X utf8 skills/lab-meeting/scripts/meeting.py record ROOM --cross --seats claude gemini --seat claude --model ACTUAL --approve CROSS_HASH
```

For the other verified reply, change the individual seat to `gemini` and use its actual model ID.

| State | What to do |
| --- | --- |
| `returned` | Check identity and reasoning before using the reply. |
| `absent` | Report the missing response. |
| `pending` | Check the running call and provider record before retrying. |
| `unconfirmed` | Inspect the failure reason in the receipt. |
| `model_mismatch` | Exclude the reply because the returned model differs from the request. |
| `stale` or `outdated_or_invalid` | Keep the records and check which input or receipt changed. |

After an interruption, inspect status before doing more work. Keep attempt records even if a response never arrived. Start a new room with a fresh revision if the evidence changes after dispatch.

## 6. Close and revisit

If nobody returned a valid first reply, report that outcome and leave the room open. Otherwise check the claims against the original sources. Resolve pending or invalid receipts. Write `ROOM/decision.json` with the current revision. This example uses fictional data.

```json
{
  "revision": "planes-01",
  "finding": "This B plane flew 70 cm farther on average (E1). Keep testing both folds.",
  "dissent": "One plane per fold and a fixed throwing order leave two explanations open (E2).",
  "next_test": "Have several builders fold a pair each and balance the throwing order.",
  "reopen_if": "Fresh pairs consistently favor B in both throwing orders."
}
```

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py close ROOM
python -B -X utf8 skills/lab-meeting/scripts/meeting.py revisit ROOM planes-02
```

The first command writes `minutes.md` and `handover.json` under `receipts/<revision>/`. Run the second when you reconvene. Review `brief.next.json` in the original room, add fresh evidence and save the result as `brief.json` in a new room. The draft starts with an empty evidence list so that a previous decision cannot silently become new evidence.
