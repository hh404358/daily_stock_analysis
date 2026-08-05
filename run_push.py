#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
晚间复盘推送脚本
通过飞书Webhook和邮件推送复盘报告
"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path
import sys


def send_feishu(url, title, content):
    """发送飞书通知"""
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
                        "content": content[:4000]  # 飞书限制
                    }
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
    """发送邮件"""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(receivers)

        # 纯文本版本
        msg.attach(MIMEText(content, "plain", "utf-8"))

        # HTML版本
        html = f'''<html>
<body style="font-family: Microsoft YaHei, Arial, sans-serif; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 20px;">
<div style="background-color: #f5f5f5; padding: 15px; border-radius: 5px;">
{content.replace(chr(10), "<br>")}
</div>
</body>
</html>'''
        msg.attach(MIMEText(html, "html", "utf-8"))

        with smtplib.SMTP_SSL("smtp.qq.com", 465) as s:
            s.login(sender, pwd)
            s.sendmail(sender, receivers, msg.as_string())

        print("[邮件] 推送成功")
    except Exception as e:
        print(f"[邮件] 推送异常: {e}")


def push_report(title, content):
    """推送报告"""
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"

    # 飞书推送
    feishu_webhook = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
    send_feishu(feishu_webhook, full_title, content)

    # 邮件推送
    sender = "2770754682@qq.com"
    pwd = "hlcsedrvznxmdeee"
    receivers = ["2770754682@qq.com"]
    send_email(sender, pwd, receivers, full_title, content)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python run_push.py <报告标题>")
        sys.exit(1)

    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"

    if not filepath.exists():
        print(f"报告文件不存在: {filepath}")
        sys.exit(1)

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    push_report(title, content)
    print("推送完成")