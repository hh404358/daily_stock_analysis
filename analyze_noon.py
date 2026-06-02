#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股午盘分析脚本
"""
import os
import sys
import logging
from datetime import datetime
from pathlib import Path

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 自选股列表
STOCK_LIST = [
    '600519',  # 贵州茅台
    '300750',  # 宁德时代
    '002594',  # 比亚迪
    '000601',  # 力帆科技
    '600666',  # 瑞芯微
    '601857',  # 中国石油
    '601015',  # 陕西黑猫
    '600815',  # 厦工股份
    '002490',  # 山东墨龙
    '600095',  # 哈高科
    '002840',  # 华统股份
    '000735',  # 罗牛山
    '300059',  # 东方财富
    '600313',  # 农发种业
    '600900',  # 长江电力
    '601868',  # 能建股份
    '002015',  # 霞客环保
]


def get_market_data():
    """获取市场数据"""
    try:
        from data_provider.base import DataFetcherManager
        manager = DataFetcherManager()
        
        # 获取主要指数
        logger.info("正在获取主要指数数据...")
        indices = manager.get_main_indices(region="cn")
        
        # 获取市场涨跌统计
        logger.info("正在获取市场涨跌统计...")
        stats = manager.get_market_stats()
        
        # 获取板块涨跌榜
        logger.info("正在获取板块涨跌榜...")
        sectors = manager.get_sector_rankings(5)
        
        # 获取自选股行情
        logger.info("正在获取自选股行情...")
        stock_quotes = []
        for code in STOCK_LIST:
            try:
                quote = manager.get_realtime_quote(code)
                if quote:
                    stock_quotes.append(quote)
            except Exception as e:
                logger.warning(f"获取 {code} 行情失败: {e}")
        
        return {
            'indices': indices,
            'stats': stats,
            'sectors': sectors,
            'stocks': stock_quotes
        }
    except Exception as e:
        logger.error(f"获取市场数据失败: {e}")
        return None


def generate_noon_report(data):
    """生成午盘总结"""
    from datetime import datetime
    today = datetime.now().strftime('%Y年%m月%d日')
    
    report_lines = []
    report_lines.append(f"# {today} A股午盘总结")
    report_lines.append("")
    
    # 1. 市场总体表现
    report_lines.append("## 1. 市场总体表现")
    report_lines.append("")
    
    if data['indices']:
        report_lines.append("### 主要指数")
        report_lines.append("| 指数 | 最新价 | 涨跌 | 涨跌幅 |")
        report_lines.append("|------|--------|------|--------|")
        for idx in data['indices']:
            arrow = "📈" if idx['change_pct'] > 0 else "📉" if idx['change_pct'] < 0 else "⚪"
            change = f"+{idx['change']:.2f}" if idx['change'] >= 0 else f"{idx['change']:.2f}"
            change_pct = f"+{idx['change_pct']:.2f}%" if idx['change_pct'] >= 0 else f"{idx['change_pct']:.2f}%"
            report_lines.append(f"| {idx['name']} | {idx['current']:.2f} | {change} | {arrow} {change_pct} |")
        report_lines.append("")
    
    if data['stats']:
        report_lines.append("### 市场涨跌分布")
        report_lines.append(f"- 上涨: **{data['stats']['up_count']}** 家")
        report_lines.append(f"- 下跌: **{data['stats']['down_count']}** 家")
        report_lines.append(f"- 平盘: **{data['stats']['flat_count']}** 家")
        report_lines.append(f"- 涨停: **{data['stats']['limit_up_count']}** 家")
        report_lines.append(f"- 跌停: **{data['stats']['limit_down_count']}** 家")
        report_lines.append(f"- 两市成交额: **{data['stats']['total_amount']:.2f}** 亿元")
        report_lines.append("")
    
    # 2. 热点板块分析
    report_lines.append("## 2. 热点板块分析")
    report_lines.append("")
    
    if data['sectors']:
        top_sectors, bottom_sectors = data['sectors']
        
        if top_sectors:
            report_lines.append("### 领涨板块")
            for sector in top_sectors:
                report_lines.append(f"- **{sector['name']}**: {sector['change_pct']:.2f}%")
            report_lines.append("")
        
        if bottom_sectors:
            report_lines.append("### 领跌板块")
            for sector in bottom_sectors:
                report_lines.append(f"- **{sector['name']}**: {sector['change_pct']:.2f}%")
            report_lines.append("")
    
    # 3. 重要个股表现
    report_lines.append("## 3. 自选股表现")
    report_lines.append("")
    report_lines.append("| 股票代码 | 名称 | 现价 | 涨跌幅 |")
    report_lines.append("|----------|------|------|--------|")
    
    if data['stocks']:
        for quote in data['stocks']:
            code = quote.code
            name = quote.name
            price = quote.price or "--"
            change_pct = quote.change_pct or 0.0
            arrow = "📈" if change_pct > 0 else "📉" if change_pct < 0 else "⚪"
            change_pct_str = f"+{change_pct:.2f}%" if change_pct >= 0 else f"{change_pct:.2f}%"
            report_lines.append(f"| {code} | {name} | {price} | {arrow} {change_pct_str} |")
    else:
        report_lines.append("| 暂无数据 |  |  |  |")
    
    report_lines.append("")
    
    # 4. 午后展望
    report_lines.append("## 4. 午后展望")
    report_lines.append("")
    report_lines.append("*注：本报告仅供参考，不构成投资建议。市场有风险，投资需谨慎。*")
    
    return "\n".join(report_lines)


def main():
    """主函数"""
    logger.info("=" * 50)
    logger.info("开始执行A股午盘分析")
    logger.info("=" * 50)
    
    # 1. 获取市场数据
    data = get_market_data()
    if not data:
        logger.error("获取市场数据失败，无法生成报告")
        return 1
    
    # 2. 生成午盘总结
    report = generate_noon_report(data)
    
    # 3. 保存报告
    date_str = datetime.now().strftime('%Y%m%d')
    log_dir = Path("/workspace/logs")
    log_dir.mkdir(exist_ok=True)
    
    report_file = log_dir / f"午盘总结_{date_str}.md"
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report)
    
    logger.info(f"午盘总结已保存至: {report_file}")
    print(report)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
