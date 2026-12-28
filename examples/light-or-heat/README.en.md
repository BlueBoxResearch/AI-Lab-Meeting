# Lab challenge 01 · Light or heat?

[简体中文](README.md) · [Project home](../../README.en.md) · [Download the bilingual exercise](https://github.com/BlueBoxResearch/AI-Lab-Meeting/releases/download/v0.3.0/light-or-heat.html)

At fixed bias, a device reads 10 nA in the dark. After 60 seconds under a lamp, it reads 20 nA. The surface probe also rises from 25 °C to 30 °C. Could warming alone explain the extra 10 nA?

**Three fresh devices. At most two runs each.** Choose between a lamp, external heating in the dark, a lamp with cooling to 25 °C, and darkness at 25 °C. Let the device recover before each run, take a fresh dark baseline and read the current once more at 60 seconds. Log the surface temperature throughout. Internal temperature is unknown.

The [brief](en/brief.json) uses synthetic data. Open the downloaded HTML file in a browser and change the order of the runs. It works offline without a model, account or server. Choose **Save brief.json** to get the question in the current language without the answers.

<details>
<summary><strong>Plan your six runs first. Then see who changed their mind.</strong></summary>

### The question that split the reviewers

Claude and Grok Bot both proposed a paired test on each device. Run the lamp once and use a heater in the dark once. To check for order effects, heat one device first and start the other two with the lamp.

Codex asked **how to replay a temperature trace on the device that had yet to see the lamp**. The pilot gave only the endpoints. Reaching 30 °C in five seconds could have different consequences from taking the full minute.

| Revised proposal | What it buys | What it costs |
| --- | --- | --- |
| Grok Bot switched to lamp first on all three | Each device can follow its own measured temperature trace | The heater always comes second, so drift can affect the difference |
| Claude kept one heater-first pair | A reversal can flag a change of sign | A poor match between the preset trace and the subsequent lamp run could cost one pair |

### The chair’s plan

| Device | First run | Second run |
| --- | --- | --- |
| 1 | Lamp, record the complete surface trace | Heat in darkness, replay this device’s trace |
| 2 | Heat in darkness, using device 1’s trace as a target | Lamp, then compare the two measured traces on device 2 |
| 3 | Lamp, record the complete surface trace | Heat in darkness, replay this device’s trace |

For each device, compute **D = (lamp endpoint − its baseline) − (heater endpoint − its baseline)**. Define temperature matching, recovery and the smallest meaningful effect in advance. If the traces for device 2 do not match, set that pair aside. No seventh run. With just one reversed pair, a change of sign could also reflect drift, noise or device variation.

### Why four readings matter

Grok Bot initially suggested about ±0.4 nA as a reference and Claude proposed 1 nA. During cross-review Claude pointed out that the two changes use four readings. If each reading has independent error with a standard deviation of 0.2 nA, the standard deviation of D is √4 × 0.2 = 0.4 nA. The brief gives only a repeatability figure of about ±0.2 nA. It does not establish those assumptions or justify either equivalence margin.

A small D with matched surface traces is compatible with heating and cannot rule out a light effect. A consistently positive D still calls for checking internal temperature gradients. Comparing light and darkness at 25 °C answers a useful, separate question.

</details>

## Reproduce the predictions

Model I adds 2 nA per degree of warming. Model II adds 1 nA per degree plus 5 nA under the lamp. Both toy models assume identical devices and uniform temperature, with no noise, drift or carryover.

| Within-device comparison | Model I | Model II |
| --- | ---: | ---: |
| Lamp minus dark heat, both at 30 °C | 0 nA | +5 nA |
| Light minus dark, both at 25 °C | 0 nA | +5 nA |
| Lamp twice, second run minus first | 0 nA | 0 nA |

Both models explain the pilot. The table shows predictions. No new device measurements were taken.

## Ask your own reviewers

Preview two independent prompts from the repository root without contacting anyone.

```sh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview examples/light-or-heat/en --seats claude grok
```

For a live discussion, copy just [brief.json](en/brief.json) to a fresh private directory outside the repository. Follow the [user guide](../../docs/usage.en.md) to choose your reviewers and authorized routes. Send only the brief in round one. For cross-review use anonymized points from that group. Preserve dissent and leave missing reviewers unscored.

**Provenance.** Codex chaired the original discussion. Claude and Grok Bot completed both rounds. The positions here are edited translations. No other participant supplied a complete response. No team ranking was made. The public example omits the original receipts, account details and private research data. The cover illustration was generated with AI.
