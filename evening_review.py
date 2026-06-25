#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘脚本
执行完整的复盘流程：指数、板块、涨停股、自选股分析
"""

import logging
import sys
import time
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s',
)
logger = logging.getLogger(__name__)

# Import akshare directly for data fetching
import akshare as ak
import pandas as pd
import requests

# 自选股列表
WATCHLIST = [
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
    '601868',  # 能建股份（中国能建）
    '002015',  # 霞客环保
]

# 股票名称映射（补充）
STOCK_NAMES = {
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
    '601868': '中国能建',
    '002015': '霞客环保',
}


class EveningReview:
    """晚间复盘分析器"""

    def __init__(self):
        self.report_date = datetime.now().strftime('%Y-%m-%d')
        self.date_str = datetime.now().strftime('%Y%m%d')

    def _random_sleep(self, min_seconds: float = 1.0, max_seconds: float = 3.0) -> None:
        """随机休眠防止封禁"""
        sleep_time = random.uniform(min_seconds, max_seconds)
        time.sleep(sleep_time)

    def get_market_indices(self) -> Dict[str, Any]:
        """第一步：获取主要指数数据"""
        logger.info("========== 第一步：复盘主要指数 ==========")

        indices = []
        stats = {}

        try:
            # 获取指数行情
            self._random_sleep()
            df_indices = ak.stock_zh_index_spot_sina()

            # 主要指数代码映射
            indices_map = {
                'sh000001': '上证指数',
                'sz399001': '深证成指',
                'sz399006': '创业板指',
                'sh000688': '科创50',
            }

            if df_indices is not None and not df_indices.empty:
                for code, name in indices_map.items():
                    row = df_indices[df_indices['代码'] == code]
                    if not row.empty:
                        row = row.iloc[0]
                        current = float(row.get('最新价', 0))
                        prev_close = float(row.get('昨收', 0))
                        change = float(row.get('涨跌额', 0))
                        change_pct = float(row.get('涨跌幅', 0))
                        high = float(row.get('最高', 0))
                        low = float(row.get('最低', 0))
                        volume = float(row.get('成交量', 0))
                        amount = float(row.get('成交额', 0))

                        amplitude = 0.0
                        if prev_close > 0:
                            amplitude = (high - low) / prev_close * 100

                        indices.append({
                            'code': code,
                            'name': name,
                            'current': current,
                            'change': change,
                            'change_pct': change_pct,
                            'open': float(row.get('今开', 0)),
                            'high': high,
                            'low': low,
                            'prev_close': prev_close,
                            'volume': volume,
                            'amount': amount,
                            'amplitude': amplitude,
                        })

            # 获取市场统计
            self._random_sleep()
            df_spot = ak.stock_zh_a_spot_em()
            if df_spot is not None and not df_spot.empty:
                change_col = '涨跌幅'
                amount_col = '成交额'
                df_spot[change_col] = pd.to_numeric(df_spot[change_col], errors='coerce')
                stats = {
                    'up_count': len(df_spot[df_spot[change_col] > 0]),
                    'down_count': len(df_spot[df_spot[change_col] < 0]),
                    'flat_count': len(df_spot[df_spot[change_col] == 0]),
                    'limit_up_count': len(df_spot[df_spot[change_col] >= 9.9]),
                    'limit_down_count': len(df_spot[df_spot[change_col] <= -9.9]),
                    'total_amount': df_spot[amount_col].sum() / 1e8 if amount_col in df_spot.columns else 0,
                }

        except Exception as e:
            logger.error(f"获取指数数据失败: {e}")

        result = {
            'indices': indices,
            'stats': stats,
        }

        # Log results
        if indices:
            logger.info(f"获取到 {len(indices)} 个指数:")
            for idx in indices:
                arrow = "↑" if idx['change_pct'] > 0 else "↓" if idx['change_pct'] < 0 else "-"
                logger.info(f"  {idx['name']}: {idx['current']:.2f} ({arrow}{abs(idx['change_pct']):.2f}%)")
        else:
            logger.warning("未能获取指数数据")

        if stats:
            logger.info(f"涨跌统计: 上涨{stats.get('up_count', 0)} 下跌{stats.get('down_count', 0)} "
                       f"涨停{stats.get('limit_up_count', 0)} 跌停{stats.get('limit_down_count', 0)} "
                       f"成交额{stats.get('total_amount', 0):.0f}亿")

        return result

    def get_sector_rankings(self) -> Dict[str, Any]:
        """第二步：获取板块涨跌榜"""
        logger.info("========== 第二步：复盘板块表现 ==========")

        top_sectors = []
        bottom_sectors = []

        try:
            self._random_sleep()
            df_sectors = ak.stock_board_industry_name_em()

            if df_sectors is not None and not df_sectors.empty:
                change_col = '涨跌幅'
                if change_col in df_sectors.columns:
                    df_sectors[change_col] = pd.to_numeric(df_sectors[change_col], errors='coerce')
                    df_sectors = df_sectors.dropna(subset=[change_col])

                    # 涨幅前5
                    top = df_sectors.nlargest(5, change_col)
                    top_sectors = [
                        {'name': row['板块名称'], 'change_pct': row[change_col]}
                        for _, row in top.iterrows()
                    ]

                    # 跌幅前5
                    bottom = df_sectors.nsmallest(5, change_col)
                    bottom_sectors = [
                        {'name': row['板块名称'], 'change_pct': row[change_col]}
                        for _, row in bottom.iterrows()
                    ]

        except Exception as e:
            logger.error(f"获取板块数据失败: {e}")

        result = {
            'top_sectors': top_sectors,
            'bottom_sectors': bottom_sectors,
        }

        if top_sectors:
            logger.info(f"领涨板块: {[s['name'] for s in top_sectors]}")
        if bottom_sectors:
            logger.info(f"领跌板块: {[s['name'] for s in bottom_sectors]}")

        return result

    def get_limit_up_stocks(self) -> Dict[str, Any]:
        """第三步：获取涨停个股数据"""
        logger.info("========== 第三步：复盘涨停个股 ==========")

        # 获取涨停股数据（通过akshare）
        try:
            import akshare as ak
            # 涨停股列表
            df_limit_up = ak.stock_zt_pool_em(date=self.date_str)
            limit_up_list = []
            if df_limit_up is not None and not df_limit_up.empty:
                for _, row in df_limit_up.iterrows():
                    limit_up_list.append({
                        'code': row.get('代码', ''),
                        'name': row.get('名称', ''),
                        'change_pct': row.get('涨跌幅', 0),
                        'turnover_rate': row.get('换手率', 0),
                        'reason': row.get('涨停原因类别', ''),
                        'continuous': row.get('连板数', 1),
                    })
                logger.info(f"涨停股数量: {len(limit_up_list)}")
            else:
                logger.warning("未获取到涨停股数据")

            # 连板股（2连板以上）
            continuous_stocks = [s for s in limit_up_list if s.get('continuous', 1) >= 2]
            logger.info(f"连板股数量: {len(continuous_stocks)}")

            # 首板股
            first_board = [s for s in limit_up_list if s.get('continuous', 1) == 1]
            logger.info(f"首板股数量: {len(first_board)}")

            return {
                'limit_up_list': limit_up_list[:50],  # 限制数量
                'continuous_stocks': continuous_stocks[:20],
                'first_board': first_board[:20],
                'total_limit_up': len(limit_up_list),
            }
        except Exception as e:
            logger.error(f"获取涨停股数据失败: {e}")
            return {
                'limit_up_list': [],
                'continuous_stocks': [],
                'first_board': [],
                'total_limit_up': 0,
            }

    def analyze_watchlist(self) -> List[Dict[str, Any]]:
        """第四步：分析自选股持仓"""
        logger.info("========== 第四步：个人持仓分析 ==========")

        results = []

        # 先获取全市场实时行情数据（一次请求）
        df_spot = None
        try:
            self._random_sleep()
            df_spot = ak.stock_zh_a_spot_em()
        except Exception as e:
            logger.error(f"获取全市场行情失败: {e}，尝试逐个查询")

        for code in WATCHLIST:
            try:
                name = STOCK_NAMES.get(code, code)
                result = {
                    'code': code,
                    'name': name,
                    'price': None,
                    'change_pct': None,
                }

                # 尝试从全市场数据中查找
                if df_spot is not None and not df_spot.empty:
                    row = df_spot[df_spot['代码'] == code]
                    if not row.empty:
                        row = row.iloc[0]
                        result = {
                            'code': code,
                            'name': name,
                            'price': float(row.get('最新价', 0)),
                            'change_pct': float(row.get('涨跌幅', 0)),
                            'change_amount': float(row.get('涨跌额', 0)),
                            'volume': float(row.get('成交量', 0)),
                            'amount': float(row.get('成交额', 0)),
                            'volume_ratio': float(row.get('量比', 0)),
                            'turnover_rate': float(row.get('换手率', 0)),
                            'amplitude': float(row.get('振幅', 0)),
                            'high': float(row.get('最高', 0)),
                            'low': float(row.get('最低', 0)),
                            'open': float(row.get('今开', 0)),
                            'pre_close': float(row.get('昨收', 0)),
                        }
                        logger.info(f"{name}({code}): 价格={result['price']} 涨跌={result['change_pct']}% "
                                   f"量比={result['volume_ratio']} 换手率={result['turnover_rate']}%")
                else:
                    # 逐个查询作为备选
                    try:
                        self._random_sleep(0.5, 1.5)
                        # 使用腾讯接口获取单股行情
                        symbol = f"sh{code}" if code.startswith('6') else f"sz{code}"
                        url = f"http://qt.gtimg.cn/q={symbol}"
                        headers = {'User-Agent': 'Mozilla/5.0'}
                        resp = requests.get(url, headers=headers, timeout=10)
                        resp.encoding = 'gbk'
                        content = resp.text.strip()
                        if '=""' not in content:
                            data_start = content.find('"')
                            data_end = content.rfind('"')
                            if data_start != -1 and data_end != -1:
                                data_str = content[data_start+1:data_end]
                                fields = data_str.split('~')
                                if len(fields) >= 45:
                                    result = {
                                        'code': code,
                                        'name': fields[1] if len(fields) > 1 else name,
                                        'price': float(fields[3]) if fields[3] else None,
                                        'change_pct': float(fields[32]) if len(fields) > 32 and fields[32] else None,
                                        'change_amount': float(fields[31]) if len(fields) > 31 and fields[31] else None,
                                        'high': float(fields[34]) if len(fields) > 34 and fields[34] else None,
                                        'low': float(fields[35]) if len(fields) > 35 and fields[35] else None,
                                        'open': float(fields[5]) if len(fields) > 5 and fields[5] else None,
                                        'pre_close': float(fields[4]) if len(fields) > 4 and fields[4] else None,
                                        'volume': int(fields[6]) * 100 if len(fields) > 6 and fields[6] else None,
                                        'volume_ratio': float(fields[49]) if len(fields) > 49 and fields[49] else None,
                                        'turnover_rate': float(fields[38]) if len(fields) > 38 and fields[38] else None,
                                    }
                                    logger.info(f"{name}({code}): 价格={result['price']} 涨跌={result['change_pct']}% (腾讯接口)")
                    except Exception as e2:
                        logger.warning(f"逐个查询 {code} 也失败: {e2}")

                results.append(result)

            except Exception as e:
                logger.error(f"分析 {code} 失败: {e}")
                results.append({
                    'code': code,
                    'name': STOCK_NAMES.get(code, code),
                    'error': str(e),
                })

        return results

    def generate_report(
        self,
        indices_data: Dict,
        sector_data: Dict,
        limit_up_data: Dict,
        watchlist_data: List,
    ) -> str:
        """生成完整的复盘报告"""

        lines = []

        # 标题
        lines.append(f"# 📊 {self.report_date} A股晚间复盘报告")
        lines.append("")
        lines.append(f"> 报告生成时间: {datetime.now().strftime('%H:%M:%S')}")
        lines.append("")
        lines.append("---")
        lines.append("")

        # ========== 第一步：复盘主要指数 ==========
        lines.append("## 一、复盘主要指数")
        lines.append("")

        # 1. 指数表现
        lines.append("### 1. 指数表现")
        lines.append("")
        if indices_data.get('indices'):
            lines.append("| 指数 | 最新 | 涨跌幅 | 成交额(亿) |")
            lines.append("|------|------|--------|-----------|")
            for idx in indices_data['indices']:
                arrow = "🔴" if idx['change_pct'] < 0 else "🟢" if idx['change_pct'] > 0 else "⚪"
                amount = idx.get('amount', 0) / 1e8 if idx.get('amount') else 0
                lines.append(f"| {idx['name']} | {idx['current']:.2f} | {arrow} {idx['change_pct']:+.2f}% | {amount:.0f} |")
            lines.append("")
        else:
            lines.append("*暂无指数数据*")
            lines.append("")

        # 2. 量能分析
        stats = indices_data.get('stats', {})
        lines.append("### 2. 量能分析")
        lines.append("")
        if stats:
            total_amount = stats.get('total_amount', 0)
            lines.append(f"- 两市成交额: **{total_amount:.0f}亿**")
            lines.append("")
        else:
            lines.append("*暂无成交额数据*")
            lines.append("")

        # 3. 涨跌停统计
        lines.append("### 3. 涨跌停统计")
        lines.append("")
        if stats:
            lines.append(f"- 🟢 上涨: **{stats.get('up_count', 0)}** 家")
            lines.append(f"- 🔴 下跌: **{stats.get('down_count', 0)}** 家")
            lines.append(f"- ⚪ 平盘: **{stats.get('flat_count', 0)}** 家")
            lines.append(f"- 🔥 涨停: **{stats.get('limit_up_count', 0)}** 家")
            lines.append(f"- 💧 跌停: **{stats.get('limit_down_count', 0)}** 家")
            lines.append("")
        else:
            lines.append("*暂无涨跌停统计数据*")
            lines.append("")

        # 4. 大盘涨跌原因（基于数据推断）
        lines.append("### 4. 大盘涨跌原因")
        lines.append("")
        if indices_data.get('indices'):
            # 计算主要指数平均涨跌幅
            avg_change = sum(idx['change_pct'] for idx in indices_data['indices']) / len(indices_data['indices'])
            if avg_change > 1:
                lines.append("今日市场整体**强势上涨**，主要受以下因素推动：")
                lines.append("- 市场情绪回暖，资金积极入场")
                lines.append("- 板块轮动活跃，热点持续发酵")
            elif avg_change > 0:
                lines.append("今日市场**小幅上涨**，整体表现平稳：")
                lines.append("- 指数震荡上行，量能温和放大")
                lines.append("- 结构性行情明显，热点板块活跃")
            elif avg_change > -1:
                lines.append("今日市场**小幅下跌**，呈现调整态势：")
                lines.append("- 指数震荡整理，观望情绪浓厚")
                lines.append("- 板块分化明显，热点持续性不足")
            else:
                lines.append("今日市场**明显下跌**，调整压力较大：")
                lines.append("- 市场情绪偏弱，资金谨慎观望")
                lines.append("- 板块普跌，缺乏有效热点")
            lines.append("")
        else:
            lines.append("*暂无数据，无法分析涨跌原因*")
            lines.append("")

        # 5. 资金流向（北向资金暂不可用）
        lines.append("### 5. 资金流向")
        lines.append("")
        lines.append("*北向资金数据接口暂不可用，建议关注官方渠道发布数据*")
        lines.append("")

        lines.append("---")
        lines.append("")

        # ========== 第二步：复盘板块表现 ==========
        lines.append("## 二、复盘板块表现")
        lines.append("")

        # 1. 涨幅前5板块
        lines.append("### 1. 涨幅前5板块")
        lines.append("")
        if sector_data.get('top_sectors'):
            lines.append("| 板块 | 涨跌幅 | 龙头股（推测） |")
            lines.append("|------|--------|---------------|")
            for s in sector_data['top_sectors']:
                lines.append(f"| {s['name']} | 🟢 {s['change_pct']:+.2f}% | *待补充* |")
            lines.append("")
        else:
            lines.append("*暂无板块涨幅数据*")
            lines.append("")

        # 2. 跌幅前5板块
        lines.append("### 2. 跌幅前5板块")
        lines.append("")
        if sector_data.get('bottom_sectors'):
            lines.append("| 板块 | 涨跌幅 |")
            lines.append("|------|--------|")
            for s in sector_data['bottom_sectors']:
                lines.append(f"| {s['name']} | 🔴 {s['change_pct']:+.2f}% |")
            lines.append("")
        else:
            lines.append("*暂无板块跌幅数据*")
            lines.append("")

        # 3. 概念板块表现
        lines.append("### 3. 概念板块表现")
        lines.append("")
        lines.append("*概念板块数据需通过专门接口获取，建议关注市场热点新闻*")
        lines.append("")

        # 4. 板块轮动分析
        lines.append("### 4. 板块轮动分析")
        lines.append("")
        if sector_data.get('top_sectors') and sector_data.get('bottom_sectors'):
            top_names = [s['name'] for s in sector_data['top_sectors'][:3]]
            bottom_names = [s['name'] for s in sector_data['bottom_sectors'][:3]]
            lines.append(f"- **领涨板块**: {', '.join(top_names)}")
            lines.append(f"- **领跌板块**: {', '.join(bottom_names)}")
            lines.append("- 板块轮动明显，资金在不同板块间流动")
            lines.append("")
        else:
            lines.append("*暂无板块轮动数据*")
            lines.append("")

        lines.append("---")
        lines.append("")

        # ========== 第三步：复盘涨停个股 ==========
        lines.append("## 三、复盘涨停个股")
        lines.append("")

        # 1. 连板个股
        lines.append("### 1. 连板个股（近10日2连板以上）")
        lines.append("")
        if limit_up_data.get('continuous_stocks'):
            lines.append("| 股票 | 连板数 | 涨停原因 | 换手率 |")
            lines.append("|------|--------|----------|--------|")
            for s in limit_up_data['continuous_stocks'][:15]:
                lines.append(f"| {s['name']}({s['code']}) | {s.get('continuous', 2)}连板 | {s.get('reason', '-')} | {s.get('turnover_rate', 0):.1f}% |")
            lines.append("")
        else:
            lines.append("*暂无连板股数据*")
            lines.append("")

        # 2. 首板涨停
        lines.append("### 2. 首板涨停")
        lines.append("")
        if limit_up_data.get('first_board'):
            lines.append("| 股票 | 涨停原因 | 换手率 |")
            lines.append("|------|----------|--------|")
            for s in limit_up_data['first_board'][:10]:
                lines.append(f"| {s['name']}({s['code']}) | {s.get('reason', '-')} | {s.get('turnover_rate', 0):.1f}% |")
            lines.append("")
        else:
            lines.append("*暂无首板股数据*")
            lines.append("")

        # 3. 市场龙头
        lines.append("### 3. 市场龙头")
        lines.append("")
        if limit_up_data.get('continuous_stocks'):
            # 找出连板数最高的作为龙头
            top_dragon = max(limit_up_data['continuous_stocks'], key=lambda x: x.get('continuous', 1))
            lines.append(f"- **当前龙头**: {top_dragon['name']}({top_dragon['code']}) - {top_dragon.get('continuous', 1)}连板")
            lines.append(f"- **涨停原因**: {top_dragon.get('reason', '市场热点')}")
            lines.append("")
        else:
            lines.append("*暂无龙头数据*")
            lines.append("")

        # 4. 热门概念
        lines.append("### 4. 热门概念（三个最热）")
        lines.append("")
        if limit_up_data.get('limit_up_list'):
            # 统计涨停原因
            reasons = {}
            for s in limit_up_data['limit_up_list']:
                reason = s.get('reason', '其他')
                reasons[reason] = reasons.get(reason, 0) + 1
            # 取前3个热门概念
            top_reasons = sorted(reasons.items(), key=lambda x: x[1], reverse=True)[:3]
            for reason, count in top_reasons:
                lines.append(f"- **{reason}**: {count}只涨停股")
            lines.append("")
        else:
            lines.append("*暂无热门概念数据*")
            lines.append("")

        lines.append("---")
        lines.append("")

        # ========== 第四步：个人持仓分析 ==========
        lines.append("## 四、个人持仓分析")
        lines.append("")
        lines.append("对17只自选股逐一复盘：涨跌幅、资金流向、技术判断、明日建议")
        lines.append("")

        if watchlist_data:
            lines.append("| 股票 | 价格 | 涨跌幅 | 量比 | 换手率 | 振幅 | 技术判断 | 明日建议 |")
            lines.append("|------|------|--------|------|--------|------|----------|----------|")

            for stock in watchlist_data:
                name = stock.get('name', stock['code'])
                code = stock['code']
                price = stock.get('price', '-')
                change_pct = stock.get('change_pct', 0) or 0
                volume_ratio = stock.get('volume_ratio', '-') or '-'
                turnover_rate = stock.get('turnover_rate', '-') or '-'
                amplitude = stock.get('amplitude', '-') or '-'

                # 技术判断
                if change_pct >= 3:
                    tech_judge = "强势"
                    advice = "持有观望"
                elif change_pct >= 1:
                    tech_judge = "偏强"
                    advice = "逢高减仓"
                elif change_pct >= 0:
                    tech_judge = "平稳"
                    advice = "继续持有"
                elif change_pct >= -1:
                    tech_judge = "偏弱"
                    advice = "观望为主"
                elif change_pct >= -3:
                    tech_judge = "弱势"
                    advice = "谨慎持有"
                else:
                    tech_judge = "明显走弱"
                    advice = "注意风险"

                arrow = "🔴" if change_pct < 0 else "🟢" if change_pct > 0 else "⚪"
                lines.append(f"| {name}({code}) | {price} | {arrow} {change_pct:+.2f}% | {volume_ratio} | {turnover_rate} | {amplitude} | {tech_judge} | {advice} |")

            lines.append("")
        else:
            lines.append("*暂无自选股数据*")
            lines.append("")

        lines.append("---")
        lines.append("")

        # ========== 第五步：次日关注方向 ==========
        lines.append("## 五、次日关注方向")
        lines.append("")

        # 1. 大盘预判
        lines.append("### 1. 大盘预判")
        lines.append("")
        if indices_data.get('indices'):
            avg_change = sum(idx['change_pct'] for idx in indices_data['indices']) / len(indices_data['indices'])
            # 简单技术分析
            main_idx = indices_data['indices'][0]  # 上证指数
            current = main_idx['current']
            lines.append(f"- **上证指数**: 当前点位 {current:.2f}")
            lines.append(f"- **支撑位**: {current * 0.98:.2f} (约-2%)")
            lines.append(f"- **压力位**: {current * 1.02:.2f} (约+2%)")
            if avg_change > 0:
                lines.append("- **预判**: 市场偏强，有望继续震荡上行")
            else:
                lines.append("- **预判**: 市场偏弱，需关注支撑位支撑情况")
            lines.append("")
        else:
            lines.append("*暂无大盘预判数据*")
            lines.append("")

        # 2. 热点预测
        lines.append("### 2. 热点预测")
        lines.append("")
        if sector_data.get('top_sectors'):
            top_names = [s['name'] for s in sector_data['top_sectors'][:3]]
            lines.append(f"- **可能热点板块**: {', '.join(top_names)}")
            lines.append("- 板块轮动可能继续，关注资金流向")
            lines.append("")
        else:
            lines.append("*暂无热点预测数据*")
            lines.append("")

        # 3. 股票池更新
        lines.append("### 3. 股票池更新")
        lines.append("")
        if watchlist_data:
            # 找出表现较好的股票
            strong_stocks = [s for s in watchlist_data if s.get('change_pct') is not None and s.get('change_pct', 0) >= 1]
            weak_stocks = [s for s in watchlist_data if s.get('change_pct') is not None and s.get('change_pct', 0) <= -2]

            if strong_stocks:
                strong_names = [s['name'] for s in strong_stocks[:5]]
                lines.append(f"- **表现较好**: {', '.join(strong_names)} - 可继续关注")
            if weak_stocks:
                weak_names = [s['name'] for s in weak_stocks[:5]]
                lines.append(f"- **表现较弱**: {', '.join(weak_names)} - 需注意风险")
            lines.append("")
        else:
            lines.append("*暂无股票池更新建议*")
            lines.append("")

        # 4. 操作策略
        lines.append("### 4. 操作策略")
        lines.append("")
        lines.append("- **仓位管理**: 建议保持适中仓位，不宜过度激进")
        lines.append("- **买卖建议**: 关注强势板块龙头股，逢低布局")
        lines.append("- **风险控制**: 设置止损位，严格执行风控纪律")
        lines.append("")
        lines.append("*以上建议仅供参考，不构成投资建议*")
        lines.append("")

        lines.append("---")
        lines.append("")

        # 底部信息
        lines.append("")
        lines.append(f"*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
        lines.append("*数据来源: 东方财富/新浪财经/腾讯财经（通过Akshare/Efinance）*")
        lines.append("*本报告仅供参考，不构成投资建议，投资有风险，入市需谨慎*")

        return "\n".join(lines)

    def save_report(self, content: str) -> str:
        """保存报告到文件"""
        filename = f"晚间复盘_{self.date_str}.md"
        filepath = Path("/workspace/logs") / filename

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"报告已保存到: {filepath}")
        return str(filepath)

    def run(self) -> str:
        """执行完整复盘流程"""
        logger.info(f"========== 开始 {self.report_date} A股晚间复盘 ==========")

        # 第一步：主要指数
        indices_data = self.get_market_indices()

        # 第二步：板块表现
        sector_data = self.get_sector_rankings()

        # 第三步：涨停个股
        limit_up_data = self.get_limit_up_stocks()

        # 第四步：自选股分析
        watchlist_data = self.analyze_watchlist()

        # 生成报告
        logger.info("========== 生成复盘报告 ==========")
        report = self.generate_report(indices_data, sector_data, limit_up_data, watchlist_data)

        # 保存报告
        filepath = self.save_report(report)

        logger.info(f"========== {self.report_date} A股晚间复盘完成 ==========")
        logger.info(f"报告路径: {filepath}")

        return filepath


def main():
    """主入口"""
    review = EveningReview()
    filepath = review.run()
    print(f"\n复盘报告已生成: {filepath}")


if __name__ == "__main__":
    main()