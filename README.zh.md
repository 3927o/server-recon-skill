# server-recon

**[English](README.md) | 中文**

一个 [Claude Code](https://docs.claude.com/en/docs/claude-code) **skill**:调查一台陌生的 Linux/Unix 服务器,并生成一份**单文件 HTML 报告**,说明这台机器上跑着什么 —— 系统基础信息、监听中的服务、容器、定时任务,以及服务之间推断出的依赖关系。

把 Claude 指向一台你刚接手的机器("摸底 / 接手 / 盘点这台服务器"、"看看这台机器上跑了啥"),它会做**只读**的迭代式探查:先探测环境,再广扫一遍,然后逐个深挖未知服务直到能解释清楚,最后写成一份**结论先行**、新接手的人能真正读懂的报告。

## 报告长什么样

报告**结论先行**,把原始数据压到后面:

1. **概览** —— 一句话说清这是台什么机器、一段大白话总结、以及对最严重问题的红色提醒。
2. **运行方式** —— 用叙述讲清请求 / 数据是怎么流动的(谁调用谁)。
3. **需要关注的问题** —— 把运维发现做成卡片(后果 + 修复建议),最严重的排在最前。
4. **详细清单** —— 主机、网络/端口、各服务卡片、容器、定时任务 —— 折叠收起,供查具体信息时展开。

**▶ 在线示例**(通过 htmlpreview.github.io 在浏览器中预览):

- **中文** —— [`examples/demo.zh.html`](examples/demo.zh.html) · [在浏览器打开](https://htmlpreview.github.io/?https://github.com/3927o/server-recon-skill/blob/main/examples/demo.zh.html)
- **English** —— [`examples/demo.html`](examples/demo.html) · [在浏览器打开](https://htmlpreview.github.io/?https://github.com/3927o/server-recon-skill/blob/main/examples/demo.html)

两份都由一台**虚构的**生产服务器(`app-prod-01`)渲染而来,故意塞满了各种情况 —— 暴露的 Redis/Elasticsearch、可疑的 cron 任务、未识别的二进制、容器、以及一个已停止维护(EOL)的服务 —— 用来展示报告的每一个部分。源输入:[`examples/demo.zh.json`](examples/demo.zh.json) / [`examples/demo.json`](examples/demo.json)。

## 安装

把 skill 放到你的 Claude Code skills 目录:

```bash
git clone https://github.com/3927o/server-recon-skill.git ~/.claude/skills/server-recon
```

(或者直接把文件夹拷过去,让它位于 `~/.claude/skills/server-recon/SKILL.md`。)Claude 会自动识别;让运行在目标机器上、或已 SSH 到目标机器的 Claude 去探查 / 审计 / 交接这台服务器即可触发。

## 工作方式

- **迭代式发现,而非固定清单。** 环境探测 → 广扫(端口、进程、单元、容器、cron)→ 对每个未知项最多 5 轮定向调查 → 渲染。
- **对每个服务**,它会尝试回答:*这是什么?谁在用它?它用了什么?由谁管理?* —— 并标注置信度(`confirmed` / `likely` / `guess` / `unidentified`),把证据链放在"为什么这么判断"的折叠区里。
- 在配置中找到的**依赖边**(`proxy_pass`、`redis://`、`postgres://`、broker URL……)会被串成"运行方式"那段叙述。

### 只读,并分风险等级

这个 skill 从不安装软件包、修改配置或重启服务。命令按风险分级:

- **绿色** —— 放心执行(`ps`、`ss -tlnp`、`systemctl status`、读取非机密配置、软件包查询……)。
- **黄色** —— 执行,但先用一句话说明意图(`find /`、不加限制的 `journalctl`、大日志文件……)。
- **红色** —— 必须在对话中获得用户明确确认(`sudo`、全系统 `lsof`、读取 `auth.log`/`secure`/`~/.ssh`、连接活跃数据库、网络请求)。被拒绝的红色命令会记录在报告的**已跳过**一节。

### 双语输出

在暂存 JSON 中设置 `lang` 为 `"en"`(默认)或 `"zh"`(简体中文);渲染器会切换章节标题、表头,以及严重程度/置信度标签。自由文本部分由 Claude 用所选语言书写。要新增语种,扩展 `scripts/render.py` 里的 `STRINGS` 表即可。

## 目录结构

```
server-recon/
├── SKILL.md                  # Claude 遵循的 skill 指令
├── references/
│   ├── schema.md             # 暂存 JSON 的字段级 schema
│   └── noise-filter.md       # 可从报告中省略的系统单元/进程
├── scripts/
│   └── render.py             # 纯标准库 Python:暂存 JSON → 单文件 HTML
└── examples/
    ├── demo.json             # 虚构示例输入(英文)
    ├── demo.html             # 渲染后的示例报告(英文)
    ├── demo.zh.json          # 虚构示例输入(中文)
    └── demo.zh.html          # 渲染后的示例报告(中文)
```

## 手动渲染

渲染器零依赖(仅 Python 3 标准库)。给它一个暂存 JSON 文件,它会在旁边写出 HTML:

```bash
python3 scripts/render.py path/to/server-recon-<host>-<timestamp>.json
# → path/to/server-recon-<host>-<timestamp>.html
```

输出是一个单文件、自包含的 HTML —— CSS 和 JS 都内联,无任何外部依赖 —— 可以直接邮件发送或放到内部 wiki 上。

## 许可证

MIT
