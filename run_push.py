#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Push morning report to Feishu and email."""

import smtplib
import sys
import time
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
EMAIL_SENDER = "2770754682@qq.com"
EMAIL_PASSWORD = "hlcsedrvznxmdeee"
EMAIL_RECEIVERS = ["2770754682@qq.com"]


def send_feishu(url: str, title: str, content: str) -> bool:
    """Send interactive card to Feishu, return True on success."""
    try:
        import requests

        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "template": "blue",
                },
                "elements": [
                    {"tag": "markdown", "content": content[:4000]}
                ],
            },
        }
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                print("[飞书] 成功")
                return True
            print(f"[飞书] 失败: {data}")
        else:
            print(f"[飞书] 失败: HTTP {resp.status_code} {resp.text}")
    except Exception as e:
        print(f"[飞书] 错误: {e}")
    return False


def send_email(sender: str, pwd: str, receivers: list, subject: str, content: str) -> bool:
    """Send report via QQ email SMTP."""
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
        with smtplib.SMTP_SSL("smtp.qq.com", 465) as s:
            s.login(sender, pwd)
            s.sendmail(sender, receivers, msg.as_string())
        print("[邮件] 成功")
        return True
    except Exception as e:
        print(f"[邮件] 错误: {e}")
        return False


def push_report(title: str, content: str) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    full_title = f"[A股分析] {title} - {now}"

    # Retry Feishu until success (persistent, with sleep)
    attempt = 0
    while True:
        attempt += 1
        if send_feishu(FEISHU_WEBHOOK, full_title, content):
            break
        print(f"[飞书] 第 {attempt} 次推送失败，5 秒后重试...")
        time.sleep(5)

    # Try email once; Feishu is the primary persistent channel
    send_email(EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECEIVERS, full_title, content)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python run_push.py <report_name>")
        sys.exit(1)

    title = sys.argv[1]
    date_str = datetime.now().strftime("%Y%m%d")
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"
    if not filepath.exists():
        print(f"文件不存在: {filepath}")
        sys.exit(1)

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    push_report(title, content)
