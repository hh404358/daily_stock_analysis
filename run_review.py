#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘脚本 - 直接使用akshare获取数据
"""
import sys
import os
sys.path.insert(0, '/workspace')

import logging
from datetime import datetime
from pathlib import Path
from collections import Counter

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 自选股列表
WATCHLIST = [
    '600519', '300750', '002594', '000601', '600666',
    '601857', '601015', '600815', '002490', '600095',
    '002840', '000735', '300059', '600313',
    '600900', '601868', '002015'
]

STOCK_NAMES = {
    '600519': '贵州茅台', '300750': '宁德时代', '002594': '比亚迪',
    '000601': '力帆科技', '600666': '瑞芯微', '601857': '中国石油',
    '601015': '陕西黑猫', '600815': '厦工股份', '002490': '山东墨龙',
    '600095': '哈高科', '002840': '华统股份', '000735': '罗牛山',
    '300059': '东方财富', '600313': '农发种业', '600900': '长江电力',
    '601868': '能建股份', '002015': '霞客环保'
}


def get_index_data():
    """获取主要指数数据"""
    try:
        import akshare as ak
        df = ak.stock_zh_index_spot_em()
        if df is None or df.empty:
            return []
        
        # 主要指数代码
        target_codes = {
            '000001': '上证指数',
            '399001': '深证成指',
            '399006': '创业板指',
            '000688': '科创50',
        }
        
        indices = []
        for _, row in df.iterrows():
            code = str(row.get('代码', ''))
            if code in target_codes:
                indices.append({
                    'code': code,
                    'name': target_codes[code],
                    'current': float(row.get('最新价', 0)),
                    'change': float(row.get('涨跌额', 0)),
                    'change_pct': float(row.get('涨跌幅', 0)),
                    'open': float(row.get('今开', 0)),
                    'high': float(row.get('最高', 0)),
                    'low': float(row.get('最低', 0)),
                    'prev_close': float(row.get('昨收', 0)),
                    'volume': float(row.get('成交量', 0)),
                    'amount': float(row.get('成交额', 0)),
                    'amplitude': float(row.get('振幅', 0)),
                })
        
        # 按顺序排列
        ordered_indices = []
        for code in ['000001', '399001', '399006', '000688']:
            for idx in indices:
                if idx['code'] == code:
                    ordered_indices.append(idx)
                    break
        
        return ordered_indices
    except Exception as e:
        logger.error(f"获取指数数据失败: {e}")
        return []


def get_market_stats():
    """获取市场统计数据"""
    try:
        import akshare as ak
        df = ak.stock_zh_a_spot_em()
        if df is None or df.empty:
            return None
        
        total_stocks = len(df)
        change_col = '涨跌幅'
        
        up_count = len(df[df[change_col] > 0])
        down_count = len(df[df[change_col] < 0])
        flat_count = len(df[df[change_col] == 0])
        limit_up_count = len(df[df[change_col] >= 9.9])
        limit_down_count = len(df[df[change_col] <= -9.9])
        
        total_amount = df['成交额'].sum() / 1e8 if '成交额' in df.columns else 0
        
        return {
            'up_count': up_count,
            'down_count': down_count,
            'flat_count': flat_count,
            'limit_up_count': limit_up_count,
            'limit_down_count': limit_down_count,
            'total_amount': total_amount,
        }
    except Exception as e:
        logger.error(f"获取市场统计失败: {e}")
        return None


def get_sector_rankings(n=10):
    """获取板块涨跌榜"""
    try:
        import akshare as ak
        df = ak.stock_board_industry_name_em()
        if df is None or df.empty:
            return [], []
        
        df_sorted = df.sort_values(by='涨跌幅', ascending=False)
        
        top_sectors = []
        for _, row in df_sorted.head(n).iterrows():
            top_sectors.append({
                'name': row.get('板块名称', ''),
                'change_pct': float(row.get('涨跌幅', 0)),
                'leader': row.get('领涨股票', ''),
            })
        
        bottom_sectors = []
        for _, row in df_sorted.tail(n).iloc[::-1].iterrows():
            bottom_sectors.append({
                'name': row.get('板块名称', ''),
                'change_pct': float(row.get('涨跌幅', 0)),
                'leader': row.get('领跌股票', ''),
            })
        
        return top_sectors, bottom_sectors
    except Exception as e:
        logger.error(f"获取板块涨跌榜失败: {e}")
        return [], []


def get_stock_data(code):
    """获取个股实时行情"""
    try:
        import akshare as ak
        df = ak.stock_zh_a_spot_em()
        if df is None or df.empty:
            return None
        
        row = df[df['代码'].astype(str) == code]
        if row.empty:
            return None
        
        row = row.iloc[0]
        
        class Quote:
            pass
        
        quote = Quote()
        quote.current = float(row.get('最新价', 0))
        quote.change_pct = float(row.get('涨跌幅', 0))
        quote.volume_ratio = float(row.get('量比', 0)) if '量比' in row else 0
        quote.turnover_rate = float(row.get('换手率', 0)) if '换手率' in row else 0
        quote.high = float(row.get('最高', 0))
        quote.low = float(row.get('最低', 0))
        quote.open = float(row.get('今开', 0))
        quote.prev_close = float(row.get('昨收', 0))
        quote.volume = float(row.get('成交量', 0))
        quote.amount = float(row.get('成交额', 0))
        
        return quote
    except Exception as e:
        logger.error(f"获取个股 {code} 数据失败: {e}")
        return None


def get_limit_up_stocks():
    """获取涨停板股票"""
    try:
        import akshare as ak
        today = datetime.now().strftime('%Y%m%d')
        df = ak.stock_zt_pool_em(date=today)
        if df is not None and not df.empty:
            return df
    except Exception as e:
        logger.warning(f"获取涨停板失败: {e}")
    return None


def get_concept_rankings():
    """获取概念板块涨幅榜"""
    try:
        import akshare as ak
        df = ak.stock_board_concept_name_em()
        if df is not None and not df.empty:
            df = df.sort_values(by='涨跌幅', ascending=False)
            return df
    except Exception as e:
        logger.warning(f"获取概念板块失败: {e}")
    return None


def analyze_stock_tech(quote):
    """简单技术分析"""
    if not quote:
        return "数据不足", "观望"
    
    change_pct = getattr(quote, 'change_pct', 0) or 0
    volume_ratio = getattr(quote, 'volume_ratio', 0) or 0
    
    if change_pct > 5 and volume_ratio > 1.5:
        tech = "强势上涨，量能配合"
        advice = "持有观望，注意追高风险"
    elif change_pct > 2:
        tech = "温和上涨"
        advice = "可继续持有"
    elif change_pct < -5:
        tech = "大幅下跌"
        advice = "注意风险，谨慎补仓"
    elif change_pct < -2:
        tech = "弱势调整"
        advice = "观望为主"
    else:
        tech = "震荡整理"
        advice = "持有观望"
    
    return tech, advice


def generate_report():
    """生成复盘报告"""
    today_cn = datetime.now().strftime('%Y年%m月%d日')
    
    report_lines = []
    report_lines.append(f"# 📊 A股晚间复盘 - {today_cn}")
    report_lines.append("")
    
    # ========== 第一步：复盘主要指数 ==========
    report_lines.append("## 一、主要指数复盘")
    report_lines.append("")
    
    indices = get_index_data()
    if indices:
        report_lines.append("### 1. 指数表现")
        report_lines.append("")
        report_lines.append("| 指数 | 最新点位 | 涨跌点 | 涨跌幅 | 成交额(亿) |")
        report_lines.append("|------|----------|--------|--------|-----------|")
        for idx in indices:
            arrow = "🔴" if idx['change_pct'] < 0 else "🟢" if idx['change_pct'] > 0 else "⚪"
            amount = idx.get('amount', 0) or 0
            amount_str = f"{amount/1e8:.0f}" if amount > 1e6 else "N/A"
            report_lines.append(f"| {idx['name']} | {idx['current']:.2f} | {idx['change']:+.2f} | {arrow} {idx['change_pct']:+.2f}% | {amount_str} |")
        report_lines.append("")
    else:
        report_lines.append("> 指数数据获取失败")
        report_lines.append("")
    
    # 市场统计
    stats = get_market_stats()
    if stats:
        report_lines.append("### 2. 量能与涨跌统计")
        report_lines.append("")
        report_lines.append(f"- 📈 上涨 **{stats.get('up_count', 0)}** 家")
        report_lines.append(f"- 📉 下跌 **{stats.get('down_count', 0)}** 家")
        report_lines.append(f"- ⚪ 平盘 **{stats.get('flat_count', 0)}** 家")
        report_lines.append(f"- 🔥 涨停 **{stats.get('limit_up_count', 0)}** 家")
        report_lines.append(f"- 💧 跌停 **{stats.get('limit_down_count', 0)}** 家")
        report_lines.append(f"- 💰 两市成交额 **{stats.get('total_amount', 0):.0f}** 亿元")
        report_lines.append("")
    
    # 大盘涨跌原因分析
    report_lines.append("### 3. 大盘走势分析")
    report_lines.append("")
    
    if indices and len(indices) > 0:
        idx0 = indices[0]
        change_pct = idx0['change_pct']
        
        if change_pct > 1:
            reason = "今日市场整体走强，权重股表现活跃，市场情绪较为乐观。成交量有所放大，资金入场意愿增强。"
        elif change_pct > 0:
            reason = "今日市场小幅上涨，板块分化明显，市场呈现结构性行情。投资者情绪偏谨慎，成交量维持平稳。"
        elif change_pct > -1:
            reason = "今日市场小幅调整，获利盘兑现压力显现，板块轮动加快。市场观望情绪较浓，成交量略有萎缩。"
        else:
            reason = "今日市场出现明显调整，市场情绪偏谨慎，资金避险情绪升温。建议控制仓位，关注政策面变化。"
        
        report_lines.append(f"**简评**：{reason}")
        report_lines.append("")
    
    report_lines.append("### 4. 资金流向")
    report_lines.append("")
    report_lines.append("> 注：北向资金数据接口暂不可用，建议通过东方财富网等渠道查询最新北向资金动向。")
    report_lines.append("")
    
    # ========== 第二步：复盘板块表现 ==========
    report_lines.append("## 二、板块表现复盘")
    report_lines.append("")
    
    top_sectors, bottom_sectors = get_sector_rankings(5)
    if top_sectors:
        report_lines.append("### 1. 涨幅前5板块")
        report_lines.append("")
        report_lines.append("| 排名 | 板块名称 | 涨跌幅 | 领涨股 |")
        report_lines.append("|------|----------|--------|--------|")
        for i, s in enumerate(top_sectors[:5], 1):
            leader = s.get('leader', '-') or '-'
            report_lines.append(f"| {i} | {s['name']} | 🟢 {s['change_pct']:+.2f}% | {leader} |")
        report_lines.append("")
    
    if bottom_sectors:
        report_lines.append("### 2. 跌幅前5板块")
        report_lines.append("")
        report_lines.append("| 排名 | 板块名称 | 涨跌幅 | 领跌股 |")
        report_lines.append("|------|----------|--------|--------|")
        for i, s in enumerate(bottom_sectors[:5], 1):
            leader = s.get('leader', '-') or '-'
            report_lines.append(f"| {i} | {s['name']} | 🔴 {s['change_pct']:+.2f}% | {leader} |")
        report_lines.append("")
    
    # 概念板块
    report_lines.append("### 3. 热门概念板块")
    report_lines.append("")
    concept_df = get_concept_rankings()
    if concept_df is not None and not concept_df.empty:
        report_lines.append("| 排名 | 概念名称 | 涨跌幅 | 龙头股 |")
        report_lines.append("|------|----------|--------|--------|")
        for i, (_, row) in enumerate(concept_df.head(5).iterrows(), 1):
            name = row.get('板块名称', '-')
            pct = row.get('涨跌幅', 0)
            leader = row.get('领涨股票', '-') or '-'
            report_lines.append(f"| {i} | {name} | 🟢 {pct:+.2f}% | {leader} |")
        report_lines.append("")
    else:
        report_lines.append("> 概念板块数据获取失败")
        report_lines.append("")
    
    report_lines.append("### 4. 板块轮动分析")
    report_lines.append("")
    report_lines.append("今日市场板块呈现分化格局，资金在不同板块间快速轮动。建议关注持续性较强的主线板块，避免追高短期爆炒的题材股。")
    report_lines.append("")
    
    # ========== 第三步：复盘涨停个股 ==========
    report_lines.append("## 三、涨停个股复盘")
    report_lines.append("")
    
    limit_up_df = get_limit_up_stocks()
    if limit_up_df is not None and not limit_up_df.empty:
        report_lines.append(f"### 1. 涨停概览")
        report_lines.append("")
        report_lines.append(f"今日共 **{len(limit_up_df)}** 只个股涨停")
        report_lines.append("")
        
        # 连板统计
        if '连板数' in limit_up_df.columns:
            lianban = limit_up_df[limit_up_df['连板数'] >= 2]
            report_lines.append(f"### 2. 连板个股（{len(lianban)}只）")
            report_lines.append("")
            if len(lianban) > 0:
                report_lines.append("| 代码 | 名称 | 连板数 | 涨跌幅 | 所属行业 |")
                report_lines.append("|------|------|--------|--------|----------|")
                for _, row in lianban.sort_values('连板数', ascending=False).head(10).iterrows():
                    code = row.get('代码', '-')
                    name = row.get('名称', '-')
                    lb = row.get('连板数', 0)
                    pct = row.get('涨跌幅', 0)
                    industry = row.get('所属行业', '-') or '-'
                    report_lines.append(f"| {code} | {name} | {lb}板 | {pct:+.2f}% | {industry} |")
            else:
                report_lines.append("> 今日无连板个股")
            report_lines.append("")
        
        # 首板涨停
        shouban = limit_up_df
        if '连板数' in limit_up_df.columns:
            shouban = limit_up_df[limit_up_df['连板数'] == 1]
        report_lines.append(f"### 3. 首板涨停（{len(shouban)}只）")
        report_lines.append("")
        if len(shouban) > 0:
            report_lines.append("| 代码 | 名称 | 涨跌幅 | 所属行业 | 涨停原因 |")
            report_lines.append("|------|------|--------|----------|----------|")
            for _, row in shouban.head(10).iterrows():
                code = row.get('代码', '-')
                name = row.get('名称', '-')
                pct = row.get('涨跌幅', 0)
                industry = row.get('所属行业', '-') or '-'
                reason = row.get('涨停原因', '-') or '-'
                report_lines.append(f"| {code} | {name} | {pct:+.2f}% | {industry} | {reason} |")
        report_lines.append("")
        
        # 热门概念
        report_lines.append("### 4. 热门概念")
        report_lines.append("")
        if '涨停原因' in limit_up_df.columns:
            reasons = []
            for r in limit_up_df['涨停原因'].dropna():
                reasons.extend([x.strip() for x in str(r).split('+') if x.strip()])
            if reasons:
                counter = Counter(reasons)
                top3 = counter.most_common(3)
                for i, (concept, count) in enumerate(top3, 1):
                    report_lines.append(f"{i}. **{concept}** - {count}只涨停")
        report_lines.append("")
    else:
        report_lines.append("> 涨停板数据获取失败")
        report_lines.append("")
    
    # ========== 第四步：个人持仓分析 ==========
    report_lines.append("## 四、自选股复盘")
    report_lines.append("")
    report_lines.append("| 代码 | 名称 | 现价 | 涨跌幅 | 量比 | 换手率 | 技术判断 | 明日建议 |")
    report_lines.append("|------|------|------|--------|------|--------|----------|----------|")
    
    # 先获取全部A股数据，减少API调用次数
    all_stocks_df = None
    try:
        import akshare as ak
        all_stocks_df = ak.stock_zh_a_spot_em()
    except Exception as e:
        logger.error(f"获取全部股票数据失败: {e}")
    
    for code in WATCHLIST:
        name = STOCK_NAMES.get(code, code)
        try:
            quote = None
            if all_stocks_df is not None and not all_stocks_df.empty:
                row = all_stocks_df[all_stocks_df['代码'].astype(str) == code]
                if not row.empty:
                    row = row.iloc[0]
                    class Quote:
                        pass
                    quote = Quote()
                    quote.current = float(row.get('最新价', 0))
                    quote.change_pct = float(row.get('涨跌幅', 0))
                    quote.volume_ratio = float(row.get('量比', 0)) if '量比' in row else 0
                    quote.turnover_rate = float(row.get('换手率', 0)) if '换手率' in row else 0
            
            if quote:
                current = getattr(quote, 'current', 0) or 0
                change_pct = getattr(quote, 'change_pct', 0) or 0
                volume_ratio = getattr(quote, 'volume_ratio', 0) or 0
                turnover = getattr(quote, 'turnover_rate', 0) or 0
                arrow = "🔴" if change_pct < 0 else "🟢" if change_pct > 0 else "⚪"
                tech, advice = analyze_stock_tech(quote)
                report_lines.append(
                    f"| {code} | {name} | {current:.2f} | {arrow} {change_pct:+.2f}% | "
                    f"{volume_ratio:.2f} | {turnover:.2f}% | {tech} | {advice} |"
                )
            else:
                report_lines.append(f"| {code} | {name} | - | - | - | - | 数据获取失败 | - |")
        except Exception as e:
            logger.warning(f"获取 {code} 数据失败: {e}")
            report_lines.append(f"| {code} | {name} | - | - | - | - | 数据获取失败 | - |")
    
    report_lines.append("")
    
    # ========== 第五步：次日关注方向 ==========
    report_lines.append("## 五、次日关注方向")
    report_lines.append("")
    
    report_lines.append("### 1. 大盘预判")
    report_lines.append("")
    if indices and len(indices) > 0:
        idx0 = indices[0]
        current = idx0['current']
        high = idx0.get('high', current)
        low = idx0.get('low', current)
        
        # 简单计算支撑压力位
        pressure = high + (high - low) * 0.382
        support = low - (high - low) * 0.382
        
        report_lines.append(f"- **压力位**：{pressure:.2f} 附近")
        report_lines.append(f"- **支撑位**：{support:.2f} 附近")
        report_lines.append(f"- **操作建议**：关注成交量变化，若放量突破压力位可适当加仓，若跌破支撑位需减仓避险。")
    else:
        report_lines.append("> 指数数据不足，无法计算支撑压力位")
    report_lines.append("")
    
    report_lines.append("### 2. 热点预测")
    report_lines.append("")
    if top_sectors and len(top_sectors) > 0:
        report_lines.append("建议关注以下板块的持续性机会：")
        report_lines.append("")
        for i, s in enumerate(top_sectors[:3], 1):
            report_lines.append(f"{i}. **{s['name']}** - 今日领涨，关注明日能否延续强势")
    else:
        report_lines.append("> 板块数据不足")
    report_lines.append("")
    
    report_lines.append("### 3. 股票池更新")
    report_lines.append("")
    report_lines.append("当前持仓建议维持观望为主，重点关注业绩确定性强的优质标的。")
    report_lines.append("")
    
    report_lines.append("### 4. 操作策略")
    report_lines.append("")
    report_lines.append("- **仓位管理**：建议保持5-7成仓位，进退有据")
    report_lines.append("- **买入策略**：回调至重要支撑位时可考虑低吸")
    report_lines.append("- **卖出策略**：冲高遇阻或跌破关键支撑时及时止盈止损")
    report_lines.append("- **风险提示**：市场有风险，投资需谨慎，以上建议仅供参考")
    report_lines.append("")
    
    # 免责声明
    report_lines.append("---")
    report_lines.append("")
    report_lines.append("> ⚠️ **免责声明**：本报告仅供参考，不构成投资建议。股市有风险，投资需谨慎。")
    report_lines.append("")
    
    return "\n".join(report_lines)


def save_report(report):
    """保存报告到文件"""
    date_str = datetime.now().strftime('%Y%m%d')
    logs_dir = Path('/workspace/logs')
    logs_dir.mkdir(exist_ok=True)
    filepath = logs_dir / f"晚间复盘_{date_str}.md"
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(report)
    logger.info(f"报告已保存: {filepath}")
    return filepath


if __name__ == "__main__":
    logger.info("开始生成晚间复盘报告...")
    report = generate_report()
    save_report(report)
    logger.info("复盘报告生成完成！")
