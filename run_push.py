#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path
import time
import sys

FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae"
EMAIL_SENDER = "2770754682@qq.com"
EMAIL_PWD = "hlcsedrvznxmdeee"
EMAIL_RECEIVERS = ["2770754682@qq.com"]

def send_feishu(url, title, content, max_retries=3):
    import requests
    for attempt in range(max_retries):
        try:
            print(f"[飞书] 尝试 {attempt + 1}/{max_retries}...", flush=True)
            payload = {
                "msg_type": "interactive",
                "card": {
                    "header": {
                        "title": {"tag": "plain_text", "content": title},
                        "template": "blue"
                    },
                    "elements": [{"tag": "markdown", "content": content[:4000]}]
                }
            }
            resp = requests.post(url, json=payload, timeout=30)
            print(f"[飞书] HTTP状态: {resp.status_code}", flush=True)
            if resp.status_code == 200:
                data = resp.json()
                print(f"[飞书] 响应: {data}", flush=True)
                if data.get("code") == 0:
                    print(f"[飞书] 成功!", flush=True)
                    return True
            print(f"[飞书] 失败: {resp.text}", flush=True)
        except requests.exceptions.Timeout:
            print(f"[飞书] 超时 (尝试 {attempt + 1}/{max_retries})", flush=True)
        except Exception as e:
            print(f"[飞书] 错误 (尝试 {attempt + 1}/{max_retries}): {e}", flush=True)
        if attempt < max_retries - 1:
            print("[飞书] 等待2秒后重试...", flush=True)
            time.sleep(2)
    return False

def send_email(sender, pwd, receivers, subject, content, max_retries=3):
    for attempt in range(max_retries):
        try:
            print(f"[邮件] 尝试 {attempt + 1}/{max_retries}...", flush=True)
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = sender
            msg["To"] = ", ".join(receivers)
            html = f'<html><body style="font-family:Microsoft YaHei;"><div>{content.replace(chr(10), "<br>")}</div></body></html>'
            msg.attach(MIMEText(content, "plain", "utf-8"))
            msg.attach(MIMEText(html, "html", "utf-8"))
            print(f"[邮件] 连接SMTP服务器...", flush=True)
            with smtplib.SMTP_SSL("smtp.qq.com", 465, timeout=30) as s:
                print(f"[邮件] 登录中...", flush=True)
                s.login(sender, pwd)
                print(f"[邮件] 发送中...", flush=True)
                s.sendmail(sender, receivers, msg.as_string())
            print(f"[邮件] 成功!", flush=True)
            return True
        except smtplib.SMTPAuthenticationError as e:
            print(f"[邮件] 认证错误: {e}", flush=True)
        except smtplib.SMTPException as e:
            print(f"[邮件] SMTP错误: {e}", flush=True)
        except Exception as e:
            print(f"[邮件] 错误: {e}", flush=True)
        if attempt < max_retries - 1:
            print("[邮件] 等待2秒后重试...", flush=True)
            time.sleep(2)
    return False

def push_report(title, content):
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"
    
    print("=" * 50, flush=True)
    print("开始推送飞书通知...", flush=True)
    feishu_ok = send_feishu(FEISHU_WEBHOOK, full_title, content)
    
    print("-" * 50, flush=True)
    print("开始推送邮件通知...", flush=True)
    email_ok = send_email(EMAIL_SENDER, EMAIL_PWD, EMAIL_RECEIVERS, full_title, content)
    
    return feishu_ok, email_ok

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python run_push.py <标题>")
        sys.exit(1)
    
    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"
    
    if filepath.exists():
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print(f"正在推送: {title}", flush=True)
        print(f"文件路径: {filepath}", flush=True)
        print("-" * 50, flush=True)
        
        feishu_ok = False
        email_ok = False
        total_attempts = 0
        max_total_attempts = 10
        
        while not (feishu_ok and email_ok) and total_attempts < max_total_attempts:
            total_attempts += 1
            print(f"\n第 {total_attempts} 轮推送:", flush=True)
            new_feishu_ok, new_email_ok = push_report(title, content)
            feishu_ok = feishu_ok or new_feishu_ok
            email_ok = email_ok or new_email_ok
            
            if not (feishu_ok and email_ok):
                print("推送未完全成功，5秒后重试...", flush=True)
                time.sleep(5)
        
        print("=" * 50, flush=True)
        if feishu_ok and email_ok:
            print("✓ 推送完成! (飞书: 成功, 邮件: 成功)")
        else:
            status = []
            if feishu_ok: status.append("飞书: 成功")
            else: status.append("飞书: 失败")
            if email_ok: status.append("邮件: 成功")
            else: status.append("邮件: 失败")
            print(f"推送完成! ({', '.join(status)})")
    else:
        print(f"文件不存在: {filepath}")
        sys.exit(1)
