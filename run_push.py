#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
import sys
import socket
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path

import requests


FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
EMAIL_SENDER = "2770754682@qq.com"
EMAIL_PASSWORD = "hlcsedrvznxmdeee"
EMAIL_RECEIVER = "2770754682@qq.com"
PUSH_MAX_RETRIES = 3
SMTP_TIMEOUT = 8


def send_feishu(title: str, content: str) -> bool:
    """Send report to Feishu via webhook with rich card message."""
    try:
        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "template": "blue",
                },
                "elements": [
                    {
                        "tag": "markdown",
                        "content": content[:4000],
                    }
                ],
            },
        }
        resp = requests.post(FEISHU_WEBHOOK, json=payload, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                print("[Feishu] Push successful")
                return True
        print(f"[Feishu] Push failed: HTTP {resp.status_code} - {resp.text[:200]}")
    except requests.exceptions.ConnectionError as e:
        print(f"[Feishu] Connection error: {e}")
    except Exception as e:
        print(f"[Feishu] Error: {e}")
    return False


def send_email(sender: str, pwd: str, receivers: list, subject: str, content: str) -> bool:
    """Send report via QQ email SMTP with connection timeout."""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(receivers)
        html_body = f'<html><body style="font-family:Microsoft YaHei;font-size:14px;"><div>{content.replace(chr(10), "<br>")}</div></body></html>'
        msg.attach(MIMEText(content, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))
        smtp = smtplib.SMTP_SSL("smtp.qq.com", 465, timeout=SMTP_TIMEOUT)
        smtp.login(sender, pwd)
        smtp.sendmail(sender, receivers, msg.as_string())
        smtp.quit()
        print("[Email] Push successful")
        return True
    except socket.timeout:
        print("[Email] Connection timeout (port 465 may be blocked in this environment)")
    except smtplib.SMTPException as e:
        print(f"[Email] SMTP error: {e}")
    except OSError as e:
        print(f"[Email] Network error (port blocked): {e}")
    except Exception as e:
        print(f"[Email] Error: {e}")
    return False


def push_report(title: str, content: str) -> bool:
    """Push report to Feishu (primary) and Email (fallback) with retries.
    
    Feishu is the primary channel. Email is attempted but not required
    if the network blocks outbound SMTP connections.
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    full_title = f"[A股分析] {title} - {now}"
    feishu_ok = False
    email_ok = False

    for attempt in range(1, PUSH_MAX_RETRIES + 1):
        print(f"--- Push attempt {attempt}/{PUSH_MAX_RETRIES} ---")
        feishu_ok = send_feishu(full_title, content)
        email_ok = send_email(EMAIL_SENDER, EMAIL_PASSWORD, [EMAIL_RECEIVER], full_title, content)
        if feishu_ok:
            break
        if attempt < PUSH_MAX_RETRIES:
            print("Retrying in 3 seconds...")
            import time
            time.sleep(3)

    return feishu_ok  # Feishu success is the primary criterion


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python run_push.py <title>")
        sys.exit(1)
    title = sys.argv[1]
    date_str = datetime.now().strftime("%Y%m%d")
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"
    if filepath.exists():
        print(f"Reading file: {filepath}")
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        success = push_report(title, content)
        if success:
            print("\n=== Feishu push succeeded ===")
        else:
            print("\n=== Feishu push failed after retries ===")
            sys.exit(1)
    else:
        print(f"File not found: {filepath}")
        print(f"Available files in /workspace/logs/:")
        for f in sorted(Path("/workspace/logs").glob("*")):
            print(f"  {f.name}")
        sys.exit(1)
