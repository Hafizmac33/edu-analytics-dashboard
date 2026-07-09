# Deploying EduAtlas on a Hostinger VPS — beginner guide

This walkthrough takes the dashboard from the zip file on your computer to a
live HTTPS website like `https://dashboard.yourdomain.com`. Every command is
copy-paste. Expect **30–45 minutes** total.

> **Why VPS and not Cloud hosting?** Hostinger's shared/Cloud plans only run
> PHP websites (WordPress etc.). A Dash app is a Python program that must run
> 24/7, which needs root access — Hostinger supports that only on VPS plans.

## What you need

1. A **Hostinger VPS** — the smallest plan (KVM 1) is enough.
2. A domain you control (any domain already in your hPanel works — we'll use
   a subdomain such as `dashboard.yourdomain.com`).
3. **FileZilla** on your computer (free, filezilla-project.org) to upload the
   project zip.
4. The file `edu-analytics-dashboard.zip`.

Throughout this guide, replace:

| Placeholder | Meaning |
|---|---|
| `YOUR_VPS_IP` | The IP address shown in hPanel after the VPS is created |
| `dashboard.yourdomain.com` | The subdomain you choose |

---

## Part 1 — Create the VPS (5 min)

1. In hPanel buy/open a VPS plan (KVM 1).
2. During setup choose the operating system template **Ubuntu 24.04**
   (the *plain* one — no panel, no application).
3. Set a strong **root password** and save it in your password manager
   (Bitwarden).
4. When it finishes, note the **IP address** from *VPS → Overview*.

**Checkpoint:** the VPS status in hPanel says *Running* and you can see its IP.

---

## Part 2 — Point a subdomain at the VPS (2 min, do it now so DNS propagates)

1. hPanel → **Domains** → your domain → **DNS / Name servers**.
2. Add a record: Type **A**, Name **dashboard**, Points to **YOUR_VPS_IP**,
   TTL default.
3. Save. Propagation usually takes 5–30 minutes; we'll continue meanwhile.

**Checkpoint:** the new A record is listed in the DNS zone.

---

## Part 3 — Open a terminal on the server (1 min)

Easiest way: hPanel → **VPS → your server → Browser terminal** — a black
window opens in your browser. Log in as `root` with the password from Part 1.

(Alternative from your PC: `ssh root@YOUR_VPS_IP` in PowerShell/Terminal.)

**Checkpoint:** you see a prompt like `root@srv123456:~#`.

---

## Part 4 — Prepare the server (5 min)

Paste these lines one block at a time:

```bash
apt update && apt -y upgrade
```

```bash
apt -y install python3-venv python3-pip nginx unzip ufw
```

Turn on the firewall (allows SSH + web traffic only):

```bash
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw --force enable
```

**Checkpoint:** `ufw status` shows OpenSSH and Nginx Full as ALLOW.

---

## Part 5 — Upload the project (5 min)

On your computer, open **FileZilla**:

* Host: `sftp://YOUR_VPS_IP`  ·  Username: `root`  ·  Password: (root password)
  ·  Port: `22` → **Quickconnect**
* Drag `edu-analytics-dashboard.zip` from the left panel into `/root` on the
  right panel.

Back in the server terminal:

```bash
mkdir -p /var/www
unzip /root/edu-analytics-dashboard.zip -d /var/www
mv /var/www/edu-analytics-dashboard /var/www/eduatlas
cd /var/www/eduatlas
```

**Checkpoint:** `ls` shows `app.py`, `pages`, `utils`, `data`, `deploy` …

---

## Part 6 — Install Python packages and warm up (5 min)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt gunicorn
```

First-run warm-up (parses the Excel file once and builds the fast cache):

```bash
.venv/bin/python -c "import app; print('OK — rows loaded:', len(app.DF))"
```

**Checkpoint:** it prints `OK — rows loaded: 36160`.

---

## Part 7 — Run it as a permanent service (5 min)

This makes the dashboard start automatically on boot and restart if it
crashes.

```bash
chown -R www-data:www-data /var/www/eduatlas
cp /var/www/eduatlas/deploy/eduatlas.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now eduatlas
systemctl status eduatlas --no-pager
```

**Checkpoint:** status shows `active (running)` in green. (Press `q` if it
waits.)

---

## Part 8 — Put Nginx in front (5 min)

Nginx receives normal web traffic on port 80/443 and forwards it to the app.

```bash
cp /var/www/eduatlas/deploy/eduatlas.nginx.conf /etc/nginx/sites-available/eduatlas
nano /etc/nginx/sites-available/eduatlas
```

In the editor, change `dashboard.yourdomain.com` to **your real subdomain**,
then save with `Ctrl+O`, `Enter`, and exit with `Ctrl+X`.

```bash
ln -s /etc/nginx/sites-available/eduatlas /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx
```

**Checkpoint:** `nginx -t` says *syntax is ok / test is successful*. Now open
`http://dashboard.yourdomain.com` in your browser — the dashboard should load.
If the domain doesn't resolve yet, wait a few more minutes for DNS.

---

## Part 9 — Free HTTPS certificate (3 min)

```bash
apt -y install certbot python3-certbot-nginx
certbot --nginx -d dashboard.yourdomain.com
```

Enter your email, agree to terms, and choose the redirect option if asked.
Certbot renews the certificate automatically.

**Checkpoint:** `https://dashboard.yourdomain.com` loads with a padlock. Done!

---

## Updating the app later

Upload the new zip to `/root` with FileZilla, then:

```bash
systemctl stop eduatlas
rm -rf /var/www/eduatlas.old && mv /var/www/eduatlas /var/www/eduatlas.old
unzip -o /root/edu-analytics-dashboard.zip -d /var/www
mv /var/www/edu-analytics-dashboard /var/www/eduatlas
cd /var/www/eduatlas && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt gunicorn
chown -R www-data:www-data /var/www/eduatlas
systemctl start eduatlas
```

## Useful commands

| Task | Command |
|---|---|
| App status | `systemctl status eduatlas` |
| Restart app | `systemctl restart eduatlas` |
| Live app logs | `journalctl -u eduatlas -f` |
| Nginx logs | `tail -50 /var/log/nginx/error.log` |
| Server resources | `htop` (install: `apt -y install htop`) |

## Troubleshooting

* **Browser shows "502 Bad Gateway"** → the app isn't running. Check
  `systemctl status eduatlas` and read the error with
  `journalctl -u eduatlas -n 50`.
* **Domain doesn't open at all** → DNS not propagated yet (wait, or test
  with `ping dashboard.yourdomain.com` from your PC), or the A record points
  to the wrong IP.
* **"Permission denied" in logs** → re-run
  `chown -R www-data:www-data /var/www/eduatlas`.
* **Changed something and want a clean restart** →
  `systemctl restart eduatlas && systemctl reload nginx`.
* Hostinger's VPS AI assistant (Kodee, in hPanel) can also run diagnostic
  commands for you if you get stuck.

## Notes

* The app listens only on `127.0.0.1:8050` internally — the outside world
  reaches it exclusively through Nginx. Don't open port 8050 in the firewall.
* Weekly VPS backups are included in the plan; snapshots are in hPanel.
* The same server can later host n8n or other tools (Docker is the easiest
  route) — KVM 1 handles this dashboard alone comfortably; pick KVM 2 if you
  plan to stack more services.
