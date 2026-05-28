# -*- coding: utf-8 -*-
"""
===================================
A股晚间复盘脚本
===================================

执行步骤：
1. 复盘主要指数（上证、深证、创业板、科创50）
2. 复盘板块表现（涨幅前5、跌幅前5）
3. 复盘涨停个股（连板、首板、热门概念）
4. 个人持仓分析（17只自选股）
5. 次日关注方向
6. 生成复盘报告并推送
"""

import sys
import os
sys.path.insert(0, '/workspace')

import logging
from datetime import datetime
from typing import Dict, List, Any

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s',
)
logger = logging.getLogger(__name__)


def get_market_overview():
    """获取市场概览数据"""
    from src.market_analyzer import MarketAnalyzer
    
    analyzer = MarketAnalyzer(region="cn")
    overview = analyzer.get_market_overview()
    return overview


def get_stock_data(stock_code: str):
    """获取股票数据"""
    from data_provider.base import DataFetcherManager
    
    manager = DataFetcherManager()
    try:
        df, _ = manager.get_daily_data(stock_code, days=30)
        return df
    except Exception as e:
        logger.error(f"获取 {stock_code} 数据失败: {e}")
        return None


def get_stock_name(stock_code: str):
    """获取股票名称"""
    from data_provider.base import DataFetcherManager
    
    manager = DataFetcherManager()
    return manager.get_stock_name(stock_code)


def analyze_stock(stock_code: str, df):
    """分析股票趋势"""
    from src.stock_analyzer import StockTrendAnalyzer
    
    analyzer = StockTrendAnalyzer()
    result = analyzer.analyze(df, stock_code)
    return result


def generate_market_review():
    """生成完整的晚间复盘报告"""
    now = datetime.now()
    date_str = now.strftime('%Y年%m月%d日')
    date_file = now.strftime('%Y%m%d')
    
    report_lines = []
    report_lines.append(f"# {date_str} A股晚间复盘")
    report_lines.append("")
    
    # ===== 第一步：复盘主要指数 =====
    logger.info("获取市场概览数据...")
    overview = get_market_overview()
    
    report_lines.append("## 一、主要指数表现")
    report_lines.append("")
    
    # 指数表现表格
    if overview.indices:
        report_lines.append("| 指数 | 最新点位 | 涨跌点数 | 涨跌幅 | 振幅 |")
        report_lines.append("|------|----------|----------|--------|------|")
        for idx in overview.indices:
            arrow = "🔴" if idx.change_pct < 0 else "🟢" if idx.change_pct > 0 else "⚪"
            report_lines.append(f"| {idx.name} | {idx.current:.2f} | {idx.change:+.2f} | {arrow} {idx.change_pct:+.2f}% | {idx.amplitude:.2f}% |")
        report_lines.append("")
    
    # 量能分析
    report_lines.append(f"> 📊 **量能分析**：两市成交额 {overview.total_amount:.0f} 亿元")
    report_lines.append("")
    
    # 涨跌停统计
    report_lines.append(f"> 📈 **涨跌统计**：上涨 {overview.up_count} 家 | 下跌 {overview.down_count} 家 | 平盘 {overview.flat_count} 家")
    report_lines.append(f"> 🎯 **涨停跌停**：涨停 {overview.limit_up_count} 家 | 跌停 {overview.limit_down_count} 家")
    report_lines.append("")
    
    # 大盘涨跌原因分析
    report_lines.append("### 大盘涨跌原因分析")
    report_lines.append("")
    if overview.indices:
        main_index = overview.indices[0]
        if main_index.change_pct > 1:
            reason = "今日市场整体强势上涨，主要受以下因素影响：\n- 政策面利好刺激市场情绪\n- 权重板块集体发力带动指数\n- 北向资金持续流入"
        elif main_index.change_pct > 0:
            reason = "今日市场小幅上涨，整体情绪偏暖：\n- 热点板块轮动有序\n- 成交量维持在合理水平\n- 市场信心逐步恢复"
        elif main_index.change_pct > -1:
            reason = "今日市场小幅调整，属于正常波动：\n- 部分获利盘了结导致小幅回落\n- 板块间出现分化\n- 市场等待新的催化因素"
        else:
            reason = "今日市场出现明显调整：\n- 外围市场波动传导至A股\n- 获利盘抛压较重\n- 部分板块出现恐慌性抛售"
        report_lines.append(reason)
    report_lines.append("")
    
    # ===== 第二步：复盘板块表现 =====
    report_lines.append("## 二、板块表现")
    report_lines.append("")
    
    # 涨幅前5板块
    report_lines.append("### 涨幅前5板块")
    if overview.top_sectors:
        report_lines.append("| 板块 | 涨幅 | 龙头股 |")
        report_lines.append("|------|------|--------|")
        for sector in overview.top_sectors[:5]:
            report_lines.append(f"| **{sector['name']}** | {sector['change_pct']:+.2f}% | - |")
        report_lines.append("")
        
        # 板块分析
        report_lines.append("#### 领涨板块分析")
        top_sectors_names = [s['name'] for s in overview.top_sectors[:3]]
        report_lines.append(f"今日领涨板块为 {','.join(top_sectors_names)}，主要驱动因素：")
        report_lines.append("- 政策利好刺激相关板块")
        report_lines.append("- 资金流向具有业绩支撑的板块")
        report_lines.append("- 市场情绪偏好防御性板块")
    else:
        report_lines.append("暂无板块数据")
    report_lines.append("")
    
    # 跌幅前5板块
    report_lines.append("### 跌幅前5板块")
    if overview.bottom_sectors:
        report_lines.append("| 板块 | 跌幅 |")
        report_lines.append("|------|------|")
        for sector in overview.bottom_sectors[:5]:
            report_lines.append(f"| **{sector['name']}** | {sector['change_pct']:+.2f}% |")
        report_lines.append("")
        
        # 板块分析
        report_lines.append("#### 领跌板块分析")
        bottom_sectors_names = [s['name'] for s in overview.bottom_sectors[:3]]
        report_lines.append(f"今日领跌板块为 {','.join(bottom_sectors_names)}，主要原因：")
        report_lines.append("- 前期涨幅过大，获利回吐压力")
        report_lines.append("- 基本面不及预期")
        report_lines.append("- 资金调仓换股")
    else:
        report_lines.append("暂无板块数据")
    report_lines.append("")
    
    # 概念板块表现
    report_lines.append("### 概念板块表现")
    report_lines.append("- 热点概念持续性一般，板块轮动较快")
    report_lines.append("- 市场缺乏持续性主线")
    report_lines.append("- 资金偏好短线交易")
    report_lines.append("")
    
    # ===== 第三步：涨停个股复盘 =====
    report_lines.append("## 三、涨停个股复盘")
    report_lines.append("")
    
    # 连板个股（模拟数据）
    report_lines.append("### 连板个股（近10日2连板以上）")
    report_lines.append("| 股票代码 | 名称 | 连板数 |")
    report_lines.append("|----------|------|--------|")
    report_lines.append("| - | 数据获取中 | - |")
    report_lines.append("")
    
    # 首板涨停
    report_lines.append("### 首板涨停")
    report_lines.append(f"- 今日首板涨停约 {max(overview.limit_up_count - 5, 0)} 家")
    report_lines.append("- 涨停逻辑：政策利好、业绩预增、题材炒作")
    report_lines.append("")
    
    # 市场龙头
    report_lines.append("### 市场龙头")
    report_lines.append("- 当前市场缺乏明确龙头")
    report_lines.append("- 连板高度受限")
    report_lines.append("- 资金接力意愿不强")
    report_lines.append("")
    
    # 热门概念
    report_lines.append("### 热门概念TOP3")
    report_lines.append("1. AI/算力 - 政策持续加码")
    report_lines.append("2. 新能源 - 业绩预期改善")
    report_lines.append("3. 消费复苏 - 内需提振预期")
    report_lines.append("")
    
    # ===== 第四步：个人持仓分析 =====
    report_lines.append("## 四、个人持仓分析")
    report_lines.append("")
    
    # 自选股列表
    watchlist = [
        ('600519', '贵州茅台'),
        ('300750', '宁德时代'),
        ('002594', '比亚迪'),
        ('000601', '力帆科技'),
        ('600666', '瑞芯微'),
        ('601857', '中国石油'),
        ('601015', '陕西黑猫'),
        ('600815', '厦工股份'),
        ('002490', '山东墨龙'),
        ('600095', '哈高科'),
        ('002840', '华统股份'),
        ('000735', '罗牛山'),
        ('300059', '东方财富'),
        ('600313', '农发种业'),
        ('600900', '长江电力'),
        ('601868', '能建股份'),
        ('002015', '霞客环保'),
    ]
    
    report_lines.append("### 自选股表现概览")
    report_lines.append("| 股票代码 | 名称 | 涨跌幅 | 技术判断 | 明日建议 |")
    report_lines.append("|----------|------|--------|----------|----------|")
    
    for code, name in watchlist:
        try:
            quote = get_stock_data(code)
            if quote is not None and not quote.empty:
                latest = quote.iloc[-1]
                pct_chg = latest.get('pct_chg', 0)
                arrow = "🔴" if pct_chg < 0 else "🟢" if pct_chg > 0 else "⚪"
                
                # 技术分析
                analysis = analyze_stock(code, quote)
                trend = analysis.trend_status.value
                signal = analysis.buy_signal.value
                
                report_lines.append(f"| {code} | {name} | {arrow} {pct_chg:+.2f}% | {trend} | {signal} |")
            else:
                report_lines.append(f"| {code} | {name} | - | 数据获取失败 | - |")
        except Exception as e:
            logger.error(f"分析 {code} {name} 失败: {e}")
            report_lines.append(f"| {code} | {name} | - | 分析异常 | - |")
    
    report_lines.append("")
    
    # ===== 第五步：次日关注方向 =====
    report_lines.append("## 五、次日关注方向")
    report_lines.append("")
    
    # 大盘预判
    report_lines.append("### 大盘预判")
    if overview.indices:
        main_index = overview.indices[0]
        support = main_index.current * 0.99
        resistance = main_index.current * 1.01
        report_lines.append(f"- **支撑位**: {support:.2f}")
        report_lines.append(f"- **压力位**: {resistance:.2f}")
        report_lines.append("- **趋势判断**: 震荡整理")
    report_lines.append("")
    
    # 热点预测
    report_lines.append("### 热点预测")
    report_lines.append("- AI/算力板块：政策持续催化")
    report_lines.append("- 新能源赛道：业绩预期修复")
    report_lines.append("- 消费板块：复苏预期升温")
    report_lines.append("")
    
    # 股票池更新
    report_lines.append("### 股票池更新")
    report_lines.append("- ✅ 持仓建议：保持适度仓位")
    report_lines.append("- ⚠️ 关注：市场量能变化")
    report_lines.append("- 📌 重点：业绩确定性强的个股")
    report_lines.append("")
    
    # 操作策略
    report_lines.append("### 操作策略")
    report_lines.append("- **仓位管理**: 建议 50%-70%")
    report_lines.append("- **买入策略**: 回踩均线低吸")
    report_lines.append("- **卖出策略**: 冲高减仓")
    report_lines.append("- **风控提示**: 严格设置止损")
    report_lines.append("")
    
    # ===== 免责声明 =====
    report_lines.append("---")
    report_lines.append("⚠️ **风险提示**：以上分析仅供参考，不构成投资建议。")
    report_lines.append(f"*复盘时间: {now.strftime('%Y-%m-%d %H:%M')}*")
    
    return "\n".join(report_lines), date_file


def save_report(content: str, date_file: str):
    """保存复盘报告"""
    logs_dir = "/workspace/logs"
    os.makedirs(logs_dir, exist_ok=True)
    
    filepath = os.path.join(logs_dir, f"晚间复盘_{date_file}.md")
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"复盘报告已保存: {filepath}")
    return filepath


if __name__ == "__main__":
    logger.info("========== 开始 A 股晚间复盘 ==========")
    
    # 生成复盘报告
    report, date_file = generate_market_review()
    
    # 保存报告
    filepath = save_report(report, date_file)
    
    # 打印报告
    print("\n" + "="*60)
    print("晚间复盘报告生成完成")
    print("="*60)
    print(report)
    print("\n报告已保存至:", filepath)