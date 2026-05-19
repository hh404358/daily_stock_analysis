#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path
import sys

def send_feishu(url, title, content):
    try:
        import requests
        payload = {"msg_type": "interactive", "card": {"header": {"title": {"tag": "plain_text", "content": title}, "template": "blue"}, "elements": [{"tag": "markdown", "content": content[:4000]}]}}
        resp = requests.post(url, json=payload, timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0: 
                print(f"[飞书] 成功")
                return True
        print(f"[飞书] 失败: {resp.text}")
    except Exception as e:
        print(f"[飞书] 错误: {e}")
    return False

def send_email(sender, pwd, receivers, subject, content):
    try:
        print(f"[邮件] 正在连接 SMTP 服务器...")
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(receivers)
        html = f'<html><body style="font-family:Microsoft YaHei;"><div>{content.replace(chr(10), "<br>")}</div></body></html>'
        msg.attach(MIMEText(content, "plain", "utf-8"))
        msg.attach(MIMEText(html, "html", "utf-8"))
        
        with smtplib.SMTP_SSL("smtp.qq.com", 465, timeout=30) as s: 
            print("[邮件] 已连接，正在登录...")
            s.login(sender, pwd)
            print("[邮件] 已登录，正在发送...")
            s.sendmail(sender, receivers, msg.as_string())
        print(f"[邮件] 成功")
        return True
    except Exception as e:
        print(f"[邮件] 错误: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2: 
        print("用法: python run_push.py <标题>")
        sys.exit(1)
    
    title = sys.argv[1]
    date_str = datetime.now().strftime('%Y%m%d')
    filepath = Path("/workspace/logs") / f"{title.replace(' ', '_')}_{date_str}.md"
    
    if not filepath.exists():
        print(f"文件不存在: {filepath}")
        sys.exit(1)
    
    with open(filepath, 'r', encoding='utf-8') as f: 
        content = f.read()
    
    print(f"读取文件: {filepath}")
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"
    
    print(f"\n开始推送...")
    print("="*50)
    
    feishu_ok = False
    email_ok = False
    
    print("\n--- 飞书推送 ---")
    feishu_ok = send_feishu("https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae", full_title, content)
    
    print("\n--- 邮件推送 ---")
    email_ok = send_email("2770754682@qq.com", "hlcsedrvznxmdeee", ["2770754682@qq.com"], full_title, content)
    
    print("\n" + "="*50)
    print("推送结果:")
    print(f"  飞书: {'✓ 成功' if feishu_ok else '✗ 失败'}")
    print(f"  邮件: {'✓ 成功' if email_ok else '✗ 失败'}")
    print("="*50)
    
    if feishu_ok:
        print("\n飞书推送成功!")
    
    if not feishu_ok and not email_ok:
        print("\n推送失败，将重试...")
        sys.exit(1)
    else:
        sys.exit(0)
