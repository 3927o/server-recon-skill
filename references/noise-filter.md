# Noise filter

These are systemd units, processes, and listening sockets you can usually omit from the report — they're OS infrastructure with nothing interesting to say. The goal: keep the report focused on what's actually *running* on this box that someone made a choice about.

**Rule of thumb:** if a unit comes bundled with the base OS install and is running its default config doing its default job, skip it. If anything looks off (failed, modified, or doing something unusual), include it.

## systemd units typically safe to omit

These ship with most distros and are background plumbing:

- `systemd-*` (all of them — journald, logind, resolved, networkd, timesyncd, udev, etc.)
- `dbus.service`, `dbus-broker.service`
- `polkit.service`
- `accounts-daemon.service`
- `cron.service` / `crond.service` — but DO read its crontabs
- `rsyslog.service` — unless config is non-default
- `unattended-upgrades.service`
- `apparmor.service`, `apport.service`
- `getty@*.service`, `serial-getty@*.service`
- `ssh.service` / `sshd.service` — mention as a one-liner ("SSH on :22, default config") but don't burn 5 rounds on it unless something's weird (non-standard port, modified config)
- `snapd.service`, `snapd.seeded.service`
- `multipathd.service` on cloud VMs (LVM stuff)
- `chronyd.service` / `ntp.service`
- `irqbalance.service`
- Cloud-init: `cloud-init.service`, `cloud-config.service`, `cloud-final.service`

Include if **failed**, or if the unit file shows modifications (compare `systemctl cat` with the package default if you can).

## Processes typically safe to skip in the report

- Kernel threads (anything in square brackets in `ps`: `[kworker/...]`, `[ksoftirqd/...]`)
- `init` / `systemd` (PID 1) itself
- The systemd-* family above
- `agetty`, `getty`
- `sshd: ...` child processes (the parent sshd is enough)
- Standard logging daemons (rsyslogd, journald) unless configured to forward somewhere interesting

## Listening sockets typically safe to skip

- `127.0.0.53:53` — systemd-resolved
- Local DBus sockets (Unix sockets, but if you saw them in ss output)
- `:25` if it's postfix in local-only mode bound to 127.0.0.1 (mention briefly, don't deep-dive)

## What's NEVER noise

- Anything you don't immediately recognize
- Anything listening on a non-loopback address that isn't standard SSH/web
- Anything with a non-package-owned binary (manually installed → always worth a line)
- Anything in a container
- Anything in `/opt`, `/srv`, `/usr/local/bin/`, `/home/*/`
- Failed units, regardless of name
- Services running as root that shouldn't be

## How to present "noise" in the report

Don't drop it entirely — collapse it. The render template has an "OS-bundled services (N items, default config)" collapsed section. Put noise-class items there as one-liners so the reader knows you looked and they were boring, rather than wondering if you missed them.

In the staging JSON, mark these with `"kind": "os-bundled"` and a one-line `reasoning`. The renderer will handle the collapsing.
