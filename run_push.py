#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path

import requests

import sys

import os

sys.path.insert(0, '/workspace')

FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
EMAIL_SENDER = "2770754682@qq.com"
EMAIL_PASSWORD = "hlcsedrvznxmdeee"
EMAIL_RECEIVER = "2770754682@qq.com"


def send_feishu(url, title, content):
    """Send Feishu notification"""
    try:
        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "template": "blue"
                },
                "elements": [
                    {"tag": "markdown", "content": content[:4000]}
                ]
            }
        }
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200 and resp.json().get("code") == 0:
            print("[飞书] 推送成功")
            return True
        print(f"[飞书] 推送失败: {resp.text}")
    except Exception as e:
        print(f"[飞书] 推送异常: {e}")
    return False


def send_email(sender, pwd, receivers, subject, content):
    """Send email notification"""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(receivers)
        
        # Plain text
        msg.attach(MIMEText(content, "plain", "utf-8"))
        
        # HTML
        html = f'<html><body style="font-family:Microsoft YaHei;"><div>{content.replace(chr(10), "<br>")}</div></body></html>'
        msg.attach(MIMEText(html, "html", "utf-8"))
        
        with smtplib.SMTP_SSL("smtp.qq.com", 465) as s:
            s.login(sender, pwd)
            s.sendmail(sender, receivers, msg.as_string())
        
        print("[邮件] 推送成功")
    except Exception as e:
        print(f"[邮件] 推送异常: {e}")


def push_report(title, content):
    """Push report to Feishu and Email"""
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"
    
    # Send to Feishu
    send_feishu(FEISHU_WEBHOOK, full_title, content)
    
    # Send to Email
    send_email(EMAIL_SENDER, EMAIL_PASSWORD, [EMAIL_RECEIVER], full_title, content)


def main():
    """Main entry"""
    if len(sys.argv) < 2:
        print("Usage: python run_push.py <report_title>")
        sys.exit(1)
    
    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    
    # Find report file
    logs_dir = Path("/workspace/logs")
    filepath = logs_dir / f"{title.replace(' ', '_')}_{date_str}.md"
    
    if not filepath.exists():
        print(f"Report file not found: {filepath}")
        sys.exit(1)
    
    # Read report content
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Push report
    push_report(title, content)


if __name__ == "__main__":
    main()