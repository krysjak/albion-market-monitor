# Albion Online — Black Market Monitor & Crafting Calculator

A market-intelligence and crafting-profitability toolkit for the MMORPG **Albion Online**, built with Python and Streamlit. It monitors live Black Market prices, forecasts future prices with machine learning, and simulates the full in-game crafting/refining economy to find the most profitable trades.

> ⚠️ **Note:** The UI strings and item-name translations are in **Russian**. The application logic, code, and data flow are language-agnostic; only the user-facing labels are localized to RU.

---

## ✨ Features

### 🏪 Black Market Monitor (3 tabs)
- **Prices & Profit** — live min/max sell & buy prices across all 7 markets (Caerleon, Bridgewatch, Fort Sterling, Lymhurst, Martlock, Thetford, **Black Market**), with per-city profit columns and best-city ranking.
- **Sales Statistics** — total sold, average price, daily sales volume, and price-trend classification (rising / falling / stable, ±5% threshold) from historical data.
- **AI Forecast** — XGBoost-based price prediction with recursive multi-step forecasting, confidence bands (±2× volatility), and a buy/sell recommendation.
- **Auto-refresh** mode that clears the cache and re-runs every 60 seconds.

### 🛠️ Craft & Refine (4 tabs)
- **Material Refining** — buy-refined vs. craft-from-raw vs. use-bank decision analysis with real return-rate math.
- **Item Crafting** — trade-vs-craft comparison ranked by a `profit × volume` score, filtered by minimum profit %.
- **Bank Manager** — tracks your inventory across 11 buckets (5 raw, 5 refined, items) and persists it to `bank_inventory.json`.
- **Resource Prices** — live resource pricing by tier.

---

## 🧠 Highlights

- **Real economy math** — embedded constants mirror the live game: 2.5% setup fee, 4%/8% transaction tax (premium/normal), return rates 15.2%–90% depending on focus, specialization (≈3.9%/100 spec), and city bonus (+10%), capped at 90%.
- **ML price forecasting** — `PricePredictor` engineers time, lag (1/3/6/12/24h), rolling-stat, and price-change features, then trains an XGBoost regressor (`n_estimators=100, max_depth=5`). Falls back to a moving-average `SimplePricePredictor` if XGBoost is unavailable.
- **Full crafting simulator** — `AdvancedCraftingCalculator` with `CraftingLocation`, `PremiumStatus`, `BankInventory`, `CraftingParameters` dataclasses, plus T4–T8 refine ratios (2:1 → 5:1).
- **18 MB item catalog** — the complete Albion item database (340k+ entries) cached locally from the `broderickhyman/ao-bin-dumps` repository, with Russian translations.

---

## 📡 Data Sources

| Source | Endpoint |
|--------|----------|
| Market prices & history | `https://www.albion-online-data.com/api/v2/stats` |
| Crafting requirements | `https://gameinfo.albiononline.com/api/gameinfo/items/{id}/data` |
| Item icons | `https://render.albiononline.com/v1/item/{item_id}.png` |
| Static item catalog | `https://raw.githubusercontent.com/broderickhyman/ao-bin-dumps/master/formatted/items.json` |

No API keys are required — all endpoints are public. The HTTP client batches requests (50 items/batch for prices, 20/batch for history) and applies exponential backoff on HTTP 429 with 3 retries.

---

## 🏗️ Architecture

```
app.py (Streamlit UI) ─── main() → render_main_menu()
        ├── render_bm_mode()  → Prices / Sales / AI Forecast
        └── render_craft_mode() → Refining / Item Craft / Bank / Resources

Service layer (plain Python classes):
  api.py                  → AlbionAPI (HTTP client, batching, backoff)
  data_processor.py       → DataProcessor (pivots, profit/tax model)
  history_processor.py    → HistoryProcessor (summaries, trends, rankings)
  price_predictor.py      → PricePredictor (XGBoost) / SimplePricePredictor
  crafting_calculator.py  → CraftingCalculator (basic trade-vs-craft)
  advanced_crafting_calculator.py → full mechanics + BankInventoryManager

Data layer:
  items.py        → LazyItemNames / BM_CATEGORIES ← items_cache.json
```

State is persisted as JSON files (`bank_inventory.json`); API responses are cached via Streamlit's `@st.cache_data`. There is no database.

---

## 🚀 Getting Started

### Prerequisites
- Python 3.9+

### Install & Run
```bash
pip install -r requirements.txt
streamlit run app.py
```
A convenience launcher (`start`) simply runs `streamlit run app.py`.

The web UI opens at `http://localhost:8501`. On the first launch, `items_cache.json` is fetched automatically (~18 MB) and cached for subsequent runs.

---

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| `streamlit` | Web UI framework |
| `pandas` | Data manipulation |
| `requests` | HTTP client |
| `scikit-learn` | ML split/evaluation for the predictor |
| `xgboost` | Gradient-boosted regression (optional — graceful fallback) |
| `plotly` | Charts & visualizations |

---

## 📁 Project Structure

```
albion/
├── app.py                          # Streamlit UI (main entry)
├── api.py                          # AlbionAPI — HTTP client
├── data_processor.py               # Live price pivots + profit
├── history_processor.py            # Historical sales analysis
├── price_predictor.py              # XGBoost ML forecasting
├── crafting_calculator.py          # Basic craft-vs-trade
├── advanced_crafting_calculator.py # Full crafting mechanics
├── items.py                        # Item catalog + RU translations
├── items_cache.json                # 18 MB cached item DB
├── requirements.txt
└── start                           # Launcher script
```

---

## 📝 License

Personal project. Game data © Albion Online / Sandbox Interactive.
