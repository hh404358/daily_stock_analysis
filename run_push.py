#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Push the morning analysis report to Feishu and email with retry."""

import smtplib
import sys
import time
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import requests

# Configuration
FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
EMAIL_SENDER = "2770754682@qq.com"
EMAIL_PASSWORD = "hlcsedrvznxmdeee"
EMAIL_RECEIVERS = ["2770754682@qq.com"]
MAX_RETRIES = 10
RETRY_DELAY_SECONDS = 5


def send_feishu(url: str, title: str, content: str) -> bool:
    """Send report to Feishu via webhook."""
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
    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                print("[飞书] 成功", flush=True)
                return True
            print(f"[飞书] 失败: {data}", flush=True)
        else:
            print(f"[飞书] 失败: HTTP {resp.status_code} {resp.text}", flush=True)
    except Exception as e:
        print(f"[飞书] 错误: {e}", flush=True)
    return False


def send_email(sender: str, pwd: str, receivers: list, subject: str, content: str) -> bool:
    """Send report via QQ SMTP."""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(receivers)
        html = (
            f'<html><body style="font-family:Microsoft YaHei;">'
            f'<div>{content.replace(chr(10), "<br>")}</div>'
            f'</body></html>'
        )
        msg.attach(MIMEText(content, "plain", "utf-8"))
        msg.attach(MIMEText(html, "html", "utf-8"))
        with smtplib.SMTP_SSL("smtp.qq.com", 465, timeout=5) as server:
            server.login(sender, pwd)
            server.sendmail(sender, receivers, msg.as_string())
        print("[邮件] 成功", flush=True)
        return True
    except Exception as e:
        print(f"[邮件] 错误: {e}", flush=True)
        return False


def push_with_retry(title: str, content: str) -> None:
    """Push report to both channels with retry until success."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    full_title = f"[A股分析] {title} - {now}"

    # Retry Feishu
    for attempt in range(1, MAX_RETRIES + 1):
        if send_feishu(FEISHU_WEBHOOK, full_title, content):
            break
        print(f"[飞书] 第 {attempt} 次推送失败，{RETRY_DELAY_SECONDS} 秒后重试...", flush=True)
        time.sleep(RETRY_DELAY_SECONDS)
    else:
        print("[飞书] 达到最大重试次数，推送最终失败", flush=True)

    # Retry email
    for attempt in range(1, MAX_RETRIES + 1):
        if send_email(EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECEIVERS, full_title, content):
            break
        print(f"[邮件] 第 {attempt} 次推送失败，{RETRY_DELAY_SECONDS} 秒后重试...", flush=True)
        time.sleep(RETRY_DELAY_SECONDS)
    else:
        print("[邮件] 达到最大重试次数，推送最终失败", flush=True)


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python run_push.py <title>")
        sys.exit(1)

    title = sys.argv[1]
    date_str = datetime.now().strftime("%Y%m%d")
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"

    if not filepath.exists():
        print(f"文件不存在: {filepath}")
        sys.exit(1)

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    push_with_retry(title, content)


if __name__ == "__main__":
    main()
