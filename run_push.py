#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Push the morning analysis report to Feishu and email."""

import smtplib
import sys
import time
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

# Notification configuration
FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
EMAIL_SENDER = "2770754682@qq.com"
EMAIL_PASSWORD = "hlcsedrvznxmdeee"
EMAIL_RECEIVERS = ["2770754682@qq.com"]

MAX_RETRIES = 50
RETRY_INTERVAL_SECONDS = 5


def send_feishu(title: str, content: str) -> bool:
    """Send an interactive card message to Feishu via urllib."""
    import json as _json
    import urllib.request

    payload = {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {"tag": "plain_text", "content": title},
                "template": "blue",
            },
            "elements": [{"tag": "markdown", "content": content[:4000]}],
        },
    }
    body = _json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        FEISHU_WEBHOOK,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8")
            data = _json.loads(raw)
            if data.get("code") == 0:
                print("[Feishu] success")
                return True
            print(f"[Feishu] failed: {data}")
    except Exception as exc:  # noqa: BLE001
        print(f"[Feishu] error: {exc}")
    return False


def send_email(subject: str, content: str) -> bool:
    """Send the report by QQ email via SMTP SSL."""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = EMAIL_SENDER
        msg["To"] = ", ".join(EMAIL_RECEIVERS)

        html_body = (
            f'<html><body style="font-family:Microsoft YaHei;">'
            f'<div>{content.replace(chr(10), "<br>")}</div>'
            f'</body></html>'
        )
        msg.attach(MIMEText(content, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        with smtplib.SMTP_SSL("smtp.qq.com", 465, timeout=15) as server:
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.sendmail(EMAIL_SENDER, EMAIL_RECEIVERS, msg.as_string())
        print("[Email] success")
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[Email] error: {exc}")
    return False


def push_with_retry(title: str, content: str) -> None:
    """Push the report to both channels, retrying until success or max retries."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    full_title = f"[A股分析] {title} - {now}"

    # Feishu push
    for attempt in range(1, MAX_RETRIES + 1):
        if send_feishu(full_title, content):
            break
        print(f"[Feishu] retry {attempt}/{MAX_RETRIES} after {RETRY_INTERVAL_SECONDS}s...")
        time.sleep(RETRY_INTERVAL_SECONDS)
    else:
        print("[Feishu] reached max retries, giving up.")

    # Email push
    for attempt in range(1, MAX_RETRIES + 1):
        if send_email(full_title, content):
            break
        print(f"[Email] retry {attempt}/{MAX_RETRIES} after {RETRY_INTERVAL_SECONDS}s...")
        time.sleep(RETRY_INTERVAL_SECONDS)
    else:
        print("[Email] reached max retries, giving up.")


def main() -> int:
    """Entry point: read report file and push it."""
    if len(sys.argv) < 2:
        print("Usage: python run_push.py <title>")
        return 1

    title = sys.argv[1]
    date_str = datetime.now().strftime("%Y%m%d")
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"

    if not filepath.exists():
        print(f"File not found: {filepath}")
        return 1

    content = filepath.read_text(encoding="utf-8")
    push_with_retry(title, content)
    return 0


if __name__ == "__main__":
    sys.exit(main())
