# 开组会！接入 Gemini、Grok Bot 和 Claude

[English](agents.en.md) · [安装与主持流程](usage.md) · [中文首页](../README.md)

在 Codex 中打开 [AI-Lab-Meeting](https://github.com/BlueBoxResearch/AI-Lab-Meeting) 的本地源码，把下面这段话发给它。

> 帮我在当前项目安装 lab-meeting，保留已有的自定义设置。请你主持组会，用本机官方 Antigravity CLI 分别邀请 Gemini 和 Claude，查看你能否通过已授权的工具联系我的 Grok Bot。需要我登录时告诉我。先拿纸飞机示例预演，列出每位成员的接入方式、还缺什么、准备发给谁和发什么。先别发送，也别调用付费模型。

接好后，在同一个对话里就能讨论具体问题。

> 开组会。B 飞得远了 70 厘米，下一批纸飞机要全换成 B 吗？请大家先各自判断，再讨论“投了 20 次，究竟有几个独立样本”。最后告诉我，明天最值得补做哪一组试飞。

Codex 从当前项目提取这次允许分享的证据，分别派发任务，带着分歧追问，再回到原始记录核验。你会看到谁实际回复了、哪里还没说服彼此、下一步怎么验证。整个过程用不着在几个聊天窗口间转贴记录。

## 先确认能请到谁

1. 按[安装说明](usage.md)放好技能。按 [Antigravity 入门指南](https://antigravity.google/docs/getting-started/?tab=cli)安装并登录官方 CLI。在 Codex 能运行命令的环境中，先查[模型列表和额度](https://antigravity.google/docs/cli/reference/)。

   ```sh
   agy models
   agy usage
   ```

2. 在运行会议脚本的会话里设置下列环境变量。只配置实际可用的成员。每次启动独立终端时，确认脚本能读到这些值。

   | 邀请谁 | 变量 | 填什么 |
   | --- | --- | --- |
   | Gemini | `LAB_AGY_GEMINI_MODEL` | 列表中的完整 `gemini-` 模型 ID |
   | Claude | `LAB_AGY_CLAUDE_MODEL` | 列表中的完整 `claude-` 模型 ID |
   | Grok Bot | `LAB_GROK_BOT_ALIAS` | 已授权的 Codex 工具能识别、不含隐私的英文别名，如 `reviewer` |

   Claude 和 Gemini 分别在原版 `agy` 内执行任务，能否使用取决于当前账号。[官方 FAQ](https://antigravity.google/docs/faq/)允许通过支持的接口把原版 CLI 当作子代理调用。凭据留在官方运行时内，勿导出登录令牌、共享账号或把 CLI 改成模型代理。

   Grok Bot 需要 Codex 已有的子代理或工具能向指定 Bot 发任务并取回结果。别名只标明收件人。普通 xAI API 调用不会联系你的个人 Bot，[预填链接](https://docs.grok.com/grok-bot/deep-links)仍需手动发送。没有连接器时，从下面两条带 `--seats` 的命令中去掉 `grok`，跳过回填步骤。其他成员不可用时也一并省略。

3. 从仓库根目录检查本地设置。此命令只查 `PATH` 和环境变量，不联网，也无法确认登录、额度或 Bot 是否可达。

   ```sh
   python -B -X utf8 skills/lab-meeting/scripts/meeting.py doctor
   ```

## 先打个招呼

> 开组会。请已接入的成员分别打个招呼，不带项目资料。

Codex 可在仓库外选一个新的空目录作为 `ROOM`，用下面的离线命令准备问候。随后按下一节从预演到收回回复，展示真实发言就结束。问候不需要互评。正式讨论另开目录。

```sh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py hello ROOM --lang zh
```

## 跟着主持人看一轮

下面由 Codex 操作。研究讨论时，把[纸飞机示例](../examples/paper-planes/brief.json)复制到仓库外的私有目录，文件名保持 `brief.json`。把 `ROOM` 换成该目录路径，含空格时加引号。

**本地预演。** 检查参与者和每份提问，记下输出中的 `approval`。预览值用于核对请求内容，外发仍须得到授权。

```sh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview ROOM --team --seats claude gemini grok
```

**正式召集会使用账号额度，可能收费。** 在获准发送的范围内，把 `HASH` 换成刚才的 `approval`。如果调整了接收者、模型或证据，先重新预演。

```sh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py convene ROOM --seats claude gemini grok --approve HASH
```

脚本并发启动选中的 `agy` 任务。选了 Grok Bot 时，它还会交给 Codex 一份含 `task_id`、`bot` 和 `prompt` 的交接单，状态为 `pending`。此时脚本尚未向 Bot 发送消息。

**收回 Bot 的回复。** Codex 用已授权的连接器把 `prompt` 发给 `bot`，在本地记下 `task_id` 对应的连接器任务。核对任务、实际回复的 Bot 和完整正文后，将如下结构的 UTF-8 JSON 通过标准输入交给下面的命令。示例里的占位文字要换成真实值。

```json
{"task_id":"TASK_ID","bot":"reviewer","text":"完整回复"}
```

```sh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py record-bot ROOM
```

仍在运行的任务保持 `pending`，不要重复发送。核查后确认无法取得有效回复时，给 `record-bot ROOM` 加 `--unconfirmed`，标准输入只保留原来的 `task_id` 和 `bot`。

**互评和散会。** 至少两位有效回复后，按[主持流程](usage.md)用 `review` 整理去名论点。仅邀请实际参与互评的成员，给 `preview`、`convene` 和需要的 `record-bot` 都加上 `--cross`，使用新预览的 `approval` 和新的 Bot 任务号。把“各折一架、每架投十次”与“各折十架”分清后，Codex 就能把下一轮该补的试飞写进纪要。
