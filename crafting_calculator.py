"""
Crafting Calculator for Albion Online Price Monitor
Calculates crafting costs and profitability with Buy vs Craft analysis
"""

import pandas as pd
from typing import Optional
from functools import lru_cache


# Resource item IDs and their base names
RESOURCE_TYPES = {
    "METALBAR": "Слиток",
    "PLANKS": "Доска", 
    "LEATHER": "Кожа",
    "CLOTH": "Ткань",
    "STONEBLOCK": "Каменный блок"
}


class CraftingCalculator:
    """Calculate crafting costs and profitability"""
    
    # Focus return rates
    RETURN_RATE_NO_FOCUS = 0.153  # ~15.3% without focus (specialization assumed)
    RETURN_RATE_WITH_FOCUS = 0.369  # ~36.9% with focus
    
    # Tax rates
    SETUP_FEE = 0.025  # 2.5%
    TAX_PREMIUM = 0.04  # 4%
    TAX_NORMAL = 0.08  # 8%
    
    # Crafting station fees (average)
    CRAFTING_FEE_RATE = 0.03  # ~3% average
    
    def __init__(self, api=None):
        self.api = api
        self._craft_cache = {}
        self._price_cache = {}
    
    def get_resource_id(self, item_id: str) -> str:
        """
        Get the primary resource ID for an item based on its type
        E.g., T4_ARMOR_PLATE_SET1 -> T4_METALBAR
        """
        tier = item_id.split('_')[0]  # T4, T5, etc.
        
        # Determine resource type from item
        if 'PLATE' in item_id or 'SWORD' in item_id or 'AXE' in item_id or 'MACE' in item_id:
            return f"{tier}_METALBAR"
        elif 'LEATHER' in item_id or 'BOW' in item_id or 'DAGGER' in item_id or 'SPEAR' in item_id:
            return f"{tier}_LEATHER"
        elif 'CLOTH' in item_id or 'STAFF' in item_id or 'BOOK' in item_id:
            return f"{tier}_CLOTH"
        else:
            return f"{tier}_METALBAR"  # Default
    
    def get_resource_count(self, item_id: str) -> int:
        """
        Get resource count needed for item
        Based on Albion crafting standards
        """
        # Armor pieces
        if any(x in item_id for x in ['HEAD', 'SHOES']):
            return 8
        elif 'ARMOR' in item_id:
            return 16
        # Weapons
        elif '2H_' in item_id:  # Two-handed
            return 20
        elif 'MAIN_' in item_id:  # One-handed
            return 12
        elif 'OFF_' in item_id:  # Off-hand
            return 8
        else:
            return 16  # Default
    
    def estimate_crafting_cost(
        self, 
        item_id: str,
        resource_price: float,
        use_focus: bool = True
    ) -> dict:
        """
        Estimate crafting cost without API call
        Fast estimation based on item type
        """
        resource_count = self.get_resource_count(item_id)
        
        # Return rate reduces effective resource cost
        return_rate = self.RETURN_RATE_WITH_FOCUS if use_focus else self.RETURN_RATE_NO_FOCUS
        effective_count = resource_count * (1 - return_rate)
        
        # Resource cost
        resource_cost = effective_count * resource_price
        
        # Crafting fee (approximation)
        crafting_fee = resource_cost * self.CRAFTING_FEE_RATE
        
        total_cost = resource_cost + crafting_fee
        
        return {
            "item_id": item_id,
            "resource_count": resource_count,
            "effective_count": round(effective_count, 1),
            "resource_price": resource_price,
            "crafting_fee": round(crafting_fee, 0),
            "total_cost": round(total_cost, 0),
            "use_focus": use_focus
        }
    
    def calculate_trade_profit(
        self,
        buy_price: float,
        sell_price: float,
        premium: bool = True
    ) -> dict:
        """
        Calculate profit from buying and reselling (no crafting)
        Buy in city -> Sell on Black Market
        """
        if buy_price <= 0 or sell_price <= 0:
            return {"profit": 0, "profit_pct": 0, "viable": False}
        
        tax_rate = self.TAX_PREMIUM if premium else self.TAX_NORMAL
        
        # Cost = buy price + setup fee
        total_cost = buy_price * (1 + self.SETUP_FEE)
        
        # Revenue = sell price - tax
        net_revenue = sell_price * (1 - tax_rate)
        
        profit = net_revenue - total_cost
        profit_pct = (profit / total_cost) * 100 if total_cost > 0 else 0
        
        return {
            "profit": round(profit, 0),
            "profit_pct": round(profit_pct, 1),
            "cost": round(total_cost, 0),
            "revenue": round(net_revenue, 0),
            "viable": profit > 0,
            "method": "trade"
        }
    
    def calculate_craft_profit(
        self,
        crafting_cost: float,
        sell_price: float,
        premium: bool = True
    ) -> dict:
        """
        Calculate profit from crafting
        Craft item -> Sell on Black Market
        """
        if crafting_cost <= 0 or sell_price <= 0:
            return {"profit": 0, "profit_pct": 0, "viable": False}
        
        tax_rate = self.TAX_PREMIUM if premium else self.TAX_NORMAL
        
        # Cost = crafting cost + setup fee
        total_cost = crafting_cost * (1 + self.SETUP_FEE)
        
        # Revenue = sell price - tax
        net_revenue = sell_price * (1 - tax_rate)
        
        profit = net_revenue - total_cost
        profit_pct = (profit / total_cost) * 100 if total_cost > 0 else 0
        
        return {
            "profit": round(profit, 0),
            "profit_pct": round(profit_pct, 1),
            "cost": round(total_cost, 0),
            "revenue": round(net_revenue, 0),
            "viable": profit > 0,
            "method": "craft"
        }
    
    def analyze_item(
        self,
        item_id: str,
        bm_price: float,
        city_price: float,
        resource_price: float,
        daily_sales: float,
        use_focus: bool = True,
        premium: bool = True
    ) -> dict:
        """
        Full analysis: compare trading vs crafting
        Returns the best strategy
        """
        # Option 1: Buy and resell
        trade_result = self.calculate_trade_profit(city_price, bm_price, premium)
        
        # Option 2: Craft and sell
        craft_data = self.estimate_crafting_cost(item_id, resource_price, use_focus)
        craft_result = self.calculate_craft_profit(craft_data['total_cost'], bm_price, premium)
        
        # Determine best strategy
        best_method = "none"
        best_profit = 0
        best_profit_pct = 0
        
        if trade_result['viable'] and craft_result['viable']:
            if trade_result['profit_pct'] > craft_result['profit_pct']:
                best_method = "trade"
                best_profit = trade_result['profit']
                best_profit_pct = trade_result['profit_pct']
            else:
                best_method = "craft"
                best_profit = craft_result['profit']
                best_profit_pct = craft_result['profit_pct']
        elif trade_result['viable']:
            best_method = "trade"
            best_profit = trade_result['profit']
            best_profit_pct = trade_result['profit_pct']
        elif craft_result['viable']:
            best_method = "craft"
            best_profit = craft_result['profit']
            best_profit_pct = craft_result['profit_pct']
        
        # Calculate score: profit * volume (considering daily turnover)
        score = best_profit * max(daily_sales, 1)
        
        return {
            "item_id": item_id,
            "bm_price": bm_price,
            "city_price": city_price,
            "crafting_cost": craft_data['total_cost'],
            "trade_profit": trade_result['profit'],
            "trade_pct": trade_result['profit_pct'],
            "craft_profit": craft_result['profit'],
            "craft_pct": craft_result['profit_pct'],
            "best_method": best_method,
            "best_profit": best_profit,
            "best_profit_pct": best_profit_pct,
            "daily_sales": daily_sales,
            "score": round(score, 0)
        }
    
    def batch_analyze(
        self,
        items_data: list[dict],
        use_focus: bool = True,
        premium: bool = True,
        min_profit_pct: float = 5.0
    ) -> pd.DataFrame:
        """
        Batch analyze multiple items efficiently
        
        Args:
            items_data: List of dicts with keys:
                - item_id, bm_price, city_price, resource_price, daily_sales
            use_focus: Use crafting focus
            premium: Premium status
            min_profit_pct: Minimum profit % to include
        
        Returns:
            DataFrame with ranked items
        """
        results = []
        
        for item in items_data:
            result = self.analyze_item(
                item['item_id'],
                item.get('bm_price', 0),
                item.get('city_price', 0),
                item.get('resource_price', 0),
                item.get('daily_sales', 0),
                use_focus,
                premium
            )
            
            # Filter by min profit
            if result['best_profit_pct'] >= min_profit_pct:
                results.append(result)
        
        if not results:
            return pd.DataFrame()
        
        df = pd.DataFrame(results)
        df = df.sort_values('score', ascending=False)
        
        return df


def get_tier_resources(tiers: list = None) -> list[str]:
    """Get list of resource IDs for given tiers"""
    tiers = tiers or ['T4', 'T5', 'T6', 'T7', 'T8']
    resources = []
    for tier in tiers:
        resources.extend([
            f'{tier}_METALBAR',
            f'{tier}_LEATHER',
            f'{tier}_CLOTH',
            f'{tier}_PLANKS'
        ])
    return resources
