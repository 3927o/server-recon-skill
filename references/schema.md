# Staging JSON schema

The recon writes one JSON file as it goes, then `render.py` turns it into HTML. Keep all timestamps as ISO 8601 strings. Anything optional can be omitted; the renderer handles missing fields gracefully.

## Top-level shape

```json
{
  "schema_version": 1,
  "generated_at": "2025-05-18T14:32:00+08:00",
  "lang": "en",
  "overview": { ... },
  "host": { ... },
  "resources": { ... },
  "network": { ... },
  "services": [ ... ],
  "containers": [ ... ],
  "scheduled_jobs": [ ... ],
  "notes": [ ... ],
  "skipped": [ ... ]
}
```

### `lang`

UI language for the rendered HTML. Currently supported: `"en"` (default) and `"zh"` (Simplified Chinese). Anything else falls back to English. The value flips fixed UI strings (section headings, table columns, confidence/severity labels). Free-form content fields (`reasoning`, `notes.message`, etc.) are passed through as you wrote them — see the **Report language** section in `SKILL.md` for what to translate and what to leave literal.

## `overview`

The conclusions-first lead of the report. Renders at the very top (before any tables) as a plain-language summary, plus a separate "How it runs" section. **Write this last**, after you've investigated everything — it's the synthesis a colleague reads first to get oriented. All fields optional; if you omit `overview` entirely the renderer simply skips the section (older staging files still render).

```json
{
  "lead": "这是一台阿里云 ECS,既跑个人网站 narcissus.life,也当作代理节点。",
  "summary": [
    "对外由 Caddy 统一接管 80/443,后端挂三个站点;AI 聊天用 Open WebUI 容器。",
    "同时机器上跑着 ShellCrash,本机的出站流量都经它转发。"
  ],
  "architecture": [
    "公网请求 → Caddy(:443)→ 按域名分流:narcissus.life 静态站 / chat 反代到 Open WebUI / webdav 网盘",
    "ShellCrash 单独接管本机的 DNS 解析与出站流量(连 Caddy 拉证书也走它)"
  ],
  "alert": "存在 2 个严重问题:ShellCrash 控制台与代理端口对外开放且弱口令/空密码。",
  "facts": ["阿里云 ECS · 2核/1.6G", "磁盘 / 已用 54%", "1 个运行中容器(+3 个废弃)"]
}
```

Field meanings:

- **`lead`** — one sentence: what is this machine, in plain language. Shown bold at the top.
- **`summary`** — array of short paragraphs expanding on `lead`. Plain prose, no jargon dumps.
- **`architecture`** — array of bullets narrating *how the box runs* (the request / data flow, what talks to what). Renders as the "How it runs" section. This is where you turn the `depends_on` edges into a story a human can follow.
- **`alert`** *(optional)* — a one-line headline of the most serious finding, shown in red. If omitted, the renderer auto-generates one from the count of `critical` / `warning` notes.
- **`facts`** — array of short chip strings (specs / counts) shown as tags. Keep literal: numbers, product names.

## `host`

What kind of machine this is. Filled in during the environment probe.

```json
{
  "hostname": "web-prod-03",
  "os": "Ubuntu 22.04.4 LTS",
  "kernel": "5.15.0-105-generic",
  "arch": "x86_64",
  "uptime": "37 days, 4:12",
  "boot_time": "2025-04-11T10:20:00+08:00",
  "timezone": "Asia/Shanghai",
  "init_system": "systemd",
  "package_managers": ["dpkg", "apt"],
  "containerized": false,
  "container_runtime_detected": ["docker"],
  "current_user": "ubuntu",
  "logged_in_users": ["ubuntu (pts/0, from 10.0.0.5)"]
}
```

`containerized: true` if PID 1 isn't init/systemd or if `/.dockerenv` exists — flag it because investigation conclusions change.

## `resources`

```json
{
  "cpu_model": "Intel Xeon Platinum 8259CL",
  "cpu_cores": 8,
  "memory_total_gb": 31.4,
  "memory_used_gb": 22.1,
  "load_avg": [1.23, 1.45, 1.30],
  "disks": [
    {
      "mount": "/",
      "fs": "ext4",
      "size_gb": 100,
      "used_gb": 67,
      "used_pct": 67
    }
  ]
}
```

## `network`

```json
{
  "interfaces": [
    {"name": "eth0", "addrs": ["10.0.1.42/24"], "state": "UP"}
  ],
  "default_gateway": "10.0.1.1",
  "listening": [
    {
      "proto": "tcp",
      "address": "0.0.0.0",
      "port": 80,
      "pid": 1234,
      "process": "nginx",
      "user": "www-data",
      "service_ref": "svc_nginx"
    }
  ]
}
```

`service_ref` links to the `id` of an entry in `services`. Leave it `null` until you've created the service record.

## `services`

The heart of the report. One entry per identified (or attempted) service.

```json
{
  "id": "svc_nginx",
  "name": "nginx",
  "summary": "本机对外的统一入口,反代后端 + 提供静态文件。",
  "kind": "web-server",
  "version": "1.22.1",
  "confidence": "confirmed",
  "managed_by": {
    "type": "systemd",
    "unit": "nginx.service",
    "exec_start": "/usr/sbin/nginx -g 'daemon on; master_process on;'",
    "user": "root (master), www-data (workers)"
  },
  "binary": "/usr/sbin/nginx",
  "package": "nginx (apt)",
  "config_paths": ["/etc/nginx/nginx.conf", "/etc/nginx/sites-enabled/"],
  "ports": [
    {"proto": "tcp", "port": 80, "bind": "0.0.0.0"},
    {"proto": "tcp", "port": 443, "bind": "0.0.0.0"}
  ],
  "exposes_externally": true,
  "depends_on": [
    {"target": "svc_myapp", "via": "proxy_pass to 127.0.0.1:8080", "kind": "http-upstream"}
  ],
  "used_by": [
    {"source": "external", "via": "public traffic", "kind": "http"}
  ],
  "reasoning": [
    "Listening on :80 and :443, master process is nginx",
    "Binary /usr/sbin/nginx owned by apt package `nginx`, version 1.22.1",
    "Two server blocks in sites-enabled: api.example.com → 127.0.0.1:8080, static → /var/www/static",
    "→ Public-facing reverse proxy + static file server"
  ],
  "notes": []
}
```

Field meanings:

- **`summary`** *(optional, recommended)* — one plain-language sentence: what this service is and what it's for. Renders as a one-liner under the service name, so a reader gets the gist before scanning the technical fields. Write it in the report language.
- **`kind`** — free-form short tag for the category. Examples: `web-server`, `app-server`, `database`, `cache`, `queue`, `proxy`, `auth`, `metrics`, `log-shipper`, `cron-job`, `custom-binary`, `unknown`.
- **`confidence`** — one of `confirmed`, `likely`, `guess`, `unidentified`. The renderer color-codes by this.
- **`managed_by.type`** — `systemd`, `docker`, `podman`, `supervisor`, `init.d`, `cron`, `raw-process`, `unknown`.
- **`depends_on`** — outgoing edges. Each has `target` (service id), `via` (human-readable evidence), `kind` (`http-upstream`, `db-connection`, `cache-connection`, `queue`, `api-call`, `unknown`).
- **`used_by`** — incoming edges. `source` can be a service id or one of the special values `"external"`, `"localhost"`, `"unknown"`.
- **`reasoning`** — short bullets, render shows them in a collapsible "Why we think so" section.
- **`notes`** — anything operationally interesting about this specific service (bound to 0.0.0.0, running as root, version is old, etc.). These render *inside the service card only*. They are **not** auto-merged into the top-level "Things to watch" section — if a finding deserves to surface there (anything `warning`/`critical`), add a matching entry to the top-level `notes` array as well, with a `service_ref` back to this service.

For `unidentified` services, fill in what you can — at minimum `ports`, `binary` (if known), and `reasoning` (the evidence trail you collected). Set `name` to something descriptive like "unknown service on :8800".

## `containers`

```json
{
  "id": "ctr_abc123",
  "container_id": "abc123def",
  "name": "myapp-redis-1",
  "image": "redis:7.2",
  "status": "Up 4 days",
  "ports": ["6379/tcp -> 127.0.0.1:6379"],
  "labels": {"com.docker.compose.project": "myapp"},
  "service_ref": "svc_redis",
  "notes": []
}
```

If the container *is* the service (no separate systemd unit, it's just `docker run`), still create both records — the `containers` entry is the lifecycle view, the `services` entry is the functional view. Link them via `service_ref`.

## `scheduled_jobs`

```json
{
  "source": "crontab:root",
  "schedule": "0 3 * * *",
  "command": "/usr/local/bin/backup.sh",
  "looks_suspicious": false,
  "notes": "Daily backup script, last modified 2024-12-03"
}
```

systemd timers go here too, with `source: "systemd-timer:backup.timer"`.

## `notes`

Top-level operational findings. This array drives the **"Things to watch"** section, which renders near the *top* of the report (right after the overview), not at the bottom. `critical` and `warning` notes render as prominent cards (title + plain-language consequence + suggested fix); `info` notes collapse into a compact "Other notes" list.

```json
{
  "severity": "critical",
  "category": "exposure",
  "title": "Redis 对全网开放且没有密码",
  "message": "Redis 监听在 0.0.0.0:6379,未设密码。任何能连到这台机器网络的人都能直接读写缓存、甚至借机执行命令。",
  "fix": "立即把它绑回 127.0.0.1,或设置密码 + 防火墙限制来源。",
  "service_ref": "svc_redis"
}
```

Field meanings:

- **`severity`** — `info`, `warning`, `critical`. Drives card vs. list placement and color.
- **`category`** — free-form, useful values: `exposure`, `resource`, `config`, `version`, `permissions`, `failed-unit`, `unmanaged-binary`.
- **`title`** *(optional, recommended for warning/critical)* — a short headline shown bold on the card. If omitted, only the severity label shows.
- **`message`** — the body. **Write the consequence in plain language** ("anyone on the network can read/write the cache"), not just the raw fact ("bind 0.0.0.0").
- **`fix`** *(optional, recommended)* — one line of concrete remediation, rendered as a "Suggestion:" line under the message.
- **`service_ref`** *(optional)* — id of the related service; renders as a jump link to that service's card.

## `skipped`

Red-tier commands the user declined, so the report records that the area wasn't investigated.

```json
{
  "command": "sudo cat /var/log/auth.log | tail -100",
  "purpose": "Check for suspicious login attempts",
  "reason": "User declined"
}
```
