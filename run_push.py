#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path

def send_feishu(url, title, content):
    try:
        import requests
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
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(receivers)
        html = f'<html><body style="font-family:Microsoft YaHei;"><div>{content.replace(chr(10), "<br>")}</div></body></html>'
        msg.attach(MIMEText(content, "plain", "utf-8"))
        msg.attach(MIMEText(html, "html", "utf-8"))
        with smtplib.SMTP_SSL("smtp.qq.com", 465) as s:
            s.login(sender, pwd)
            s.sendmail(sender, receivers, msg.as_string())
        print(f"[邮件] 推送成功")
        return True
    except Exception as e:
        print(f"[邮件] 推送错误: {e}")
        return False

def push_report(title, content):
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"

    # 发送飞书通知
    feishu_url = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
    send_feishu(feishu_url, full_title, content)

    # 发送邮件通知
    send_email(
        "2770754682@qq.com",
        "hlcsedrvznxmdeee",
        ["2770754682@qq.com"],
        full_title,
        content
    )

if __name__ == "__main__":
    import sys
    import time

    if len(sys.argv) < 2:
        print("Usage: python run_push.py <report_title>")
        sys.exit(1)

    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"

    if not filepath.exists():
        print(f"错误: 文件不存在 - {filepath}")
        sys.exit(1)

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    print(f"正在推送报告: {filepath}")

    # Retry logic: keep trying until success
    max_retries = 10
    retry_count = 0
    success = False

    while retry_count < max_retries and not success:
        retry_count += 1
        print(f"\n第 {retry_count} 次尝试推送...")

        now = datetime.now().strftime('%Y-%m-%d %H:%M')
        full_title = f"[A股分析] {title} - {now}"

        # Try Feishu
        feishu_url = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
        feishu_success = send_feishu(feishu_url, full_title, content)

        # Try Email
        email_success = send_email(
            "2770754682@qq.com",
            "hlcsedrvznxmdeee",
            ["2770754682@qq.com"],
            full_title,
            content
        )

        if feishu_success or email_success:
            success = True
            print(f"\n✓ 推送成功（飞书: {'成功' if feishu_success else '失败'}, 邮件: {'成功' if email_success else '失败'}）")
        else:
            if retry_count < max_retries:
                wait_time = 30  # Wait 30 seconds before retry
                print(f"\n✗ 推送失败，{wait_time}秒后重试...")
                time.sleep(wait_time)

    if success:
        print("\n推送完成")
    else:
        print(f"\n推送失败: 已尝试 {max_retries} 次")
        sys.exit(1)