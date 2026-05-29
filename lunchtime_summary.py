#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
今日A股午盘总结脚本
"""
import sys
import os
from datetime import datetime
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_provider import DataFetcherManager
from src.analyzer import STOCK_NAME_MAP

# 自选股列表
STOCK_CODES = [
    '600519', '300750', '002594', '000601', '600666',
    '601857', '601015', '600815', '002490', '600095',
    '002840', '000735', '300059', '600313', '600900',
    '601868', '002015'
]


def get_stock_name(code):
    """获取股票名称"""
    if code in STOCK_NAME_MAP:
        return STOCK_NAME_MAP[code]
    return f"股票{code}"


def fetch_market_data():
    """获取市场数据"""
    manager = DataFetcherManager()
    
    # 获取主要指数
    indices = manager.get_main_indices(region="cn")
    
    # 获取市场统计
    market_stats = manager.get_market_stats()
    
    # 获取板块排行
    top_sectors, bottom_sectors = manager.get_sector_rankings(10)
    
    return indices, market_stats, top_sectors, bottom_sectors


def fetch_stock_quotes():
    """获取自选股行情"""
    manager = DataFetcherManager()
    quotes = []
    
    for code in STOCK_CODES:
        try:
            quote = manager.get_realtime_quote(code)
            name = get_stock_name(code)
            if quote:
                quotes.append({
                    'code': code,
                    'name': name,
                    'price': quote.price,
                    'change_pct': quote.change_pct,
                    'change': quote.change,
                    'volume_ratio': quote.volume_ratio,
                    'turnover_rate': quote.turnover_rate
                })
            else:
                quotes.append({
                    'code': code,
                    'name': name,
                    'price': None,
                    'change_pct': None,
                    'change': None,
                    'volume_ratio': None,
                    'turnover_rate': None
                })
        except Exception as e:
            print(f"获取 {code} 行情失败: {e}")
            quotes.append({
                'code': code,
                'name': get_stock_name(code),
                'price': None,
                'change_pct': None,
                'change': None,
                'volume_ratio': None,
                'turnover_rate': None
            })
    
    return quotes


def generate_report(indices, market_stats, top_sectors, bottom_sectors, quotes):
    """生成午盘总结报告"""
    now = datetime.now()
    date_str = now.strftime('%Y-%m-%d')
    time_str = now.strftime('%H:%M')
    
    report = f"""# A股午盘总结 - {date_str}

**发布时间**: {time_str}

---

## 一、市场总体表现

"""
    
    # 主要指数
    if indices:
        report += "### 主要指数行情\n"
        report += "| 指数 | 最新 | 涨跌幅 |\n"
        report += "|------|------|--------|\n"
        for idx in indices:
            arrow = "🔴" if idx.get('change_pct', 0) < 0 else "🟢" if idx.get('change_pct', 0) > 0 else "⚪"
            report += f"| {idx.get('name', 'N/A')} | {idx.get('current', 'N/A'):.2f} | {arrow} {idx.get('change_pct', 0):+.2f}% |\n"
        report += "\n"
    
    # 市场统计
    if market_stats:
        report += "### 市场涨跌统计\n"
        report += f"- 上涨: {market_stats.get('up_count', 'N/A')} 家\n"
        report += f"- 下跌: {market_stats.get('down_count', 'N/A')} 家\n"
        report += f"- 平盘: {market_stats.get('flat_count', 'N/A')} 家\n"
        report += f"- 涨停: {market_stats.get('limit_up_count', 'N/A')} 家\n"
        report += f"- 跌停: {market_stats.get('limit_down_count', 'N/A')} 家\n"
        if market_stats.get('total_amount'):
            report += f"- 两市成交额: {market_stats['total_amount'] / 100000000:.2f} 亿元\n"
        report += "\n"
    
    # 板块排行
    report += "## 二、热点板块分析\n\n"
    
    if top_sectors:
        report += "### 领涨板块\n"
        for sector in top_sectors:
            report += f"- {sector.get('name', 'N/A')}: {sector.get('change_pct', 0):+.2f}%\n"
        report += "\n"
    
    if bottom_sectors:
        report += "### 领跌板块\n"
        for sector in bottom_sectors:
            report += f"- {sector.get('name', 'N/A')}: {sector.get('change_pct', 0):+.2f}%\n"
        report += "\n"
    
    # 自选股
    report += "## 三、自选股表现\n\n"
    report += "| 股票代码 | 股票名称 | 最新价 | 涨跌幅 |\n"
    report += "|----------|----------|--------|--------|\n"
    
    for quote in quotes:
        arrow = "🔴" if (quote.get('change_pct') or 0) < 0 else "🟢" if (quote.get('change_pct') or 0) > 0 else "⚪"
        price = f"{quote['price']:.2f}" if quote['price'] is not None else "N/A"
        change_pct = f"{arrow} {quote['change_pct']:+.2f}%" if quote['change_pct'] is not None else "N/A"
        report += f"| {quote['code']} | {quote['name']} | {price} | {change_pct} |\n"
    
    report += "\n"
    
    # 午后展望
    report += """## 四、午后展望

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
import requests

def send_feishu(url, title, content):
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
    import sys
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
    
    # 1. 获取市场数据
    print("正在获取市场数据...")
    indices, market_stats, top_sectors, bottom_sectors = fetch_market_data()
    
    # 2. 获取自选股行情
    print("正在获取自选股行情...")
    quotes = fetch_stock_quotes()
    
    # 3. 生成报告
    print("正在生成午盘总结报告...")
    report = generate_report(indices, market_stats, top_sectors, bottom_sectors, quotes)
    
    # 4. 保存报告
    print("正在保存报告...")
    save_report(report)
    
    # 5. 创建推送脚本
    print("正在创建推送脚本...")
    create_push_script()
    
    print("\n=== 午盘总结生成完成 ===")
    print("\n接下来请运行: cd /workspace && python run_push.py \"午盘总结\"")


if __name__ == "__main__":
    main()
