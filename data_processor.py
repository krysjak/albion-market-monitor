"""
Data Processor for Albion Online Price Monitor
Handles data transformation, pivot tables, and profit calculations
"""

import pandas as pd
from datetime import datetime
from typing import Optional
from items import ITEM_NAMES


class DataProcessor:
    """Process and transform price data"""
    
    # Tax rates
    SETUP_FEE = 0.025  # 2.5% for all players
    TRANSACTION_TAX_PREMIUM = 0.04  # 4% for premium
    TRANSACTION_TAX_NORMAL = 0.08  # 8% for non-premium
    
    def __init__(self):
        self.item_names = ITEM_NAMES
    
    def process_prices(self, raw_data: list[dict]) -> pd.DataFrame:
        """
        Convert raw API data to DataFrame
        
        Args:
            raw_data: List of price dictionaries from API
        
        Returns:
            Processed DataFrame
        """
        if not raw_data:
            return pd.DataFrame()
        
        df = pd.DataFrame(raw_data)
        
        # Parse dates (ISO 8601 format from API)
        date_columns = ['sell_price_min_date', 'sell_price_max_date', 
                       'buy_price_min_date', 'buy_price_max_date']
        
        for col in date_columns:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], format='ISO8601', errors='coerce')
        
        # Add item names (Russian)
        df['item_name'] = df['item_id'].map(
            lambda x: self.item_names.get(x, x)
        )
        
        # Add time since update
        df['update_age'] = df['sell_price_min_date'].apply(self._format_time_ago)
        
        return df
    
    def create_pivot_table(
        self, 
        df: pd.DataFrame,
        black_market_city: str = "Black Market"
    ) -> pd.DataFrame:
        """
        Create pivot table with cities as columns
        
        Args:
            df: Processed DataFrame
            black_market_city: Name of Black Market in data
        
        Returns:
            Pivoted DataFrame ready for display
        """
        if df.empty:
            return pd.DataFrame()
        
        # Get Black Market prices
        bm_df = df[df['city'] == black_market_city].copy()
        bm_df = bm_df.set_index(['item_id', 'quality'])
        
        # Get other city prices
        cities_df = df[df['city'] != black_market_city].copy()
        
        # Pivot cities
        pivot = cities_df.pivot_table(
            index=['item_id', 'quality', 'item_name'],
            columns='city',
            values=['sell_price_min', 'sell_price_min_date'],
            aggfunc='first'
        )
        
        # Flatten column names
        pivot.columns = [f"{col[1]}_{col[0]}" if col[0] != 'sell_price_min' 
                        else col[1] for col in pivot.columns]
        
        pivot = pivot.reset_index()
        
        # Add Black Market data
        if not bm_df.empty:
            pivot = pivot.merge(
                bm_df[['sell_price_min', 'sell_price_min_date', 'update_age']].reset_index(),
                on=['item_id', 'quality'],
                how='left',
                suffixes=('', '_bm')
            )
            pivot.rename(columns={
                'sell_price_min': 'bm_price',
                'sell_price_min_date': 'bm_date',
                'update_age': 'bm_update'
            }, inplace=True)
        
        return pivot
    
    def calculate_profit(
        self, 
        buy_price: float, 
        sell_price: float, 
        premium: bool = True
    ) -> tuple[float, float]:
        """
        Calculate profit with taxes
        
        Args:
            buy_price: Price to buy item in city
            sell_price: Price to sell on Black Market
            premium: Whether player has premium
        
        Returns:
            Tuple of (profit amount, profit percentage)
        """
        if buy_price <= 0 or sell_price <= 0:
            return 0, 0
        
        # Cost = buy price + setup fee (2.5%)
        cost = buy_price * (1 + self.SETUP_FEE)
        
        # Revenue = sell price - transaction tax
        tax_rate = self.TRANSACTION_TAX_PREMIUM if premium else self.TRANSACTION_TAX_NORMAL
        revenue = sell_price * (1 - tax_rate)
        
        profit = revenue - cost
        profit_percent = (profit / cost) * 100
        
        return profit, profit_percent
    
    def add_profit_columns(
        self, 
        df: pd.DataFrame, 
        cities: list[str],
        premium: bool = True
    ) -> pd.DataFrame:
        """
        Add profit calculation columns for each city
        
        Args:
            df: DataFrame with prices
            cities: List of city names to calculate profit for
            premium: Whether to use premium tax rates
        
        Returns:
            DataFrame with profit columns added
        """
        if df.empty or 'bm_price' not in df.columns:
            return df
        
        for city in cities:
            if city in df.columns:
                df[f'{city}_profit'] = df.apply(
                    lambda row: self.calculate_profit(
                        row[city], 
                        row['bm_price'], 
                        premium
                    )[0] if pd.notna(row[city]) and pd.notna(row['bm_price']) else 0,
                    axis=1
                )
                df[f'{city}_profit_pct'] = df.apply(
                    lambda row: self.calculate_profit(
                        row[city], 
                        row['bm_price'], 
                        premium
                    )[1] if pd.notna(row[city]) and pd.notna(row['bm_price']) else 0,
                    axis=1
                )
        
        return df
    
    def get_best_city(self, row: pd.Series, cities: list[str]) -> tuple[str, float]:
        """
        Find the city with best profit for an item
        
        Args:
            row: DataFrame row
            cities: List of city names
        
        Returns:
            Tuple of (best city name, profit percentage)
        """
        best_city = None
        best_profit = float('-inf')
        
        for city in cities:
            profit_col = f'{city}_profit_pct'
            if profit_col in row and pd.notna(row[profit_col]):
                if row[profit_col] > best_profit:
                    best_profit = row[profit_col]
                    best_city = city
        
        return best_city, best_profit
    
    @staticmethod
    def _format_time_ago(dt: Optional[datetime]) -> str:
        """Format datetime as 'X ago' string"""
        if pd.isna(dt):
            return "N/A"
        
        now = datetime.now(dt.tzinfo) if dt.tzinfo else datetime.now()
        diff = now - dt
        
        minutes = int(diff.total_seconds() / 60)
        hours = int(minutes / 60)
        days = int(hours / 24)
        
        if days > 0:
            return f"{days}d"
        elif hours > 0:
            return f"{hours}h"
        elif minutes > 0:
            return f"{minutes}m"
        else:
            return "now"
    
    @staticmethod
    def format_price(price: float) -> str:
        """Format price with thousands separator"""
        if pd.isna(price) or price == 0:
            return "-"
        return f"{int(price):,}".replace(",", " ")
    
    @staticmethod  
    def format_profit(profit_pct: float) -> str:
        """Format profit percentage with sign"""
        if pd.isna(profit_pct):
            return "-"
        sign = "+" if profit_pct > 0 else ""
        return f"{sign}{profit_pct:.1f}%"


# Example usage  
if __name__ == "__main__":
    processor = DataProcessor()
    
    # Test profit calculation
    profit, pct = processor.calculate_profit(10000, 12000, premium=True)
    print(f"Profit: {profit:.0f} silver ({pct:.1f}%)")
    
    profit, pct = processor.calculate_profit(10000, 12000, premium=False)
    print(f"Profit (no premium): {profit:.0f} silver ({pct:.1f}%)")
