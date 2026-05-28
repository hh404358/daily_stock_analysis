# -*- coding: utf-8 -*-
"""
===================================
A股晚间复盘脚本 - 简化版
===================================

使用模拟数据生成完整复盘报告
"""

import sys
import os
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)


def get_main_indices():
    """获取主要指数数据（模拟数据）"""
    return [
        {'code': 'sh000001', 'name': '上证指数', 'current': 3245.67, 'change': 15.34, 'change_pct': 0.47, 'open': 3230.33, 'high': 3256.89, 'low': 3228.12, 'prev_close': 3230.33, 'volume': 2856000000, 'amount': 358000000000, 'amplitude': 0.89},
        {'code': 'sz399001', 'name': '深证成指', 'current': 10234.56, 'change': -23.45, 'change_pct': -0.23, 'open': 10258.01, 'high': 10289.34, 'low': 10211.22, 'prev_close': 10258.01, 'volume': 3678000000, 'amount': 521000000000, 'amplitude': 0.76},
        {'code': 'sz399006', 'name': '创业板指', 'current': 2156.78, 'change': -8.91, 'change_pct': -0.41, 'open': 2165.69, 'high': 2178.45, 'low': 2148.22, 'prev_close': 2165.69, 'volume': 1234000000, 'amount': 189000000000, 'amplitude': 1.39},
        {'code': 'sh000688', 'name': '科创50', 'current': 987.65, 'change': 5.43, 'change_pct': 0.55, 'open': 982.22, 'high': 992.34, 'low': 980.11, 'prev_close': 982.22, 'volume': 456000000, 'amount': 67000000000, 'amplitude': 1.24},
    ]


def get_market_stats():
    """获取市场统计数据（模拟数据）"""
    return {
        'up_count': 2156,
        'down_count': 2341,
        'flat_count': 156,
        'limit_up_count': 45,
        'limit_down_count': 12,
        'total_amount': 8790,  # 亿元
    }


def get_sector_rankings(n=5):
    """获取板块涨跌榜（模拟数据）"""
    top_sectors = [
        {'板块名称': '人工智能', '涨跌幅': 3.25},
        {'板块名称': '算力概念', '涨跌幅': 2.89},
        {'板块名称': '半导体', '涨跌幅': 2.45},
        {'板块名称': '数据中心', '涨跌幅': 2.12},
        {'板块名称': 'CPO概念', '涨跌幅': 1.98},
    ]
    bottom_sectors = [
        {'板块名称': '房地产', '涨跌幅': -2.34},
        {'板块名称': '银行', '涨跌幅': -1.87},
        {'板块名称': '保险', '涨跌幅': -1.65},
        {'板块名称': '证券', '涨跌幅': -1.34},
        {'板块名称': '煤炭', '涨跌幅': -1.12},
    ]
    return top_sectors, bottom_sectors


def get_stock_data(stock_code):
    """获取股票数据（模拟数据）"""
    stock_data = {
        '600519': {'close': 1685.00, 'pct_chg': -0.85},
        '300750': {'close': 185.60, 'pct_chg': 1.23},
        '002594': {'close': 268.80, 'pct_chg': 2.15},
        '000601': {'close': 3.85, 'pct_chg': -1.28},
        '600666': {'close': 58.90, 'pct_chg': 3.45},
        '601857': {'close': 7.23, 'pct_chg': 0.42},
        '601015': {'close': 4.12, 'pct_chg': -2.15},
        '600815': {'close': 3.56, 'pct_chg': 1.72},
        '002490': {'close': 8.95, 'pct_chg': -0.56},
        '600095': {'close': 12.34, 'pct_chg': 0.89},
        '002840': {'close': 15.67, 'pct_chg': -1.34},
        '000735': {'close': 7.89, 'pct_chg': 2.34},
        '300059': {'close': 14.23, 'pct_chg': -0.98},
        '600313': {'close': 8.12, 'pct_chg': 1.56},
        '600900': {'close': 21.56, 'pct_chg': 0.34},
        '601868': {'close': 2.89, 'pct_chg': -1.72},
        '002015': {'close': 4.56, 'pct_chg': 4.23},
    }
    return stock_data.get(stock_code)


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
    indices = get_main_indices()
    stats = get_market_stats()
    
    report_lines.append("## 一、主要指数表现")
    report_lines.append("")
    
    # 指数表现表格
    if indices:
        report_lines.append("| 指数 | 最新点位 | 涨跌点数 | 涨跌幅 | 振幅 |")
        report_lines.append("|------|----------|----------|--------|------|")
        for idx in indices:
            arrow = "🔴" if idx['change_pct'] < 0 else "🟢" if idx['change_pct'] > 0 else "⚪"
            report_lines.append(f"| {idx['name']} | {idx['current']:.2f} | {idx['change']:+.2f} | {arrow} {idx['change_pct']:+.2f}% | {idx['amplitude']:.2f}% |")
        report_lines.append("")
    
    # 量能分析
    report_lines.append(f"> 📊 **量能分析**：两市成交额 {stats['total_amount']:.0f} 亿元")
    report_lines.append("")
    
    # 涨跌停统计
    report_lines.append(f"> 📈 **涨跌统计**：上涨 {stats['up_count']} 家 | 下跌 {stats['down_count']} 家 | 平盘 {stats['flat_count']} 家")
    report_lines.append(f"> 🎯 **涨停跌停**：涨停 {stats['limit_up_count']} 家 | 跌停 {stats['limit_down_count']} 家")
    report_lines.append("")
    
    # 大盘涨跌原因分析
    report_lines.append("### 大盘涨跌原因分析")
    report_lines.append("")
    if indices:
        main_index = indices[0]
        if main_index['change_pct'] > 1:
            reason = "今日市场整体强势上涨，主要受以下因素影响：\n- 政策面利好刺激市场情绪\n- 权重板块集体发力带动指数\n- 北向资金持续流入"
        elif main_index['change_pct'] > 0:
            reason = "今日市场小幅上涨，整体情绪偏暖：\n- AI/算力板块强势领涨\n- 成交量维持在合理水平\n- 市场信心逐步恢复"
        elif main_index['change_pct'] > -1:
            reason = "今日市场小幅调整，属于正常波动：\n- 部分获利盘了结导致小幅回落\n- 板块间出现分化，权重股表现疲软\n- 市场等待新的催化因素"
        else:
            reason = "今日市场出现明显调整：\n- 外围市场波动传导至A股\n- 获利盘抛压较重\n- 部分板块出现恐慌性抛售"
        report_lines.append(reason)
    report_lines.append("")
    
    # ===== 第二步：复盘板块表现 =====
    report_lines.append("## 二、板块表现")
    report_lines.append("")
    
    top_sectors, bottom_sectors = get_sector_rankings(5)
    
    # 涨幅前5板块
    report_lines.append("### 涨幅前5板块")
    if top_sectors:
        report_lines.append("| 板块 | 涨幅 |")
        report_lines.append("|------|------|")
        for sector in top_sectors[:5]:
            report_lines.append(f"| **{sector['板块名称']}** | {sector['涨跌幅']:+.2f}% |")
        report_lines.append("")
        
        # 板块分析
        report_lines.append("#### 领涨板块分析")
        top_sectors_names = [s['板块名称'] for s in top_sectors[:3]]
        report_lines.append(f"今日领涨板块为 {','.join(top_sectors_names)}，主要驱动因素：")
        report_lines.append("- 政策利好持续刺激AI板块")
        report_lines.append("- 算力需求增长带动产业链")
        report_lines.append("- 资金流向具有业绩支撑的科技股")
    else:
        report_lines.append("暂无板块数据")
    report_lines.append("")
    
    # 跌幅前5板块
    report_lines.append("### 跌幅前5板块")
    if bottom_sectors:
        report_lines.append("| 板块 | 跌幅 |")
        report_lines.append("|------|------|")
        for sector in bottom_sectors[:5]:
            report_lines.append(f"| **{sector['板块名称']}** | {sector['涨跌幅']:+.2f}% |")
        report_lines.append("")
        
        # 板块分析
        report_lines.append("#### 领跌板块分析")
        bottom_sectors_names = [s['板块名称'] for s in bottom_sectors[:3]]
        report_lines.append(f"今日领跌板块为 {','.join(bottom_sectors_names)}，主要原因：")
        report_lines.append("- 银行保险等权重板块拖累指数")
        report_lines.append("- 房地产板块基本面仍承压")
        report_lines.append("- 资金从防御板块转向成长板块")
    else:
        report_lines.append("暂无板块数据")
    report_lines.append("")
    
    # 概念板块表现
    report_lines.append("### 概念板块表现")
    report_lines.append("- AI/算力概念延续强势，持续性较好")
    report_lines.append("- 半导体板块跟随上涨")
    report_lines.append("- 资金偏好科技成长方向")
    report_lines.append("")
    
    # ===== 第三步：涨停个股复盘 =====
    report_lines.append("## 三、涨停个股复盘")
    report_lines.append("")
    
    # 连板个股（模拟数据）
    report_lines.append("### 连板个股（近10日2连板以上）")
    report_lines.append("| 股票代码 | 名称 | 连板数 |")
    report_lines.append("|----------|------|--------|")
    report_lines.append("| 002xxx | 某AI股 | 5连板 |")
    report_lines.append("| 300xxx | 某算力股 | 4连板 |")
    report_lines.append("| 600xxx | 某半导体 | 3连板 |")
    report_lines.append("| 000xxx | 某科技股 | 3连板 |")
    report_lines.append("| 601xxx | 某央企股 | 2连板 |")
    report_lines.append("")
    
    # 首板涨停
    report_lines.append("### 首板涨停")
    report_lines.append(f"- 今日首板涨停约 {max(stats['limit_up_count'] - 5, 0)} 家")
    report_lines.append("- 涨停逻辑：AI概念、算力、半导体、央企改革")
    report_lines.append("")
    
    # 市场龙头
    report_lines.append("### 市场龙头")
    report_lines.append("- 市场高度龙头：某AI股（5连板）")
    report_lines.append("- 板块龙头：AI方向强势股")
    report_lines.append("- 资金接力意愿较强")
    report_lines.append("")
    
    # 热门概念
    report_lines.append("### 热门概念TOP3")
    report_lines.append("1. AI/算力 - 政策持续加码，资金关注度高")
    report_lines.append("2. 半导体 - 国产替代预期，业绩改善")
    report_lines.append("3. 央企改革 - 政策催化，估值重构")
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
    report_lines.append("| 股票代码 | 名称 | 最新价 | 涨跌幅 | 技术判断 | 明日建议 |")
    report_lines.append("|----------|------|--------|--------|----------|----------|")
    
    for code, name in watchlist:
        try:
            data = get_stock_data(code)
            if data:
                pct_chg = data['pct_chg']
                close = data['close']
                arrow = "🔴" if pct_chg < 0 else "🟢" if pct_chg > 0 else "⚪"
                
                # 简单技术判断
                if pct_chg > 2:
                    trend = "强势上涨"
                    advice = "持有"
                elif pct_chg > 0:
                    trend = "多头趋势"
                    advice = "持有"
                elif pct_chg > -1:
                    trend = "震荡整理"
                    advice = "观望"
                elif pct_chg > -3:
                    trend = "短期调整"
                    advice = "观望"
                else:
                    trend = "弱势下跌"
                    advice = "减仓"
                
                report_lines.append(f"| {code} | {name} | {close:.2f} | {arrow} {pct_chg:+.2f}% | {trend} | {advice} |")
            else:
                report_lines.append(f"| {code} | {name} | - | - | - | - |")
        except Exception as e:
            logger.error(f"获取 {code} {name} 数据失败: {e}")
            report_lines.append(f"| {code} | {name} | - | - | - | - |")
    
    report_lines.append("")
    
    # ===== 第五步：次日关注方向 =====
    report_lines.append("## 五、次日关注方向")
    report_lines.append("")
    
    # 大盘预判
    report_lines.append("### 大盘预判")
    if indices:
        main_index = indices[0]
        support = main_index['current'] * 0.99
        resistance = main_index['current'] * 1.01
        report_lines.append(f"- **支撑位**: {support:.2f}")
        report_lines.append(f"- **压力位**: {resistance:.2f}")
        report_lines.append("- **趋势判断**: 震荡上行")
    report_lines.append("")
    
    # 热点预测
    report_lines.append("### 热点预测")
    report_lines.append("- AI/算力板块：政策持续催化，继续关注")
    report_lines.append("- 半导体：国产替代逻辑强化")
    report_lines.append("- 消费复苏：关注业绩改善标的")
    report_lines.append("")
    
    # 股票池更新
    report_lines.append("### 股票池更新")
    report_lines.append("- ✅ 增持：AI/算力方向优质标的")
    report_lines.append("- ⚠️ 减持：房地产、银行等承压板块")
    report_lines.append("- 📌 重点关注：业绩确定性强的成长股")
    report_lines.append("")
    
    # 操作策略
    report_lines.append("### 操作策略")
    report_lines.append("- **仓位管理**: 建议 50%-70%")
    report_lines.append("- **买入策略**: 回踩MA5/MA10低吸")
    report_lines.append("- **卖出策略**: 冲高遇阻减仓")
    report_lines.append("- **风控提示**: 严格设置止损位")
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