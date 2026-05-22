# server-recon

**English | [中文](README.zh.md)**

A [Claude Code](https://docs.claude.com/en/docs/claude-code) **skill** that investigates an unfamiliar Linux/Unix server and produces a single, self-contained HTML report describing what's running on it — system basics, listening services, containers, scheduled jobs, and the inferred dependencies between services.

Point Claude at a box you just inherited ("摸底/接手/盘点 this server", "tell me what's running here") and it does iterative, **read-only** discovery: probes the environment, scans broadly, digs into each unknown service until it can explain it, and writes up a conclusions-first report a new operator can actually read.

## What the report looks like

The report leads with conclusions and pushes raw data to the back:

1. **Overview** — one line on what the machine *is*, a plain-language summary, and an alert for the worst finding.
2. **How it runs** — a narrative of the request / data flow (what talks to what).
3. **Things to watch** — operational findings as cards (consequence + suggested fix), worst first.
4. **Detailed reference** — host, network/ports, per-service cards, containers, scheduled jobs — folded, for looking things up.

**▶ Live demo** (preview in the browser via htmlpreview.github.io):

- **English** — [`examples/demo.html`](examples/demo.html) · [open in browser](https://htmlpreview.github.io/?https://github.com/3927o/server-recon-skill/blob/main/examples/demo.html)
- **中文** — [`examples/demo.zh.html`](examples/demo.zh.html) · [open in browser](https://htmlpreview.github.io/?https://github.com/3927o/server-recon-skill/blob/main/examples/demo.zh.html)

Both are rendered from a **fictional** production box (`app-prod-01`) deliberately seeded with a full range of findings — exposed Redis/Elasticsearch, a suspicious cron job, an unidentified binary, containers, and an EOL service — to show every part of the layout. Source inputs: [`examples/demo.json`](examples/demo.json) / [`examples/demo.zh.json`](examples/demo.zh.json).

## Install

Drop the skill into your Claude Code skills directory:

```bash
git clone https://github.com/3927o/server-recon-skill.git ~/.claude/skills/server-recon
```

(Or copy the folder so it lives at `~/.claude/skills/server-recon/SKILL.md`.) Claude picks it up automatically; trigger it by asking Claude — running on or SSH'd into the target host — to explore / audit / hand off the server.

## How it works

- **Iterative discovery, not a fixed checklist.** Environment probe → broad scan (ports, processes, units, containers, cron) → up to 5 rounds of targeted investigation per unknown → render.
- **For each service** it tries to answer: *What is it? Who uses it? What does it use? How is it managed?* — and records a confidence level (`confirmed` / `likely` / `guess` / `unidentified`) with the evidence trail behind a "Why we think so" expander.
- **Dependency edges** (`proxy_pass`, `redis://`, `postgres://`, broker URLs, …) found in configs become the "How it runs" narrative.

### Read-only, with risk tiers

The skill never installs packages, edits configs, or restarts services. Commands are graded:

- **Green** — run freely (`ps`, `ss -tlnp`, `systemctl status`, reading non-secret configs, package queries…).
- **Yellow** — run, but state intent first (`find /`, unbounded `journalctl`, large logs…).
- **Red** — require explicit user confirmation in chat (`sudo`, system-wide `lsof`, reading `auth.log`/`secure`/`~/.ssh`, talking to live databases, network requests). Declined red commands are recorded in the report's **Skipped** section.

### Bilingual output

Set `lang` in the staging JSON to `"en"` (default) or `"zh"` (Simplified Chinese); the renderer flips section headings, table columns, and severity/confidence labels. Free-form prose is written in the chosen language by Claude. Add another locale by extending the `STRINGS` table in `scripts/render.py`.

## Layout

```
server-recon/
├── SKILL.md                  # the skill instructions Claude follows
├── references/
│   ├── schema.md             # staging JSON schema, field by field
│   └── noise-filter.md       # OS units/processes safe to omit from the report
├── scripts/
│   └── render.py             # pure-stdlib Python: staging JSON → single-file HTML
└── examples/
    ├── demo.json             # fictional sample input (English)
    ├── demo.html             # rendered sample report (English)
    ├── demo.zh.json          # fictional sample input (Chinese)
    └── demo.zh.html          # rendered sample report (Chinese)
```

## Rendering manually

The renderer is dependency-free (Python 3 stdlib only). Given a staging JSON file it writes the HTML next to it:

```bash
python3 scripts/render.py path/to/server-recon-<host>-<timestamp>.json
# → path/to/server-recon-<host>-<timestamp>.html
```

The output is a single self-contained HTML file — CSS and JS inlined, no external dependencies — safe to email or drop on an internal wiki.

## License

MIT
