"""
Price Predictor for Albion Online
Uses XGBoost to predict future prices
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

try:
    from xgboost import XGBRegressor
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False

try:
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False


class PricePredictor:
    """ML-based price prediction for Albion items"""
    
    def __init__(self):
        self.model = None
        self.is_trained = False
        self.feature_columns = []
        
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare features for ML model
        
        Args:
            df: DataFrame with columns [timestamp, avg_price, item_count]
        
        Returns:
            DataFrame with features
        """
        if df.empty:
            return pd.DataFrame()
        
        df = df.copy()
        df = df.sort_values('timestamp')
        
        # Time features
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['day_of_month'] = df['timestamp'].dt.day
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
        
        # Lag features (previous prices)
        for lag in [1, 3, 6, 12, 24]:
            df[f'price_lag_{lag}'] = df['avg_price'].shift(lag)
            df[f'volume_lag_{lag}'] = df['item_count'].shift(lag)
        
        # Rolling statistics
        for window in [6, 12, 24, 48]:
            df[f'price_ma_{window}'] = df['avg_price'].rolling(window=window).mean()
            df[f'price_std_{window}'] = df['avg_price'].rolling(window=window).std()
            df[f'volume_ma_{window}'] = df['item_count'].rolling(window=window).mean()
        
        # Price change features
        df['price_change_1h'] = df['avg_price'].pct_change(1)
        df['price_change_6h'] = df['avg_price'].pct_change(6)
        df['price_change_24h'] = df['avg_price'].pct_change(24)
        
        # Drop rows with NaN from lag features
        df = df.dropna()
        
        return df
    
    def train(
        self, 
        df: pd.DataFrame,
        target_col: str = 'avg_price'
    ) -> dict:
        """
        Train the prediction model
        
        Args:
            df: DataFrame with historical data
            target_col: Column to predict
        
        Returns:
            Dict with training metrics
        """
        if not XGBOOST_AVAILABLE or not SKLEARN_AVAILABLE:
            return {"error": "Required libraries not installed"}
        
        if df.empty or len(df) < 100:
            return {"error": "Not enough data for training"}
        
        # Prepare features
        df_features = self.prepare_features(df)
        
        if df_features.empty:
            return {"error": "Failed to prepare features"}
        
        # Feature columns
        self.feature_columns = [
            col for col in df_features.columns 
            if col not in ['timestamp', 'avg_price', 'item_count', 'item_id', 'location', 'quality']
        ]
        
        X = df_features[self.feature_columns]
        y = df_features[target_col]
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, shuffle=False
        )
        
        # Train model
        self.model = XGBRegressor(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            random_state=42,
            verbosity=0
        )
        
        self.model.fit(X_train, y_train)
        self.is_trained = True
        
        # Evaluate
        y_pred = self.model.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mape = np.mean(np.abs((y_test - y_pred) / y_test)) * 100
        
        return {
            "success": True,
            "samples": len(df_features),
            "features": len(self.feature_columns),
            "mae": round(mae, 2),
            "rmse": round(rmse, 2),
            "mape": round(mape, 2)
        }
    
    def predict(
        self, 
        df: pd.DataFrame, 
        hours_ahead: int = 24
    ) -> pd.DataFrame:
        """
        Predict future prices
        
        Args:
            df: DataFrame with recent history
            hours_ahead: How many hours to predict
        
        Returns:
            DataFrame with predictions
        """
        if not self.is_trained or self.model is None:
            return pd.DataFrame()
        
        if df.empty:
            return pd.DataFrame()
        
        df_features = self.prepare_features(df)
        
        if df_features.empty:
            return pd.DataFrame()
        
        predictions = []
        last_row = df_features.iloc[-1:].copy()
        last_timestamp = df_features['timestamp'].max()
        
        for i in range(hours_ahead):
            # Update time features
            new_timestamp = last_timestamp + timedelta(hours=i+1)
            last_row['hour'] = new_timestamp.hour
            last_row['day_of_week'] = new_timestamp.dayofweek
            last_row['day_of_month'] = new_timestamp.day
            last_row['is_weekend'] = 1 if new_timestamp.dayofweek >= 5 else 0
            
            # Predict
            X = last_row[self.feature_columns]
            pred = self.model.predict(X)[0]
            
            predictions.append({
                'timestamp': new_timestamp,
                'predicted_price': round(pred, 0),
                'hours_ahead': i + 1
            })
            
            # Update lag features for next prediction
            # Shift the lag features
            last_row['price_lag_1'] = pred
        
        return pd.DataFrame(predictions)
    
    def get_prediction_with_confidence(
        self, 
        df: pd.DataFrame,
        hours_ahead: int = 24
    ) -> dict:
        """
        Get prediction with confidence interval
        
        Args:
            df: Historical data
            hours_ahead: Hours to predict ahead
        
        Returns:
            Dict with predictions and confidence
        """
        if df.empty:
            return {"error": "No data"}
        
        # Train if not already trained
        if not self.is_trained:
            result = self.train(df)
            if "error" in result:
                return result
        
        # Get predictions
        predictions_df = self.predict(df, hours_ahead)
        
        if predictions_df.empty:
            return {"error": "Prediction failed"}
        
        # Calculate confidence based on historical volatility
        df_features = self.prepare_features(df)
        if not df_features.empty and 'price_std_24' in df_features.columns:
            volatility = df_features['price_std_24'].iloc[-1]
        else:
            volatility = df['avg_price'].std() if not df.empty else 0
        
        # Current price
        current_price = df['avg_price'].iloc[-1] if not df.empty else 0
        
        # Final prediction (24h ahead)
        final_pred = predictions_df.iloc[-1]['predicted_price']
        
        # Confidence interval (approximate)
        confidence_low = final_pred - 2 * volatility
        confidence_high = final_pred + 2 * volatility
        
        # Trend
        price_change = ((final_pred - current_price) / current_price) * 100 if current_price > 0 else 0
        
        if price_change > 5:
            trend = "rising"
            recommendation = "ПРОДАТЬ СЕЙЧАС"
        elif price_change < -5:
            trend = "falling"
            recommendation = "ПОДОЖДАТЬ"
        else:
            trend = "stable"
            recommendation = "НЕЙТРАЛЬНО"
        
        return {
            "current_price": round(current_price, 0),
            "predicted_price": round(final_pred, 0),
            "confidence_low": round(max(0, confidence_low), 0),
            "confidence_high": round(confidence_high, 0),
            "price_change_pct": round(price_change, 1),
            "trend": trend,
            "recommendation": recommendation,
            "predictions": predictions_df.to_dict('records')
        }


class SimplePricePredictor:
    """
    Simple fallback predictor using moving averages
    Used when XGBoost/sklearn not installed
    """
    
    def predict_simple(self, df: pd.DataFrame, hours_ahead: int = 24) -> dict:
        """
        Simple prediction based on moving average and trend
        
        Args:
            df: Historical price data
            hours_ahead: Hours to predict
        
        Returns:
            Prediction dict
        """
        if df.empty:
            return {"error": "No data"}
        
        # Sort by time
        df = df.sort_values('timestamp')
        
        # Current price
        current_price = df['avg_price'].iloc[-1]
        
        # Calculate trend from last 24 hours vs previous 24 hours
        if len(df) >= 48:
            recent_avg = df.iloc[-24:]['avg_price'].mean()
            older_avg = df.iloc[-48:-24]['avg_price'].mean()
            trend_pct = ((recent_avg - older_avg) / older_avg) * 100 if older_avg > 0 else 0
        else:
            trend_pct = 0
        
        # Simple linear projection
        predicted_price = current_price * (1 + trend_pct / 100 * (hours_ahead / 24))
        
        # Volatility (standard deviation)
        volatility = df['avg_price'].std()
        
        # Trend classification
        if trend_pct > 5:
            trend = "rising"
            recommendation = "ПРОДАТЬ СЕЙЧАС"
        elif trend_pct < -5:
            trend = "falling" 
            recommendation = "ПОДОЖДАТЬ"
        else:
            trend = "stable"
            recommendation = "НЕЙТРАЛЬНО"
        
        return {
            "current_price": round(current_price, 0),
            "predicted_price": round(predicted_price, 0),
            "confidence_low": round(max(0, predicted_price - 2 * volatility), 0),
            "confidence_high": round(predicted_price + 2 * volatility, 0),
            "price_change_pct": round(trend_pct, 1),
            "trend": trend,
            "recommendation": recommendation,
            "method": "simple_moving_average"
        }


def get_predictor():
    """Get the best available predictor"""
    if XGBOOST_AVAILABLE and SKLEARN_AVAILABLE:
        return PricePredictor()
    else:
        return SimplePricePredictor()
