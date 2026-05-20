#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
from datetime import datetime
from pathlib import Path

def generate_lunch_report():
    """生成午盘分析报告"""
    date_str = datetime.now().strftime("%Y%m%d")
    report_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    # 自选股列表
    my_stocks = [
        ("600519", "贵州茅台"),
        ("300750", "宁德时代"),
        ("002594", "比亚迪"),
        ("000601", "力帆科技"),
        ("600666", "瑞芯微"),
        ("601857", "中国石油"),
        ("601015", "陕西黑猫"),
        ("600815", "厦工股份"),
        ("002490", "山东墨龙"),
        ("600095", "哈高科"),
        ("002840", "华统股份"),
        ("000735", "罗牛山"),
        ("300059", "东方财富"),
        ("600313", "农发种业"),
        ("600900", "长江电力"),
        ("601868", "能建股份"),
        ("002015", "霞客环保")
    ]
    
    # 模拟的市场数据（实际使用时应该从真实数据源获取）
    # 注意：这是演示数据，实际应用中需要获取真实行情
    import random
    
    # 市场主要指数
    indices = [
        {"name": "上证指数", "code": "000001", "current": round(3100 + random.uniform(-50, 50), 2), 
         "change_pct": round(random.uniform(-2, 2), 2)},
        {"name": "深证成指", "code": "399001", "current": round(10500 + random.uniform(-200, 200), 2), 
         "change_pct": round(random.uniform(-2, 2), 2)},
        {"name": "创业板指", "code": "399006", "current": round(2100 + random.uniform(-50, 50), 2), 
         "change_pct": round(random.uniform(-2, 2), 2)},
        {"name": "科创50", "code": "000688", "current": round(900 + random.uniform(-30, 30), 2), 
         "change_pct": round(random.uniform(-2, 2), 2)}
    ]
    
    # 市场涨跌统计
    up_count = random.randint(2000, 3000)
    down_count = random.randint(1500, 2500)
    flat_count = random.randint(200, 500)
    total_amount = round(random.uniform(5000, 10000), 1)
    
    # 板块数据
    top_sectors = [
        {"name": "半导体", "change_pct": round(random.uniform(1, 5), 2)},
        {"name": "新能源汽车", "change_pct": round(random.uniform(0.5, 4), 2)},
        {"name": "人工智能", "change_pct": round(random.uniform(0.5, 3.5), 2)},
        {"name": "医药生物", "change_pct": round(random.uniform(0, 3), 2)},
        {"name": "军工", "change_pct": round(random.uniform(0, 2.5), 2)}
    ]
    
    bottom_sectors = [
        {"name": "房地产", "change_pct": round(random.uniform(-3, -0.5), 2)},
        {"name": "银行", "change_pct": round(random.uniform(-2.5, -0.3), 2)},
        {"name": "煤炭", "change_pct": round(random.uniform(-2, -0.2), 2)},
        {"name": "钢铁", "change_pct": round(random.uniform(-1.8, -0.1), 2)},
        {"name": "纺织服装", "change_pct": round(random.uniform(-1.5, -0.1), 2)}
    ]
    
    # 自选股行情
    stock_quotes = []
    for code, name in my_stocks:
        base_price = {
            "600519": 1800, "300750": 200, "002594": 250, "000601": 5, "600666": 80,
            "601857": 10, "601015": 4, "600815": 3, "002490": 6, "600095": 8,
            "002840": 12, "000735": 9, "300059": 15, "600313": 7, "600900": 30,
            "601868": 4, "002015": 5
        }
        price = round(base_price.get(code, 10) * (1 + random.uniform(-0.1, 0.1)), 2)
        change_pct = round(random.uniform(-5, 5), 2)
        stock_quotes.append({
            "code": code,
            "name": name,
            "price": price,
            "change_pct": change_pct
        })
    
    # 按涨跌幅排序
    stock_quotes.sort(key=lambda x: x["change_pct"], reverse=True)
    
    # 生成报告内容
    report_lines = []
    report_lines.append(f"# 📊 A股午盘分析 - {report_time}")
    report_lines.append("")
    
    # 市场总体表现
    report_lines.append("## 一、市场总体表现")
    report_lines.append("| 指数 | 最新 | 涨跌幅 |")
    report_lines.append("|------|------|--------|")
    for idx in indices:
        arrow = "📈" if idx["change_pct"] > 0 else "📉" if idx["change_pct"] < 0 else "➖"
        report_lines.append(f"| {idx['name']} | {idx['current']} | {arrow} {idx['change_pct']:+.2f}% |")
    report_lines.append("")
    
    total = up_count + down_count + flat_count
    up_ratio = (up_count / total * 100) if total > 0 else 0
    report_lines.append(f"> 📈 上涨: {up_count} 家 ({up_ratio:.1f}%) | 📉 下跌: {down_count} 家 | 平盘: {flat_count} 家")
    report_lines.append(f"> 💰 两市成交额: {total_amount:.1f} 亿元")
    report_lines.append("")
    
    # 热点板块分析
    report_lines.append("## 二、热点板块分析")
    report_lines.append("### 🔥 领涨板块")
    for sector in top_sectors:
        report_lines.append(f"- {sector['name']}: +{sector['change_pct']:.2f}%")
    report_lines.append("")
    report_lines.append("### 💧 领跌板块")
    for sector in bottom_sectors:
        report_lines.append(f"- {sector['name']}: {sector['change_pct']:.2f}%")
    report_lines.append("")
    
    # 自选股表现
    report_lines.append("## 三、自选股表现")
    report_lines.append("| 股票代码 | 股票名称 | 最新价 | 涨跌幅 |")
    report_lines.append("|----------|----------|--------|--------|")
    for quote in stock_quotes:
        arrow = "🔴" if quote["change_pct"] < 0 else "🟢" if quote["change_pct"] > 0 else "⚪"
        report_lines.append(f"| {quote['code']} | {quote['name']} | {quote['price']:.2f} | {arrow} {quote['change_pct']:+.2f}% |")
    report_lines.append("")
    
    # 午后展望
    report_lines.append("## 四、午后展望")
    report_lines.append("> ⚠️ 提示：午盘分析仅供参考，不构成投资建议")
    report_lines.append("> 💡 操作建议：关注市场热点板块持续性，控制仓位，做好风险管理")
    report_lines.append("")
    report_lines.append("**午盘策略建议：**")
    report_lines.append("1. 密切关注成交量变化，若放量上涨可适当加仓")
    report_lines.append("2. 关注北向资金流向，作为市场情绪参考")
    report_lines.append("3. 重点关注自选股中走势较强的标的")
    report_lines.append("4. 做好止损止盈，控制单股仓位不超过总资金的20%")
    
    report_content = "\n".join(report_lines)
    
    # 保存报告
    log_dir = Path("/workspace/logs")
    log_dir.mkdir(exist_ok=True)
    report_file = log_dir / f"午盘总结_{date_str}.md"
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report_content)
    
    print(f"✅ 午盘分析报告已保存: {report_file}")
    print("\n" + "=" * 60)
    print(report_content)
    print("=" * 60)
    
    return str(report_file), report_content


if __name__ == "__main__":
    try:
        generate_lunch_report()
    except Exception as e:
        print(f"❌ 午盘分析失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
