"""
Albion Online Black Market Price Monitor
Main Streamlit Application - Premium UI with Tabs
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import time
import plotly.express as px
import plotly.graph_objects as go

from api import AlbionAPI
from data_processor import DataProcessor
from history_processor import HistoryProcessor
from price_predictor import PricePredictor
from items import ITEM_NAMES, QUALITY_NAMES, get_items_by_category, get_category_list, init_items, get_items_by_tier
from crafting_calculator import CraftingCalculator
from advanced_crafting_calculator import (
    AdvancedCraftingCalculator, BankInventory, CraftingParameters,
    CraftingLocation, BankInventoryManager, get_material_types, get_raw_types,
    format_crafting_result
)

# Check available modules
try:
    import xgboost
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False

PLOTLY_AVAILABLE = True

st.set_page_config(
    page_title="Albion BM Monitor",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize items
if not ITEM_NAMES:
    init_items()

# Custom CSS
st.markdown("""
<style>
/* Main Container */
.main {
    background-color: #0e1117;
    color: #ffffff;
}

/* Header */
.main-header {
    text-align: center;
    padding: 1.5rem 0;
    margin-bottom: 1rem;
    background: linear-gradient(180deg, rgba(253, 215, 0, 0.1) 0%, transparent 100%);
    border-bottom: 1px solid #2a2a3a;
    border-radius: 12px;
}

.main-header h1 {
    font-size: 2.2rem;
    font-weight: 700;
    background: linear-gradient(135deg, #ffd700 0%, #ffaa00 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 0;
}

.main-header p {
    color: #8b8b9b;
    font-size: 1rem;
    margin-top: 0.5rem;
}

/* Table container */
.table-container {
    overflow-x: auto;
    background: #1e1e2ae6;
    border-radius: 12px;
    border: 1px solid #2a2a3a;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
    margin-bottom: 2rem;
}

.data-table {
    width: 100%;
    border-collapse: collapse;
    font-family: 'Segoe UI', sans-serif;
}

.data-table th {
    background: #252535;
    color: #a0a0b0;
    font-weight: 600;
    padding: 12px 10px;
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    border-bottom: 2px solid #2a2a3a;
    text-align: center;
}

.data-table td {
    padding: 12px 10px;
    text-align: center;
    color: #ffffff;
    font-size: 0.9rem;
    border-bottom: 1px solid #2a2a3a;
}

.data-table tr:hover {
    background-color: #2a2a3a;
}

/* Item cell with icon */
.item-cell {
    display: flex;
    align-items: center;
    gap: 12px;
    text-align: left;
    min-width: 220px;
}

.item-icon {
    width: 44px;
    height: 44px;
    border-radius: 8px;
    background: linear-gradient(135deg, #2a2a3a 0%, #1a1a25 100%);
    border: 1px solid #3a3a4a;
    padding: 2px;
    object-fit: contain;
}

/* Fallback for broken images */
.item-icon[src=""], .item-icon:not([src]) {
    visibility: hidden;
}

.item-info {
    display: flex;
    flex-direction: column;
}

.item-name {
    font-weight: 600;
    color: #e0e0e0;
    font-size: 0.95rem;
}

.item-id {
    font-size: 0.75rem;
    color: #6a6a7a;
    font-family: monospace;
}

/* Quality badges */
.quality-badge {
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.75rem;
    font-weight: 600;
    background: #2a2a3a;
    color: #a0a0b0;
}
.quality-1 { border: 1px solid #3a3a4a; color: #a0a0b0; }
.quality-2 { border: 1px solid #4ade80; color: #4ade80; background: rgba(74, 222, 128, 0.1); }
.quality-3 { border: 1px solid #60a5fa; color: #60a5fa; background: rgba(96, 165, 250, 0.1); }
.quality-4 { border: 1px solid #a78bfa; color: #a78bfa; background: rgba(167, 139, 250, 0.1); }
.quality-5 { border: 1px solid #fbbf24; color: #fbbf24; background: rgba(251, 191, 36, 0.1); }

/* Price and Profit */
.price-cell {
    font-family: 'Roboto Mono', monospace;
    font-weight: 500;
}

.price-bm {
    color: #ffd700;
    font-weight: 700;
}

.update-time {
    font-size: 0.7rem;
    color: #6a6a7a;
}

/* Profit cells */
.profit-cell {
    font-weight: 700;
    font-size: 0.95rem;
    padding: 2px 6px;
    border-radius: 4px;
}

.profit-high {
    color: #00ff88;
    background: rgba(0, 255, 136, 0.15);
    text-shadow: 0 0 10px rgba(0, 255, 136, 0.5);
}

.profit-good {
    color: #4ade80;
    background: rgba(74, 222, 128, 0.1);
}

.profit-ok {
    color: #a3e635;
    background: rgba(163, 230, 53, 0.1);
}

.profit-low {
    color: #facc15;
    background: rgba(250, 204, 21, 0.1);
}

.profit-neg {
    color: #f87171;
    background: rgba(248, 113, 113, 0.1);
}

/* Cities */
.city-header { border-bottom: 2px solid #3a3a4a; }
.city-caerleon { color: #f87171; }
.city-bridgewatch { color: #fbbf24; }
.city-fort-sterling { color: #ffffff; }
.city-lymhurst { color: #4ade80; }
.city-martlock { color: #60a5fa; }
.city-thetford { color: #a78bfa; }

/* Tooltip */
.tooltip-container {
    position: relative;
    display: inline-block;
}

.tooltip-text {
    visibility: hidden;
    width: auto;
    background-color: #1a1a25;
    color: #fff;
    text-align: center;
    border-radius: 6px;
    padding: 5px 10px;
    border: 1px solid #3a3a4a;
    position: absolute;
    z-index: 1;
    bottom: 125%;
    left: 50%;
    margin-left: -60px;
    white-space: nowrap;
    font-size: 0.85rem;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5);
    opacity: 0;
    transition: opacity 0.3s;
}

.tooltip-container:hover .tooltip-text {
    visibility: visible;
    opacity: 1;
}

/* Metrics override */
[data-testid="stMetric"] {
    background: #1e1e2a;
    padding: 1rem;
    border-radius: 10px;
    border: 1px solid #2a2a3a;
}

[data-testid="stMetricLabel"] {
    color: #6a6a7a !important;
}

[data-testid="stMetricValue"] {
    color: #ffffff !important;
}

/* Tabs styling */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
}

.stTabs [data-baseweb="tab"] {
    background: #1e1e2a;
    border-radius: 8px 8px 0 0;
    padding: 10px 20px;
    color: #a0a0b0;
    border: 1px solid transparent;
}

.stTabs [aria-selected="true"] {
    background: linear-gradient(180deg, #252535 0%, #1e1e2a 100%);
    color: #ffd700 !important;
    border-bottom: 2px solid #ffd700;
    border-top: 1px solid #2a2a3a;
    border-left: 1px solid #2a2a3a;
    border-right: 1px solid #2a2a3a;
}

/* Rank badges */
.rank-badge {
    display: inline-flex;
    justify-content: center;
    align-items: center;
    width: 28px;
    height: 28px;
    border-radius: 50%;
    font-weight: 700;
    font-size: 0.9rem;
}
.rank-1 { background: linear-gradient(135deg, #ffd700 0%, #ffaa00 100%); color: #000; box-shadow: 0 0 10px rgba(255, 215, 0, 0.5); }
.rank-2 { background: linear-gradient(135deg, #c0c0c0 0%, #a0a0a0 100%); color: #000; }
.rank-3 { background: linear-gradient(135deg, #cd7f32 0%, #b87333 100%); color: #fff; }
.rank-other { background: #3a3a4a; color: #a0a0b0; }

#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


# Initialize API and processors
@st.cache_resource
def get_api():
    return AlbionAPI()

@st.cache_resource
def get_processor():
    return DataProcessor()

@st.cache_resource
def get_history_processor():
    return HistoryProcessor()

@st.cache_resource
def get_predictor():
    return PricePredictor()

# Fetch data with caching
@st.cache_data(ttl=60)
def fetch_prices(items, cities, qualities):
    api = get_api()
    return api.get_prices(items, cities, qualities)

@st.cache_data(ttl=300)
def fetch_history(items, cities, qualities):
    api = get_api()
    # Assuming the API has this method based on usage below
    return api.get_history_batch(items, cities, qualities=qualities) 

# Get CSS class for profit value
def get_profit_class(profit_pct):
    if profit_pct >= 100: return "profit-high"
    if profit_pct >= 50: return "profit-good"
    if profit_pct >= 20: return "profit-ok"
    if profit_pct > 0: return "profit-low"
    return "profit-neg"

# Format price with thousands separator
def format_price(price):
    if price is None or price == 0:
        return "--"
    return f"{int(price):,}".replace(",", " ")

# Format datetime as time ago
def format_time_ago(dt_str):
    if not dt_str: return "-"
    try:
        if isinstance(dt_str, str):
            dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        else:
            dt = dt_str
            
        now = datetime.now(dt.tzinfo)
        diff = now - dt
        seconds = diff.total_seconds()
        
        if seconds < 60: return "Только что"
        if seconds < 3600: return f"{int(seconds/60)}м назад"
        if seconds < 86400: return f"{int(seconds/3600)}ч назад"
        return f"{int(seconds/86400)}д назад"
    except Exception:
        return str(dt_str)

# Get CSS class for city
def get_city_class(city):
    return f"city-{city.lower().replace(' ', '-')}"

# Build the complete table HTML
def build_table_html(data: list[dict], cities: list[str]) -> str:
    """Build the complete table HTML"""
    
    # Start table
    html = '<div class="table-container"><table class="data-table">'
    
    # Header row
    html += '<thead><tr>'
    html += '<th style="text-align: left; padding-left: 20px;">Предмет</th>'
    html += '<th>Кач.</th>'
    html += '<th class="bm-header">ЧР Цена</th>'
    html += '<th class="bm-header">Обн.</th>'
    
    for city in cities:
        city_class = get_city_class(city)
        city_short = city.replace("Fort Sterling", "Fort St.")
        html += f'<th class="city-header {city_class}">{city_short}<br><small style="font-weight:400;opacity:0.7">Цена / Профит</small></th>'
    
    html += '</tr></thead>'
    
    # Body
    html += '<tbody>'
    
    for item in data:
        html += '<tr>'
        
        # Item cell with icon and tooltip
        icon_url = item['icon']
        name = item['name']
        item_id = item['item_id']
        
        html += f'''
        <td>
            <div class="item-cell">
                <div class="tooltip-container">
                    <img src="{icon_url}" class="item-icon" alt="{name}" onerror="this.style.display='none';this.nextElementSibling.style.display='flex'">
                    <div class="item-icon" style="display:none;align-items:center;justify-content:center;font-size:1.5rem;">📦</div>
                    <span class="tooltip-text">{item_id}</span>
                </div>
                <div class="item-info">
                    <span class="item-name">{name}</span>
                    <span class="item-id">{item_id}</span>
                </div>
            </div>
        </td>
        '''
        
        # Quality
        quality = item.get('quality_num', 1)
        quality_text = item.get('quality', 'Обычное')
        html += f'<td><span class="quality-badge quality-{quality}">{quality_text}</span></td>'
        
        # BM Price
        html += f'<td class="price-cell price-bm">{item["bm_price"]}</td>'
        html += f'<td class="update-time">{item["bm_update"]}</td>'
        
        # City prices with profit in same cell
        for city in cities:
            price = item.get(f'{city}_price', '--')
            profit = item.get(f'{city}_profit', 0)
            
            # Don't show profit if price is unavailable
            if price == '--' or price == '-':
                profit_class = ''
                profit_text = '--'
            elif profit != 0:
                profit_class = get_profit_class(profit)
                profit_text = f'+{profit:.0f}%' if profit > 0 else f'{profit:.0f}%'
            else:
                profit_class = ''
                profit_text = '--'
            
            html += f'''<td class="price-cell">
                <div style="display:flex;flex-direction:column;align-items:center;gap:2px;">
                    <span>{price}</span>
                    <span class="profit-cell {profit_class}" style="font-size:0.8rem;padding:2px 6px;">{profit_text}</span>
                </div>
            </td>'''
        
        html += '</tr>'
    
    html += '</tbody></table></div>'
    
    return html


def build_sales_table_html(data: list[dict]) -> str:
    """Build sales statistics table HTML"""
    
    html = '<div class="table-container"><table class="data-table">'
    
    html += '<thead><tr>'
    html += '<th style="text-align: left; padding-left: 20px;">Предмет</th>'
    html += '<th>Продано (7д)</th>'
    html += '<th>Ср. цена</th>'
    html += '<th>Тренд</th>'
    html += '</tr></thead>'
    
    html += '<tbody>'
    
    for item in data:
        icon_url = item.get('icon', '')
        name = item.get('name', '')
        total_sold = item.get('total_sold', 0)
        avg_price = item.get('avg_price', 0)
        trend = item.get('trend', 'stable')
        change_pct = item.get('change_pct', 0)
        
        trend_class = 'trend-up' if trend == 'rising' else ('trend-down' if trend == 'falling' else 'trend-stable')
        trend_icon = '📈' if trend == 'rising' else ('📉' if trend == 'falling' else '➡️')
        
        html += f'''<tr>
            <td>
                <div class="item-cell">
                    <img src="{icon_url}" class="item-icon" alt="{name}">
                    <span class="item-name">{name}</span>
                </div>
            </td>
            <td class="price-cell">{int(total_sold):,}</td>
            <td class="price-cell">{format_price(avg_price)}</td>
            <td class="{trend_class}">{trend_icon} {change_pct:+.1f}%</td>
        </tr>'''
    
    html += '</tbody></table></div>'
    
    return html


def build_ranking_table_html(data: list[dict]) -> str:
    """Build best items ranking table HTML with Trade vs Craft comparison"""
    
    html = '<div class="table-container"><table class="data-table">'
    
    html += '<thead><tr>'
    html += '<th>#</th>'
    html += '<th style="text-align: left; padding-left: 20px;">Предмет</th>'
    html += '<th>Метод</th>'
    html += '<th>Цена ЧР</th>'
    html += '<th>Покупка</th>'
    html += '<th>Крафт</th>'
    html += '<th>Профит</th>'
    html += '<th>Продажи/д</th>'
    html += '<th>Скор</th>'
    html += '</tr></thead>'
    
    html += '<tbody>'
    
    for i, item in enumerate(data, 1):
        rank_class = f'rank-{i}' if i <= 3 else 'rank-other'
        icon_url = item.get('icon', '')
        name = item.get('name', '')
        bm_price = item.get('bm_price', 0)
        city_price = item.get('city_price', 0)
        craft_cost = item.get('crafting_cost', 0)
        best_method = item.get('best_method', 'trade')
        best_profit_pct = item.get('best_profit_pct', 0)
        daily_sales = item.get('daily_sales', 0)
        score = item.get('score', 0)
        
        profit_class = get_profit_class(best_profit_pct)
        
        # Method badge
        if best_method == 'trade':
            method_badge = '<span style="background:#2563eb;color:#fff;padding:2px 6px;border-radius:4px;font-size:0.7rem;">КУПИТЬ</span>'
        else:
            method_badge = '<span style="background:#7c3aed;color:#fff;padding:2px 6px;border-radius:4px;font-size:0.7rem;">КРАФТ</span>'
        
        html += f'''<tr>
            <td><span class="rank-badge {rank_class}">{i}</span></td>
            <td>
                <div class="item-cell">
                    <img src="{icon_url}" class="item-icon" alt="{name}">
                    <span class="item-name">{name}</span>
                </div>
            </td>
            <td>{method_badge}</td>
            <td class="price-cell price-bm">{format_price(bm_price)}</td>
            <td class="price-cell">{format_price(city_price)}</td>
            <td class="price-cell">{format_price(craft_cost)}</td>
            <td class="profit-cell {profit_class}">{best_profit_pct:+.1f}%</td>
            <td class="price-cell">{daily_sales:.0f}</td>
            <td class="price-cell">{format_price(score)}</td>
        </tr>'''
    
    html += '</tbody></table></div>'
    
    return html


# ===================== TAB RENDERERS =====================

def render_prices_tab(items, selected_cities, qualities, premium, search_query):
    """Render the prices and profit tab"""
    
    if not items or not selected_cities or not qualities:
        st.warning("⚠️ Выберите предметы, города и качество")
        return
    
    # Use session state to track if data should be loaded
    if 'prices_loaded' not in st.session_state:
        st.session_state.prices_loaded = False
    
    # Show load button if data not loaded
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("🔄 Загрузить цены", type="primary", use_container_width=True):
            st.session_state.prices_loaded = True
            st.rerun()
    with col2:
        st.caption(f"📦 {len(items)} предметов • {len(selected_cities)} городов")
    
    if not st.session_state.prices_loaded:
        st.info("👆 Нажмите 'Загрузить цены' для получения данных с API")
        return
    
    cities_to_fetch = selected_cities + ["Black Market"]
    
    with st.spinner("⏳ Загрузка данных с API..."):
        raw_data = fetch_prices(
            tuple(items),
            tuple(cities_to_fetch),
            tuple(qualities)
        )
    
    if not raw_data:
        st.error("❌ Не удалось загрузить данные. Проверьте подключение к интернету.")
        return
    
    processor = get_processor()
    df = processor.process_prices(raw_data)
    
    if df.empty:
        st.warning("Нет данных для отображения")
        return
    
    pivot_df = processor.create_pivot_table(df, "Black Market")
    
    if pivot_df.empty:
        st.warning("Нет данных для отображения")
        return
    
    pivot_df = processor.add_profit_columns(pivot_df, selected_cities, premium)
    
    if search_query:
        mask = pivot_df['item_name'].str.lower().str.contains(search_query.lower())
        pivot_df = pivot_df[mask]
    
    # Calculate stats
    best_profit = 0
    avg_profits = []
    
    for city in selected_cities:
        col_name = f'{city}_profit_pct'
        if col_name in pivot_df.columns:
            max_val = pivot_df[col_name].max()
            if pd.notna(max_val) and max_val > best_profit:
                best_profit = max_val
            avg = pivot_df[col_name].mean()
            if pd.notna(avg):
                avg_profits.append(avg)
    
    avg_profit = sum(avg_profits) / len(avg_profits) if avg_profits else 0
    
    # Display metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("📦 Предметов", len(pivot_df))
    
    with col2:
        st.metric("🚀 Лучший профит", f"+{best_profit:.0f}%" if best_profit > 0 else "-")
    
    with col3:
        st.metric("📊 Средний профит", f"{avg_profit:+.1f}%" if avg_profit != 0 else "-")
    
    with col4:
        st.metric("🕐 Обновлено", datetime.now().strftime("%H:%M:%S"))
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Create table data
    table_data = []
    for _, row in pivot_df.iterrows():
        item_id = row.get('item_id', '')
        quality = row.get('quality', 1)
        
        item = {
            'icon': AlbionAPI.get_icon_url(item_id, quality, size=48),
            'item_id': item_id,
            'name': ITEM_NAMES.get(item_id, item_id),
            'quality': QUALITY_NAMES.get(quality, str(quality)),
            'quality_num': quality,
            'bm_price': format_price(row.get('bm_price', 0)),
            'bm_update': row.get('bm_update', '-'),
        }
        
        for city in selected_cities:
            item[f'{city}_price'] = format_price(row.get(city, 0))
            item[f'{city}_profit'] = row.get(f'{city}_profit_pct', 0) if pd.notna(row.get(f'{city}_profit_pct')) else 0
        
        table_data.append(item)
    
    if table_data:
        table_data.sort(key=lambda x: (x['name'], x['quality_num']))
    
    if table_data:
        html = build_table_html(table_data, selected_cities)
        st.markdown(html, unsafe_allow_html=True)
    else:
        st.warning("Нет данных для отображения")


def render_sales_tab(items, qualities):
    """Render the sales statistics tab"""
    
    if not items:
        st.warning("⚠️ Выберите категорию предметов")
        return
    
    # Lazy loading
    if 'sales_loaded' not in st.session_state:
        st.session_state.sales_loaded = False
    
    if st.button("📊 Загрузить статистику", type="primary", key="load_sales"):
        st.session_state.sales_loaded = True
        st.rerun()
    
    if not st.session_state.sales_loaded:
        st.info("👆 Нажмите кнопку для загрузки статистики продаж")
        return
    
    with st.spinner("⏳ Загрузка истории продаж..."):
        history_data = fetch_history(
            tuple(items[:50]),  # Limit to first 50 items for performance
            tuple(["Black Market"]),
            tuple(qualities)
        )
    
    if not history_data:
        st.warning("📊 Нет исторических данных")
        return
    
    hp = get_history_processor()
    df = hp.process_history_data(history_data)
    
    if df.empty:
        st.warning("Нет данных для отображения")
        return
    
    summary = hp.get_sales_summary(df, days=7)
    
    if summary.empty:
        st.warning("Нет данных за последние 7 дней")
        return
    
    # Metrics
    total_sold = summary['total_sold'].sum()
    avg_price = summary['avg_price'].mean()
    unique_items = summary['item_id'].nunique()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("🛒 Всего продано (7д)", f"{int(total_sold):,}")
    
    with col2:
        st.metric("💰 Средняя цена", format_price(avg_price))
    
    with col3:
        st.metric("📦 Уникальных предметов", unique_items)
    
    st.markdown("---")
    
    # Build table data with trends
    table_data = []
    for item_id in summary['item_id'].unique():
        item_summary = summary[summary['item_id'] == item_id]
        
        trend_info = hp.calculate_price_trend(df, item_id, location="Black Market")
        
        table_data.append({
            'icon': AlbionAPI.get_icon_url(item_id, 1, size=48),
            'name': ITEM_NAMES.get(item_id, item_id),
            'total_sold': item_summary['total_sold'].sum(),
            'avg_price': item_summary['avg_price'].mean(),
            'trend': trend_info.get('trend', 'stable'),
            'change_pct': trend_info.get('change_pct', 0)
        })
    
    # Sort by total sold
    table_data.sort(key=lambda x: x['total_sold'], reverse=True)
    
    if table_data:
        st.markdown("### 📊 Топ предметов по продажам")
        html = build_sales_table_html(table_data[:30])
        st.markdown(html, unsafe_allow_html=True)
    
    # Daily chart
    if PLOTLY_AVAILABLE:
        daily = hp.get_daily_sales(df)
        if not daily.empty:
            st.markdown("### 📈 Продажи по дням")
            
            daily_total = daily.groupby('date')['sold'].sum().reset_index()
            
            fig = px.bar(
                daily_total, 
                x='date', 
                y='sold',
                labels={'date': 'Дата', 'sold': 'Продано'},
                color_discrete_sequence=['#ffd700']
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='#ffffff',
                xaxis=dict(gridcolor='#2a2a3a'),
                yaxis=dict(gridcolor='#2a2a3a')
            )
            st.plotly_chart(fig, width='stretch')


def render_best_items_tab(items, qualities, premium):
    """Render the best items to craft/trade tab with Trade vs Craft comparison"""
    
    if not items:
        st.warning("⚠️ Выберите категорию предметов")
        return
    
    st.markdown("""
    **Формула расчёта:** `Скор = Профит × Продажи/день`
    
    - 🔵 **КУПИТЬ** = выгоднее купить в городе и продать на ЧР
    - 🟣 **КРАФТ** = выгоднее скрафтить и продать на ЧР
    """)
    
    col1, col2 = st.columns(2)
    with col1:
        use_focus = st.toggle("Использовать Focus (36.9% возврат)", value=True)
    with col2:
        buy_city = st.selectbox("Город покупки", ["Caerleon", "Bridgewatch", "Fort Sterling", "Lymhurst", "Martlock", "Thetford"], index=0)
    
    # Lazy loading
    if 'best_items_loaded' not in st.session_state:
        st.session_state.best_items_loaded = False
    
    if st.button("🏆 Анализировать предметы", type="primary", key="load_best"):
        st.session_state.best_items_loaded = True
        st.rerun()
    
    if not st.session_state.best_items_loaded:
        st.info("👆 Нажмите кнопку для анализа лучших предметов")
        return
    
    # Limit items for performance
    items_to_analyze = items[:25]
    
    # Fetch all data in parallel (cached)
    with st.spinner("⏳ Анализ предметов..."):
        api = get_api()
        
        # Get resource prices (for crafting cost estimation)
        from crafting_calculator import get_tier_resources
        resource_ids = get_tier_resources()
        resource_data = fetch_prices(tuple(resource_ids), tuple([buy_city]), tuple([1]))
        
        # Build resource price lookup
        resource_prices = {}
        for entry in resource_data:
            resource_prices[entry['item_id']] = entry.get('sell_price_min', 0)
        
        # Get item prices (BM + city)
        cities_to_fetch = ["Black Market", buy_city]
        raw_data = fetch_prices(tuple(items_to_analyze), tuple(cities_to_fetch), tuple(qualities))
        
        # Get sales history (BM only)
        history_data = fetch_history(tuple(items_to_analyze), tuple(["Black Market"]), tuple(qualities))
    
    if not raw_data:
        st.warning("Не удалось загрузить цены")
        return
    
    # Process prices
    processor = get_processor()
    prices_df = processor.process_prices(raw_data)
    
    # Process sales history
    hp = get_history_processor()
    history_df = hp.process_history_data(history_data) if history_data else pd.DataFrame()
    sales_summary = hp.get_sales_summary(history_df, days=7) if not history_df.empty else pd.DataFrame()
    
    # Analyze items with new calculator
    calc = CraftingCalculator()
    results = []
    
    for item_id in items_to_analyze:
        # Get BM price
        bm_row = prices_df[(prices_df['item_id'] == item_id) & (prices_df['city'] == 'Black Market')]
        bm_price = bm_row['sell_price_min'].iloc[0] if not bm_row.empty else 0
        
        if bm_price <= 0:
            continue
        
        # Get city price (for buy option)
        city_row = prices_df[(prices_df['item_id'] == item_id) & (prices_df['city'] == buy_city)]
        city_price = city_row['sell_price_min'].iloc[0] if not city_row.empty else 0
        
        # Get resource price for crafting
        resource_id = calc.get_resource_id(item_id)
        resource_price = resource_prices.get(resource_id, 0)
        
        # Get sales volume
        daily_sales = 0
        if not sales_summary.empty:
            sales_row = sales_summary[sales_summary['item_id'] == item_id]
            if not sales_row.empty:
                daily_sales = sales_row['total_sold'].sum() / 7
        
        # Analyze (Trade vs Craft)
        analysis = calc.analyze_item(
            item_id,
            bm_price,
            city_price if city_price > 0 else bm_price * 1.5,  # Fallback
            resource_price if resource_price > 0 else bm_price * 0.5,  # Fallback
            daily_sales,
            use_focus,
            premium
        )
        
        if analysis['best_method'] != 'none' and analysis['best_profit_pct'] > 0:
            results.append({
                'item_id': item_id,
                'icon': AlbionAPI.get_icon_url(item_id, 1, size=48),
                'name': ITEM_NAMES.get(item_id, item_id),
                'bm_price': bm_price,
                'city_price': city_price,
                'crafting_cost': analysis['crafting_cost'],
                'best_method': analysis['best_method'],
                'best_profit': analysis['best_profit'],
                'best_profit_pct': analysis['best_profit_pct'],
                'trade_pct': analysis['trade_pct'],
                'craft_pct': analysis['craft_pct'],
                'daily_sales': round(daily_sales, 1),
                'score': analysis['score']
            })
    
    # Sort by score
    results.sort(key=lambda x: x['score'], reverse=True)
    
    if results:
        # Metrics
        trade_count = sum(1 for r in results if r['best_method'] == 'trade')
        craft_count = sum(1 for r in results if r['best_method'] == 'craft')
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("🏆 Лучший", results[0]['name'][:18])
        
        with col2:
            st.metric("💰 Профит", f"{results[0]['best_profit_pct']:+.1f}%")
        
        with col3:
            st.metric("🔵 Купить", trade_count)
        
        with col4:
            st.metric("🟣 Крафт", craft_count)
        
        st.markdown("---")
        st.markdown("### 🏆 Рейтинг лучших предметов")
        
        html = build_ranking_table_html(results[:20])
        st.markdown(html, unsafe_allow_html=True)
        
        # Tips
        st.markdown("---")
        st.caption("💡 **Совет:** Предметы с высоким скором имеют хорошее сочетание профита и объёма продаж")
    else:
        st.warning("Нет прибыльных предметов с текущими ценами. Попробуйте другую категорию.")




def render_prediction_tab(items, qualities):
    """Render the AI price prediction tab"""
    
    st.info("🤖 AI модель анализирует исторические данные и предсказывает цены на 24 часа вперёд")
    
    if not XGBOOST_AVAILABLE:
        st.warning("⚠️ Для полного функционала установите: `pip install xgboost scikit-learn`")
        st.info("Используется упрощённая модель на основе скользящих средних")
    
    # Item selector
    item_options = [(item_id, ITEM_NAMES.get(item_id, item_id)) for item_id in items[:50]]
    
    selected_item = st.selectbox(
        "Выберите предмет для прогноза",
        options=[i[0] for i in item_options],
        format_func=lambda x: ITEM_NAMES.get(x, x)
    )
    
    if not selected_item:
        return
    
    # Fetch history
    with st.spinner("⏳ Загрузка исторических данных..."):
        history_data = fetch_history(
            tuple([selected_item]),
            tuple(["Black Market"]),
            tuple(qualities)
        )
    
    if not history_data:
        st.warning("Нет исторических данных для этого предмета")
        return
    
    hp = get_history_processor()
    df = hp.process_history_data(history_data)
    
    if df.empty or len(df) < 24:
        st.warning("Недостаточно данных для прогноза (минимум 24 точки)")
        return
    
    # Filter to selected item
    item_df = df[(df['item_id'] == selected_item) & (df['location'] == 'Black Market')]
    
    if item_df.empty:
        st.warning("Нет данных для выбранного предмета")
        return
    
    # Get prediction
    predictor = get_predictor()
    
    with st.spinner("🧠 Генерация прогноза..."):
        if XGBOOST_AVAILABLE:
            result = predictor.get_prediction_with_confidence(item_df, hours_ahead=24)
        else:
            result = predictor.predict_simple(item_df, hours_ahead=24)
    
    if 'error' in result:
        st.error(f"Ошибка прогноза: {result['error']}")
        return
    
    # Display results
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("💰 Текущая цена", format_price(result['current_price']))
    
    with col2:
        st.metric("🔮 Прогноз (24ч)", format_price(result['predicted_price']))
    
    with col3:
        trend_emoji = "📈" if result['trend'] == 'rising' else ("📉" if result['trend'] == 'falling' else "➡️")
        st.metric("📊 Изменение", f"{result['price_change_pct']:+.1f}%")
    
    with col4:
        rec_color = "green" if "ПРОДАТЬ" in result['recommendation'] else ("red" if "ПОДОЖДАТЬ" in result['recommendation'] else "gray")
        st.markdown(f"**Рекомендация:**<br><span style='color:{rec_color};font-size:1.2rem'>{result['recommendation']}</span>", unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Confidence interval
    st.markdown(f"""
    **Доверительный интервал:** {format_price(result['confidence_low'])} - {format_price(result['confidence_high'])}
    """)
    
    # Chart
    if PLOTLY_AVAILABLE:
        st.markdown("### 📈 История цен и прогноз")
        
        fig = go.Figure()
        
        # Sort historical data by time
        item_df_sorted = item_df.sort_values('timestamp')
        
        # Historical prices
        fig.add_trace(go.Scatter(
            x=item_df_sorted['timestamp'],
            y=item_df_sorted['avg_price'],
            mode='lines',
            name='Исторические цены',
            line=dict(color='#ffd700', width=2)
        ))
        
        # Prediction line
        last_time = item_df_sorted['timestamp'].max()
        pred_time = last_time + timedelta(hours=24)
        
        fig.add_trace(go.Scatter(
            x=[last_time, pred_time],
            y=[result['current_price'], result['predicted_price']],
            mode='lines+markers',
            name='Прогноз',
            line=dict(color='#4ade80', width=3, dash='dash'),
            marker=dict(size=12, symbol='circle')
        ))
        
        # Confidence band (filled area)
        fig.add_trace(go.Scatter(
            x=[pred_time],
            y=[result['confidence_high']],
            mode='markers',
            name='Макс прогноз',
            marker=dict(size=8, color='#4ade80', symbol='triangle-up'),
            showlegend=False
        ))
        
        fig.add_trace(go.Scatter(
            x=[pred_time],
            y=[result['confidence_low']],
            mode='markers',
            name='Мин прогноз',
            marker=dict(size=8, color='#4ade80', symbol='triangle-down'),
            showlegend=False
        ))
        
        # Add vertical line for confidence interval
        fig.add_shape(
            type="line",
            x0=pred_time, x1=pred_time,
            y0=result['confidence_low'], y1=result['confidence_high'],
            line=dict(color="#4ade80", width=2, dash="dot"),
        )
        
        # Add annotation for confidence
        fig.add_annotation(
            x=pred_time,
            y=result['predicted_price'],
            text=f"±{int((result['confidence_high'] - result['confidence_low'])/2)}",
            showarrow=False,
            xanchor="left",
            xshift=10,
            font=dict(color="#4ade80", size=12)
        )
        
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(30,30,42,1)',
            font_color='#ffffff',
            xaxis=dict(
                gridcolor='#2a2a3a', 
                title='Время',
                showgrid=True
            ),
            yaxis=dict(
                gridcolor='#2a2a3a', 
                title='Цена',
                showgrid=True
            ),
            legend=dict(
                orientation='h', 
                yanchor='bottom', 
                y=1.02,
                bgcolor='rgba(0,0,0,0)'
            ),
            hovermode='x unified',
            margin=dict(l=50, r=50, t=30, b=50)
        )
        
        st.plotly_chart(fig, width='stretch')
    
    # Method info
    method = result.get('method', 'xgboost')
    st.caption(f"Метод: {'XGBoost ML' if method != 'simple_moving_average' else 'Скользящие средние'}")


# ===================== MAIN =====================

def main():
    # Initialize session state
    if 'app_mode' not in st.session_state:
        st.session_state.app_mode = None
    
    # Route to appropriate mode
    if st.session_state.app_mode == "bm":
        render_bm_mode()
    elif st.session_state.app_mode == "craft":
        render_craft_mode()
    else:
        render_main_menu()


def render_main_menu():
    """Render the main menu with mode selection"""
    st.markdown('''
        <div class="main-header">
            <h1>⚔️ Albion Tools</h1>
            <p>Инструменты для Albion Online</p>
        </div>
    ''', unsafe_allow_html=True)
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        <div style="text-align: center; padding: 2rem; background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); border-radius: 16px; border: 1px solid #ffd700;">
            <h2 style="color: #ffd700; margin-bottom: 1rem;">⚔️ Чёрный Рынок</h2>
            <p style="color: #a0a0b0;">Мониторинг цен, статистика продаж, AI прогнозы</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Открыть ЧР Монитор", key="bm_btn", use_container_width=True, type="primary"):
            st.session_state.app_mode = "bm"
            st.rerun()
    
    with col2:
        st.markdown("""
        <div style="text-align: center; padding: 2rem; background: linear-gradient(135deg, #1a1a2e 0%, #0f3460 100%); border-radius: 16px; border: 1px solid #00f3ff;">
            <h2 style="color: #00f3ff; margin-bottom: 1rem;">🔨 Крафт & Переработка</h2>
            <p style="color: #a0a0b0;">Калькуляторы крафта и переработки материалов</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Открыть Крафт", key="craft_btn", use_container_width=True, type="primary"):
            st.session_state.app_mode = "craft"
            st.rerun()


def render_bm_mode():
    """Render Black Market Monitor mode"""
    st.markdown('''
        <div class="main-header">
            <h1>⚔️ Чёрный Рынок</h1>
            <p>Мониторинг цен в реальном времени</p>
        </div>
    ''', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown("### ⚙️ Настройки")
        
        # Category selection
        categories = get_category_list()
        selected_category = st.selectbox(
            "Категория",
            ["Все"] + categories,
            index=0
        )
        
        # Tier filter
        tiers = ["Все", "T4", "T5", "T6", "T7", "T8"]
        selected_tier = st.selectbox("Уровень", tiers, index=0)
        
        # Quality filter
        qualities = st.multiselect(
            "Качество",
            options=[1, 2, 3],
            default=[1, 2, 3],
            format_func=lambda x: QUALITY_NAMES.get(x, str(x))
        )
        
        # Search
        search_query = st.text_input("🔍 Поиск", placeholder="Алебарда, T6 Меч...")
        
        # Premium toggle
        premium = st.toggle("Premium статус", value=True)
        
        st.markdown("---")
        
        # Tax info
        st.markdown("### 💰 Налоги")
        if premium:
            st.success("✨ Premium активен")
            st.markdown("""
                - Setup fee: **2.5%**
                - Налог продажи: **4%**
            """)
        else:
            st.warning("Без премиума")
            st.markdown("""
                - Setup fee: **2.5%**
                - Налог продажи: **8%**
            """)
        
        st.markdown("---")
        
        # Cities selection
        st.markdown("### 🏙️ Города для сравнения")
        all_cities = ["Caerleon", "Bridgewatch", "Fort Sterling", "Lymhurst", "Martlock", "Thetford"]
        selected_cities = st.multiselect(
            "Выберите города",
            options=all_cities,
            default=["Caerleon", "Bridgewatch"],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        
        # Search
        search_query = st.text_input("🔍 Поиск по названию", "")
        
        st.markdown("---")
        
        # Back button
        if st.button("🏠 Главное меню", use_container_width=True):
            st.session_state.app_mode = None
            st.rerun()
        
        # Refresh button
        if st.button("🔄 Обновить данные", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
        
        # Auto-refresh
        auto_refresh = st.toggle("Авто-обновление (60с)", value=False)
    
    # Get items to fetch
    if selected_category == "Все":
        items = []
        for cat in categories:
            items.extend(get_items_by_category(cat))
        # Limit items when "All" is selected to avoid API rate limiting
        if len(items) > 200:
            st.warning(f"⚠️ Выбрано 'Все' категории ({len(items)} предметов). Показаны первые 200. Выберите конкретную категорию для полного списка.")
            items = items[:200]
    else:
        items = get_items_by_category(selected_category)
    
    # Filter by tier
    if selected_tier != "Все":
        items = [item for item in items if item.startswith(selected_tier + "_")]
    
    # Filter by search query
    if search_query:
        query_lower = search_query.lower()
        filtered = []
        for item_id in items:
            # Search in ID and translated name
            item_name = ITEM_NAMES.get(item_id, item_id).lower()
            if query_lower in item_id.lower() or query_lower in item_name:
                filtered.append(item_id)
        items = filtered
        if not items:
            st.warning(f"🔍 По запросу '{search_query}' ничего не найдено")
    
    # Main tabs (3 tabs - removed Best for Craft)
    tab1, tab2, tab3 = st.tabs([
        "📊 Цены и Профит",
        "📈 Статистика продаж",
        "🤖 AI Прогноз"
    ])
    
    with tab1:
        render_prices_tab(items, selected_cities, qualities, premium, search_query)
    
    with tab2:
        render_sales_tab(items, qualities)
    
    with tab3:
        render_prediction_tab(items, qualities)
    
    # Auto refresh
    if auto_refresh:
        time.sleep(60)
        st.cache_data.clear()
        st.rerun()


def render_craft_mode():
    """Render Craft & Refining Calculator mode"""
    st.markdown('''
        <div class="main-header">
            <h1>🔨 Крафт & Переработка</h1>
            <p>Калькуляторы для крафтеров с учётом банка, специализации и рыночных цен</p>
        </div>
    ''', unsafe_allow_html=True)
    
    with st.sidebar:
        st.markdown("### 🔨 Крафт калькулятор")
        
        # City for price fetching
        st.markdown("### 🌍 Город для цен")
        price_city = st.selectbox(
            "Город покупки",
            ["Caerleon", "Fort Sterling", "Lymhurst", "Bridgewatch", "Martlock", "Thetford"],
            index=0,
            key="craft_price_city"
        )
        # Widget with key automatically updates session_state
        
        
        # Back button
        if st.button("🏠 Главное меню", use_container_width=True):
            st.session_state.app_mode = None
            st.rerun()
    
    # Tabs for craft mode
    tab1, tab2, tab3, tab4 = st.tabs([
        "🧪 Переработка материалов",
        "⚒️ Крафт предметов",
        "📦 Управление банком",
        "📍 Цены ресурсов"
    ])
    
    with tab1:
        render_refining_calculator()
    
    with tab2:
        render_item_craft_calculator()
    
    with tab3:
        render_bank_manager()
    
    with tab4:
        render_resource_prices()


def render_refining_calculator():
    """Advanced refining calculator with bank inventory and full mechanics"""
    st.markdown("### 🧪 Калькулятор переработки материалов")
    st.markdown("Рассчитай что выгоднее: купить готовый материал или сделать самому")
    
    # Load bank inventory
    bank_inventory = BankInventoryManager.load()
    
    # Sidebar for parameters
    st.sidebar.markdown("---")
    st.sidebar.markdown("### ⚙️ Параметры крафта")
    
    has_premium = st.sidebar.toggle("✨ Premium", value=True, key="ref_premium")
    use_focus = st.sidebar.toggle("🎯 Focus (44.8% возврат)", value=True, key="ref_focus")
    
    location = st.sidebar.selectbox(
        "📍 Локация",
        ["Проф. город (+10% возврат)", "Обычный город", "Остров (без бонуса)"],
        index=0,
        key="ref_location"
    )
    location_map = {
        "Проф. город (+10% возврат)": CraftingLocation.PROF_CITY,
        "Обычный город": CraftingLocation.NON_PROF_CITY,
        "Остров (без бонуса)": CraftingLocation.ISLAND
    }
    
    refining_spec = st.sidebar.slider(
        "🎓 Специализация переработки",
        min_value=0,
        max_value=400,
        value=100,
        step=10,
        key="ref_spec"
    )
    
    station_fee = st.sidebar.slider(
        "💰 Комиссия станции (%)",
        min_value=0,
        max_value=30,
        value=10,
        step=1,
        key="ref_fee"
    ) / 100
    
    # Main form
    col1, col2, col3 = st.columns(3)
    
    material_types = {
        "Кожа (LEATHER)": "LEATHER",
        "Ткань (CLOTH)": "CLOTH",
        "Металл (METALBAR)": "METALBAR",
        "Дерево (PLANKS)": "PLANKS",
        "Камень (STONEBLOCK)": "STONEBLOCK"
    }
    
    with col1:
        material_name = st.selectbox(
            "Тип материала",
            list(material_types.keys()),
            key="ref_material"
        )
        material_type = material_types[material_name]
    
    with col2:
        target_tier = st.selectbox(
            "Уровень (Tier)",
            ["T4", "T5", "T6", "T7", "T8"],
            index=0,
            key="ref_tier"
        )
    
    with col3:
        target_quantity = st.number_input(
            "Количество",
            min_value=1,
            max_value=10000,
            value=100,
            step=10,
            key="ref_qty"
        )
    
    # Get price city from session state
    price_city = st.session_state.get('craft_price_city', 'Caerleon')
    
    # Load prices button
    col_load1, col_load2 = st.columns([1, 3])
    with col_load1:
        load_prices = st.button("📥 Загрузить цены с API", type="secondary", use_container_width=True, key="ref_load_prices")
    with col_load2:
        st.caption(f"Цены будут загружены из города: **{price_city}**")
    
    # Price inputs
    st.markdown("### 💵 Цены")
    price_cols = st.columns(3)
    
    raw_suffix = {
        "LEATHER": "_HIDE",
        "CLOTH": "_FIBER",
        "METALBAR": "_ORE",
        "PLANKS": "_WOOD",
        "STONEBLOCK": "_ROCK"
    }
    
    refined_id = f"{target_tier}_{material_type}"
    raw_id = f"{target_tier}{raw_suffix[material_type]}"
    
    # Default prices
    default_raw_price = 100
    default_refined_price = 300
    
    # Load prices from API if requested
    if load_prices:
        with st.spinner(f"⏳ Загрузка цен из {price_city}..."):
            try:
                prices = fetch_prices(tuple([raw_id, refined_id]), tuple([price_city]), tuple([1]))
                for p in prices:
                    if p['item_id'] == raw_id:
                        default_raw_price = p.get('sell_price_min', 100) or 100
                    elif p['item_id'] == refined_id:
                        default_refined_price = p.get('sell_price_min', 300) or 300
                st.success(f"✅ Цены загружены из {price_city}")
                st.session_state['ref_raw_price_val'] = default_raw_price
                st.session_state['ref_refined_price_val'] = default_refined_price
            except Exception as e:
                st.error(f"❌ Ошибка загрузки цен: {e}")
    
    # Get values from session state or defaults
    raw_price_val = st.session_state.get('ref_raw_price_val', default_raw_price)
    refined_price_val = st.session_state.get('ref_refined_price_val', default_refined_price)
    
    with price_cols[0]:
        raw_price = st.number_input(
            f"Цена сырья ({raw_id})",
            min_value=0,
            value=raw_price_val,
            step=10,
            key="ref_raw_price"
        )
    
    with price_cols[1]:
        refined_price = st.number_input(
            f"Цена готового ({refined_id})",
            min_value=0,
            value=refined_price_val,
            step=10,
            key="ref_refined_price"
        )
    
    with price_cols[2]:
        st.markdown("**Банк (запасы):**")
        bank_raw = st.number_input(f"{raw_id}", min_value=0, value=bank_inventory.get_raw_count(raw_id), step=10, key=f"bank_{raw_id}")
        bank_refined = st.number_input(f"{refined_id}", min_value=0, value=bank_inventory.get_refined_count(refined_id), step=10, key=f"bank_{refined_id}")
    
    # Update bank inventory from inputs
    bank_inventory.raw_ore[raw_id] = bank_raw if "_ORE" in raw_id else bank_inventory.raw_ore.get(raw_id, 0)
    bank_inventory.raw_hide[raw_id] = bank_raw if "_HIDE" in raw_id else bank_inventory.raw_hide.get(raw_id, 0)
    bank_inventory.raw_fiber[raw_id] = bank_raw if "_FIBER" in raw_id else bank_inventory.raw_fiber.get(raw_id, 0)
    bank_inventory.raw_wood[raw_id] = bank_raw if "_WOOD" in raw_id else bank_inventory.raw_wood.get(raw_id, 0)
    bank_inventory.raw_rock[raw_id] = bank_raw if "_ROCK" in raw_id else bank_inventory.raw_rock.get(raw_id, 0)
    
    if "_METALBAR" in refined_id:
        bank_inventory.metal_bars[refined_id] = bank_refined
    elif "_LEATHER" in refined_id:
        bank_inventory.leather[refined_id] = bank_refined
    elif "_CLOTH" in refined_id:
        bank_inventory.cloth[refined_id] = bank_refined
    elif "_PLANKS" in refined_id:
        bank_inventory.planks[refined_id] = bank_refined
    elif "_STONEBLOCK" in refined_id:
        bank_inventory.stone_blocks[refined_id] = bank_refined
    
    if st.button("🧮 Рассчитать переработку", type="primary", use_container_width=True, key="ref_calc"):
        # Create calculator
        params = CraftingParameters(
            location=location_map[location],
            has_premium=has_premium,
            use_focus=use_focus,
            refining_spec=refining_spec,
            station_usage_fee=station_fee
        )
        
        calc = AdvancedCraftingCalculator(bank_inventory, params)
        
        result = calc.analyze_material_crafting(
            refined_id,
            raw_price,
            refined_price,
            target_quantity,
            use_bank_stock=True
        )
        
        # Display results
        st.markdown("---")
        st.markdown("### 📊 Результат анализа")
        
        # Summary metrics
        mcol1, mcol2, mcol3, mcol4 = st.columns(4)
        
        with mcol1:
            method_emoji = {"buy_refined": "🛒", "craft_from_raw": "🔨", "use_bank": "📦"}
            method_text = {
                "buy_refined": "Купить готовое",
                "craft_from_raw": "Скрафтить из сырья",
                "use_bank": "Использовать из банка"
            }
            st.metric(
                "Рекомендация",
                method_text.get(result['best_method'], result['best_method'])
            )
        
        with mcol2:
            st.metric("Общая стоимость", f"{result['best_cost']:,.0f} 💰")
        
        with mcol3:
            profit = result['profit']
            profit_color = "normal" if profit >= 0 else "inverse"
            st.metric(
                "Прибыль за шт",
                f"{profit/target_quantity:,.0f}" if target_quantity > 0 else "0",
                f"{result['profit_pct']:+.1f}%",
                delta_color=profit_color
            )
        
        with mcol4:
            st.metric("Возврат ресурсов", f"{result['return_rate']*100:.1f}%")
        
        # Detailed breakdown
        st.markdown("---")
        st.markdown("### 📋 Детальный расчёт")
        
        det_col1, det_col2 = st.columns(2)
        
        with det_col1:
            st.markdown("**🔨 Переработка из сырья:**")
            st.markdown(f"- Нужно сырья: **{result['raw_needed']:.1f}** шт")
            st.markdown(f"- Из банка: **{result['raw_from_bank']:.1f}** шт")
            st.markdown(f"- Купить: **{result['raw_to_buy']:.1f}** шт")
            st.markdown(f"- Setup fee: **{result['setup_cost']:,.0f}** 💰")
            st.markdown(f"- Комиссия станции: **{result['station_cost']:,.0f}** 💰")
            st.markdown(f"- **Итого крафт:** {result['craft_cost']:,.0f} 💰")
        
        with det_col2:
            st.markdown("**🛒 Покупка готового:**")
            st.markdown(f"- Цена: **{result['buy_refined_cost']:,.0f}** 💰")
            
            if result['bank_raw_stock'] > 0 or result['bank_refined_stock'] > 0:
                st.markdown("**📦 Запасы в банке:**")
                st.markdown(f"- Сырьё: **{result['bank_raw_stock']}** шт")
                st.markdown(f"- Готовое: **{result['bank_refined_stock']}** шт")
        
        # Comparison table
        st.markdown("---")
        st.markdown("### 📊 Сравнение вариантов")
        
        comparison_data = {
            "Вариант": ["Купить готовое", "Скрафтить из сырья", "Использовать банк"],
            "Стоимость": [result['buy_refined_cost'], result['craft_cost'], result['use_bank_cost']],
            "Разница": [
                0,
                result['buy_refined_cost'] - result['craft_cost'],
                result['buy_refined_cost'] - result['use_bank_cost']
            ]
        }
        
        comp_df = pd.DataFrame(comparison_data)
        comp_df['Стоимость'] = comp_df['Стоимость'].apply(lambda x: f"{x:,.0f} 💰")
        comp_df['Разница'] = comp_df['Разница'].apply(lambda x: f"{x:+,.0f} 💰" if x != 0 else "—")
        
        st.dataframe(comp_df, use_container_width=True, hide_index=True)
        
        # Recommendation
        st.markdown("---")
        if result['best_method'] == "buy_refined":
            st.success(f"💡 **Выгоднее купить готовый материал** на рынке")
            st.info(f"Экономия: {result['savings_vs_buy']:,.0f} серебра ({result['savings_vs_buy']/result['buy_refined_cost']*100:.1f}%)")
        elif result['best_method'] == "craft_from_raw":
            st.success(f"🔨 **Выгоднее сделать самому из сырья**")
            st.info(f"Экономия: {result['savings_vs_buy']:,.0f} серебра ({result['savings_vs_buy']/result['buy_refined_cost']*100:.1f}%)")
            
            # Show what to buy
            st.markdown(f"**Что нужно купить:**")
            st.markdown(f"- {raw_id}: **{result['raw_to_buy']:.1f}** шт по {raw_price} = **{result['raw_to_buy']*raw_price:,.0f}** 💰")
        else:
            st.success(f"📦 **Используйте запасы из банка**")
            st.info(f"Экономия: {result['savings_vs_buy']:,.0f} серебра")
        
        # Save bank button
        if st.button("💾 Сохранить запасы банка", use_container_width=True):
            BankInventoryManager.save(bank_inventory)
            st.success("✅ Запасы сохранены!")


def render_item_craft_calculator():
    """Advanced item craft calculator with bank inventory and full mechanics"""
    st.markdown("### ⚒️ Калькулятор крафта предметов")
    st.markdown("Рассчитай что выгоднее: купить готовый предмет или скрафтить самому")
    
    # Load bank inventory
    bank_inventory = BankInventoryManager.load()
    
    # Sidebar for parameters
    st.sidebar.markdown("---")
    st.sidebar.markdown("### ⚙️ Параметры крафта предметов")
    
    has_premium = st.sidebar.toggle("✨ Premium", value=True, key="item_premium")
    use_focus = st.sidebar.toggle("🎯 Focus (36.9% возврат)", value=True, key="item_focus")
    
    location = st.sidebar.selectbox(
        "📍 Локация",
        ["Проф. город (+10% возврат)", "Обычный город", "Остров (без бонуса)"],
        index=0,
        key="item_location"
    )
    location_map = {
        "Проф. город (+10% возврат)": CraftingLocation.PROF_CITY,
        "Обычный город": CraftingLocation.NON_PROF_CITY,
        "Остров (без бонуса)": CraftingLocation.ISLAND
    }
    
    crafting_spec = st.sidebar.slider(
        "🎓 Специализация крафта",
        min_value=0,
        max_value=400,
        value=100,
        step=10,
        key="item_spec"
    )
    
    station_fee = st.sidebar.slider(
        "💰 Комиссия станции (%)",
        min_value=0,
        max_value=30,
        value=10,
        step=1,
        key="item_fee"
    ) / 100
    
    # Main form
    from crafting_calculator import CraftingCalculator
    
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        # Item selection
        categories = get_category_list()
        # Filter to equipment categories
        equipment_cats = [c for c in categories if c in [
            "Латы Солдата", "Латы Рыцаря", "Латы Хранителя",
            "Кожа Наёмника", "Кожа Охотника", "Кожа Убийцы",
            "Ткань Учёного", "Ткань Клирика", "Ткань Чародея",
            "Мечи", "Топоры", "Булавы", "Луки", "Арбалеты",
            "Огненные посохи", "Морозные посохи", "Левая рука",
            "Сумки", "Плащи"
        ]]
        
        selected_cat = st.selectbox("Категория", equipment_cats, key="craft_cat_adv")
        items = get_items_by_category(selected_cat)
        
        # Filter to T4+ and quality 1
        items = [i for i in items if any(i.startswith(f"T{t}_") for t in [4,5,6,7,8])]
        
        if items:
            # Sort by tier
            items_sorted = sorted(items, key=lambda x: (x.split('_')[0], ITEM_NAMES.get(x, x)))
            item_options = {ITEM_NAMES.get(i, i): i for i in items_sorted[:50]}
            selected_name = st.selectbox("Предмет", list(item_options.keys()), key="craft_item_adv")
            selected_item = item_options[selected_name]
        else:
            st.warning("Нет предметов в категории")
            return
    
    with col2:
        target_tier = st.selectbox(
            "Tier",
            ["T4", "T5", "T6", "T7", "T8"],
            index=0,
            key="item_tier_adv"
        )
    
    with col3:
        quantity = st.number_input(
            "Кол-во",
            min_value=1,
            max_value=100,
            value=1,
            step=1,
            key="item_qty_adv"
        )
    
    # Prices
    st.markdown("### 💵 Цены")
    
    # Get resource requirements
    tier = selected_item.split('_')[0]
    calc = CraftingCalculator()
    resource_id = calc.get_resource_id(selected_item)
    resource_count = calc.get_resource_count(selected_item)
    
    # Get price city from session state
    price_city = st.session_state.get('craft_price_city', 'Caerleon')
    
    # Load prices button
    col_load1, col_load2 = st.columns([1, 3])
    with col_load1:
        load_item_prices = st.button("📥 Загрузить цены с API", type="secondary", use_container_width=True, key="item_load_prices")
    with col_load2:
        st.caption(f"Цены будут загружены из {price_city} (ресурсы) и Black Market (продажа)")
    
    # Default prices
    default_res_price = 500
    default_buy_price = 5000
    default_sell_price = 8000
    
    # Load prices from API if requested
    if load_item_prices:
        with st.spinner(f"⏳ Загрузка цен..."):
            try:
                # Get resource price
                res_prices = fetch_prices(tuple([resource_id]), tuple([price_city]), tuple([1]))
                if res_prices:
                    default_res_price = res_prices[0].get('sell_price_min', 500) or 500
                
                # Get item prices (BM for sell, city for buy)
                item_prices = fetch_prices(tuple([selected_item]), tuple([price_city, "Black Market"]), tuple([1]))
                for p in item_prices:
                    if p['city'] == price_city:
                        default_buy_price = p.get('sell_price_min', 5000) or 5000
                    elif p['city'] == 'Black Market':
                        default_sell_price = p.get('sell_price_min', 8000) or 8000
                
                st.success(f"✅ Цены загружены")
                st.session_state['item_res_price_val'] = default_res_price
                st.session_state['item_buy_price_val'] = default_buy_price
                st.session_state['item_sell_price_val'] = default_sell_price
            except Exception as e:
                st.error(f"❌ Ошибка загрузки цен: {e}")
    
    # Get values from session state or defaults
    res_price_val = st.session_state.get('item_res_price_val', default_res_price)
    buy_price_val = st.session_state.get('item_buy_price_val', default_buy_price)
    sell_price_val = st.session_state.get('item_sell_price_val', default_sell_price)
    
    price_cols = st.columns(4)
    
    with price_cols[0]:
        resource_price = st.number_input(
            f"Ресурс ({resource_id})",
            min_value=0,
            value=res_price_val,
            step=10,
            key="item_res_price"
        )
    
    with price_cols[1]:
        item_buy_price = st.number_input(
            f"Цена предмета ({price_city})",
            min_value=0,
            value=buy_price_val,
            step=100,
            key="item_buy_price"
        )
    
    with price_cols[2]:
        item_sell_price = st.number_input(
            f"Цена продажи (ЧР)",
            min_value=0,
            value=sell_price_val,
            step=100,
            key="item_sell_price"
        )
    
    with price_cols[3]:
        st.markdown("**Банк:**")
        bank_resource = st.number_input(f"{resource_id}", min_value=0, value=bank_inventory.get_refined_count(resource_id), step=10, key=f"bank_res_{resource_id}")
        bank_items = st.number_input(f"Предметов", min_value=0, value=bank_inventory.items.get(selected_item, 0), step=1, key=f"bank_item_{selected_item}")
    
    # Update bank inventory
    if "_METALBAR" in resource_id:
        bank_inventory.metal_bars[resource_id] = bank_resource
    elif "_LEATHER" in resource_id:
        bank_inventory.leather[resource_id] = bank_resource
    elif "_CLOTH" in resource_id:
        bank_inventory.cloth[resource_id] = bank_resource
    elif "_PLANKS" in resource_id:
        bank_inventory.planks[resource_id] = bank_resource
    
    bank_inventory.items[selected_item] = bank_items
    
    # Calculate button
    if st.button("🧮 Рассчитать крафт", type="primary", use_container_width=True, key="item_calc"):
        # Create calculator
        params = CraftingParameters(
            location=location_map[location],
            has_premium=has_premium,
            use_focus=use_focus,
            crafting_spec=crafting_spec,
            station_usage_fee=station_fee
        )
        
        calc = AdvancedCraftingCalculator(bank_inventory, params)
        
        resource_prices = {resource_id: resource_price}
        
        result = calc.analyze_item_crafting(
            selected_item,
            item_buy_price,
            resource_prices,
            quantity,
            use_bank_stock=True
        )
        
        # Display results
        st.markdown("---")
        st.markdown("### 📊 Результат анализа")
        
        # Summary metrics
        mcol1, mcol2, mcol3, mcol4 = st.columns(4)
        
        with mcol1:
            method_text = {"buy": "🛒 Купить", "craft": "🔨 Скрафтить"}
            st.metric("Рекомендация", method_text.get(result['best_method'], result['best_method']))
        
        with mcol2:
            st.metric("Стоимость", f"{result['best_cost']:,.0f} 💰")
        
        with mcol3:
            profit = result['profit']
            profit_color = "normal" if profit >= 0 else "inverse"
            st.metric(
                "Профит за шт",
                f"{profit/quantity:,.0f}" if quantity > 0 else "0",
                f"{result['profit_pct']:+.1f}%",
                delta_color=profit_color
            )
        
        with mcol4:
            st.metric("Возврат", f"{result['return_rate']*100:.1f}%")
        
        # Resources breakdown
        st.markdown("---")
        st.markdown("### 📋 Материалы")
        
        res_df_data = []
        for res in result['resources']:
            res_df_data.append({
                "Ресурс": res['resource_id'],
                "Нужно базово": res['base_qty'],
                "Эффективно": res['effective_qty'],
                "Из банка": res['from_bank'],
                "Купить": res['to_buy'],
                "Цена": f"{res['unit_price']:,}",
                "Стоимость": f"{res['cost']:,.0f}"
            })
        
        if res_df_data:
            res_df = pd.DataFrame(res_df_data)
            st.dataframe(res_df, use_container_width=True, hide_index=True)
        
        # Costs breakdown
        st.markdown("---")
        st.markdown("### 💰 Расчёт стоимости")
        
        cost_cols = st.columns(3)
        
        with cost_cols[0]:
            st.markdown("**🛒 Купить готовый:**")
            st.markdown(f"Цена покупки: **{result['buy_cost']:,.0f}** 💰")
        
        with cost_cols[1]:
            st.markdown("**🔨 Скрафтить:**")
            st.markdown(f"Ресурсы: **{result['craft_cost'] - result['setup_cost'] - result['station_cost']:,.0f}** 💰")
            st.markdown(f"Setup fee: **{result['setup_cost']:,.0f}** 💰")
            st.markdown(f"Станция: **{result['station_cost']:,.0f}** 💰")
            st.markdown(f"**Итого: {result['craft_cost']:,.0f}** 💰")
        
        with cost_cols[2]:
            st.markdown("**📊 Сравнение:**")
            diff = result['buy_cost'] - result['craft_cost']
            if diff > 0:
                st.success(f"Крафт дешевле на: **{diff:,.0f}** 💰")
            else:
                st.info(f"Покупка дешевле на: **{abs(diff):,.0f}** 💰")
        
        # Profit analysis if selling
        st.markdown("---")
        st.markdown("### 📈 Профит при продаже")
        
        tax_rate = 0.04 if has_premium else 0.08
        revenue = item_sell_price * quantity * (1 - tax_rate)
        
        profit_col1, profit_col2, profit_col3 = st.columns(3)
        
        with profit_col1:
            st.metric("Выручка", f"{revenue:,.0f} 💰")
        
        with profit_col2:
            st.metric("Затраты", f"{result['best_cost']:,.0f} 💰")
        
        with profit_col3:
            net_profit = revenue - result['best_cost']
            st.metric("Чистый профит", f"{net_profit:+,.0f} 💰", f"{net_profit/result['best_cost']*100:+.1f}%")
        
        # Recommendation
        st.markdown("---")
        if result['best_method'] == "buy":
            st.success("💡 **Выгоднее купить готовый предмет** на рынке")
        else:
            st.success("🔨 **Выгоднее скрафтить самому**")
            st.info(f"Нужно купить: {result['resources'][0]['to_buy']:.1f} x {resource_id}")
        
        # Save bank button
        if st.button("💾 Сохранить запасы банка", use_container_width=True, key="save_bank_item"):
            BankInventoryManager.save(bank_inventory)
            st.success("✅ Запасы сохранены!")


def render_bank_manager():
    """Bank inventory manager - view and edit all stock"""
    st.markdown("### 📦 Управление запасами в банке")
    st.markdown("Введите количество ресурсов и предметов в вашем банке")
    
    # Load current inventory
    bank_inventory = BankInventoryManager.load()
    
    tabs = st.tabs(["Сырьё (Raw)", "Материалы (Refined)", "Предметы"])
    
    # Raw materials
    with tabs[0]:
        st.markdown("#### Руда (Ore)")
        ore_cols = st.columns(5)
        for i, tier in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "T8"]):
            with ore_cols[i % 5]:
                bank_inventory.raw_ore[f"{tier}_ORE"] = st.number_input(
                    f"{tier}_ORE", 
                    value=bank_inventory.raw_ore.get(f"{tier}_ORE", 0),
                    min_value=0, step=10, key=f"ore_{tier}"
                )
        
        st.markdown("#### Шкуры (Hide)")
        hide_cols = st.columns(5)
        for i, tier in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "T8"]):
            with hide_cols[i % 5]:
                bank_inventory.raw_hide[f"{tier}_HIDE"] = st.number_input(
                    f"{tier}_HIDE",
                    value=bank_inventory.raw_hide.get(f"{tier}_HIDE", 0),
                    min_value=0, step=10, key=f"hide_{tier}"
                )
        
        st.markdown("#### Волокно (Fiber)")
        fiber_cols = st.columns(5)
        for i, tier in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "T8"]):
            with fiber_cols[i % 5]:
                bank_inventory.raw_fiber[f"{tier}_FIBER"] = st.number_input(
                    f"{tier}_FIBER",
                    value=bank_inventory.raw_fiber.get(f"{tier}_FIBER", 0),
                    min_value=0, step=10, key=f"fiber_{tier}"
                )
        
        st.markdown("#### Древесина (Wood)")
        wood_cols = st.columns(5)
        for i, tier in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "T8"]):
            with wood_cols[i % 5]:
                bank_inventory.raw_wood[f"{tier}_WOOD"] = st.number_input(
                    f"{tier}_WOOD",
                    value=bank_inventory.raw_wood.get(f"{tier}_WOOD", 0),
                    min_value=0, step=10, key=f"wood_{tier}"
                )
        
        st.markdown("#### Камень (Rock)")
        rock_cols = st.columns(5)
        for i, tier in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "T8"]):
            with rock_cols[i % 5]:
                bank_inventory.raw_rock[f"{tier}_ROCK"] = st.number_input(
                    f"{tier}_ROCK",
                    value=bank_inventory.raw_rock.get(f"{tier}_ROCK", 0),
                    min_value=0, step=10, key=f"rock_{tier}"
                )
    
    # Refined materials
    with tabs[1]:
        st.markdown("#### Слитки (Metal Bars)")
        bar_cols = st.columns(5)
        for i, tier in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "T8"]):
            with bar_cols[i % 5]:
                bank_inventory.metal_bars[f"{tier}_METALBAR"] = st.number_input(
                    f"{tier}_METALBAR",
                    value=bank_inventory.metal_bars.get(f"{tier}_METALBAR", 0),
                    min_value=0, step=10, key=f"bar_{tier}"
                )
        
        st.markdown("#### Кожа (Leather)")
        leather_cols = st.columns(5)
        for i, tier in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "T8"]):
            with leather_cols[i % 5]:
                bank_inventory.leather[f"{tier}_LEATHER"] = st.number_input(
                    f"{tier}_LEATHER",
                    value=bank_inventory.leather.get(f"{tier}_LEATHER", 0),
                    min_value=0, step=10, key=f"leather_{tier}"
                )
        
        st.markdown("#### Ткань (Cloth)")
        cloth_cols = st.columns(5)
        for i, tier in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "T8"]):
            with cloth_cols[i % 5]:
                bank_inventory.cloth[f"{tier}_CLOTH"] = st.number_input(
                    f"{tier}_CLOTH",
                    value=bank_inventory.cloth.get(f"{tier}_CLOTH", 0),
                    min_value=0, step=10, key=f"cloth_{tier}"
                )
        
        st.markdown("#### Доски (Planks)")
        plank_cols = st.columns(5)
        for i, tier in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "T8"]):
            with plank_cols[i % 5]:
                bank_inventory.planks[f"{tier}_PLANKS"] = st.number_input(
                    f"{tier}_PLANKS",
                    value=bank_inventory.planks.get(f"{tier}_PLANKS", 0),
                    min_value=0, step=10, key=f"plank_{tier}"
                )
        
        st.markdown("#### Каменные блоки (Stone Blocks)")
        stone_cols = st.columns(5)
        for i, tier in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "T8"]):
            with stone_cols[i % 5]:
                bank_inventory.stone_blocks[f"{tier}_STONEBLOCK"] = st.number_input(
                    f"{tier}_STONEBLOCK",
                    value=bank_inventory.stone_blocks.get(f"{tier}_STONEBLOCK", 0),
                    min_value=0, step=10, key=f"stone_{tier}"
                )
    
    # Items (simplified)
    with tabs[2]:
        st.markdown("#### Предметы в банке")
        st.info("Предметы автоматически добавляются при расчёте крафта")
        
        if bank_inventory.items:
            items_df = pd.DataFrame([
                {"Предмет": k, "Количество": v} 
                for k, v in bank_inventory.items.items()
            ])
            st.dataframe(items_df, use_container_width=True)
        else:
            st.caption("Нет сохранённых предметов")
    
    # Save button
    st.markdown("---")
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("💾 Сохранить запасы", type="primary", use_container_width=True):
            BankInventoryManager.save(bank_inventory)
            st.success("✅ Запасы банка сохранены!")
    
    with col2:
        if st.button("🗑️ Очистить всё", use_container_width=True):
            empty_inventory = BankInventory()
            BankInventoryManager.save(empty_inventory)
            st.success("✅ Банк очищен!")
            st.rerun()


def render_resource_prices():
    """Resource prices table by city"""
    st.markdown("### 📍 Цены ресурсов по городам")
    st.markdown("Сравни цены на ресурсы во всех городах")
    
    from crafting_calculator import get_tier_resources
    
    col1, col2 = st.columns(2)
    with col1:
        material_filter = st.selectbox(
            "Тип материала",
            ["Все", "Металл (METALBAR)", "Кожа (LEATHER)", "Ткань (CLOTH)", "Дерево (PLANKS)"],
            key="res_material"
        )
    with col2:
        tier_filter = st.selectbox(
            "Уровень",
            ["Все", "T4", "T5", "T6", "T7", "T8"],
            key="res_tier"
        )
    
    if st.button("📥 Загрузить цены", type="primary", use_container_width=True):
        # Build resource list
        tiers = [tier_filter] if tier_filter != "Все" else ["T4", "T5", "T6", "T7", "T8"]
        
        material_map = {
            "Металл (METALBAR)": "METALBAR",
            "Кожа (LEATHER)": "LEATHER",
            "Ткань (CLOTH)": "CLOTH",
            "Дерево (PLANKS)": "PLANKS"
        }
        
        if material_filter != "Все":
            mat_type = material_map[material_filter]
            resource_ids = [f"{t}_{mat_type}" for t in tiers]
        else:
            resource_ids = get_tier_resources(tiers)
        
        cities = ["Caerleon", "Bridgewatch", "Fort Sterling", "Lymhurst", "Martlock", "Thetford"]
        
        with st.spinner("⏳ Загрузка цен..."):
            try:
                raw_data = fetch_prices(tuple(resource_ids), tuple(cities), tuple([1]))
            except Exception as e:
                st.error(f"Ошибка загрузки: {e}")
                return
        
        if not raw_data:
            st.warning("Нет данных о ценах ресурсов")
            return
        
        df = pd.DataFrame(raw_data)
        
        if df.empty:
            st.warning("Нет данных")
            return
        
        # Pivot for display
        pivot = df.pivot_table(
            index='item_id',
            columns='city',
            values='sell_price_min',
            aggfunc='first'
        ).reset_index()
        
        # Add friendly names
        pivot['Ресурс'] = pivot['item_id'].map(lambda x: ITEM_NAMES.get(x, x.replace("_", " ")))
        
        # Reorder columns
        city_cols = [c for c in cities if c in pivot.columns]
        display_cols = ['Ресурс', 'item_id'] + city_cols
        pivot = pivot[[c for c in display_cols if c in pivot.columns]]
        
        # Find min price per row for highlighting
        for idx, row in pivot.iterrows():
            prices = [row.get(c, float('inf')) for c in city_cols if pd.notna(row.get(c)) and row.get(c) > 0]
            if prices:
                min_price = min(prices)
                for c in city_cols:
                    if row.get(c) == min_price:
                        pivot.at[idx, c] = f"✅ {int(row[c]):,}"
        
        # Format prices
        for c in city_cols:
            pivot[c] = pivot[c].apply(lambda x: f"{int(x):,}" if isinstance(x, (int, float)) and pd.notna(x) and x > 0 else (x if isinstance(x, str) else "--"))
        
        # Rename columns
        pivot = pivot.drop(columns=['item_id'], errors='ignore')
        
        st.dataframe(pivot, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
