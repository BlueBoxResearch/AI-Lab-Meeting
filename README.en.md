# Research Skills

[简体中文](README.md) · [User guide](docs/usage.en.md) · [Contributing](CONTRIBUTING.en.md) · [Example brief](examples/paper-planes-en/brief.json) · [MIT license](LICENSE)

Research skills for Codex. Each skill lives in a self-contained folder, so you can install just the one you need.

| Skill | When to use it | First prompt |
| --- | --- | --- |
| [Lab Meeting · 开组会](skills/lab-meeting) | Review the evidence and choose the next experiment | `$lab-meeting Run a local dry run. Show me only the brief.` |

## Lab Meeting · 开组会

**Should you repeat the measurement or make more samples?**

Lab Meeting is a research review skill for Codex. Ask it to run a lab meeting. Codex checks the project and prepares a brief you can share. Once connected, Claude, Gemini and Grok review the evidence independently and challenge each other’s reasoning. You leave with a next test and a clear condition for changing your mind.

### Would you switch to fold B?

> **Chair**　Our B plane flew 70 cm farther on average. Should we switch?<br>
> **Evidence check**　We threw each plane ten times. We still have just one plane per fold.<br>
> **Alternative explanation**　A always flew first. Would B still win if we reversed the order?<br>
> **Experiment design**　Give each builder a fresh pair of sheets. Alternate which plane flies first.<br>
> **Decision**　This B plane flew farther. Test freshly folded pairs before adopting the design.

This fictional exchange illustrates the kind of decision a meeting can produce. The demo counts none of these lines as model replies.

## Try the offline demo

From the repository root, run the following command with Python 3.10 or later. It uses the standard library and needs no keys or network connection.

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py demo --lang en
```

Look for two simulated rounds followed by **Decision**, **Next test** and **Reopen if**. Use `--lang zh` for Chinese. The demo removes its temporary meeting folder on exit.

## Bring it into your project

Download `lab-meeting.zip` from **Releases** and extract its `lab-meeting/` folder into `.agents/skills/` in your project. If you have the source, copy the entire [lab-meeting folder](skills/lab-meeting) there instead. Check for `.agents/skills/lab-meeting/SKILL.md`. Keep any existing version you have customized. Open your project in Codex and try one of these prompts.

| What you want | What to say |
| --- | --- |
| Check what would be shared | “Run a lab meeting as a local dry run. Show me the brief.” |
| Choose an experiment | “Run a lab meeting. Should we repeat the measurement or make new samples?” |
| Review new evidence | “Resume the last lab meeting. Did the new samples change our decision?” |

The Chinese prompts **开组会** and **继续上次组会** work too. You can invoke the skill explicitly with `$lab-meeting`. See the [usage guide](docs/usage.en.md) for setup and commands.

## How a meeting works

1. **Frame the decision.** Codex checks the current project, labels the evidence and flags earlier conclusions you have withdrawn. You control which facts can leave the project.
2. **Collect independent answers.** Each reviewer sees the same brief and a separate assignment. No reviewer sees another answer in this round.
3. **Test the disagreement.** Codex removes names from the key arguments. With at least two verified respondents, reviewers can challenge each other’s reasoning and say what would change their minds.
4. **Make the call.** Codex checks the arguments against the sources and records the finding, dissent, next test and conditions for reopening the question. The next meeting starts there.

## Connect reviewers

**Relay is the default.** Codex previews each prompt locally, then uses tools you have authorized to deliver it and record the actual reply. The record identifies relayed replies separately from direct API responses. Missing reviewers are listed as absent. The skill does not import your chat history from other apps.

**Direct API calls are optional and may incur charges.** Each selected provider needs an API key and model ID. A desktop sign-in or subscription does not configure these settings. Preview the API round before explicitly sending it.

Keep real meeting folders outside this repository. Include only material you can share with every selected reviewer, including in the follow-up round. Check the preview for sensitive details in notes, data and filenames. If the prompts change, preview them again and use the new approval hash.

## Contribute

[SKILL.md](skills/lab-meeting/SKILL.md) guides the chair. Python scripts prepare prompts, check receipts and carry decisions forward. See the [contributing guide](CONTRIBUTING.en.md) before adding an adapter, changing a fixture or reporting an issue.

```bash
python -B -X utf8 -m unittest discover -s tests -v
```

Tests use local fixtures and simulated responses. Please use fictional data when reporting issues and keep meeting records, keys and unpublished work private.
