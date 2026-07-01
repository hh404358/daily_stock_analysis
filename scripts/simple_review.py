#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===================================
A股晚间复盘分析脚本（简化版）
===================================

功能：
1. 获取主要指数表现
2. 获取板块涨跌榜
3. 获取涨停个股数据
4. 分析自选股表现
5. 生成晚间复盘报告

依赖：仅使用 akshare 和 pandas
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any
import pandas as pd

try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    print("⚠️ akshare 未安装，请运行: pip install akshare")

logger = logging.getLogger(__name__)


class SimpleEveningReview:
    """A股晚间复盘分析器（简化版）"""
    
    def __init__(self):
        """初始化"""
        if not AKSHARE_AVAILABLE:
            raise ImportError("akshare 库未安装")
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s | %(levelname)-8s | %(message)s',
        )
    
    def get_indices_data(self) -> List[Dict]:
        """获取主要指数数据"""
        logger.info("[复盘] 获取主要指数数据...")
        try:
            # 使用新浪接口获取指数行情
            df = ak.stock_zh_index_spot_sina()
            
            if df is None or df.empty:
                logger.warning("[复盘] 未获取到指数数据")
                return []
            
            # 主要指数代码
            indices_map = {
                'sh000001': '上证指数',
                'sz399001': '深证成指',
                'sz399006': '创业板指',
                'sh000688': '科创50',
            }
            
            results = []
            for code, name in indices_map.items():
                row = df[df['代码'] == code]
                if row.empty:
                    # 尝试带前缀查找
                    row = df[df['代码'].str.contains(code.replace('sh', '').replace('sz', ''))]
                
                if not row.empty:
                    row = row.iloc[0]
                    current = float(row.get('最新价', 0))
                    prev_close = float(row.get('昨收', 0))
                    high = float(row.get('最高', 0))
                    low = float(row.get('最低', 0))
                    
                    # 计算涨跌幅
                    change_pct = 0.0
                    if prev_close > 0:
                        change_pct = ((current - prev_close) / prev_close) * 100
                    
                    # 计算振幅
                    amplitude = 0.0
                    if prev_close > 0:
                        amplitude = (high - low) / prev_close * 100
                    
                    results.append({
                        'code': code,
                        'name': name,
                        'current': current,
                        'change': float(row.get('涨跌额', 0)),
                        'change_pct': change_pct,
                        'open': float(row.get('今开', 0)),
                        'high': high,
                        'low': low,
                        'prev_close': prev_close,
                        'volume': float(row.get('成交量', 0)),
                        'amount': float(row.get('成交额', 0)),
                        'amplitude': amplitude,
                    })
            
            logger.info(f"[复盘] 获取到 {len(results)} 个指数")
            return results
            
        except Exception as e:
            logger.error(f"[复盘] 获取指数失败: {e}")
            return []
    
    def get_market_stats(self) -> Dict:
        """获取市场涨跌统计"""
        logger.info("[复盘] 获取市场涨跌统计...")
        try:
            # 获取全市场实时行情
            df = ak.stock_zh_a_spot_em()
            
            if df is None or df.empty:
                logger.warning("[复盘] 未获取到实时行情数据")
                return {}
            
            # 统计涨跌
            change_col = '涨跌幅'
            df[change_col] = pd.to_numeric(df[change_col], errors='coerce')
            
            stats = {
                'up_count': len(df[df[change_col] > 0]),
                'down_count': len(df[df[change_col] < 0]),
                'flat_count': len(df[df[change_col] == 0]),
                'limit_up_count': len(df[df[change_col] >= 9.9]),
                'limit_down_count': len(df[df[change_col] <= -9.9]),
                'total_amount': df['成交额'].sum() / 1e8 if '成交额' in df.columns else 0.0,
            }
            
            logger.info(f"[复盘] 涨:{stats['up_count']} 跌:{stats['down_count']} "
                       f"涨停:{stats['limit_up_count']} 跌停:{stats['limit_down_count']}")
            
            return stats
            
        except Exception as e:
            logger.error(f"[复盘] 获取市场统计失败: {e}")
            return {}
    
    def get_sector_rankings(self, n: int = 5) -> tuple:
        """获取板块涨跌榜"""
        logger.info("[复盘] 获取板块涨跌榜...")
        try:
            df = ak.stock_board_industry_name_em()
            
            if df is None or df.empty:
                logger.warning("[复盘] 未获取到板块数据")
                return [], []
            
            change_col = '涨跌幅'
            if change_col not in df.columns:
                logger.warning("[复盘] 板块数据缺少涨跌幅列")
                return [], []
            
            df[change_col] = pd.to_numeric(df[change_col], errors='coerce')
            df = df.dropna(subset=[change_col])
            
            # 涨幅前n
            top = df.nlargest(n, change_col)
            top_sectors = [
                {'name': row['板块名称'], 'change_pct': float(row[change_col])}
                for _, row in top.iterrows()
            ]
            
            # 跌幅前n
            bottom = df.nsmallest(n, change_col)
            bottom_sectors = [
                {'name': row['板块名称'], 'change_pct': float(row[change_col])}
                for _, row in bottom.iterrows()
            ]
            
            logger.info(f"[复盘] 领涨板块: {[s['name'] for s in top_sectors]}")
            logger.info(f"[复盘] 领跌板块: {[s['name'] for s in bottom_sectors]}")
            
            return top_sectors, bottom_sectors
            
        except Exception as e:
            logger.error(f"[复盘] 获取板块排行失败: {e}")
            return [], []
    
    def get_limit_up_stocks(self) -> Dict:
        """获取涨停个股数据"""
        logger.info("[复盘] 获取涨停个股数据...")
        try:
            df = ak.stock_zh_a_spot_em()
            
            if df is None or df.empty:
                logger.warning("[复盘] 未获取到实时行情数据")
                return {}
            
            # 筛选涨停股（涨跌幅 >= 9.9%）
            limit_up_df = df[df['涨跌幅'] >= 9.9].copy()
            
            if limit_up_df.empty:
                logger.info("[复盘] 今日无涨停个股")
                return {'total': 0, 'stocks': []}
            
            total_count = len(limit_up_df)
            
            stocks_info = []
            for _, row in limit_up_df.iterrows():
                stock_info = {
                    'code': row['代码'],
                    'name': row['名称'],
                    'change_pct': float(row['涨跌幅']),
                    'price': float(row['最新价']),
                    'amount': float(row['成交额']) / 1e8,
                    'turnover_rate': float(row.get('换手率', 0)),
                }
                stocks_info.append(stock_info)
            
            # 按成交额排序，取前20只
            stocks_info.sort(key=lambda x: x['amount'], reverse=True)
            top_stocks = stocks_info[:20]
            
            logger.info(f"[复盘] 涨停个股总数: {total_count}, 前20只成交额最大")
            
            return {
                'total': total_count,
                'stocks': top_stocks
            }
            
        except Exception as e:
            logger.error(f"[复盘] 获取涨停个股失败: {e}")
            return {}
    
    def analyze_watchlist(self, stock_codes: List[str]) -> List[Dict]:
        """分析自选股表现"""
        logger.info(f"[复盘] 分析 {len(stock_codes)} 只自选股...")
        results = []
        
        try:
            df = ak.stock_zh_a_spot_em()
            
            if df is None or df.empty:
                logger.warning("[复盘] 未获取到实时行情数据")
                return results
            
            for code in stock_codes:
                try:
                    row = df[df['代码'] == code]
                    
                    if row.empty:
                        logger.warning(f"[复盘] 未找到股票 {code}")
                        continue
                    
                    row = row.iloc[0]
                    
                    stock_data = {
                        'code': code,
                        'name': row['名称'],
                        'price': float(row['最新价']),
                        'change_pct': float(row['涨跌幅']),
                        'change_amount': float(row['涨跌额']),
                        'volume_ratio': float(row.get('量比', 0)),
                        'turnover_rate': float(row.get('换手率', 0)),
                        'amount': float(row['成交额']) / 1e8,
                        'amplitude': float(row.get('振幅', 0)),
                        'high': float(row.get('最高', 0)),
                        'low': float(row.get('最低', 0)),
                    }
                    
                    # 简单技术判断
                    if stock_data['change_pct'] > 3:
                        judgment = "强势上涨"
                    elif stock_data['change_pct'] > 0:
                        judgment = "小幅上涨"
                    elif stock_data['change_pct'] > -3:
                        judgment = "小幅下跌"
                    else:
                        judgment = "明显下跌"
                    
                    # 明日建议
                    if stock_data['change_pct'] >= 9.9:
                        suggestion = "涨停，关注明日能否连板"
                    elif stock_data['change_pct'] > 5:
                        suggestion = "强势，可持有观察"
                    elif stock_data['change_pct'] < -5:
                        suggestion = "弱势，注意风险控制"
                    else:
                        suggestion = "震荡，按原计划执行"
                    
                    stock_data['judgment'] = judgment
                    stock_data['suggestion'] = suggestion
                    
                    results.append(stock_data)
                    
                    logger.info(f"[复盘] {code} {stock_data['name']}: "
                               f"{stock_data['change_pct']:+.2f}% | {judgment}")
                    
                except Exception as e:
                    logger.error(f"[复盘] 分析 {code} 失败: {e}")
                    continue
            
            logger.info(f"[复盘] 成功分析 {len(results)} 只自选股")
            return results
            
        except Exception as e:
            logger.error(f"[复盘] 自选股分析失败: {e}")
            return results
    
    def generate_report(
        self,
        indices: List[Dict],
        stats: Dict,
        top_sectors: List[Dict],
        bottom_sectors: List[Dict],
        limit_up_data: Dict,
        watchlist_data: List[Dict]
    ) -> str:
        """生成晚间复盘报告"""
        logger.info("[复盘] 生成晚间复盘报告...")
        
        today = datetime.now().strftime('%Y-%m-%d')
        now = datetime.now().strftime('%H:%M')
        
        report_lines = []
        
        # 标题
        report_lines.append(f"# A股晚间复盘报告")
        report_lines.append(f"\n**日期**: {today}  \n**时间**: {now}")
        report_lines.append(f"\n---")
        
        # 第一部分：主要指数复盘
        report_lines.append(f"\n## 一、主要指数复盘")
        
        if indices:
            report_lines.append(f"\n### 1. 指数表现")
            report_lines.append(f"\n| 指数 | 最新点位 | 涨跌幅 | 成交额(亿) |")
            report_lines.append(f"|------|---------|--------|-----------|")
            
            for idx in indices:
                arrow = "🔴" if idx['change_pct'] < 0 else "🟢" if idx['change_pct'] > 0 else "⚪"
                amount = idx.get('amount', 0)
                if amount > 1e6:
                    amount_str = f"{amount / 1e8:.0f}"
                else:
                    amount_str = f"{amount:.0f}" if amount > 0 else "N/A"
                
                report_lines.append(
                    f"| {idx['name']} | {idx['current']:.2f} | {arrow} {idx['change_pct']:+.2f}% | {amount_str} |"
                )
        
        # 市场统计
        if stats:
            report_lines.append(f"\n### 2. 量能分析")
            report_lines.append(f"\n> 📊 上涨 **{stats.get('up_count', 0)}** 家 / "
                               f"下跌 **{stats.get('down_count', 0)}** 家 / "
                               f"平盘 **{stats.get('flat_count', 0)}** 家")
            report_lines.append(f"\n> 🎯 涨停 **{stats.get('limit_up_count', 0)}** 家 / "
                               f"跌停 **{stats.get('limit_down_count', 0)}** 家")
            if stats.get('total_amount', 0) > 0:
                report_lines.append(f"\n> 💰 两市成交额 **{stats['total_amount']:.0f}** 亿元")
            
            # 简单分析
            up_count = stats.get('up_count', 0)
            down_count = stats.get('down_count', 0)
            limit_up = stats.get('limit_up_count', 0)
            
            if up_count > down_count * 1.5:
                market_mood = "强势上涨，多头主导"
            elif up_count > down_count:
                market_mood = "小幅上涨，情绪偏暖"
            elif down_count > up_count * 1.5:
                market_mood = "明显下跌，空头占优"
            elif down_count > up_count:
                market_mood = "小幅下跌，情绪偏弱"
            else:
                market_mood = "震荡整理，多空平衡"
            
            report_lines.append(f"\n**大盘涨跌原因**: {market_mood}")
            
            if limit_up > 50:
                report_lines.append(f"\n涨停家数较多({limit_up}家)，市场情绪活跃，短线资金积极做多。")
            elif limit_up > 20:
                report_lines.append(f"\n涨停家数适中({limit_up}家)，市场有一定热点，但需关注持续性。")
            else:
                report_lines.append(f"\n涨停家数较少({limit_up}家)，市场情绪低迷，短线观望气氛浓厚。")
        
        # 第二部分：板块表现
        report_lines.append(f"\n## 二、板块表现复盘")
        
        if top_sectors:
            report_lines.append(f"\n### 1. 涨幅前5板块")
            report_lines.append(f"\n| 板块 | 涨跌幅 | 龙头股(推测) |")
            report_lines.append(f"|------|--------|-------------|")
            
            for sector in top_sectors[:5]:
                report_lines.append(
                    f"| {sector['name']} | 🟢 {sector['change_pct']:+.2f}% | (待补充) |"
                )
            
            top_names = [s['name'] for s in top_sectors[:3]]
            report_lines.append(f"\n**领涨板块分析**: {', '.join(top_names)} 等板块领涨，"
                               f"反映出市场资金偏好和热点方向。")
        
        if bottom_sectors:
            report_lines.append(f"\n### 2. 跌幅前5板块")
            report_lines.append(f"\n| 板块 | 涨跌幅 |")
            report_lines.append(f"|------|--------|")
            
            for sector in bottom_sectors[:5]:
                report_lines.append(
                    f"| {sector['name']} | 🔴 {sector['change_pct']:+.2f}% |"
                )
            
            bottom_names = [s['name'] for s in bottom_sectors[:3]]
            report_lines.append(f"\n**领跌板块分析**: {', '.join(bottom_names)} 等板块跌幅居前，"
                               f"需关注是否拖累大盘及是否存在轮动机会。")
        
        # 第三部分：涨停个股
        report_lines.append(f"\n## 三、涨停个股复盘")
        
        if limit_up_data and limit_up_data.get('total', 0) > 0:
            total = limit_up_data['total']
            stocks = limit_up_data.get('stocks', [])
            
            report_lines.append(f"\n### 1. 涨停统计")
            report_lines.append(f"\n> 今日涨停个股共 **{total}** 家")
            
            if stocks:
                report_lines.append(f"\n### 2. 成交额前20涨停股")
                report_lines.append(f"\n| 代码 | 名称 | 涨跌幅 | 成交额(亿) | 换手率 |")
                report_lines.append(f"|------|------|--------|-----------|--------|")
                
                for stock in stocks[:20]:
                    report_lines.append(
                        f"| {stock['code']} | {stock['name']} | "
                        f"{stock['change_pct']:+.2f}% | {stock['amount']:.2f} | "
                        f"{stock['turnover_rate']:.2f}% |"
                    )
            
            report_lines.append(f"\n### 3. 涨停逻辑分析")
            report_lines.append(f"\n涨停股主要集中在热点板块的龙头个股，"
                               f"反映出短线资金的攻击方向。需关注明日连板情况和板块持续性。")
            
            if stocks:
                top_stock = stocks[0]
                report_lines.append(f"\n**市场龙头**: {top_stock['name']}({top_stock['code']}) "
                                   f"成交额{top_stock['amount']:.2f}亿，换手率{top_stock['turnover_rate']:.2f}%，"
                                   f"关注明日能否继续强势。")
        
        # 第四部分：自选股分析
        report_lines.append(f"\n## 四、自选股持仓分析")
        
        if watchlist_data:
            report_lines.append(f"\n| 代码 | 名称 | 最新价 | 涨跌幅 | 成交额(亿) | 量比 | 换手率 | 技术判断 | 明日建议 |")
            report_lines.append(f"|------|------|--------|--------|-----------|------|--------|---------|---------|")
            
            for stock in watchlist_data:
                arrow = "🔴" if stock['change_pct'] < 0 else "🟢" if stock['change_pct'] > 0 else "⚪"
                report_lines.append(
                    f"| {stock['code']} | {stock['name']} | {stock['price']:.2f} | "
                    f"{arrow} {stock['change_pct']:+.2f}% | {stock['amount']:.2f} | "
                    f"{stock['volume_ratio']:.2f} | {stock['turnover_rate']:.2f}% | "
                    f"{stock['judgment']} | {stock['suggestion']} |"
                )
            
            up_count = sum(1 for s in watchlist_data if s['change_pct'] > 0)
            down_count = sum(1 for s in watchlist_data if s['change_pct'] < 0)
            avg_change = sum(s['change_pct'] for s in watchlist_data) / len(watchlist_data) if watchlist_data else 0
            
            report_lines.append(f"\n**自选股总结**: 上涨{up_count}只，下跌{down_count}只，"
                               f"平均涨跌幅{avg_change:+.2f}%。整体表现{'偏强' if avg_change > 0 else '偏弱' if avg_change < 0 else '平稳'}。")
        
        # 第五部分：次日关注方向
        report_lines.append(f"\n## 五、次日关注方向")
        
        if indices and stats:
            main_idx = indices[0] if indices else {}
            main_change = main_idx.get('change_pct', 0)
            up_ratio = stats.get('up_count', 0) / (stats.get('up_count', 1) + stats.get('down_count', 1)) if stats else 0.5
            
            if main_change > 1 and up_ratio > 0.6:
                trend = "强势上行"
                support = main_idx.get('current', 0) * 0.98
                resistance = main_idx.get('current', 0) * 1.02
            elif main_change > 0:
                trend = "震荡偏强"
                support = main_idx.get('current', 0) * 0.99
                resistance = main_idx.get('current', 0) * 1.01
            elif main_change > -1:
                trend = "震荡偏弱"
                support = main_idx.get('current', 0) * 0.99
                resistance = main_idx.get('current', 0) * 1.01
            else:
                trend = "弱势下行"
                support = main_idx.get('current', 0) * 0.98
                resistance = main_idx.get('current', 0) * 1.00
            
            report_lines.append(f"\n### 1. 大盘预判")
            report_lines.append(f"\n**趋势判断**: {trend}")
            report_lines.append(f"\n**支撑位**: {support:.2f}  **压力位**: {resistance:.2f}")
        
        if top_sectors:
            hot_sectors = [s['name'] for s in top_sectors[:3]]
            report_lines.append(f"\n### 2. 热点预测")
            report_lines.append(f"\n**可能热点**: {', '.join(hot_sectors)} 等板块有望延续强势，"
                               f"关注龙头股的持续性。")
        
        report_lines.append(f"\n### 3. 操作策略")
        report_lines.append(f"\n**仓位建议**: 根据大盘趋势和个股表现调整仓位，"
                           f"强势可加仓，弱势需减仓。")
        report_lines.append(f"\n**买卖建议**: 关注涨停股的连板机会，"
                           f"同时注意领跌板块的风险释放。")
        
        report_lines.append(f"\n### 4. 风险提示")
        report_lines.append(f"\n- 市场有风险，投资需谨慎")
        report_lines.append(f"- 以上分析仅供参考，不构成投资建议")
        report_lines.append(f"- 请根据自身风险承受能力做出决策")
        
        report_lines.append(f"\n---")
        report_lines.append(f"\n*报告生成时间: {now}*")
        
        report = "\n".join(report_lines)
        logger.info(f"[复盘] 报告生成完成，共 {len(report)} 字符")
        return report
    
    def run_review(self, watchlist: List[str]) -> str:
        """执行完整复盘流程"""
        logger.info("========== 开始A股晚间复盘 ==========")
        
        indices = self.get_indices_data()
        stats = self.get_market_stats()
        top_sectors, bottom_sectors = self.get_sector_rankings(5)
        limit_up_data = self.get_limit_up_stocks()
        watchlist_data = self.analyze_watchlist(watchlist)
        
        report = self.generate_report(
            indices=indices,
            stats=stats,
            top_sectors=top_sectors,
            bottom_sectors=bottom_sectors,
            limit_up_data=limit_up_data,
            watchlist_data=watchlist_data
        )
        
        logger.info("========== A股晚间复盘完成 ==========")
        return report


def main():
    """主函数"""
    if not AKSHARE_AVAILABLE:
        print("❌ akshare 未安装，无法执行复盘")
        return
    
    # 自选股列表
    watchlist = [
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
    
    reviewer = SimpleEveningReview()
    report = reviewer.run_review(watchlist)
    
    # 保存报告
    logs_dir = Path('/workspace/logs')
    logs_dir.mkdir(exist_ok=True)
    
    today = datetime.now().strftime('%Y%m%d')
    report_file = logs_dir / f"晚间复盘_{today}.md"
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    logger.info(f"[复盘] 报告已保存至: {report_file}")
    
    print("\n" + "="*50)
    print("A股晚间复盘报告摘要")
    print("="*50)
    print(report[:500] + "...")
    print("\n完整报告请查看:", report_file)


if __name__ == "__main__":
    main()