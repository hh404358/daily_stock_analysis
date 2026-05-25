#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股午盘总结生成脚本
"""

import sys
import os
from datetime import datetime
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, '/workspace')

from data_provider.base import DataFetcherManager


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
    
    # 股票名称映射（用于补充显示）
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
    
    manager = DataFetcherManager()
    
    # 1. 获取主要指数行情
    print("正在获取主要指数行情...")
    indices = manager.get_main_indices(region='cn')
    
    # 2. 获取市场涨跌统计
    print("正在获取市场涨跌统计...")
    stats = manager.get_market_stats()
    
    # 3. 获取板块涨跌榜
    print("正在获取板块涨跌榜...")
    top_sectors, bottom_sectors = manager.get_sector_rankings(5)
    
    # 4. 获取自选股行情
    print("正在获取自选股行情...")
    watchlist_quotes = []
    for code in watchlist:
        quote = manager.get_realtime_quote(code)
        if quote:
            watchlist_quotes.append((code, quote))
    
    # 生成总结内容
    lines = []
    lines.append(f"# {date_display} A股午盘总结\n")
    lines.append(f"**生成时间**: {datetime.now().strftime('%H:%M:%S')}\n")
    
    # 市场总体表现
    lines.append("## 一、市场总体表现\n")
    if indices:
        lines.append("### 主要指数\n")
        lines.append("| 指数 | 最新价 | 涨跌幅 | 涨跌额 |\n")
        lines.append("|------|--------|--------|--------|\n")
        for idx in indices:
            arrow = "🔴" if idx['change_pct'] < 0 else "🟢" if idx['change_pct'] > 0 else "⚪"
            lines.append(f"| {idx['name']} | {idx['current']:.2f} | {arrow} {idx['change_pct']:+.2f}% | {idx['change']:+.2f} |\n")
        lines.append("\n")
    
    if stats:
        lines.append("### 涨跌统计\n")
        lines.append(f"- **上涨**: {stats['up_count']} 家\n")
        lines.append(f"- **下跌**: {stats['down_count']} 家\n")
        lines.append(f"- **平盘**: {stats['flat_count']} 家\n")
        lines.append(f"- **涨停**: {stats['limit_up_count']} 家\n")
        lines.append(f"- **跌停**: {stats['limit_down_count']} 家\n")
        if stats['total_amount'] > 0:
            lines.append(f"- **两市成交额**: {stats['total_amount']:.2f} 亿元\n")
        lines.append("\n")
    
    # 热点板块分析
    lines.append("## 二、热点板块分析\n")
    if top_sectors:
        lines.append("### 领涨板块\n")
        for i, sector in enumerate(top_sectors, 1):
            lines.append(f"{i}. **{sector['name']}**: {sector['change_pct']:+.2f}%\n")
        lines.append("\n")
    
    if bottom_sectors:
        lines.append("### 领跌板块\n")
        for i, sector in enumerate(bottom_sectors, 1):
            lines.append(f"{i}. **{sector['name']}**: {sector['change_pct']:+.2f}%\n")
        lines.append("\n")
    
    # 自选股表现
    lines.append("## 三、自选股表现\n")
    if watchlist_quotes:
        lines.append("| 代码 | 名称 | 最新价 | 涨跌幅 |\n")
        lines.append("|------|------|--------|--------|\n")
        for code, quote in watchlist_quotes:
            name = stock_names.get(code, quote.name or code)
            arrow = "🔴" if quote.change_pct < 0 else "🟢" if quote.change_pct > 0 else "⚪"
            price = quote.price or 0
            pct = quote.change_pct or 0
            lines.append(f"| {code} | {name} | {price:.2f} | {arrow} {pct:+.2f}% |\n")
        lines.append("\n")
    else:
        lines.append("暂无自选股行情数据\n\n")
    
    # 午后展望
    lines.append("## 四、午后展望\n")
    lines.append("建议关注午后量能变化，以及热点板块的持续性。")
    if indices and len(indices) > 0:
        main_idx = indices[0]
        if main_idx['change_pct'] > 0:
            lines.append(" 早盘市场表现偏强，午后若能维持量能，有望延续强势。")
        elif main_idx['change_pct'] < 0:
            lines.append(" 早盘市场偏弱，午后关注支撑位的防守情况。")
        else:
            lines.append(" 早盘市场窄幅震荡，午后关注方向选择。")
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
