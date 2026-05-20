#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===================================
A股午盘分析脚本
===================================
执行午盘分析并生成报告
"""
import os
import sys
from datetime import datetime
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 环境设置
from src.config import setup_env
setup_env()

import logging
from src.logging_config import setup_logging
from src.config import get_config

# 导入项目核心模块
from data_provider.base import DataFetcherManager
from src.market_analyzer import MarketAnalyzer
from data_provider.realtime_types import safe_float, safe_int

# 设置日志
logger = logging.getLogger(__name__)


def get_stock_quotes(stock_codes):
    """获取指定股票的实时行情"""
    data_manager = DataFetcherManager()
    quotes = []
    
    for code in stock_codes:
        try:
            quote = data_manager.get_realtime_quote(code)
            if quote:
                quotes.append(quote)
        except Exception as e:
            logger.warning(f"获取 {code} 行情失败: {e}")
    
    return quotes


def generate_lunch_report():
    """生成午盘分析报告"""
    date_str = datetime.now().strftime("%Y%m%d")
    config = get_config()
    
    # 自选股列表
    my_stocks = [
        "600519", "300750", "002594", "000601", "600666",
        "601857", "601015", "600815", "002490", "600095",
        "002840", "000735", "300059", "600313",
        "600900", "601868", "002015"
    ]
    
    # 1. 获取市场概览
    logger.info("正在获取市场概览...")
    analyzer = MarketAnalyzer()
    overview = analyzer.get_market_overview()
    
    # 2. 获取自选股行情
    logger.info("正在获取自选股行情...")
    my_quotes = get_stock_quotes(my_stocks)
    
    # 3. 生成报告内容
    report_lines = []
    
    # 报告标题
    report_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    report_lines.append(f"# 📊 A股午盘分析 - {report_time}")
    report_lines.append("")
    
    # 市场总体表现
    report_lines.append("## 一、市场总体表现")
    if overview.indices:
        report_lines.append("| 指数 | 最新 | 涨跌幅 |")
        report_lines.append("|------|------|--------|")
        for idx in overview.indices[:4]:  # 前4个主要指数
            arrow = "📈" if idx.change_pct > 0 else "📉" if idx.change_pct < 0 else "➖"
            report_lines.append(f"| {idx.name} | {idx.current:.2f} | {arrow} {idx.change_pct:+.2f}% |")
        report_lines.append("")
    
    if overview.up_count or overview.down_count:
        total = overview.up_count + overview.down_count + overview.flat_count
        up_ratio = (overview.up_count / total * 100) if total > 0 else 0
        report_lines.append(f"> 📈 上涨: {overview.up_count} 家 ({up_ratio:.1f}%) | 📉 下跌: {overview.down_count} 家 | 平盘: {overview.flat_count} 家")
    if overview.total_amount:
        report_lines.append(f"> 💰 两市成交额: {overview.total_amount:.1f} 亿元")
    report_lines.append("")
    
    # 热点板块分析
    report_lines.append("## 二、热点板块分析")
    if overview.top_sectors:
        report_lines.append("### 🔥 领涨板块")
        for sector in overview.top_sectors[:5]:
            report_lines.append(f"- {sector['name']}: +{sector['change_pct']:.2f}%")
    if overview.bottom_sectors:
        report_lines.append("\n### 💧 领跌板块")
        for sector in overview.bottom_sectors[:5]:
            report_lines.append(f"- {sector['name']}: {sector['change_pct']:.2f}%")
    report_lines.append("")
    
    # 自选股表现
    report_lines.append("## 三、自选股表现")
    if my_quotes:
        report_lines.append("| 股票代码 | 股票名称 | 最新价 | 涨跌幅 |")
        report_lines.append("|----------|----------|--------|--------|")
        
        # 按涨跌幅排序
        sorted_quotes = sorted(
            my_quotes, 
            key=lambda q: q.change_pct if q.change_pct is not None else -999, 
            reverse=True
        )
        
        for q in sorted_quotes:
            arrow = "🔴" if (q.change_pct is not None and q.change_pct < 0) else "🟢" if (q.change_pct is not None and q.change_pct > 0) else "⚪"
            pct_str = f"{q.change_pct:+.2f}%" if q.change_pct is not None else "--"
            price_str = f"{q.price:.2f}" if q.price is not None else "--"
            report_lines.append(f"| {q.code} | {q.name} | {price_str} | {arrow} {pct_str} |")
    else:
        report_lines.append("暂无自选股行情数据")
    report_lines.append("")
    
    # 午后展望
    report_lines.append("## 四、午后展望")
    report_lines.append("> ⚠️ 提示：午盘分析仅供参考，不构成投资建议")
    report_lines.append("> 💡 操作建议：关注市场热点板块持续性，控制仓位，做好风险管理")
    
    # 保存报告
    report_content = "\n".join(report_lines)
    log_dir = Path(config.log_dir) if config.log_dir else (project_root / "logs")
    log_dir.mkdir(exist_ok=True)
    
    report_file = log_dir / f"午盘总结_{date_str}.md"
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report_content)
    
    logger.info(f"午盘报告已保存: {report_file}")
    return str(report_file), report_content


if __name__ == "__main__":
    setup_logging(log_prefix="lunch_analysis", debug=True)
    try:
        report_file, report_content = generate_lunch_report()
        print(f"\n✅ 午盘分析完成！报告已保存至: {report_file}")
        print("\n" + "=" * 60)
        print(report_content)
        print("=" * 60)
    except Exception as e:
        logger.exception(f"午盘分析失败: {e}")
        sys.exit(1)
