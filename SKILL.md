---
name: server-recon
description: Investigate an unfamiliar server (one Claude can run bash on) and produce a single-file HTML report describing what's running on it — system basics, listening services, containers, scheduled jobs, and inferred dependencies between services. Use this whenever the user wants to "understand", "explore", "audit", "take over", "hand off", "get familiar with", or "摸底/接手/盘点" a server, VPS, EC2/ECS instance, droplet, or any Linux/Unix host they SSH'd into. Trigger even when the user just says "tell me what's running on this box" or pastes a hostname and asks "what is this". Read-only investigation — never installs packages, modifies configs, or restarts services. High-risk commands (sudo, lsof full scan, reading auth logs) require explicit user confirmation in chat before execution.
---

# Server Recon

You've been pointed at an unfamiliar machine and need to figure out what it does. Not run a fixed checklist — actually understand it. The goal is a report where every listening port, every running service, every container has an explanation, written in a way that someone taking over this machine can read it and feel oriented.

This skill assumes you can execute bash locally on the target host (Claude Code on the box, or any agent with shell access).

## The shape of the work

Recon is **iterative discovery**, not a script. You scan broadly, find unknowns, dig into each unknown until you understand it (or hit the depth limit), then write up what you found. Concretely:

1. **Environment probe** (one round) — figure out what kind of machine this is
2. **Broad scan** (one round) — pull listening ports, processes, systemd units, containers, cron, package manager
3. **Targeted investigation** (multiple rounds) — for each unidentified service, dig until you can answer the four questions below or you've used your budget
4. **Render** — emit structured JSON to a staging file as you go, render HTML at the end

For each service you discover, try to answer:
- **What is it?** (named software? self-built binary? known middleware?)
- **Who uses it?** (which clients connect to it; is it exposed externally?)
- **What does it use?** (downstream DBs, caches, external APIs)
- **How is it managed?** (systemd unit, docker, supervisor, raw process, cron-launched?)

Answer what you can. Be honest about what you can't — "unidentified" is a valid status and more useful than a guess.

## Risk tiers and confirmation

Three tiers. Don't ask Claude to judge each command in the moment — follow this table.

**Green (run freely):**
- Reading `/proc/*`, `/etc/*` config files (non-secrets), `/var/log/` files that aren't `auth.log`/`secure`
- `ps`, `pstree`, `ss -tlnp`, `ss -tnp` (established connections too, this is fine)
- `systemctl status`, `systemctl list-units`, `systemctl list-timers`
- `docker ps`, `docker inspect`, `docker logs --tail 50`, `podman ps`
- `df`, `du` with depth limits, `free`, `uname`, `lsb_release`, `hostnamectl`
- `journalctl --no-pager -n 200` for a specific unit
- Package queries: `dpkg -l`, `dpkg -S`, `rpm -qa`, `rpm -qf`, `apk info`
- `crontab -l`, reading `/etc/cron.*` and `/var/spool/cron/*`
- `which`, `file`, `strings | head`, `--version`, `--help`
- `cat`/`head`/`tail` on config files in `/etc`

**Yellow (run, but state intent in one line first; no confirmation wait):**
- Anything that might be slow or produce huge output: `find /` (always bound with `-maxdepth` or specific path), `du -sh /*`
- `journalctl` without `-n` limit
- Reading large log files (>10MB)
- `docker logs` without `--tail`

**Red (must get user confirmation in chat before running):**
- Anything with `sudo`
- `lsof` system-wide (slow + reveals a lot; targeted `lsof -p <pid>` is yellow)
- Reading `/var/log/auth.log`, `/var/log/secure`, `~/.ssh/`, `/etc/shadow` (stat is fine, content is red)
- Touching databases: `mysql -e`, `psql -c`, `redis-cli`, even read-only — these speak to a live service
- Network requests to anywhere
- Anything writing to disk outside of the report's own staging file

For red commands: state the command, what it'll reveal, the risk, then wait for the user. They confirm with "yes", "1", "确认", or similar. If they say no, note it in the report's "skipped" section and move on.

## Step 1: Environment probe

Don't assume Linux + systemd + Docker. Probe first, branch later. Run this batch as green:

```bash
uname -a
cat /etc/os-release 2>/dev/null || cat /etc/*release 2>/dev/null
hostnamectl 2>/dev/null
command -v systemctl docker podman supervisorctl rc-service service 2>/dev/null
command -v dpkg rpm apk pacman 2>/dev/null
id
who
uptime
date
cat /proc/1/comm 2>/dev/null  # what's PID 1
```

The output tells you what flavor of machine this is and which probes are available downstream. Record it — this becomes the report's "Host" section.

If `/proc/1/comm` is something unusual (not systemd/init/openrc-init), you might be in a container or on something exotic — say so in the report and adjust expectations.

## Step 2: Broad scan

Run these in parallel where possible. All green.

```bash
# Listening ports → process → user
ss -tlnp 2>/dev/null; ss -ulnp 2>/dev/null
# (fall back to `netstat -tlnp` on old systems if ss is missing)

# Established connections — for dependency inference
ss -tnp state established 2>/dev/null

# Processes, sorted by RSS
ps auxf --sort=-rss | head -50

# systemd surface area
systemctl list-units --type=service --state=running --no-pager 2>/dev/null
systemctl list-units --state=failed --no-pager 2>/dev/null
systemctl list-timers --no-pager 2>/dev/null

# Containers
docker ps -a 2>/dev/null
podman ps -a 2>/dev/null

# Cron
ls -la /etc/cron.* /etc/crontab 2>/dev/null
for u in $(cut -d: -f1 /etc/passwd); do crontab -l -u "$u" 2>/dev/null | head -20 | sed "s/^/[$u] /"; done

# Disk / mounts (for "anything weird mounted?" signal)
df -hT
mount | grep -v "^/dev/loop\|^tmpfs\|^cgroup\|^proc\|^sys\|^devpts\|^mqueue"

# Network
ip -br addr; ip -br route
```

After this, you should have a working list of:
- Listening sockets (port → pid → process name → user)
- Established connections (pid → remote ip:port)
- Running systemd services (filter out the OS noise — see the filter list in `references/noise-filter.md`)
- Containers
- Scheduled jobs

This is your **target list** for step 3.

## Step 3: Targeted investigation

For each item on the target list that isn't immediately obvious (nginx serving on 80/443 is obvious; a Go binary in `/opt/myapp` listening on 8800 is not), run up to **5 rounds** of investigation. After 5 rounds without confident identification, mark it `unidentified` and write down the trail of evidence.

### Techniques (in rough order of cost)

**Cheap, do these first:**

```bash
# What is this process really?
readlink /proc/<pid>/exe
cat /proc/<pid>/cmdline | tr '\0' ' '; echo
readlink /proc/<pid>/cwd
cat /proc/<pid>/environ | tr '\0' '\n' | grep -iE 'host|url|port|env|conf|home' | head -20
ls -la /proc/<pid>/fd/ 2>/dev/null | head  # what files/sockets it has open

# Who owns this binary?
dpkg -S /path/to/binary 2>/dev/null || rpm -qf /path/to/binary 2>/dev/null || apk info --who-owns /path/to/binary 2>/dev/null

# What does the binary say about itself?
file /path/to/binary
/path/to/binary --version 2>&1 | head -5
/path/to/binary --help 2>&1 | head -20
strings /path/to/binary 2>/dev/null | grep -iE 'version|usage|^https?://' | head -10
```

**Medium cost:**

```bash
# systemd unit details
systemctl cat <unit>
systemctl show <unit> --no-pager | grep -E '^(Description|ExecStart|User|Group|WorkingDirectory|EnvironmentFile)='

# Container details
docker inspect <id> --format '{{.Config.Image}} {{.Config.Cmd}} {{.Config.Env}} {{.Config.Labels}}'
docker logs --tail 30 <id>

# Find config files near the binary
ls -la $(dirname /path/to/binary)
# common config locations
ls -la /etc/<servicename>* 2>/dev/null
find /opt /srv /var/lib -maxdepth 3 -name "*.conf" -o -name "*.yaml" -o -name "*.yml" -o -name "*.toml" 2>/dev/null | head -20
```

**Cross-reference (this is where the report gets good):**

When you find a config file, read it for `upstream`, `proxy_pass`, `host=`, `redis://`, `postgres://`, `mongodb://`, AMQP URLs, S3 endpoints, etc. These are the **dependency edges** — record them. They tell you "this service talks to that one" and make the report useful.

For nginx/caddy/apache specifically: parse `server_name` and upstream/proxy_pass targets. These are the public face of the box.

### When to stop a thread

You've done enough investigation on a service when you can fill in the four-question card (what / who-uses / what-it-uses / how-managed) with reasonable confidence. If after 5 rounds you can't, fill in what you have, set `confidence: "unidentified"`, and include the **evidence trail** so a human reading the report can pick up where you left off.

### What goes in "things to notice"

These aren't checked off a list — they emerge while you investigate. Note anything a competent operator would raise an eyebrow at:
- Service running as root that doesn't need to (web app, app server)
- Service bound to `0.0.0.0` that looks like it should be local-only (Redis, DB, Elasticsearch, admin panels)
- Failed systemd units
- Disk mounts above ~85%
- OOM kills in dmesg / journal recently
- Two versions of the same software installed (e.g., MySQL 5.7 and 8.0)
- Cron jobs running scripts in `/tmp`, `/home/<user>/`, or with suspicious names
- Containers running `--privileged` or with the docker socket mounted
- Configs referencing IPs/hostnames that don't resolve or aren't reachable
- Binaries in `/opt`, `/usr/local/bin`, etc. with no package owner (likely manually installed; track who/when if possible via `stat`)

If you see none of these, the report's "Notes" section just says "Nothing unusual surfaced during investigation" — don't pad it.

## Step 4: Staging and render

Don't write HTML incrementally. As you investigate, append structured records to a staging JSON file, then render at the end. This way a partial recon (you got interrupted) still has usable data.

**Staging file location:** `~/server-recon-<hostname>-<YYYYMMDD-HHMMSS>.json`
**Final report location:** same path, `.html` extension.

The render script is `scripts/render.py` (bundled with this skill). It takes the JSON path as argument and writes the HTML next to it. Run it as the final step:

```bash
python3 /path/to/this/skill/scripts/render.py ~/server-recon-<hostname>-<timestamp>.json
```

The script produces a **single self-contained HTML file** (CSS and JS inlined, no external dependencies). Tell the user the file path when you're done.

For the schema of the staging JSON, see `references/schema.md`. Append to it as you go using a small helper pattern — read JSON, mutate Python dict, write back. Write **atomically** (dump to a temp file, then `os.replace` it over the target) so an interrupted run never leaves a half-written file the renderer can't parse. Don't try to be clever with streaming JSON.

### Report language

Pick the language to match the user's. Set the `lang` field at the top of the staging JSON:

- `"lang": "en"` — English (default if you omit the field).
- `"lang": "zh"` — Chinese (Simplified). The renderer flips section headings, table columns, confidence/severity labels, and the report chrome into Chinese.

How to decide:
- If the user has been writing in Chinese (this turn or earlier in the session), use `"zh"`.
- If they've been writing in English, use `"en"`.
- If mixed or unclear, mirror the language of their most recent substantive message.
- Don't ask; pick the obvious one and move on.

What you write in that language vs. leave literal:

- **Translate** (write in the chosen language): `reasoning` bullets, `notes` messages, `scheduled_jobs.notes`, free-form `service.name` when it's a description rather than a brand (e.g. "未命名服务" vs "Caddy"), and any other prose.
- **Leave literal** (always English / verbatim): file paths, package names, unit names, environment variable names, command lines, IP addresses, port numbers, kernel/distro version strings, vendor product names (Caddy, Nginx, Docker, ShellCrash…), `kind` tags (`web-server`, `proxy`, `cache`, …), `confidence` values (`confirmed`/`likely`/…), `severity` values (`info`/`warning`/`critical`), and `category` values. The renderer's i18n table converts those into the right language on render; you don't.

To extend the language set, add another entry to `STRINGS` in `scripts/render.py` (copy the structure of the en/zh tables for the new locale) and mention it here.

## Report structure (conclusions first)

The report leads with conclusions and pushes raw data to the back. Top to bottom, the renderer emits:

1. **Overview** (`overview`) — a one-line "what is this machine", a short plain-language summary, an alert for the worst finding (auto-derived from note severities if you don't write one), and a few fact chips.
2. **How it runs** (`overview.architecture`) — a plain narrative of the request / data flow: what the entry point is, what it routes to, which databases / caches / upstreams things talk to. This is the *story*; turn your `depends_on` edges into it.
3. **Things to watch** (`notes`) — the operational findings, placed near the top so nobody misses them. `critical` / `warning` notes render as cards (title + consequence + fix); `info` notes collapse into a short list.
4. **Detailed reference** — host, network / ports, service cards, containers, scheduled jobs — folded, for looking up specifics.

So `overview` is **not** optional polish — it's the part a colleague reads first. Fill it in **last**, once you actually understand the box, and make `architecture` a real flow narrative (not just a list of service names). If you omit `overview`, the report still renders (it just opens straight into "Things to watch"), but a good recon always includes it.

## Writing for a human (content rules)

The report is read by a competent engineer who is new to this box. Write **conclusions**, not raw command output. Concretely:

- **Every service gets a one-line `summary`** — what it is and what it's for, in plain language, shown before the technical fields.
- **State the consequence, not just the fact.** A note's `message` should say what the finding *means* ("anyone on the network can read / write the cache, or run commands on the box"), not just the raw observation ("`bind 0.0.0.0`, no `requirepass`"). Give warning / critical notes a `title` and a `fix`.
- **Explain jargon in passing.** The first time an unfamiliar product or term appears, add a few words ("`node_exporter` — exposes host CPU / memory / disk metrics for a monitoring system to scrape; standard ops tooling, harmless").
- **Narrate the main flow** in `overview.architecture` — how a request travels through the box, what depends on what.
- **Make judgments.** Say which services are core business, which are background OS plumbing, which are dead or misconfigured. Don't present everything as equally important.
- **Tone:** clear written language — plain, but not chatty. Avoid slang and overly casual phrasing (write "相关访问行为将归属到本机", not "责任算你头上"; "可回收数 GB 空间", not "能清出好几个 G"). Keep file paths, commands, ports, and product names literal.

The `reasoning` trail (the "Why we think so" expander) is where the raw evidence belongs — keep the prose above it at conclusion level.

## Stopping conditions

The recon is "done" when:
- All listening ports have an explanation (or are explicitly marked unidentified with evidence)
- All running non-noise systemd units have an explanation
- All containers have an explanation
- All cron entries with non-obvious commands have been looked at

You do **not** need to explain every process in `ps` — only the long-running, non-trivial ones surface from the port/unit/container lists anyway.

## Reasoning trails

The user wants the report to include your reasoning (how you got from raw evidence to "this is X"), but not as wall-of-text — as collapsible details next to each service. When you record a service in the staging JSON, include a `reasoning` field that's 2–4 short bullets like:

```
- Port 6379 → process redis-server (pid 1823, user redis)
- Binary at /usr/bin/redis-server, owned by package `redis-server` (apt)
- /etc/redis/redis.conf has `bind 127.0.0.1` → local-only
- No ESTABLISHED connections to it from outside the box
→ Local Redis cache, used by something on this host
```

The render template will show this as a "Why we think so" expander.

## Confidence levels

For each service, set `confidence` to one of:
- `confirmed` — package-owned, version matches, behavior matches, no ambiguity
- `likely` — strong evidence but some piece missing (e.g., custom binary but config + behavior matches a known pattern)
- `guess` — best-effort identification from partial evidence
- `unidentified` — couldn't determine; evidence trail recorded for human follow-up

The render uses these for visual labels — be honest, the colors are useful only if `confirmed` actually means confirmed.

## References

- `references/schema.md` — Staging JSON shape, field-by-field
- `references/noise-filter.md` — systemd units / processes safe to omit from the report (kernel threads, OS-bundled services with nothing interesting to say)

## A note on tone in the report

Write report copy like you're handing this off to a colleague who's competent but new to this box. Skip narration ("I then ran ps..."). State findings. Use the reasoning expander for the "how I got there" part. The HTML template will keep things compact — don't try to fight it with verbose prose.
