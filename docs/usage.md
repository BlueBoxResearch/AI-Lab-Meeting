# 开组会！使用指南

[中文首页](../README.md) · [English guide](usage.en.md) · [主持规则](../skills/lab-meeting/SKILL.md)

仓库名是 `AI-Lab-Meeting`。安装时保留文件夹名 `lab-meeting`，在 Codex 里说「开组会！」或输入 `$lab-meeting` 即可使用。

## 1. 先在本机试跑

下载源码后，在根目录运行。需要 Python 3.10+，无需其他依赖。仅有安装包时，从解压后的 `lab-meeting/` 运行 `python -B -X utf8 scripts/meeting.py demo --lang zh`。下面的示例文件包含在源码包内。

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py demo --lang zh
```

演示在临时目录里完成首轮、互评、纪要和下次会议草稿，退出后清理。对话均为预先编写的虚构台词。要查看首轮会分享的确切文字，运行下面这条离线命令。

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview examples/paper-planes
```

**六次测量挑战**　用浏览器打开技能包里的 [assets/light-or-heat.html](../skills/lab-meeting/assets/light-or-heat.html)，先安排实验，再看两位成员的互评摘编。网页不调用模型。下载题面的 `brief.json` 到新的私有目录，可以在不透露答案的情况下再开一场。源码仓库还提供[案例说明](../examples/light-or-heat/README.md)和以下离线预览命令。

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview examples/light-or-heat/zh --seats claude grok
```

## 2. 安装到 Codex

把 [lab-meeting](../skills/lab-meeting) **整个文件夹**复制到下列目录之一，保留 `SKILL.md` 与 `scripts/` 的相对位置。只需安装一份。遇到已有同名技能时先比较两份内容，保留自己的版本。

| 使用范围 | 放好后应有的文件 |
| --- | --- |
| 当前项目 | `<project>/.agents/skills/lab-meeting/SKILL.md` |
| 用户级 | `$HOME/.agents/skills/lab-meeting/SKILL.md` |

在 Codex 的新对话里输入 `$lab-meeting 先预演本项目的组会，只给我看准备分享的摘要`。如果客户端使用自定义技能目录，按其本地配置放置。安装技能不会连接外部账号。参见 [Codex 技能说明](https://developers.openai.com/codex/skills/)。

通常只需在对话里说“开组会”或“继续上次组会”。接下来的命令供主持人运行、检查或调试。每个命令都从仓库根目录运行。若只复制了技能目录，从技能目录运行并把路径前缀改成 `scripts/`。

## 3. 整理一页可分享的议题

为这一次会议在仓库外新建一个私有目录。下文中的 `ROOM` 都换成它的路径，含空格时加引号。把[示例](../examples/paper-planes/brief.json)复制为该目录内的 `brief.json`，再换成自己的问题与证据。JSON 采用 UTF-8。

| 字段 | 写什么 |
| --- | --- |
| `revision` | 本轮短编号，如 `planes-01`，字母或数字开头，可用连字符和下划线 |
| `question` | 一句需要做决定的问题 |
| `progress` | 已完成的工作与上次待办的结果，可为空数组 |
| `withdrawn` | 已纠正的判断，提示所有人不再使用，可为空数组 |
| `evidence` | 至少一项，各用唯一 `id` 和 `text` 表示来源可查的事实 |

证据编号对应的原始资料留在本机。只填写所有拟邀请者都可以看到的内容。预览哈希用于核对本轮请求的文字、模式和接收者。它不会识别研究内容是否保密，也不代表用户同意外发。

## 4. 选择一种接入方式

### 在 Codex 里接入 Gemini、Claude 和 Grok Bot

按[接入其他 Agent](agents.md)配置官方 Antigravity CLI 和已授权的 Bot 工具。用 `preview ROOM --team` 核对接收者和内容，再由 `convene` 调用 CLI。Grok Bot 由 Codex 的连接器单独联系，收到答复后用 `record-bot` 回填。下文另列两种途径。

### 通过其他已有工具转交

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview ROOM
```

将返回的每个 `requests` 项中的 `prompt` 单独发给相应的已授权工具。使用干净的会话，不开放工作区读取权限，不把其他人的回答带入首轮。核对回包里的模型标识，然后通过标准输入录入完整正文。下面的 `ACTUAL` 和 `HASH` 分别换成核实过的模型标识和这次预览里的 `approval`。命令行可通过管道传入 UTF-8 文本。

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py record ROOM --seat claude --model ACTUAL --approve HASH
```

其余成员用对应的 `--seat` 分别录入。若预览用过 `--seats claude gemini` 这样的子集，录入时也要附相同子集。脚本将这些回复标成 `relay`，真实性由主持人核对。未返回或无法确认来源的发言不录入。

### 可选的 API 直连

服务可能按量收费。只有选用这条路线才需要配置 API 环境变量。使用模型服务提供的精确模型 ID，避免自动指向其他版本的别名。不要把密钥写在命令、摘要、代码或仓库中。

| 参与者 | 密钥变量 | 模型变量 | 调用文档 |
| --- | --- | --- | --- |
| Claude | `ANTHROPIC_API_KEY` | `LAB_CLAUDE_MODEL` | [Messages](https://platform.claude.com/docs/en/api/messages/create) |
| Gemini | `GEMINI_API_KEY` | `LAB_GEMINI_MODEL` | [GenerateContent](https://aistudio.google.com/api-reference/generate-content) |
| Grok | `XAI_API_KEY` | `LAB_GROK_MODEL` | [Responses](https://docs.grok.com/developers/rest-api-reference/inference/responses) |

下面只选两位。预览会读取模型设置并在本机展示完整请求。

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview ROOM --api --seats claude gemini
```

**实际发送，可能计费。** 确认可分享、已获授权且接受相应费用后，再把 `API_HASH` 换成这次 API 预览的 `approval`，执行下面的命令。

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py send ROOM --seats claude gemini --approve API_HASH
```

省略两条命令的 `--seats` 时默认选择所有可用座位，首轮即三位。每个入选服务每轮发送一次请求，完整三方两轮最多六次。程序不自动重试。本节的 API 模式在执行 `send` 时实际请求服务。调用 xAI API 不会把问题发给指定的 Grok Bot。

## 5. 先看出席情况，再互评

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py status ROOM
python -B -X utf8 skills/lab-meeting/scripts/meeting.py review ROOM --seats claude gemini
```

第一条命令可在任何阶段查看。第二条命令需要至少两位有可用首轮回执，示例选两位。检查 `receipts/<revision>/first/` 中的回执，将主要分歧录入自动生成的 `review.json` 的 `focus`，把每位的核心论点压缩后填入 `points`，去掉人名、模型名及私密信息。保留生成的 `revision` 和 `first_sha256`。

互评时重复第 4 步的预览与录入或发送，命令都加 `--cross`，使用新哈希。以下是本地转交模式的两人互评示例。先查看预览，交给两位参与者，再分别从标准输入录入回复。

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py preview ROOM --cross --seats claude gemini
python -B -X utf8 skills/lab-meeting/scripts/meeting.py record ROOM --cross --seats claude gemini --seat claude --model ACTUAL --approve CROSS_HASH
```

录入另一位的真实回复时改用 `--seat gemini` 和对应的模型标识。每位收到共同事实、自己原先的立场和其他人的去名论点。请核对是否确实回应了他人的判断。只有一位返回时跳过互评。

| 状态 | 处理 |
| --- | --- |
| `returned` | 检查来源与论证，回执可用于下一步 |
| `absent` | 未收到本轮发言，报告缺席 |
| `pending` | 已登记尝试，先查仍在运行的调用和服务记录 |
| `unconfirmed` | 未确认完整返回，检查回执中的原因 |
| `model_mismatch` | 服务报告的模型 ID 与请求不同，不计入有效回复 |
| `stale` 或 `outdated_or_invalid` | 输入已改变或记录不一致，保留旧记录并核实版本 |

中断时先查 `status`。不要删除启动记录来重发可能已经计费的请求。更换议题、修改已派发的证据或确认需要重来时，用新编号和新目录。

## 6. 散会和接续

至少有一位首轮有效回复时，主持人核对原始依据，写 `ROOM/decision.json`。没有人返回就直接向用户说明，不以组会名义生成结论。

```json
{
  "revision": "planes-01",
  "finding": "这次 B 比 A 远 70 厘米（E1）。是否换折法尚待验证。",
  "dissent": "先投 A 再投 B，且每种折法只有一架飞机（E2）。",
  "next_test": "由多位折纸人各做一对，平衡每对的投掷顺序。",
  "reopen_if": "两种顺序下新飞机对都显示稳定优势，再考虑改用 B。"
}
```

```bash
python -B -X utf8 skills/lab-meeting/scripts/meeting.py close ROOM
python -B -X utf8 skills/lab-meeting/scripts/meeting.py revisit ROOM planes-02
```

第一条把纪要和接续记录写入 `receipts/<revision>/`。下次开会时再运行第二条，从旧目录取出 `brief.next.json`，核对上次的行动和改判条件，补充新证据，另存为新目录的 `brief.json`。草稿默认没有证据，无法直接发送。旧回执和完整对话留在原处。
