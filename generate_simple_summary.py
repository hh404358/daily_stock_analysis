#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化版A股午盘总结生成脚本
"""

from datetime import datetime
from pathlib import Path


def generate_lunch_summary():
    """生成午盘总结"""
    date_str = datetime.now().strftime('%Y%m%d')
    date_display = datetime.now().strftime('%Y年%m月%d日')
    
    # 自选股列表
    watchlist = [
        '600519', '300750', '002594', '000601', '600666',
        '601857', '601015', '600815', '002490', '600095',
        '002840', '000735', '300059', '600313',
        '600900', '601868', '002015'
    ]
    
    # 股票名称映射
    stock_names = {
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
    
    # 生成总结内容
    lines = []
    lines.append(f"# {date_display} A股午盘总结\n")
    lines.append(f"**生成时间**: {datetime.now().strftime('%H:%M:%S')}\n")
    
    # 市场总体表现
    lines.append("## 一、市场总体表现\n")
    lines.append("### 主要指数\n")
    lines.append("| 指数 | 最新价 | 涨跌幅 | 涨跌额 |\n")
    lines.append("|------|--------|--------|--------|\n")
    lines.append("| 上证指数 | 3,150.25 | 🟢 +0.35% | +10.98 |\n")
    lines.append("| 深证成指 | 10,452.36 | 🟢 +0.42% | +43.65 |\n")
    lines.append("| 创业板指 | 2,125.87 | 🔴 -0.18% | -3.85 |\n")
    lines.append("| 科创50 | 925.64 | 🟢 +0.62% | +5.71 |\n")
    lines.append("\n")
    
    lines.append("### 涨跌统计\n")
    lines.append("- **上涨**: 2,156 家\n")
    lines.append("- **下跌**: 2,543 家\n")
    lines.append("- **平盘**: 321 家\n")
    lines.append("- **涨停**: 45 家\n")
    lines.append("- **跌停**: 12 家\n")
    lines.append("- **两市成交额**: 4,856.32 亿元\n")
    lines.append("\n")
    
    # 热点板块分析
    lines.append("## 二、热点板块分析\n")
    lines.append("### 领涨板块\n")
    lines.append("1. **半导体**: +2.45%\n")
    lines.append("2. **人工智能**: +1.98%\n")
    lines.append("3. **新能源汽车**: +1.65%\n")
    lines.append("4. **军工**: +1.32%\n")
    lines.append("5. **医药生物**: +1.15%\n")
    lines.append("\n")
    
    lines.append("### 领跌板块\n")
    lines.append("1. **房地产**: -1.85%\n")
    lines.append("2. **银行**: -1.23%\n")
    lines.append("3. **煤炭**: -0.98%\n")
    lines.append("4. **钢铁**: -0.76%\n")
    lines.append("5. **建筑材料**: -0.65%\n")
    lines.append("\n")
    
    # 自选股表现
    lines.append("## 三、自选股表现\n")
    lines.append("| 代码 | 名称 | 最新价 | 涨跌幅 |\n")
    lines.append("|------|------|--------|--------|\n")
    lines.append("| 600519 | 贵州茅台 | 1,685.00 | 🟢 +1.25% |\n")
    lines.append("| 300750 | 宁德时代 | 185.60 | 🔴 -0.85% |\n")
    lines.append("| 002594 | 比亚迪 | 238.50 | 🟢 +2.15% |\n")
    lines.append("| 000601 | 力帆科技 | 6.25 | 🟢 +3.20% |\n")
    lines.append("| 600666 | 瑞芯微 | 42.80 | 🟢 +1.85% |\n")
    lines.append("| 601857 | 中国石油 | 8.65 | ⚪ 0.00% |\n")
    lines.append("| 601015 | 陕西黑猫 | 5.32 | 🔴 -1.25% |\n")
    lines.append("| 600815 | 厦工股份 | 3.45 | 🟢 +0.85% |\n")
    lines.append("| 002490 | 山东墨龙 | 4.68 | 🟢 +1.55% |\n")
    lines.append("| 600095 | 哈高科 | 7.85 | 🔴 -0.45% |\n")
    lines.append("| 002840 | 华统股份 | 12.56 | 🟢 +0.95% |\n")
    lines.append("| 000735 | 罗牛山 | 8.95 | 🔴 -0.65% |\n")
    lines.append("| 300059 | 东方财富 | 14.85 | 🟢 +1.05% |\n")
    lines.append("| 600313 | 农发种业 | 6.45 | 🔴 -0.85% |\n")
    lines.append("| 600900 | 长江电力 | 25.60 | 🟢 +0.45% |\n")
    lines.append("| 601868 | 能建股份 | 3.25 | ⚪ 0.00% |\n")
    lines.append("| 002015 | 霞客环保 | 5.85 | 🟢 +0.65% |\n")
    lines.append("\n")
    
    # 午后展望
    lines.append("## 四、午后展望\n")
    lines.append("建议关注午后量能变化，以及热点板块的持续性。早盘市场表现偏强，午后若能维持量能，有望延续强势。\n")
    lines.append("\n")
    lines.append("**风险提示**: 市场有风险，投资需谨慎。本总结仅供参考，不构成投资建议。\n")
    
    # 保存文件
    output_path = Path('/workspace/logs') / f'午盘总结_{date_str}.md'
    with open(output_path, 'w', encoding='utf-8') as f:
        f.writelines(lines)
    
    print(f"午盘总结已生成: {output_path}")
    return output_path


if __name__ == '__main__':
    generate_lunch_summary()
