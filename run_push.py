#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘报告推送脚本
支持飞书Webhook和邮件推送
"""
import smtplib
import json
import urllib.request
import urllib.error
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path


def send_feishu(url, title, content):
    """Send report to Feishu via webhook using urllib"""
    try:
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
                        "content": content[:4000]  # Feishu limit
                    }
                ]
            }
        }
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            url,
            data=data,
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read().decode('utf-8'))
            if result.get("code") == 0:
                print("[飞书] 推送成功")
                return True
            print(f"[飞书] 推送失败: {result}")
    except urllib.error.URLError as e:
        print(f"[飞书] 网络错误: {e}")
    except Exception as e:
        print(f"[飞书] 推送异常: {e}")
    return False


def send_email(sender, pwd, receivers, subject, content):
    """Send report via email"""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(receivers)

        # Plain text version
        msg.attach(MIMEText(content, "plain", "utf-8"))

        # HTML version
        html = f'''<html><body style="font-family:Microsoft YaHei;">
<div style="max-width:800px;margin:0 auto;">
<h2 style="color:#333;">{subject}</h2>
<div style="line-height:1.8;">{content.replace(chr(10), "<br>")}</div>
</div></body></html>'''
        msg.attach(MIMEText(html, "html", "utf-8"))

        with smtplib.SMTP_SSL("smtp.qq.com", 465) as s:
            s.login(sender, pwd)
            s.sendmail(sender, receivers, msg.as_string())

        print("[邮件] 推送成功")
    except Exception as e:
        print(f"[邮件] 推送异常: {e}")


def push_report(title, content):
    """Push report to all configured channels"""
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"

    # Feishu webhook
    feishu_url = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
    send_feishu(feishu_url, full_title, content)

    # Email
    email_sender = "2770754682@qq.com"
    email_pwd = "hlcsedrvznxmdeee"
    email_receivers = ["2770754682@qq.com"]
    send_email(email_sender, email_pwd, email_receivers, full_title, content)


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python run_push.py <title>")
        print("Example: python run_push.py '晚间复盘'")
        sys.exit(1)

    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')

    # Try to find the report file
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"

    if filepath.exists():
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        print(f"读取报告文件: {filepath}")
        push_report(title, content)
    else:
        print(f"报告文件不存在: {filepath}")
        print("尝试搜索其他可能的文件名...")
        # Try alternative filename pattern
        alternative_path = Path("/workspace/logs") / f"晚间复盘_{date_str}.md"
        if alternative_path.exists():
            with open(alternative_path, 'r', encoding='utf-8') as f:
                content = f.read()
            print(f"读取报告文件: {alternative_path}")
            push_report(title, content)
        else:
            print(f"报告文件不存在: {alternative_path}")
            sys.exit(1)

    print("\n推送完成!")