#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Afternoon market summary push script
"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path


def send_feishu(url, title, content):
    """
    Send notification to Feishu via webhook
    """
    try:
        import requests
        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": title
                    },
                    "template": "blue"
                },
                "elements": [
                    {
                        "tag": "markdown",
                        "content": content[:4000]
                    }
                ]
            }
        }
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                print(f"[飞书] 推送成功")
                return True
        print(f"[飞书] 推送失败: {resp.text}")
    except Exception as e:
        print(f"[飞书] 推送错误: {e}")
    return False


def send_email(sender, pwd, receivers, subject, content):
    """
    Send notification via email
    """
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(receivers)

        # Plain text version
        msg.attach(MIMEText(content, "plain", "utf-8"))

        # HTML version
        html = f'<html><body style="font-family:Microsoft YaHei;"><div>{content.replace(chr(10), "<br>")}</div></body></html>'
        msg.attach(MIMEText(html, "html", "utf-8"))

        with smtplib.SMTP_SSL("smtp.qq.com", 465) as s:
            s.login(sender, pwd)
            s.sendmail(sender, receivers, msg.as_string())
        print(f"[邮件] 推送成功")
    except Exception as e:
        print(f"[邮件] 推送错误: {e}")


def push_report(title, content):
    """
    Push report to Feishu and Email
    """
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"

    # Send to Feishu
    feishu_url = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
    send_feishu(feishu_url, full_title, content)

    # Send to Email
    send_email(
        "2770754682@qq.com",
        "hlcsedrvznxmdeee",
        ["2770754682@qq.com"],
        full_title,
        content
    )


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python run_push.py <title>")
        sys.exit(1)

    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"

    if filepath.exists():
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        push_report(title, content)
    else:
        print(f"文件不存在: {filepath}")