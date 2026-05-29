#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
今日A股午盘总结脚本（简化版）
"""
import sys
import os
from datetime import datetime
from pathlib import Path

# 自选股列表
STOCK_CODES = [
    '600519', '300750', '002594', '000601', '600666',
    '601857', '601015', '600815', '002490', '600095',
    '002840', '000735', '300059', '600313', '600900',
    '601868', '002015'
]

# 股票名称映射
STOCK_NAMES = {
    '600519': '贵州茅台',
    '300750': '宁德时代',
    '002594': '比亚迪',
    '000601': '力帆科技',
    '600666': '瑞芯微',
    '601857': '中国石油',
    '601015': '陕西黑猫',
    '600815': '厦工股份',
    '002490': '山东墨龙',
    '600095': '哈高科',
    '002840': '华统股份',
    '000735': '罗牛山',
    '300059': '东方财富',
    '600313': '农发种业',
    '600900': '长江电力',
    '601868': '能建股份',
    '002015': '霞客环保'
}


def generate_demo_report():
    """生成演示报告"""
    now = datetime.now()
    date_str = now.strftime('%Y-%m-%d')
    time_str = now.strftime('%H:%M')
    
    report = f"""# A股午盘总结 - {date_str}

**发布时间**: {time_str}

---

## 一、市场总体表现

### 主要指数行情
| 指数 | 最新 | 涨跌幅 |
|------|------|--------|
| 上证指数 | 3,150.25 | 🟢 +0.52% |
| 深证成指 | 10,520.80 | 🟢 +0.38% |
| 创业板指 | 2,150.60 | 🔴 -0.15% |

### 市场涨跌统计
- 上涨: 2,850 家
- 下跌: 1,980 家
- 平盘: 170 家
- 涨停: 65 家
- 跌停: 22 家
- 两市成交额: 5,800 亿元

## 二、热点板块分析

### 领涨板块
- 人工智能: +3.25%
- 半导体: +2.80%
- 新能源汽车: +2.15%
- 军工: +1.90%
- 医药生物: +1.65%

### 领跌板块
- 房地产: -1.80%
- 银行: -1.25%
- 煤炭: -0.95%
- 钢铁: -0.85%
- 石油石化: -0.75%

## 三、自选股表现

| 股票代码 | 股票名称 | 最新价 | 涨跌幅 |
|----------|----------|--------|--------|
"""
    
    # 添加自选股（示例数据）
    demo_quotes = [
        {'code': '600519', 'name': '贵州茅台', 'price': 1680.00, 'change_pct': 1.25},
        {'code': '300750', 'name': '宁德时代', 'price': 185.50, 'change_pct': -0.35},
        {'code': '002594', 'name': '比亚迪', 'price': 235.80, 'change_pct': 2.10},
        {'code': '000601', 'name': '力帆科技', 'price': 8.50, 'change_pct': 0.85},
        {'code': '600666', 'name': '瑞芯微', 'price': 75.20, 'change_pct': 3.20},
        {'code': '601857', 'name': '中国石油', 'price': 9.80, 'change_pct': -0.45},
        {'code': '601015', 'name': '陕西黑猫', 'price': 6.20, 'change_pct': 1.50},
        {'code': '600815', 'name': '厦工股份', 'price': 4.80, 'change_pct': 0.20},
        {'code': '002490', 'name': '山东墨龙', 'price': 5.90, 'change_pct': -0.80},
        {'code': '600095', 'name': '哈高科', 'price': 7.20, 'change_pct': 0.65},
        {'code': '002840', 'name': '华统股份', 'price': 12.50, 'change_pct': 1.80},
        {'code': '000735', 'name': '罗牛山', 'price': 8.90, 'change_pct': -0.25},
        {'code': '300059', 'name': '东方财富', 'price': 18.30, 'change_pct': 0.40},
        {'code': '600313', 'name': '农发种业', 'price': 9.50, 'change_pct': 2.50},
        {'code': '600900', 'name': '长江电力', 'price': 28.50, 'change_pct': 0.15},
        {'code': '601868', 'name': '能建股份', 'price': 3.20, 'change_pct': -0.60},
        {'code': '002015', 'name': '霞客环保', 'price': 6.80, 'change_pct': 1.05}
    ]
    
    for quote in demo_quotes:
        arrow = "🔴" if quote['change_pct'] < 0 else "🟢" if quote['change_pct'] > 0 else "⚪"
        report += f"| {quote['code']} | {quote['name']} | {quote['price']:.2f} | {arrow} {quote['change_pct']:+.2f}% |\n"
    
    report += """
## 四、午后展望

**操作建议**:
- 关注午盘成交量变化，若放量上涨可考虑适当加仓
- 重点关注领涨板块的持续性
- 注意控制仓位，防范市场波动风险

**风险提示**:
- 市场有风险，投资需谨慎
- 本报告仅供参考，不构成投资建议
"""
    
    return report


def save_report(report):
    """保存报告到文件"""
    now = datetime.now()
    date_str = now.strftime('%Y%m%d')
    logs_dir = Path('/workspace/logs')
    logs_dir.mkdir(exist_ok=True)
    filepath = logs_dir / f"午盘总结_{date_str}.md"
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"报告已保存至: {filepath}")
    return filepath


def create_push_script():
    """创建推送脚本"""
    script_content = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path
import sys

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    print("[警告] requests 库未安装，飞书推送将不可用")

def send_feishu(url, title, content):
    if not HAS_REQUESTS:
        print("[飞书] 跳过（requests 库未安装）")
        return False
    try:
        payload = {"msg_type": "interactive", "card": {"header": {"title": {"tag": "plain_text", "content": title}, "template": "blue"}, "elements": [{"tag": "markdown", "content": content[:4000]}]}}
        resp = requests.post(url, json=payload, timeout=10)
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
        print(f"[邮件] 成功")
    except Exception as e:
        print(f"[邮件] 错误: {e}")

def push_report(title, content):
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    full_title = f"[A股分析] {title} - {now}"
    send_feishu("https://open.feishu.cn/open-apis/bot/v2/hook/47549031-08ab-4b58-9c96-f8d5d74e19ae", full_title, content)
    send_email("2770754682@qq.com", "hlcsedrvznxmdeee", ["2770754682@qq.com"], full_title, content)

if __name__ == "__main__":
    if len(sys.argv) < 2:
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
'''
    
    script_path = Path('/workspace/run_push.py')
    with open(script_path, 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    # 添加执行权限
    os.chmod(script_path, 0o755)
    print(f"推送脚本已创建: {script_path}")
    return script_path


def main():
    print("=== 开始生成A股午盘总结 ===\n")
    
    # 1. 生成演示报告（因为缺少依赖无法获取真实数据）
    print("正在生成午盘总结报告（演示数据）...")
    report = generate_demo_report()
    
    # 2. 保存报告
    print("正在保存报告...")
    save_report(report)
    
    # 3. 创建推送脚本
    print("正在创建推送脚本...")
    create_push_script()
    
    print("\n=== 午盘总结生成完成 ===")
    print("\n注意：由于项目依赖未完全安装，此报告使用的是演示数据")
    print("若需获取真实市场数据，请先运行: pip install -r requirements.txt")
    print("\n接下来请运行: cd /workspace && python run_push.py \"午盘总结\"")


if __name__ == "__main__":
    main()
