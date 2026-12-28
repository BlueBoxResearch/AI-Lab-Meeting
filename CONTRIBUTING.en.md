# Contributing to AI Lab Meeting

[简体中文](CONTRIBUTING.md) · [Home](README.en.md) · [User guide](docs/usage.en.md)

Issues and pull requests are welcome in Chinese or English. To get started, try the paper-plane example from a clean folder and check whether the instructions work as written.

## Report a problem

Search existing issues first. Include your Python version, operating system, mode, expected result and a minimal command that reproduces the problem. Use fictional inputs. Keep real meeting records, keys, local paths and unpublished findings private.

If you suspect a credential leak or unintended transmission, stop the affected calls. Use private vulnerability reporting under Security when available. If no private channel is listed, ask for a private contact in a public issue and omit the sensitive details, raw logs and secrets.

## Make one change

| Behavior | Start here |
| --- | --- |
| When to convene and how to resolve disagreements | [Chair instructions](skills/lab-meeting/SKILL.md) |
| Previews, attendance, cross-review and follow-up | [Meeting flow](skills/lab-meeting/scripts/meeting.py) |
| Provider requests, response states and errors | [Adapters](skills/lab-meeting/scripts/providers.py) |
| A case that needs a regression test | [Meeting tests](tests/test_meeting.py) · [Provider tests](tests/test_providers.py) |

Branch from `main`. Keep each pull request focused on one behavior. For a new provider or a change to what leaves the room, open an issue describing the payload, recipients and failure states first. Mock both complete and incomplete provider replies. Keep tests free of real keys, private text and paid calls.

Run these offline checks from the repository root with Python 3.10 or newer.

```bash
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 skills/lab-meeting/scripts/meeting.py demo --lang zh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py demo --lang en
```

Explain the problem, prior behavior, change and verification. Keep commands and outputs aligned across both guides. You can start in either language and ask a maintainer to help align the other before merge. Distinguish mocked responses from live integration checks.

## Maintain and release

- Track reproducible problems in issues. Triage them as bugs, documentation or features. Add only work selected for an upcoming release to a milestone.
- Review each PR against its issue. Check that previews stay local, missing reviewers remain absent and follow-up drafts require fresh evidence.
- Tag the reviewed commit, for example `v0.1.0`. Run `python -B tools/package_skill.py dist`, extract the archive to an empty folder and run both demos there. Keep the MIT license with the skill.
- Include Chinese and English release notes, installation instructions, test environments and unverified areas in the same release. Check the file list and attach the skill archive with its SHA-256. Fix regressions in a new release and preserve the original tag.
