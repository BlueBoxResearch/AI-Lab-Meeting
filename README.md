# 开组会！

**在一个 Codex 对话里，拥有自己的 AI 课题组。**

[English](README.en.md) · [下载技能包](https://github.com/BlueBoxResearch/AI-Lab-Meeting/releases/latest/download/lab-meeting.zip) · [接入其他 Agent](docs/agents.md) · [使用指南](docs/usage.md) · [更新记录](https://github.com/BlueBoxResearch/AI-Lab-Meeting/releases)

> 开组会！昨天那组数据我们已经排除了。看完今天补的对照，大家还坚持原来的结论吗？

你和 Codex 刚查完原始记录，想听听 Gemini 的意见。打开另一个对话框，却得先解释一遍昨天的结论为什么作废。

**「开组会！」（AI Lab Meeting）** 是一个让 Codex 召集其他 Agent 的科研技能。Codex 把核实过的进度、证据和已撤回的判断整理成一份简报，分别交给你接入的 Gemini、Grok Bot 和 Claude。等大家独立回答后，Codex 再挑出一处分歧，带回去追问。

散会后，你可以接着说「那就按刚才的方案，把图重画一遍」。还是原来那个 Codex，接着用原来的项目做验证。

## 只剩六次测量，你会怎么排？

[![同题组会 01。开灯后电流从 10 nA 升到 20 nA，表面温度也升了 5 °C。下载六次测量挑战。](docs/images/light-or-heat.zh.png)](https://github.com/BlueBoxResearch/AI-Lab-Meeting/releases/download/v0.3.0/light-or-heat.html)

**[下载离线挑战](https://github.com/BlueBoxResearch/AI-Lab-Meeting/releases/download/v0.3.0/light-or-heat.html)**　·　[先读题面和讨论](examples/light-or-heat/README.md)　·　[查看网页源码](skills/lab-meeting/assets/light-or-heat.html)

下载后用浏览器打开，选好三片器件各做哪两次实验，再看看两种解释的预测。最后，你来主持一轮匿名评议。

> 两位都建议留一片先关灯加热。Codex 追问了一句，**这片还没照过灯，怎么知道要照着哪条曲线加热？**

题目和读数是虚构的。两位成员确实独立作答、互相质疑，其中一位改变了方案。页面收录脱敏摘编，支持中英文切换，无需账号。想让自己的组员也试试，下载页面里的 `brief.json` 就能只带走题目。

<details>
<summary>第一次组会，我们先打了个招呼</summary>

![首次组会的脱敏重绘。Claude 想核对图表，Gemini 对异常点感兴趣，Grok Bot 愿意记下要点，Codex 负责动手验证。](docs/images/first-meeting.zh.png)

*根据首次组会对话脱敏重绘。图中型号来自当时的账户环境，可用成员以你自己的接入情况为准。*

</details>

## 把组员请到你的 Codex 里

下载 [lab-meeting.zip](https://github.com/BlueBoxResearch/AI-Lab-Meeting/releases/latest/download/lab-meeting.zip)，把其中的 `lab-meeting/` 放进项目的 `.agents/skills/`。也可以直接复制 [技能目录](skills/lab-meeting)。保留已有的同名自用版。需要 Python 3.10 或更高版本，只用标准库。

在新对话里把这段话交给 Codex。

> $lab-meeting 帮我接入其他 Agent。先检查本机的 Antigravity CLI，看看能用哪些 Gemini 和 Claude 型号，再检查有没有能联系我指定的 Grok Bot 的工具。需要我登录时告诉我。列出谁能接入、还缺什么，先别发消息。

| 谁来参加 | 怎么接入 | 怎样确认到场 |
| --- | --- | --- |
| **Codex** | 主持当前对话，查看项目资料 | 核对原始记录，给出自己的判断和下一步 |
| **Gemini** | 通过官方 Antigravity CLI 启动独立会话 | 核对 CLI 返回的型号和完整答复 |
| **Claude** | 同一个 CLI，另开会话，按账号实际可用型号选择 | 单独核对型号，不自动换模型 |
| **Grok Bot** | Codex 已授权的工具或子代理联系你指定的 Bot | 核对 Bot、任务和回信。普通 xAI API 另列 |

技能包不含账号和私人连接器。缺一位也能开会。只有一位外部成员回复时，Codex 会说明没有进行互评。[查看逐步接入指南](docs/agents.md)

**确认接入后，试着说三句话。** 正式问候和讨论会使用对应账号的额度。

1. **「开组会，先让大家打个招呼，别带项目资料。」** 只发一句问候，谁回了就展示谁的原话。
2. **「开组会。看一下今天的新结果，挑一处最值得争论的地方。」** Codex 先核实资料，在允许的范围内分享同一份简报。每位成员先独立作答，再回应彼此的具体质疑。
3. **「继续上次组会。我补了对照，现在能改判了吗？」** Codex 调出上次留下的改判条件，对照新证据，不必重新介绍项目。

## 能让人改主意的那一问

> **问题**　B 折法的纸飞机平均多飞了 70 厘米。明天全换成 B 吗？<br>
> **第一轮**　A 总是先飞，会不会越投越熟练？<br>
> **追问**　那明天先投 B，问题就解决了吗？<br>
> **反驳**　我们每种折法只折了一架。哪怕倒过来还是 B 赢，也可能只是这架折得好。<br>
> **散会**　明天让几个人各折一对新飞机，一半人先投 A。按每对飞机比较航程，再决定换不换折法。

这是一个[虚构的离线示例](examples/paper-planes/brief.json)。在仓库根目录运行下面的命令，无需登录。

```sh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py demo --lang zh
```

**分享什么由你决定。** 说「只预演」就能先看要发给每位成员的文字。原始记录和会议目录留在仓库外。分享前检查可识别信息和未公开内容，别把登录凭据写进简报。

[主持规则](skills/lab-meeting/SKILL.md) · [手动转交与可选 API](docs/usage.md) · [参与开发](CONTRIBUTING.md) · [MIT](LICENSE)
