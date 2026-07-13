#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股晚间复盘数据获取脚本 - 独立版
"""
import sys
import json
import time
import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import numpy as np


def random_sleep(min_sec=1.5, max_sec=3.0):
    time.sleep(random.uniform(min_sec, max_sec))


def get_main_indices():
    """获取主要指数"""
    import efinance as ef
    random_sleep()
    indices_map = {
        '000001': ('上证指数', 'sh000001'),
        '399001': ('深证成指', 'sz399001'),
        '399006': ('创业板指', 'sz399006'),
        '000688': ('科创50', 'sh000688'),
    }
    try:
        df = ef.stock.get_realtime_quotes(['沪深系列指数'])
        if df is None or df.empty:
            return {}
        code_col = '股票代码' if '股票代码' in df.columns else 'code'
        results = {}
        for code, (name, full_code) in indices_map.items():
            row = df[df[code_col].astype(str).str.zfill(6) == code]
            if not row.empty:
                item = row.iloc[0]
                price_col = '最新价' if '最新价' in df.columns else 'price'
                pct_col = '涨跌幅' if '涨跌幅' in df.columns else 'pct_chg'
                chg_col = '涨跌额' if '涨跌额' in df.columns else 'change'
                results[name] = {
                    'code': full_code,
                    'name': name,
                    'current': float(item.get(price_col, 0)),
                    'change': float(item.get(chg_col, 0)),
                    'change_pct': float(item.get(pct_col, 0)),
                }
        return results
    except Exception as e:
        print(f"获取指数失败: {e}")
        return {}


def get_market_stats():
    """获取市场统计"""
    import efinance as ef
    random_sleep()
    try:
        df = ef.stock.get_realtime_quotes()
        if df is None or df.empty:
            return {}
        change_col = '涨跌幅' if '涨跌幅' in df.columns else 'pct_chg'
        amount_col = '成交额' if '成交额' in df.columns else 'amount'
        df[change_col] = pd.to_numeric(df[change_col], errors='coerce')
        stats = {
            'up_count': int(len(df[df[change_col] > 0])),
            'down_count': int(len(df[df[change_col] < 0])),
            'flat_count': int(len(df[df[change_col] == 0])),
            'limit_up_count': int(len(df[df[change_col] >= 9.9])),
            'limit_down_count': int(len(df[df[change_col] <= -9.9])),
        }
        if amount_col in df.columns:
            df[amount_col] = pd.to_numeric(df[amount_col], errors='coerce')
            stats['total_amount'] = float(df[amount_col].sum() / 1e8)
        return stats
    except Exception as e:
        print(f"获取市场统计失败: {e}")
        return {}


def get_sector_rankings(n=5):
    """获取板块排行"""
    import efinance as ef
    random_sleep()
    try:
        df = ef.stock.get_realtime_quotes(['行业板块'])
        if df is None or df.empty:
            return {"top": [], "bottom": []}
        change_col = '涨跌幅' if '涨跌幅' in df.columns else 'pct_chg'
        name_col = '股票名称' if '股票名称' in df.columns else 'name'
        df[change_col] = pd.to_numeric(df[change_col], errors='coerce')
        df = df.dropna(subset=[change_col])
        top = df.nlargest(n, change_col)
        bottom = df.nsmallest(n, change_col)
        top_sectors = [{'name': str(row[name_col]), 'change_pct': float(row[change_col])} for _, row in top.iterrows()]
        bottom_sectors = [{'name': str(row[name_col]), 'change_pct': float(row[change_col])} for _, row in bottom.iterrows()]
        return {"top": top_sectors, "bottom": bottom_sectors}
    except Exception as e:
        print(f"获取板块排行失败: {e}")
        return {"top": [], "bottom": []}


def get_north_flow():
    """获取北向资金数据"""
    try:
        import akshare as ak
        random_sleep()
        df = ak.stock_hsgt_north_net_flow_in_em(symbol="北上")
        if df is not None and not df.empty:
            latest = df.iloc[-1]
            net_flow = float(latest.get('当日净流入', latest.get('净流入', 0))) / 1e8
            return {"net_flow": round(net_flow, 2)}
    except Exception as e:
        print(f"获取北向资金失败: {e}")
    return {"net_flow": 0}


def get_limit_up_stocks():
    """获取涨停个股"""
    try:
        import akshare as ak
        random_sleep()
        df = ak.stock_zt_pool_em()
        if df is None or df.empty:
            return []
        stocks = []
        for _, row in df.iterrows():
            stocks.append({
                "code": str(row.get('代码', '')),
                "name": str(row.get('名称', '')),
                "change_pct": float(row.get('涨跌幅', 0)),
                "reason": str(row.get('涨停原因类别', '')),
                "lianban": int(row.get('连板数', 0)),
                "open_times": int(row.get('开板次数', 0)),
            })
        return stocks
    except Exception as e:
        print(f"获取涨停股票失败: {e}")
    return []


def get_realtime_quote(code):
    """获取实时行情"""
    import efinance as ef
    try:
        df = ef.stock.get_realtime_quotes()
        if df is None or df.empty:
            return None
        code_col = '股票代码' if '股票代码' in df.columns else 'code'
        row = df[df[code_col] == code]
        if row.empty:
            return None
        row = row.iloc[0]
        name_col = '股票名称' if '股票名称' in df.columns else 'name'
        price_col = '最新价' if '最新价' in df.columns else 'price'
        pct_col = '涨跌幅' if '涨跌幅' in df.columns else 'pct_chg'
        chg_col = '涨跌额' if '涨跌额' in df.columns else 'change'
        vol_col = '成交量' if '成交量' in df.columns else 'volume'
        amt_col = '成交额' if '成交额' in df.columns else 'amount'
        return {
            "name": str(row.get(name_col, '')),
            "price": float(row.get(price_col, 0)),
            "change_pct": float(row.get(pct_col, 0)),
            "change_amount": float(row.get(chg_col, 0)),
            "volume": float(row.get(vol_col, 0)),
            "amount": float(row.get(amt_col, 0)),
        }
    except Exception as e:
        print(f"获取 {code} 实时行情失败: {e}")
        return None


def get_daily_data(code, days=60):
    """获取日线数据"""
    import efinance as ef
    random_sleep()
    try:
        end_date = datetime.now().strftime('%Y%m%d')
        start_dt = datetime.now() - timedelta(days=days * 2)
        start_date = start_dt.strftime('%Y%m%d')
        df = ef.stock.get_quote_history(stock_codes=code, beg=start_date, end=end_date, klt=101, fqt=1)
        if df is None or df.empty:
            return None
        df = df.rename(columns={
            '日期': 'date', '开盘': 'open', '收盘': 'close',
            '最高': 'high', '最低': 'low', '成交量': 'volume',
            '成交额': 'amount', '涨跌幅': 'pct_chg'
        })
        df['date'] = pd.to_datetime(df['date'])
        for col in ['open', 'high', 'low', 'close', 'volume', 'amount', 'pct_chg']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        df = df.dropna(subset=['close', 'volume'])
        df = df.sort_values('date', ascending=True).reset_index(drop=True)
        return df
    except Exception as e:
        print(f"获取 {code} 日线数据失败: {e}")
        return None


def calculate_indicators(df):
    """计算技术指标"""
    df = df.copy()
    df['ma5'] = df['close'].rolling(window=5, min_periods=1).mean()
    df['ma10'] = df['close'].rolling(window=10, min_periods=1).mean()
    df['ma20'] = df['close'].rolling(window=20, min_periods=1).mean()
    
    ema_fast = df['close'].ewm(span=12, adjust=False).mean()
    ema_slow = df['close'].ewm(span=26, adjust=False).mean()
    df['macd_dif'] = ema_fast - ema_slow
    df['macd_dea'] = df['macd_dif'].ewm(span=9, adjust=False).mean()
    df['macd_bar'] = (df['macd_dif'] - df['macd_dea']) * 2
    
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.rolling(window=12).mean()
    avg_loss = loss.rolling(window=12).mean()
    rs = avg_gain / avg_loss
    df['rsi'] = 100 - (100 / (1 + rs))
    df['rsi'] = df['rsi'].fillna(50)
    
    return df


def analyze_stock(df, code):
    """分析股票"""
    if df is None or df.empty or len(df) < 20:
        return None
    
    df = calculate_indicators(df)
    latest = df.iloc[-1]
    
    ma5, ma10, ma20 = float(latest['ma5']), float(latest['ma10']), float(latest['ma20'])
    price = float(latest['close'])
    
    if ma5 > ma10 > ma20:
        trend_status = "多头排列"
        trend_strength = 75
    elif ma5 > ma10 and ma10 <= ma20:
        trend_status = "弱势多头"
        trend_strength = 55
    elif ma5 < ma10 < ma20:
        trend_status = "空头排列"
        trend_strength = 25
    elif ma5 < ma10 and ma10 >= ma20:
        trend_status = "弱势空头"
        trend_strength = 40
    else:
        trend_status = "盘整"
        trend_strength = 50
    
    bias_ma5 = (price - ma5) / ma5 * 100 if ma5 > 0 else 0
    
    if len(df) >= 5:
        vol_5d_avg = df['volume'].iloc[-6:-1].mean()
        volume_ratio = float(latest['volume']) / vol_5d_avg if vol_5d_avg > 0 else 1
    else:
        volume_ratio = 1
    
    macd_dif = float(latest['macd_dif'])
    macd_dea = float(latest['macd_dea'])
    macd_bar = float(latest['macd_bar'])
    
    if macd_dif > macd_dea > 0:
        macd_status = "多头"
    elif macd_dif > macd_dea:
        macd_status = "金叉"
    elif macd_dif < macd_dea:
        macd_status = "死叉"
    else:
        macd_status = "空头"
    
    rsi = float(latest['rsi'])
    if rsi > 70:
        rsi_status = "超买"
    elif rsi < 30:
        rsi_status = "超卖"
    else:
        rsi_status = "中性"
    
    score = 0
    if trend_status in ["多头排列", "强势多头"]:
        score += 30
    elif trend_status == "弱势多头":
        score += 15
    elif trend_status == "盘整":
        score += 10
    
    if -2 <= bias_ma5 <= 2:
        score += 20
    elif bias_ma5 < 0:
        score += 15
    elif bias_ma5 < 5:
        score += 10
    else:
        score += 5
    
    if volume_ratio < 0.8:
        score += 10
    elif volume_ratio > 1.5:
        score += 8
    else:
        score += 5
    
    if macd_status in ["金叉", "多头"]:
        score += 15
    elif macd_status == "死叉":
        score += 5
    else:
        score += 10
    
    if rsi_status == "超卖":
        score += 10
    elif rsi_status == "中性":
        score += 5
    else:
        score += 3
    
    if score >= 75:
        signal = "强烈买入"
    elif score >= 60:
        signal = "买入"
    elif score >= 45:
        signal = "持有"
    elif score >= 30:
        signal = "观望"
    else:
        signal = "卖出"
    
    return {
        'code': code,
        'trend_status': trend_status,
        'trend_strength': trend_strength,
        'ma5': ma5,
        'ma10': ma10,
        'ma20': ma20,
        'current_price': price,
        'bias_ma5': bias_ma5,
        'volume_ratio_5d': volume_ratio,
        'macd_status': macd_status,
        'macd_dif': macd_dif,
        'macd_dea': macd_dea,
        'macd_bar': macd_bar,
        'rsi': rsi,
        'rsi_status': rsi_status,
        'signal_score': score,
        'buy_signal': signal,
    }


def main():
    print("=" * 60)
    print("A股晚间复盘数据获取")
    print("=" * 60)
    
    # 1. 获取主要指数
    print("\n1. 获取主要指数...")
    indices = get_main_indices()
    print(f"   成功获取 {len(indices)} 个指数")
    for name, data in indices.items():
        print(f"   {name}: {data['current']:.2f} ({data['change_pct']:+.2f}%)")
    
    # 2. 获取市场统计
    print("\n2. 获取市场统计...")
    stats = get_market_stats()
    print(f"   上涨: {stats.get('up_count', 0)} | 下跌: {stats.get('down_count', 0)}")
    print(f"   涨停: {stats.get('limit_up_count', 0)} | 跌停: {stats.get('limit_down_count', 0)}")
    print(f"   成交额: {stats.get('total_amount', 0):.0f}亿")
    
    # 3. 获取板块排行
    print("\n3. 获取板块排行...")
    sectors = get_sector_rankings(5)
    print(f"   领涨板块: {[s['name'] for s in sectors['top']]}")
    print(f"   领跌板块: {[s['name'] for s in sectors['bottom']]}")
    
    # 4. 获取北向资金
    print("\n4. 获取北向资金...")
    north_flow = get_north_flow()
    print(f"   北向资金净流入: {north_flow['net_flow']}亿")
    
    # 5. 获取涨停个股
    print("\n5. 获取涨停个股...")
    limit_up_stocks = get_limit_up_stocks()
    print(f"   涨停家数: {len(limit_up_stocks)}")
    
    # 6. 获取自选股数据
    watchlist = [
        "600519", "300750", "002594", "000601", "600666",
        "601857", "601015", "600815", "002490", "600095",
        "002840", "000735", "300059", "600313",
        "600900", "601868", "002015"
    ]
    
    print("\n6. 获取自选股数据...")
    watchlist_analysis = {}
    latest_quotes = {}
    
    for code in watchlist:
        print(f"   {code}...", end=" ")
        df = get_daily_data(code, days=60)
        if df is not None and not df.empty:
            analysis = analyze_stock(df, code)
            watchlist_analysis[code] = analysis
            print("分析完成")
        else:
            watchlist_analysis[code] = None
            print("数据获取失败")
        
        quote = get_realtime_quote(code)
        if quote:
            latest_quotes[code] = quote
    
    output = {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "indices": indices,
        "stats": stats,
        "sectors": sectors,
        "north_flow": north_flow,
        "limit_up_stocks": limit_up_stocks,
        "watchlist": watchlist_analysis,
        "latest_quotes": latest_quotes,
    }
    
    output_path = Path("/workspace/logs") / f"market_data_{datetime.now().strftime('%Y%m%d')}.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"\n数据已保存到: {output_path}")
    print("=" * 60)
    
    return output


if __name__ == "__main__":
    main()