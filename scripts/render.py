#!/usr/bin/env python3
"""
Render a server-recon staging JSON file to a single-file HTML report.

Usage:
    python3 render.py /path/to/server-recon-host-timestamp.json
    # writes /path/to/server-recon-host-timestamp.html

Pure standard library, no dependencies. Output is a single self-contained HTML
file (CSS and JS inlined). Background is light, info-dense, code in monospace.
Colors only surface for confidence/severity. No external fonts or CDNs.
"""

import html
import json
import os
import sys
from datetime import datetime


# ---------- i18n ----------

LANG = "en"

STRINGS = {
    "en": {
        # section headers
        "host": "Host",
        "resources": "Resources",
        "network": "Network",
        "services": "Services",
        "containers": "Containers",
        "scheduled": "Scheduled jobs",
        "notes": "Notes",
        "skipped": "Not investigated",
        "sections": "Sections",
        # report chrome
        "title": "Server recon — {name}",
        "generated_line": "Generated {ts} · {os} · {kernel}",
        # host rows
        "hostname": "Hostname",
        "os": "OS",
        "kernel": "Kernel",
        "arch": "Architecture",
        "uptime": "Uptime",
        "boot_time": "Boot time",
        "timezone": "Timezone",
        "init_system": "Init system",
        "package_managers": "Package managers",
        "container_runtimes": "Container runtimes",
        "containerized_host": "Containerized host",
        "current_user": "Current user",
        "logged_in": "Logged in",
        "yes": "yes",
        "no": "no",
        # resources
        "cpu": "CPU",
        "memory": "Memory",
        "load_avg": "Load avg",
        "cores_suffix": "cores",
        "mem_used_of_total": "{used} / {total} GB used",
        "mount": "Mount",
        "fs": "FS",
        "used": "Used",
        # network
        "interfaces": "Interfaces",
        "name": "Name",
        "addresses": "Addresses",
        "state": "State",
        "default_gateway": "Default gateway",
        "listening_sockets": "Listening sockets",
        "proto": "Proto",
        "bind": "Bind",
        "process": "Process",
        "service": "Service",
        "external": "external",
        "local": "local",
        "unmapped": "unmapped",
        "pid_user": "(pid {pid}, {user})",
        # service card
        "unnamed_service": "Unnamed service",
        "ports": "Ports",
        "binary": "Binary",
        "configs": "Configs",
        "exposed_externally": "Exposed externally",
        "none_word": "none",
        "talks_to": "Talks to",
        "used_by": "Used by",
        "managed_by_label": "managed by",
        "unknown": "unknown",
        "package_label": "package",
        "no_outgoing": "No outgoing dependencies recorded.",
        "no_incoming": "No incoming connections recorded.",
        "no_reasoning": "No reasoning recorded.",
        "why_we_think_so": "Why we think so",
        # services container
        "no_services_recorded": "No services recorded.",
        "no_non_os_services": "No non-OS services found.",
        "os_bundled_summary": "OS-bundled services ({n} items, default config)",
        "note": "Note",
        # containers
        "name_id": "Name / ID",
        "image": "Image",
        "status": "Status",
        # scheduled
        "source": "Source",
        "schedule_col": "Schedule",
        "command": "Command",
        # notes
        "nothing_unusual": "Nothing unusual surfaced during investigation.",
        # skipped
        "skipped_intro": "High-risk commands the user declined. Re-run the recon and approve these if you want them covered.",
        "purpose": "Purpose",
        "reason": "Reason",
        # confidence
        "conf_confirmed": "Confirmed",
        "conf_likely": "Likely",
        "conf_guess": "Guess",
        "conf_unidentified": "Unidentified",
        # severity
        "sev_info": "Info",
        "sev_warning": "Warning",
        "sev_critical": "Critical",
        # overview / how-it-runs / issues (conclusions-first)
        "overview": "Overview",
        "how_it_runs": "How it runs",
        "issues": "Things to watch",
        "issues_ranked": "ranked by severity",
        "other_notes": "Other notes",
        "reference": "Detailed reference",
        "reference_hint": "expand when you need the specifics",
        "alert_critical": "{n} critical issue(s) need attention — see “Things to watch” below.",
        "alert_warning": "{n} issue(s) worth attention — see “Things to watch” below.",
        "suggestion": "Suggestion",
        # html attr
        "html_lang": "en",
    },
    "zh": {
        "host": "主机",
        "resources": "资源",
        "network": "网络",
        "services": "服务",
        "containers": "容器",
        "scheduled": "定时任务",
        "notes": "备注",
        "skipped": "未调查",
        "sections": "目录",
        "title": "服务器摸底 — {name}",
        "generated_line": "生成于 {ts} · {os} · {kernel}",
        "hostname": "主机名",
        "os": "操作系统",
        "kernel": "内核",
        "arch": "架构",
        "uptime": "运行时长",
        "boot_time": "启动时间",
        "timezone": "时区",
        "init_system": "Init 系统",
        "package_managers": "包管理器",
        "container_runtimes": "容器运行时",
        "containerized_host": "容器化主机",
        "current_user": "当前用户",
        "logged_in": "已登录",
        "yes": "是",
        "no": "否",
        "cpu": "CPU",
        "memory": "内存",
        "load_avg": "负载",
        "cores_suffix": "核",
        "mem_used_of_total": "{used} / {total} GB 已用",
        "mount": "挂载点",
        "fs": "文件系统",
        "used": "已用",
        "interfaces": "网卡",
        "name": "名称",
        "addresses": "地址",
        "state": "状态",
        "default_gateway": "默认网关",
        "listening_sockets": "监听端口",
        "proto": "协议",
        "bind": "绑定",
        "process": "进程",
        "service": "服务",
        "external": "对外",
        "local": "本地",
        "unmapped": "未关联",
        "pid_user": "(pid {pid}, {user})",
        "unnamed_service": "未命名服务",
        "ports": "端口",
        "binary": "二进制",
        "configs": "配置",
        "exposed_externally": "对外暴露",
        "none_word": "无",
        "talks_to": "调用",
        "used_by": "被调用",
        "managed_by_label": "由",
        "unknown": "未知",
        "package_label": "包",
        "no_outgoing": "未记录出向依赖。",
        "no_incoming": "未记录入向连接。",
        "no_reasoning": "未记录推断依据。",
        "why_we_think_so": "推断依据",
        "no_services_recorded": "未记录任何服务。",
        "no_non_os_services": "未发现非系统自带服务。",
        "os_bundled_summary": "系统自带服务（{n} 项，默认配置）",
        "note": "说明",
        "name_id": "名称 / ID",
        "image": "镜像",
        "status": "状态",
        "source": "来源",
        "schedule_col": "调度",
        "command": "命令",
        "nothing_unusual": "未发现异常。",
        "skipped_intro": "用户拒绝执行的高风险命令。如需覆盖请重新执行并放行。",
        "purpose": "目的",
        "reason": "原因",
        "conf_confirmed": "已确认",
        "conf_likely": "大致确认",
        "conf_guess": "推测",
        "conf_unidentified": "未识别",
        "sev_info": "提示",
        "sev_warning": "警告",
        "sev_critical": "严重",
        "overview": "概览",
        "how_it_runs": "运行方式",
        "issues": "需要关注的问题",
        "issues_ranked": "按严重程度排列",
        "other_notes": "其他提示",
        "reference": "详细清单",
        "reference_hint": "需要查具体信息时再展开",
        "alert_critical": "存在 {n} 个严重问题需要处理 —— 详见下方“需要关注的问题”。",
        "alert_warning": "有 {n} 个问题值得关注 —— 详见下方“需要关注的问题”。",
        "suggestion": "建议",
        "html_lang": "zh-CN",
    },
}


def T(key, **kwargs):
    table = STRINGS.get(LANG) or STRINGS["en"]
    s = table.get(key) or STRINGS["en"].get(key) or key
    return s.format(**kwargs) if kwargs else s


# ---------- helpers ----------

def esc(s):
    if s is None:
        return ""
    return html.escape(str(s))


def fmt_pct(v):
    if v is None:
        return ""
    try:
        return f"{float(v):.0f}%"
    except (TypeError, ValueError):
        return esc(v)


def disk_bar_class(pct):
    try:
        p = float(pct)
    except (TypeError, ValueError):
        return ""
    if p >= 90:
        return "bar-critical"
    if p >= 80:
        return "bar-warning"
    return "bar-normal"


def conf_label(c):
    keys = {
        "confirmed": "conf_confirmed",
        "likely": "conf_likely",
        "guess": "conf_guess",
        "unidentified": "conf_unidentified",
    }
    if c in keys:
        return T(keys[c])
    return esc(c) if c else "—"


def severity_label(s):
    keys = {"info": "sev_info", "warning": "sev_warning", "critical": "sev_critical"}
    if s in keys:
        return T(keys[s])
    return esc(s)


# ---------- section renderers ----------

def render_overview(data):
    """Conclusions-first lead block. Skipped entirely if no overview provided."""
    ov = data.get("overview") or {}
    notes = data.get("notes") or []
    lead = ov.get("lead")
    summary = ov.get("summary") or []
    facts = ov.get("facts") or []
    if not (lead or summary or facts):
        return ""
    if isinstance(summary, str):
        summary = [summary]
    lead_html = f'<p class="lead">{esc(lead)}</p>' if lead else ""
    summary_html = "".join(f"<p>{esc(p)}</p>" for p in summary)

    # alert teaser: explicit override, else auto-derive from note severities
    teaser_html = ""
    alert = ov.get("alert")
    if alert:
        teaser_html = f'<p class="teaser">⚠ {esc(alert)}</p>'
    else:
        crit = sum(1 for n in notes if n.get("severity") == "critical")
        warn = sum(1 for n in notes if n.get("severity") == "warning")
        if crit:
            teaser_html = f'<p class="teaser">⚠ {T("alert_critical", n=crit)}</p>'
        elif warn:
            teaser_html = f'<p class="teaser warn">⚠ {T("alert_warning", n=warn)}</p>'

    chips_html = ""
    if facts:
        chips_html = '<div class="chips">' + "".join(
            f'<span class="chip">{esc(f)}</span>' for f in facts
        ) + "</div>"

    return f"""
<section id="overview">
  <h2>{T("overview")}</h2>
  <div class="ovw">
    {lead_html}
    {summary_html}
    {teaser_html}
    {chips_html}
  </div>
</section>
"""


def render_how_it_runs(overview):
    """Plain-language narrative of how the box runs. Skipped if no architecture."""
    ov = overview or {}
    arch = ov.get("architecture")
    if not arch:
        return ""
    if isinstance(arch, str):
        arch = [arch]
    items = "".join(f"<li>{esc(a)}</li>" for a in arch)
    return f"""
<section id="how">
  <h2>{T("how_it_runs")}</h2>
  <div class="arch"><ul>{items}</ul></div>
</section>
"""


def render_host(host):
    if not host:
        return ""
    rows = [
        (T("hostname"), host.get("hostname")),
        (T("os"), host.get("os")),
        (T("kernel"), host.get("kernel")),
        (T("arch"), host.get("arch")),
        (T("uptime"), host.get("uptime")),
        (T("boot_time"), host.get("boot_time")),
        (T("timezone"), host.get("timezone")),
        (T("init_system"), host.get("init_system")),
        (T("package_managers"), ", ".join(host.get("package_managers") or [])),
        (T("container_runtimes"), ", ".join(host.get("container_runtime_detected") or [])),
        (T("containerized_host"), T("yes") if host.get("containerized") else T("no")),
        (T("current_user"), host.get("current_user")),
        (T("logged_in"), ", ".join(host.get("logged_in_users") or [])),
    ]
    body = "".join(
        f"<tr><th>{esc(k)}</th><td>{esc(v) if v else '—'}</td></tr>"
        for k, v in rows
    )
    return f"""
<details class="ref" id="host" open>
  <summary>{T("host")}</summary>
  <div class="ref-body"><table class="kv">{body}</table></div>
</details>
"""


def render_resources(res):
    if not res:
        return ""
    summary_rows = [
        (T("cpu"), f"{esc(res.get('cpu_model') or '—')} ({esc(res.get('cpu_cores') or '?')} {T('cores_suffix')})"),
        (T("memory"), T("mem_used_of_total", used=esc(res.get('memory_used_gb') or '?'), total=esc(res.get('memory_total_gb') or '?'))),
        (T("load_avg"), ", ".join(str(x) for x in (res.get("load_avg") or [])) or "—"),
    ]
    summary = "".join(f"<tr><th>{esc(k)}</th><td>{v}</td></tr>" for k, v in summary_rows)

    disks = res.get("disks") or []
    if disks:
        disk_rows = []
        for d in disks:
            bar_cls = disk_bar_class(d.get("used_pct"))
            pct = d.get("used_pct") or 0
            disk_rows.append(f"""
              <tr>
                <td><code>{esc(d.get('mount'))}</code></td>
                <td>{esc(d.get('fs') or '—')}</td>
                <td>{esc(d.get('used_gb') or '?')} / {esc(d.get('size_gb') or '?')} GB</td>
                <td>
                  <div class="bar-wrap">
                    <div class="bar {bar_cls}" style="width:{esc(min(100, pct))}%"></div>
                    <span class="bar-label">{fmt_pct(pct)}</span>
                  </div>
                </td>
              </tr>
            """)
        disk_table = f"""
          <table class="data disks">
            <thead><tr><th>{T("mount")}</th><th>{T("fs")}</th><th>{T("used")}</th><th></th></tr></thead>
            <tbody>{''.join(disk_rows)}</tbody>
          </table>
        """
    else:
        disk_table = ""

    return f"""
<details class="ref" id="resources">
  <summary>{T("resources")}</summary>
  <div class="ref-body">
    <table class="kv">{summary}</table>
    {disk_table}
  </div>
</details>
"""


def render_network(net, services_by_id):
    if not net:
        return ""

    ifaces = net.get("interfaces") or []
    if ifaces:
        iface_rows = "".join(
            f"<tr><td><code>{esc(i.get('name'))}</code></td>"
            f"<td>{esc(', '.join(i.get('addrs') or []))}</td>"
            f"<td>{esc(i.get('state') or '—')}</td></tr>"
            for i in ifaces
        )
        iface_block = f"""
          <h3>{T("interfaces")}</h3>
          <table class="data">
            <thead><tr><th>{T("name")}</th><th>{T("addresses")}</th><th>{T("state")}</th></tr></thead>
            <tbody>{iface_rows}</tbody>
          </table>
          <p class="meta">{T("default_gateway")}: <code>{esc(net.get('default_gateway') or '—')}</code></p>
        """
    else:
        iface_block = ""

    listening = net.get("listening") or []
    if listening:
        rows = []
        for l in listening:
            svc_id = l.get("service_ref")
            svc = services_by_id.get(svc_id) if svc_id else None
            if svc:
                svc_link = f"<a href=\"#{esc(svc_id)}\">{esc(svc.get('name'))}</a>"
            else:
                svc_link = f"<span class=\"muted\">{T('unmapped')}</span>"
            bind_label = f"{esc(l.get('address'))}:{esc(l.get('port'))}"
            external = l.get("address") not in (None, "127.0.0.1", "::1", "localhost")
            ext_tag = f'<span class="tag tag-ext">{T("external")}</span>' if external else f'<span class="tag tag-local">{T("local")}</span>'
            pid_user = T("pid_user", pid=esc(l.get('pid') or '?'), user=esc(l.get('user') or '?'))
            rows.append(f"""
              <tr>
                <td><code>{esc(l.get('proto'))}</code></td>
                <td><code>{bind_label}</code> {ext_tag}</td>
                <td><code>{esc(l.get('process') or '—')}</code> <span class="muted">{pid_user}</span></td>
                <td>{svc_link}</td>
              </tr>
            """)
        listen_block = f"""
          <h3>{T("listening_sockets")}</h3>
          <table class="data ports">
            <thead><tr><th>{T("proto")}</th><th>{T("bind")}</th><th>{T("process")}</th><th>{T("service")}</th></tr></thead>
            <tbody>{''.join(rows)}</tbody>
          </table>
        """
    else:
        listen_block = ""

    return f"""
<details class="ref" id="network">
  <summary>{T("network")}</summary>
  <div class="ref-body">
    {iface_block}
    {listen_block}
  </div>
</details>
"""


def render_service(svc):
    sid = svc.get("id", "")
    conf = svc.get("confidence") or "guess"

    managed = svc.get("managed_by") or {}
    managed_str = ""
    if managed:
        mtype = managed.get("type", "?")
        unit = managed.get("unit") or managed.get("container_id") or ""
        managed_str = f"<code>{esc(mtype)}</code>" + (f" · <code>{esc(unit)}</code>" if unit else "")

    ports = svc.get("ports") or []
    if ports:
        port_strs = [
            f"<code>{esc(p.get('proto'))}/{esc(p.get('port'))}@{esc(p.get('bind'))}</code>"
            for p in ports
        ]
        ports_html = " ".join(port_strs)
    else:
        ports_html = f'<span class="muted">{T("none_word")}</span>'

    deps = svc.get("depends_on") or []
    dep_items = ""
    if deps:
        items = []
        for d in deps:
            tgt = d.get("target")
            via = d.get("via") or ""
            kind = d.get("kind") or ""
            if tgt and tgt.startswith("svc_"):
                tgt_html = f"<a href=\"#{esc(tgt)}\">{esc(tgt)}</a>"
            else:
                tgt_html = f"<code>{esc(tgt or '?')}</code>"
            items.append(f"<li>{tgt_html} <span class=\"muted\">— {esc(via)}{' · ' + esc(kind) if kind else ''}</span></li>")
        dep_items = "<ul class=\"deps\">" + "".join(items) + "</ul>"
    else:
        dep_items = f'<p class="muted">{T("no_outgoing")}</p>'

    used = svc.get("used_by") or []
    used_items = ""
    if used:
        items = []
        for u in used:
            src = u.get("source")
            via = u.get("via") or ""
            kind = u.get("kind") or ""
            if src and src.startswith("svc_"):
                src_html = f"<a href=\"#{esc(src)}\">{esc(src)}</a>"
            else:
                src_html = f"<code>{esc(src or '?')}</code>"
            items.append(f"<li>{src_html} <span class=\"muted\">— {esc(via)}{' · ' + esc(kind) if kind else ''}</span></li>")
        used_items = "<ul class=\"deps\">" + "".join(items) + "</ul>"
    else:
        used_items = f'<p class="muted">{T("no_incoming")}</p>'

    reasoning = svc.get("reasoning") or []
    if reasoning:
        reasoning_html = "<ul>" + "".join(f"<li>{esc(r)}</li>" for r in reasoning) + "</ul>"
    else:
        reasoning_html = f'<p class="muted">{T("no_reasoning")}</p>'

    configs = svc.get("config_paths") or []
    if configs:
        config_html = " ".join(f"<code>{esc(c)}</code>" for c in configs)
    else:
        config_html = '<span class="muted">—</span>'

    notes = svc.get("notes") or []
    notes_html = ""
    if notes:
        notes_html = "<div class=\"svc-notes\">" + "".join(
            f"<div class=\"note note-{esc(n.get('severity') or 'info')}\">"
            f"<span class=\"sev\">{severity_label(n.get('severity'))}</span> {esc(n.get('message'))}"
            f"</div>"
            for n in notes
        ) + "</div>"

    summary_line = (
        f'<p class="svc-summary">{esc(svc.get("summary"))}</p>'
        if svc.get("summary") else ""
    )

    return f"""
<article id="{esc(sid)}" class="service conf-{esc(conf)}">
  <header class="svc-head">
    <div class="svc-title">
      <h3>{esc(svc.get('name') or T("unnamed_service"))}</h3>
      <span class="conf conf-{esc(conf)}">{conf_label(conf)}</span>
      <span class="kind">{esc(svc.get('kind') or '—')}</span>
    </div>
    <div class="svc-sub">
      {('<span class="version">v' + esc(svc.get('version')) + '</span> · ') if svc.get('version') else ''}
      {T("managed_by_label")} {managed_str or '<span class="muted">' + T("unknown") + '</span>'}
      {(' · ' + T("package_label") + ' <code>' + esc(svc.get('package')) + '</code>') if svc.get('package') else ''}
    </div>
  </header>
  {summary_line}
  <dl class="svc-grid">
    <dt>{T("ports")}</dt><dd>{ports_html}</dd>
    <dt>{T("binary")}</dt><dd>{'<code>' + esc(svc.get('binary')) + '</code>' if svc.get('binary') else '<span class="muted">—</span>'}</dd>
    <dt>{T("configs")}</dt><dd>{config_html}</dd>
    <dt>{T("exposed_externally")}</dt><dd>{'<span class="tag tag-ext">' + T("yes") + '</span>' if svc.get('exposes_externally') else T("no")}</dd>
  </dl>

  <div class="svc-deps">
    <div>
      <h4>{T("talks_to")}</h4>
      {dep_items}
    </div>
    <div>
      <h4>{T("used_by")}</h4>
      {used_items}
    </div>
  </div>

  {notes_html}

  <details class="reasoning">
    <summary>{T("why_we_think_so")}</summary>
    {reasoning_html}
  </details>
</article>
"""


def render_services(services):
    if not services:
        return (
            f'<details class="ref" id="services" open><summary>{T("services")}</summary>'
            f'<div class="ref-body"><p class="muted">{T("no_services_recorded")}</p></div></details>'
        )

    # Partition: noise vs. real
    real = [s for s in services if s.get("kind") != "os-bundled"]
    noise = [s for s in services if s.get("kind") == "os-bundled"]

    real_html = "".join(render_service(s) for s in real) if real else f'<p class="muted">{T("no_non_os_services")}</p>'

    noise_html = ""
    if noise:
        rows = []
        for s in noise:
            reasoning = s.get("reasoning") or []
            r0 = reasoning[0] if reasoning else ""
            rows.append(
                f"<tr><td><code>{esc(s.get('name'))}</code></td>"
                f"<td>{esc(r0)}</td></tr>"
            )
        noise_html = f"""
          <details class="noise">
            <summary>{T("os_bundled_summary", n=len(noise))}</summary>
            <table class="data noise-tbl">
              <thead><tr><th>{T("name")}</th><th>{T("note")}</th></tr></thead>
              <tbody>{''.join(rows)}</tbody>
            </table>
          </details>
        """

    return f"""
<details class="ref" id="services" open>
  <summary>{T("services")} ({len(real)})</summary>
  <div class="ref-body">
    {real_html}
    {noise_html}
  </div>
</details>
"""


def render_containers(containers, services_by_id):
    if not containers:
        return ""
    rows = []
    for c in containers:
        svc_id = c.get("service_ref")
        svc = services_by_id.get(svc_id) if svc_id else None
        svc_link = (
            f"<a href=\"#{esc(svc_id)}\">{esc(svc.get('name'))}</a>"
            if svc else '<span class="muted">—</span>'
        )
        ports = ", ".join(c.get("ports") or []) or "—"
        rows.append(f"""
          <tr>
            <td><code>{esc(c.get('name'))}</code><br><span class="muted">{esc(c.get('container_id') or '')}</span></td>
            <td><code>{esc(c.get('image'))}</code></td>
            <td>{esc(c.get('status'))}</td>
            <td><code>{esc(ports)}</code></td>
            <td>{svc_link}</td>
          </tr>
        """)
    return f"""
<details class="ref" id="containers">
  <summary>{T("containers")} ({len(containers)})</summary>
  <div class="ref-body">
    <table class="data">
      <thead><tr><th>{T("name_id")}</th><th>{T("image")}</th><th>{T("status")}</th><th>{T("ports")}</th><th>{T("service")}</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table>
  </div>
</details>
"""


def render_scheduled(jobs):
    if not jobs:
        return ""
    rows = []
    for j in jobs:
        sus_cls = "row-warn" if j.get("looks_suspicious") else ""
        rows.append(f"""
          <tr class="{sus_cls}">
            <td><code>{esc(j.get('source'))}</code></td>
            <td><code>{esc(j.get('schedule'))}</code></td>
            <td><code>{esc(j.get('command'))}</code></td>
            <td>{esc(j.get('notes') or '')}</td>
          </tr>
        """)
    return f"""
<details class="ref" id="scheduled">
  <summary>{T("scheduled")} ({len(jobs)})</summary>
  <div class="ref-body">
    <table class="data">
      <thead><tr><th>{T("source")}</th><th>{T("schedule_col")}</th><th>{T("command")}</th><th>{T("notes")}</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table>
  </div>
</details>
"""


def render_issues(notes, services_by_id):
    """Prominent 'Things to watch' section: critical/warning as cards, info condensed."""
    notes = notes or []
    if not notes:
        return f'<section id="issues"><h2>{T("issues")}</h2><p class="muted">{T("nothing_unusual")}</p></section>'

    def jump(n):
        sid = n.get("service_ref")
        if sid and sid in services_by_id:
            return f' <a class="jump" href="#{esc(sid)}">→ {esc(services_by_id[sid].get("name"))}</a>'
        return ""

    order = {"critical": 0, "warning": 1}
    cards = sorted(
        [n for n in notes if n.get("severity") in ("critical", "warning")],
        key=lambda n: order.get(n.get("severity"), 9),
    )
    infos = [n for n in notes if n.get("severity") not in ("critical", "warning")]

    card_html = ""
    for n in cards:
        sev = n.get("severity")
        cls = "crit" if sev == "critical" else "warn"
        title = n.get("title")
        if title:
            head = f'<div><span class="lv">{severity_label(sev)}</span><span class="h">{esc(title)}</span></div>'
        else:
            head = f'<div><span class="lv">{severity_label(sev)}</span></div>'
        fix = n.get("fix")
        jp = jump(n)
        if fix:
            fix_html = f'<div class="fix"><strong>{T("suggestion")}:</strong> {esc(fix)}{jp}</div>'
        elif jp:
            fix_html = f'<div class="fix">{jp}</div>'
        else:
            fix_html = ""
        card_html += (
            f'<div class="risk {cls}">{head}'
            f'<div class="body">{esc(n.get("message"))}</div>{fix_html}</div>'
        )

    info_html = ""
    if infos:
        items = "".join(f'<li>{esc(n.get("message"))}{jump(n)}</li>' for n in infos)
        info_html = (
            f'<div class="infolist"><div class="lab">{T("other_notes")}</div>'
            f'<ul>{items}</ul></div>'
        )

    return f"""
<section id="issues">
  <h2>{T("issues")} <span class="count">{T("issues_ranked")}</span></h2>
  {card_html}
  {info_html}
</section>
"""


def render_skipped(skipped):
    if not skipped:
        return ""
    rows = "".join(
        f"<tr><td><code>{esc(s.get('command'))}</code></td>"
        f"<td>{esc(s.get('purpose'))}</td>"
        f"<td>{esc(s.get('reason'))}</td></tr>"
        for s in skipped
    )
    return f"""
<details class="ref" id="skipped">
  <summary>{T("skipped")} ({len(skipped)})</summary>
  <div class="ref-body">
    <p class="meta">{T("skipped_intro")}</p>
    <table class="data">
      <thead><tr><th>{T("command")}</th><th>{T("purpose")}</th><th>{T("reason")}</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
  </div>
</details>
"""


# ---------- top-level ----------

CSS = r"""
:root {
  --bg: #fdfdfc;
  --bg-soft: #f4f3ef;
  --bg-code: #f0eee8;
  --border: #d9d6cc;
  --border-soft: #e8e5dd;
  --text: #1f1d18;
  --muted: #7a766c;
  --accent: #2d5a8a;
  --critical: #b03030;
  --warning: #b07a20;
  --info: #5a7090;
  --good: #2f6b3a;
}
* { box-sizing: border-box; }
html, body {
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif;
  font-size: 14px;
  line-height: 1.5;
  margin: 0;
  padding: 0;
}
code, pre, .mono {
  font-family: ui-monospace, "SF Mono", "Cascadia Mono", Menlo, Monaco, Consolas, monospace;
  font-size: 0.92em;
  background: var(--bg-code);
  padding: 1px 5px;
  border-radius: 3px;
  word-break: break-all;
}
.layout { display: grid; grid-template-columns: 220px 1fr; max-width: 1280px; margin: 0 auto; }
nav.toc {
  position: sticky;
  top: 0;
  align-self: start;
  height: 100vh;
  overflow-y: auto;
  padding: 24px 16px;
  border-right: 1px solid var(--border-soft);
  font-size: 13px;
}
nav.toc h1 { font-size: 14px; margin: 0 0 4px 0; }
nav.toc .subtitle { color: var(--muted); margin-bottom: 16px; font-size: 12px; }
nav.toc ul { list-style: none; padding: 0; margin: 0; }
nav.toc li { margin: 4px 0; }
nav.toc a { color: var(--text); text-decoration: none; display: block; padding: 3px 6px; border-radius: 3px; }
nav.toc a:hover { background: var(--bg-soft); }
main { padding: 24px 32px 60px; min-width: 0; }
section { margin-bottom: 36px; }
section > h2 {
  font-size: 18px;
  margin: 0 0 12px 0;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border);
}
section > h2 .count { color: var(--muted); font-weight: normal; font-size: 14px; }
h3 { font-size: 15px; margin: 16px 0 8px 0; }
h4 { font-size: 13px; margin: 8px 0 6px 0; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
.muted { color: var(--muted); }
.meta { color: var(--muted); font-size: 13px; margin: 6px 0; }
.tag {
  display: inline-block;
  padding: 1px 7px;
  font-size: 11px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg-soft);
  color: var(--muted);
  margin-left: 4px;
}
.tag-ext { color: var(--critical); border-color: #e3c0c0; background: #fbf4f4; }
.tag-local { color: var(--muted); }

/* tables */
table { border-collapse: collapse; width: 100%; margin: 6px 0 12px; }
table.kv th { text-align: left; width: 180px; font-weight: 500; color: var(--muted); padding: 4px 12px 4px 0; vertical-align: top; }
table.kv td { padding: 4px 0; }
table.data { font-size: 13px; }
table.data th, table.data td { padding: 6px 10px; border-bottom: 1px solid var(--border-soft); text-align: left; vertical-align: top; }
table.data thead th { background: var(--bg-soft); font-weight: 600; }
table.data tbody tr:hover { background: var(--bg-soft); }
.row-warn { background: #fbf6eb !important; }

/* disk bars */
.bar-wrap { position: relative; width: 100%; max-width: 220px; height: 14px; background: var(--bg-soft); border: 1px solid var(--border-soft); border-radius: 2px; }
.bar { height: 100%; background: var(--good); }
.bar-normal { background: #9bb89b; }
.bar-warning { background: #d4a85a; }
.bar-critical { background: #c46a6a; }
.bar-label { position: absolute; top: -2px; left: 6px; font-size: 11px; color: var(--text); }

/* services */
article.service {
  border: 1px solid var(--border-soft);
  border-left: 3px solid var(--border);
  border-radius: 4px;
  padding: 14px 16px;
  margin: 12px 0;
  background: #fefdfb;
}
article.service.conf-confirmed { border-left-color: var(--good); }
article.service.conf-likely { border-left-color: var(--accent); }
article.service.conf-guess { border-left-color: var(--warning); }
article.service.conf-unidentified { border-left-color: var(--muted); background: var(--bg-soft); }

.svc-head { margin-bottom: 8px; }
.svc-title { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }
.svc-title h3 { margin: 0; font-size: 15px; }
.svc-sub { font-size: 12px; color: var(--muted); margin-top: 2px; }
.kind {
  font-size: 11px;
  color: var(--muted);
  background: var(--bg-soft);
  padding: 1px 7px;
  border-radius: 10px;
}
.conf {
  font-size: 11px;
  padding: 1px 7px;
  border-radius: 10px;
  border: 1px solid;
}
.conf-confirmed { color: var(--good); border-color: #b5cdb5; background: #f1f7f1; }
.conf-likely { color: var(--accent); border-color: #c0d0e0; background: #f3f6fa; }
.conf-guess { color: var(--warning); border-color: #d8c79b; background: #f9f4e7; }
.conf-unidentified { color: var(--muted); border-color: var(--border); background: var(--bg-soft); }

.svc-grid {
  display: grid;
  grid-template-columns: 140px 1fr;
  gap: 4px 12px;
  margin: 10px 0;
  font-size: 13px;
}
.svc-grid dt { color: var(--muted); }
.svc-grid dd { margin: 0; }

.svc-deps { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 10px; }
.svc-deps ul.deps { list-style: none; padding: 0; margin: 0; }
.svc-deps ul.deps li { font-size: 13px; padding: 2px 0; }

.svc-notes { margin-top: 10px; }
.note {
  padding: 6px 10px;
  border-radius: 3px;
  margin: 4px 0;
  font-size: 13px;
  border-left: 3px solid var(--info);
  background: var(--bg-soft);
}
.note-warning { border-left-color: var(--warning); background: #fbf6eb; }
.note-critical { border-left-color: var(--critical); background: #fbf2f2; }
.note-info { border-left-color: var(--info); }
.note .sev {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  margin-right: 8px;
  letter-spacing: 0.04em;
}
.note-critical .sev { color: var(--critical); }
.note-warning .sev { color: var(--warning); }
.note-info .sev { color: var(--info); }
.note .cat {
  font-size: 11px;
  color: var(--muted);
  margin-right: 6px;
}

details.reasoning {
  margin-top: 10px;
  font-size: 13px;
  border-top: 1px dashed var(--border-soft);
  padding-top: 6px;
}
details.reasoning summary {
  cursor: pointer;
  color: var(--muted);
  font-size: 12px;
  user-select: none;
}
details.reasoning ul { margin: 6px 0 0 18px; padding: 0; }
details.reasoning li { padding: 2px 0; }

details.noise {
  margin-top: 16px;
  padding: 8px 12px;
  background: var(--bg-soft);
  border-radius: 3px;
  font-size: 13px;
}
details.noise summary { cursor: pointer; color: var(--muted); user-select: none; }
table.noise-tbl { margin-top: 8px; }

/* header */
header.report-head {
  padding: 18px 32px;
  border-bottom: 1px solid var(--border);
  background: var(--bg-soft);
}
header.report-head h1 { margin: 0; font-size: 20px; }
header.report-head .meta-line { color: var(--muted); font-size: 13px; margin-top: 4px; }

/* responsive */
@media (max-width: 880px) {
  .layout { grid-template-columns: 1fr; }
  nav.toc { position: static; height: auto; border-right: none; border-bottom: 1px solid var(--border-soft); }
  main { padding: 16px; }
  .svc-deps { grid-template-columns: 1fr; }
  .svc-grid { grid-template-columns: 100px 1fr; }
}

/* overview (conclusions-first) */
.ovw {
  background: #fefdfb; border: 1px solid var(--border-soft);
  border-left: 4px solid var(--accent); border-radius: 5px; padding: 16px 20px;
}
.ovw .lead { font-size: 16px; font-weight: 600; margin: 0 0 8px; }
.ovw p { margin: 7px 0; }
.ovw .teaser { color: var(--critical); font-weight: 600; margin-top: 10px; }
.ovw .teaser.warn { color: var(--warning); }
.chips { margin-top: 12px; }
.chip {
  display: inline-block; padding: 1px 9px; font-size: 12px; border-radius: 11px;
  border: 1px solid var(--border); background: #fff; color: var(--muted); margin: 2px 4px 2px 0;
}

/* how it runs */
.arch { border: 1px solid var(--border-soft); border-radius: 5px; padding: 6px 18px; background: #fefdfb; }
.arch ul { margin: 8px 0; padding-left: 20px; }
.arch li { padding: 3px 0; }
.arch p { margin: 8px 0; }

/* issue cards */
.risk {
  border-radius: 4px; padding: 11px 14px 11px 16px; margin: 9px 0;
  border-left: 4px solid var(--info); background: var(--bg-soft);
}
.risk.crit { border-left-color: var(--critical); background: #fbf2f2; }
.risk.warn { border-left-color: var(--warning); background: #fbf6eb; }
.risk .lv { font-size: 11px; font-weight: 700; letter-spacing: .04em; margin-right: 8px; }
.risk.crit .lv { color: var(--critical); }
.risk.warn .lv { color: var(--warning); }
.risk .lv.info { color: var(--info); }
.risk .h { font-weight: 600; }
.risk .body { margin-top: 2px; }
.risk .fix { color: var(--muted); font-size: 13px; margin-top: 3px; }
.risk .fix a.jump { color: var(--accent); text-decoration: none; }
.infolist { border-left: 4px solid var(--info); background: var(--bg-soft); border-radius: 4px; padding: 8px 16px; margin: 9px 0; }
.infolist .lab { font-weight: 600; font-size: 12px; color: var(--muted); letter-spacing: .04em; }
.infolist ul { margin: 6px 0 0 18px; padding: 0; }
.infolist li { margin: 5px 0; font-size: 13px; }
a.jump { color: var(--accent); text-decoration: none; }
a.jump:hover { text-decoration: underline; }

/* service one-line summary */
.svc-summary { color: var(--muted); font-size: 13px; margin: 4px 0 2px; }

/* folded detailed reference */
h2.detail-head { margin-top: 36px; }
details.ref { margin: 10px 0; border: 1px solid var(--border-soft); border-radius: 4px; background: #fefdfb; }
details.ref > summary { cursor: pointer; padding: 10px 14px; font-weight: 600; user-select: none; }
details.ref[open] > summary { border-bottom: 1px solid var(--border-soft); }
details.ref .ref-body { padding: 8px 14px 14px; }
details.ref h3 { margin-top: 6px; }

@media print {
  nav.toc { display: none; }
  .layout { grid-template-columns: 1fr; }
  details { open: true; }
  details > summary { list-style: none; }
}
"""


def build_toc(data, services_by_id):
    ov = data.get("overview") or {}
    sections = []
    if ov.get("lead") or ov.get("summary") or ov.get("facts"):
        sections.append(("overview", T("overview")))
    if ov.get("architecture"):
        sections.append(("how", T("how_it_runs")))
    sections.append(("issues", T("issues")))
    sections.append(("detail", T("reference")))

    main_links = "".join(
        f'<li><a href="#{sid}">{esc(label)}</a></li>'
        for sid, label in sections
    )

    real_services = [s for s in (data.get("services") or []) if s.get("kind") != "os-bundled"]
    svc_links = ""
    if real_services:
        svc_links = (
            f'<h1 style="margin-top:18px">{T("services")}</h1>'
            + "<ul>"
            + "".join(
                f'<li><a href="#{esc(s.get("id",""))}">{esc(s.get("name") or "—")}</a></li>'
                for s in real_services
            )
            + "</ul>"
        )

    return main_links, svc_links


def render(data):
    global LANG
    lang = (data.get("lang") or "en").lower()
    if lang.startswith("zh"):
        LANG = "zh"
    elif lang in STRINGS:
        LANG = lang
    else:
        LANG = "en"

    services = data.get("services") or []
    services_by_id = {s.get("id"): s for s in services if s.get("id")}

    main_links, svc_links = build_toc(data, services_by_id)
    host = data.get("host") or {}
    title = T("title", name=host.get('hostname') or T("unknown"))
    generated = data.get("generated_at") or datetime.now().isoformat(timespec="seconds")

    reference_heading = (
        f'<h2 class="detail-head" id="detail">{T("reference")} '
        f'<span class="count">{T("reference_hint")}</span></h2>'
    )
    body = "".join([
        render_overview(data),
        render_how_it_runs(data.get("overview")),
        render_issues(data.get("notes") or [], services_by_id),
        reference_heading,
        render_host(host),
        render_resources(data.get("resources")),
        render_network(data.get("network"), services_by_id),
        render_services(services),
        render_containers(data.get("containers") or [], services_by_id),
        render_scheduled(data.get("scheduled_jobs") or []),
        render_skipped(data.get("skipped") or []),
    ])

    return f"""<!DOCTYPE html>
<html lang="{T('html_lang')}">
<head>
<meta charset="utf-8">
<title>{esc(title)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{CSS}</style>
</head>
<body>
<header class="report-head">
  <h1>{esc(title)}</h1>
  <div class="meta-line">{T("generated_line", ts=esc(generated), os=esc(host.get('os') or ''), kernel=esc(host.get('kernel') or ''))}</div>
</header>
<div class="layout">
  <nav class="toc">
    <h1>{T("sections")}</h1>
    <ul>{main_links}</ul>
    {svc_links}
  </nav>
  <main>
    {body}
  </main>
</div>
</body>
</html>
"""


def main():
    if len(sys.argv) < 2:
        print("usage: render.py <staging.json>", file=sys.stderr)
        sys.exit(2)

    inp = sys.argv[1]
    if not os.path.isfile(inp):
        print(f"error: file not found: {inp}", file=sys.stderr)
        sys.exit(1)

    with open(inp, "r", encoding="utf-8") as f:
        data = json.load(f)

    out = os.path.splitext(inp)[0] + ".html"
    html_text = render(data)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html_text)

    print(out)


if __name__ == "__main__":
    main()
