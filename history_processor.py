"""
History Processor for Albion Online Price Monitor
Handles historical sales data analysis
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Optional


class HistoryProcessor:
    """Process historical sales data"""
    
    def __init__(self):
        pass
    
    def process_history_data(self, history_data: dict) -> pd.DataFrame:
        """
        Process raw history data into a DataFrame
        
        Args:
            history_data: Dict from API {item_id: [history entries]}
        
        Returns:
            DataFrame with processed sales data
        """
        rows = []
        
        for item_id, entries in history_data.items():
            for entry in entries:
                location = entry.get("location", "")
                quality = entry.get("quality", 1)
                data_points = entry.get("data", [])
                
                for point in data_points:
                    rows.append({
                        "item_id": item_id,
                        "location": location,
                        "quality": quality,
                        "item_count": point.get("item_count", 0),
                        "avg_price": point.get("avg_price", 0),
                        "timestamp": pd.to_datetime(point.get("timestamp"))
                    })
        
        if not rows:
            return pd.DataFrame()
        
        df = pd.DataFrame(rows)
        return df
    
    def get_sales_summary(
        self, 
        df: pd.DataFrame, 
        days: int = 7
    ) -> pd.DataFrame:
        """
        Calculate sales summary for items
        
        Args:
            df: DataFrame with history data
            days: Number of days to summarize
        
        Returns:
            DataFrame with sales summary per item
        """
        if df.empty:
            return pd.DataFrame()
        
        # Filter to last N days
        cutoff = datetime.now() - timedelta(days=days)
        df_filtered = df[df['timestamp'] >= cutoff].copy()
        
        if df_filtered.empty:
            return pd.DataFrame()
        
        # Group by item and quality
        summary = df_filtered.groupby(['item_id', 'quality', 'location']).agg({
            'item_count': 'sum',
            'avg_price': 'mean'
        }).reset_index()
        
        summary.columns = ['item_id', 'quality', 'location', 'total_sold', 'avg_price']
        summary['avg_price'] = summary['avg_price'].round(0)
        
        return summary
    
    def get_daily_sales(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Get daily sales breakdown
        
        Args:
            df: DataFrame with history data
        
        Returns:
            DataFrame with daily sales
        """
        if df.empty:
            return pd.DataFrame()
        
        df = df.copy()
        df['date'] = df['timestamp'].dt.date
        
        daily = df.groupby(['item_id', 'quality', 'location', 'date']).agg({
            'item_count': 'sum',
            'avg_price': 'mean'
        }).reset_index()
        
        daily.columns = ['item_id', 'quality', 'location', 'date', 'sold', 'avg_price']
        
        return daily
    
    def calculate_price_trend(
        self, 
        df: pd.DataFrame, 
        item_id: str,
        quality: int = 1,
        location: str = "Black Market"
    ) -> dict:
        """
        Calculate price trend for an item
        
        Args:
            df: DataFrame with history data
            item_id: Item to analyze
            quality: Quality level
            location: City
        
        Returns:
            Dict with trend info
        """
        if df.empty:
            return {"trend": "unknown", "change_pct": 0}
        
        item_df = df[
            (df['item_id'] == item_id) & 
            (df['quality'] == quality) &
            (df['location'] == location)
        ].copy()
        
        if item_df.empty or len(item_df) < 2:
            return {"trend": "unknown", "change_pct": 0}
        
        item_df = item_df.sort_values('timestamp')
        
        # Compare first half vs second half average
        mid = len(item_df) // 2
        first_half_avg = item_df.iloc[:mid]['avg_price'].mean()
        second_half_avg = item_df.iloc[mid:]['avg_price'].mean()
        
        if first_half_avg == 0:
            return {"trend": "unknown", "change_pct": 0}
        
        change_pct = ((second_half_avg - first_half_avg) / first_half_avg) * 100
        
        if change_pct > 5:
            trend = "rising"
        elif change_pct < -5:
            trend = "falling"
        else:
            trend = "stable"
        
        return {
            "trend": trend,
            "change_pct": round(change_pct, 1),
            "first_avg": round(first_half_avg, 0),
            "second_avg": round(second_half_avg, 0)
        }
    
    def get_volume_ranking(
        self, 
        summary_df: pd.DataFrame, 
        location: str = "Black Market",
        top_n: int = 50
    ) -> pd.DataFrame:
        """
        Rank items by sales volume
        
        Args:
            summary_df: Sales summary DataFrame
            location: Filter by location
            top_n: Number of top items to return
        
        Returns:
            DataFrame with top items by volume
        """
        if summary_df.empty:
            return pd.DataFrame()
        
        df = summary_df[summary_df['location'] == location].copy()
        
        # Aggregate across qualities
        ranking = df.groupby('item_id').agg({
            'total_sold': 'sum',
            'avg_price': 'mean'
        }).reset_index()
        
        ranking = ranking.sort_values('total_sold', ascending=False)
        ranking = ranking.head(top_n)
        
        return ranking
