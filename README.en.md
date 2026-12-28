# AI Lab Meeting

**Your own AI research group, in one Codex conversation.**

[简体中文](README.md) · [Download the skill](https://github.com/BlueBoxResearch/AI-Lab-Meeting/releases/latest/download/lab-meeting.zip) · [Connect your agents](docs/agents.en.md) · [User guide](docs/usage.en.md) · [Releases](https://github.com/BlueBoxResearch/AI-Lab-Meeting/releases)

> Run a lab meeting. We ruled out yesterday’s data. Does today’s control change anyone’s mind?

You and Codex just finished checking the raw data. You want Gemini’s opinion, but a new chat means explaining all over again why yesterday’s conclusion fell apart.

**AI Lab Meeting** is a Codex skill that brings your other agents into that conversation. Codex prepares a brief with the latest evidence, progress and corrections. Your connected Gemini, Grok Bot and Claude respond independently. Codex then picks a disagreement worth pursuing and asks the group to take a second look.

When the meeting ends, say “Let’s redraw the figure the way we discussed.” The same Codex can get to work in the same project.

## Six runs. Which controls would you choose?

[![Lab challenge 01. Under a lamp the current rises from 10 to 20 nA as the surface warms by 5 °C. Download the six-run challenge.](docs/images/light-or-heat.en.png)](https://github.com/BlueBoxResearch/AI-Lab-Meeting/releases/download/v0.3.0/light-or-heat.html)

**[Download the offline challenge](https://github.com/BlueBoxResearch/AI-Lab-Meeting/releases/download/v0.3.0/light-or-heat.html)** · [Read the case and discussion](examples/light-or-heat/README.en.md) · [View the source](skills/lab-meeting/assets/light-or-heat.html)

Open the downloaded file in a browser. Give each of three devices two runs, compare predictions, then choose between two anonymous proposals.

> Both reviewers wanted to heat one device in the dark first. Codex asked a question. **How would you know its heating curve before turning on the lamp?**

The readings are synthetic. The two reviewers independently proposed experiments, challenged each other and one changed their plan. The bilingual exercise replays edited summaries offline. Save `brief.json` to give your own reviewers the question without the answers.

<details>
<summary>Our first meeting started with a hello</summary>

![An English rendering of the first meeting. Claude checks figures, Gemini investigates anomalies, Grok Bot captures open questions, and Codex tests the ideas.](docs/images/first-meeting.en.png)

*Translated and redrawn from our first conversation with personal details removed. The model names reflect the accounts available at the time. Your lineup may differ.*

</details>

## Invite your own agents

Download [lab-meeting.zip](https://github.com/BlueBoxResearch/AI-Lab-Meeting/releases/latest/download/lab-meeting.zip) and put the enclosed `lab-meeting/` folder in your project’s `.agents/skills/`. You can also copy the [skill directory](skills/lab-meeting). Preserve any existing custom version. The scripts use only the Python 3.10+ standard library.

Start a new Codex conversation and try this prompt.

> $lab-meeting Help me connect my agents. Check which Gemini and Claude models my local Antigravity CLI offers. See whether an authorized tool can reach my Grok Bot. Tell me if I need to sign in. Show me what’s available and what’s missing before sending any messages.

| Participant | How they join | What Codex checks |
| --- | --- | --- |
| **Codex** | Chairs the current conversation with access to the project | Returns to the source evidence and recommends a next step |
| **Gemini** | An independent session in the official Antigravity CLI | Reported model ID and complete response |
| **Claude** | A separate session in the same CLI, subject to account availability | Its own model ID, with no silent substitution |
| **Grok Bot** | An authorized Codex tool or subagent that reaches your chosen Bot | The Bot, the task and its reply. Direct xAI API calls are separate |

Bring your own accounts and Bot connector. Meetings can run with a partial team. If only one outside reviewer replies, Codex explains why it skipped cross-review. [Follow the connection guide](docs/agents.en.md)

**Once connected, try these three prompts.** Live greetings and reviews use your accounts’ quotas.

1. **“Run a lab meeting. Just say hello, with no project details.”** Codex sends a greeting and shows the words of those who replied.
2. **“Run a lab meeting on today’s results. Find the one point worth arguing about.”** Codex checks the sources and shares the same approved facts with each reviewer. They answer independently before seeing each other’s objections.
3. **“Resume our last lab meeting. I added the control. Does that change the decision?”** Codex compares the new evidence with the condition the group agreed would change its mind.

## The question that changed tomorrow’s experiment

> **Question**　Fold B flew 70 cm farther on average. Should we switch tomorrow?<br>
> **First round**　We always threw A first. Maybe we got better with practice.<br>
> **Follow-up**　Would throwing B first settle it?<br>
> **Objection**　We folded one plane of each kind. Even if B wins again, we might just have made a particularly good plane.<br>
> **Decision**　Have several people each fold a fresh pair. Half start with A. Compare distances within pairs before switching designs.

This is a [fictional offline example](examples/paper-planes-en/brief.json). Try it from the repository root without signing in.

```sh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py demo --lang en
```

**You control what leaves the project.** Ask for a dry run to see each outgoing prompt. Keep source records and meeting folders outside this repository. Check for identifying details and unpublished material before sharing. Keep credentials out of the brief.

[Chair instructions](skills/lab-meeting/SKILL.md) · [Relay and optional API routes](docs/usage.en.md) · [Contribute](CONTRIBUTING.en.md) · [MIT](LICENSE)
