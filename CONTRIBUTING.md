# 参与「开组会！」的开发

[English](CONTRIBUTING.en.md) · [首页](README.md) · [操作指南](docs/usage.md)

欢迎用中文或英文提问。第一次贡献可以从纸飞机示例开始，检查某条命令能否在新目录里直接运行。

## 发现问题

先搜索已有 Issue。报告问题时说明 Python 版本、操作系统、使用方式和预期结果，再附一条能重现问题的命令。请用虚构数据复现。真实会议记录、密钥、内部路径和未公开数据留在本地。

如果问题涉及凭据泄露或未授权发送，请停止相关调用。可用时通过仓库 Security 页的私密报告渠道联系维护者。没有私密入口时，公开 Issue 只说明需要私下联系，不要贴出利用细节、原始日志或秘密。

## 改进一件事

| 要改变的行为 | 从这里读起 |
| --- | --- |
| 哪句话会开会、如何判断分歧 | [主持规则](skills/lab-meeting/SKILL.md) |
| 预览、出席、互评和接续 | [会议流程](skills/lab-meeting/scripts/meeting.py) |
| 模型请求、返回状态和错误处理 | [服务接口](skills/lab-meeting/scripts/providers.py) |
| 复现一个边界情况 | [会议测试](tests/test_meeting.py) · [接口测试](tests/test_providers.py) |

从 `main` 新建短期分支。每个 PR 聚焦一个行为。涉及新增服务或变更会议信息的分享范围时，先用 Issue 说明会发出什么、由谁接收、失败时如何判定。接口测试应使用模拟回包，覆盖正常返回和不完整返回，避免把密钥、原文或付费请求引入测试。

在仓库根目录执行离线检查。需要 Python 3.10 或以上版本。

```bash
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 skills/lab-meeting/scripts/meeting.py demo --lang zh
python -B -X utf8 skills/lab-meeting/scripts/meeting.py demo --lang en
```

PR 写清问题、原行为、改动和验证结果。命令或输出变化时同步中英文说明。贡献者可以先用熟悉的语言说明，维护者在合并前核对另一版。注明哪些测试用的是模拟回复，哪些做过真实联调。

## 维护与发布

- 用 Issue 跟踪可以验证的问题。维护者按缺陷、文档或功能分类，只有已选入近期版本的事项才加入里程碑。
- 审阅 PR 时对照原 Issue 复现结果，重点检查预览能否保持本地、缺席者会不会被算成出席、接续是否误用旧证据。
- 从核对过的提交打版本标签，如 `v0.1.0`。运行 `python -B tools/package_skill.py dist`，把生成的压缩包解到空目录，从中运行两种语言的演示。保留 MIT 许可。
- 在同一份 Release 中列出中英文变化、安装方式、测试环境与未验证项，附上技能包和 SHA-256。发布前检查文件清单。出现回归时用修复版本说明影响，保留原标签。
