# Albion Online — Black Market Monitor

Монитор цен чёрного рынка Albion Online с калькулятором крафта и прогнозом цен.

## Возможности
- 📈 Мониторинг цен предметов в реальном времени (через публичный API Albion)
- 🛠️ Калькулятор крафта (базовый и продвинутый) с учётом материалов, локаций и банков
- 🔮 Прогнозирование цен на основе истории
- 📊 Визуализация через Plotly, UI на Streamlit

## Структура
| Файл | Назначение |
|------|------------|
| `app.py` | Главная Streamlit-страница с вкладками |
| `api.py` | Обёртка над Albion Online API |
| `data_processor.py` | Обработка текущих цен |
| `history_processor.py` | Работа с историческими данными |
| `price_predictor.py` | Модель прогноза цен |
| `crafting_calculator.py` / `advanced_crafting_calculator.py` | Калькуляторы крафта |
| `items.py` + `items_cache.json` | Справочник предметов |
| `start` | Скрипт запуска |

## Запуск
```bash
pip install -r requirements.txt
streamlit run app.py
```

**Статус:** ✅ Готово
