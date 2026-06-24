"""
Advanced Crafting Calculator for Albion Online
Calculates optimal crafting strategies with bank inventory management
Supports: Material refining (Ore->Bar, Hide->Leather, etc.) and Item crafting
"""

import json
import pandas as pd
from dataclasses import dataclass, asdict
from typing import Optional, Dict, List, Tuple
from enum import Enum
from pathlib import Path


class CraftingLocation(Enum):
    """Where crafting is performed"""
    ISLAND = "island"
    NON_PROF_CITY = "non_prof_city"
    PROF_CITY = "prof_city"


class PremiumStatus(Enum):
    """Premium subscription status"""
    NO_PREMIUM = 0
    PREMIUM = 1


@dataclass
class BankInventory:
    """Player's bank inventory"""
    # Raw materials (сырьё)
    raw_ore: Dict[str, int] = None      # T4_ORE, T5_ORE, etc.
    raw_hide: Dict[str, int] = None     # T4_HIDE, T5_HIDE, etc.
    raw_fiber: Dict[str, int] = None    # T4_FIBER, T5_FIBER, etc.
    raw_wood: Dict[str, int] = None     # T4_WOOD, T5_WOOD, etc.
    raw_rock: Dict[str, int] = None     # T4_ROCK, T5_ROCK, etc.
    
    # Refined materials (обработанные)
    metal_bars: Dict[str, int] = None   # T4_METALBAR, T5_METALBAR, etc.
    leather: Dict[str, int] = None      # T4_LEATHER, T5_LEATHER, etc.
    cloth: Dict[str, int] = None        # T4_CLOTH, T5_CLOTH, etc.
    planks: Dict[str, int] = None       # T4_PLANKS, T5_PLANKS, etc.
    stone_blocks: Dict[str, int] = None # T4_STONEBLOCK, T5_STONEBLOCK, etc.
    
    # Finished items (готовые предметы)
    items: Dict[str, int] = None
    
    def __post_init__(self):
        for attr in ['raw_ore', 'raw_hide', 'raw_fiber', 'raw_wood', 'raw_rock',
                     'metal_bars', 'leather', 'cloth', 'planks', 'stone_blocks', 'items']:
            if getattr(self, attr) is None:
                setattr(self, attr, {})
    
    def get_raw_count(self, item_id: str) -> int:
        """Get count of raw material"""
        if "_ORE" in item_id:
            return self.raw_ore.get(item_id, 0)
        elif "_HIDE" in item_id:
            return self.raw_hide.get(item_id, 0)
        elif "_FIBER" in item_id:
            return self.raw_fiber.get(item_id, 0)
        elif "_WOOD" in item_id:
            return self.raw_wood.get(item_id, 0)
        elif "_ROCK" in item_id:
            return self.raw_rock.get(item_id, 0)
        return 0
    
    def get_refined_count(self, item_id: str) -> int:
        """Get count of refined material"""
        if "_METALBAR" in item_id:
            return self.metal_bars.get(item_id, 0)
        elif "_LEATHER" in item_id:
            return self.leather.get(item_id, 0)
        elif "_CLOTH" in item_id:
            return self.cloth.get(item_id, 0)
        elif "_PLANKS" in item_id:
            return self.planks.get(item_id, 0)
        elif "_STONEBLOCK" in item_id:
            return self.stone_blocks.get(item_id, 0)
        return 0
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'BankInventory':
        return cls(**data)


@dataclass
class CraftingParameters:
    """Crafting calculation parameters"""
    # Location
    location: CraftingLocation = CraftingLocation.PROF_CITY
    
    # Player status
    has_premium: bool = True
    use_focus: bool = True
    
    # Specialization levels (0-400)
    refining_spec: int = 100  # Specialization for refining
    crafting_spec: int = 100  # Specialization for item crafting
    
    # Activity bonuses (0-150 typically)
    refining_activity: int = 50
    crafting_activity: int = 50
    
    # City-specific
    is_professional_city: bool = True  # Crafting in city with bonus
    
    # Taxes and fees
    setup_fee: float = 0.025  # 2.5%
    tax_premium: float = 0.04  # 4%
    tax_normal: float = 0.08  # 8%
    
    # Station usage fee (varies by city/station owner)
    station_usage_fee: float = 0.10  # 10% - adjustable based on station
    
    # Refined material ratios (base Albion values)
    # T2-T3: 1:1, T4: 2:1, T5: 2:1, T6: 3:1, T7: 4:1, T8: 5:1
    REFINE_RATIOS = {
        "T2": 1, "T3": 1, "T4": 2, "T5": 2, "T6": 3, "T7": 4, "T8": 5
    }


class AdvancedCraftingCalculator:
    """
    Advanced crafting calculator with full Albion Online mechanics
    """
    
    # Base return rates for refining
    BASE_RETURN_RATE_NO_FOCUS = 0.152  # 15.2% base
    BASE_RETURN_RATE_WITH_FOCUS = 0.448  # 44.8% with focus
    
    # City bonus for professional city
    CITY_BONUS_RETURN = 0.10  # +10% return rate
    
    # Setup fee
    SETUP_FEE = 0.025  # 2.5%
    
    # Taxes
    TAX_PREMIUM = 0.04
    TAX_NORMAL = 0.08
    
    # Resource type mapping
    RAW_TO_REFINED = {
        "_ORE": "_METALBAR",
        "_HIDE": "_LEATHER",
        "_FIBER": "_CLOTH",
        "_WOOD": "_PLANKS",
        "_ROCK": "_STONEBLOCK"
    }
    
    REFINED_TO_RAW = {v: k for k, v in RAW_TO_REFINED.items()}
    
    # Tier refine ratios
    REFINE_RATIOS = {
        "T2": 1, "T3": 1, "T4": 2, "T5": 2, "T6": 3, "T7": 4, "T8": 5
    }
    
    def __init__(self, inventory: Optional[BankInventory] = None, 
                 params: Optional[CraftingParameters] = None):
        self.inventory = inventory or BankInventory()
        self.params = params or CraftingParameters()
        self._price_cache = {}
    
    def get_return_rate(self, use_focus: bool = None, 
                       location: CraftingLocation = None) -> float:
        """
        Calculate effective return rate based on:
        - Focus usage
        - Location (island vs city vs prof city)
        - Specialization
        - Activity bonus
        """
        if use_focus is None:
            use_focus = self.params.use_focus
        if location is None:
            location = self.params.location
        
        # Base rate
        if use_focus:
            base_rate = self.BASE_RETURN_RATE_WITH_FOCUS
        else:
            base_rate = self.BASE_RETURN_RATE_NO_FOCUS
        
        # Location bonus
        if location == CraftingLocation.PROF_CITY:
            base_rate += self.CITY_BONUS_RETURN
        elif location == CraftingLocation.ISLAND:
            # No city bonus on island
            pass
        
        # Specialization bonus (each 100 spec = ~3.9% extra return)
        spec_bonus = (self.params.refining_spec / 100) * 0.039
        base_rate += spec_bonus
        
        # Activity bonus (diminishing returns)
        activity_bonus = min(self.params.refining_activity / 1000, 0.05)
        base_rate += activity_bonus
        
        return min(base_rate, 0.90)  # Cap at 90%
    
    def get_raw_material_id(self, refined_id: str) -> str:
        """Get raw material ID from refined material ID"""
        for raw_suffix, refined_suffix in self.RAW_TO_REFINED.items():
            if refined_suffix in refined_id:
                return refined_id.replace(refined_suffix, raw_suffix)
        return refined_id
    
    def get_refined_material_id(self, raw_id: str) -> str:
        """Get refined material ID from raw material ID"""
        for raw_suffix, refined_suffix in self.RAW_TO_REFINED.items():
            if raw_suffix in raw_id:
                return raw_id.replace(raw_suffix, refined_suffix)
        return raw_id
    
    def get_tier_from_id(self, item_id: str) -> str:
        """Extract tier from item ID (e.g., T4_METALBAR -> T4)"""
        if item_id.startswith("T") and len(item_id) > 1:
            tier_end = 2
            if len(item_id) > 2 and item_id[2].isdigit():
                tier_end = 3
            return item_id[:tier_end]
        return "T4"
    
    def get_refine_ratio(self, item_id: str) -> int:
        """Get refine ratio for item tier"""
        tier = self.get_tier_from_id(item_id)
        return self.REFINE_RATIOS.get(tier, 2)
    
    def calculate_effective_resource_cost(self, 
                                          base_amount: int, 
                                          return_rate: float) -> float:
        """
        Calculate effective resource cost considering return rate
        
        With return rate R, to get 1 output you need:
        input = 1 / (1 + R) resources
        """
        if return_rate >= 1:
            return base_amount * 0.01  # Almost free
        return base_amount / (1 + return_rate)
    
    def analyze_material_crafting(self,
                                  refined_id: str,
                                  raw_price: float,
                                  refined_price: float,
                                  quantity: int = 1,
                                  use_bank_stock: bool = True) -> dict:
        """
        Analyze crafting refined material from raw material
        
        Returns detailed breakdown of:
        - Cost to buy refined vs craft from raw
        - Profit from refining
        - What to buy (raw or refined)
        - Bank stock utilization
        """
        tier = self.get_tier_from_id(refined_id)
        ratio = self.get_refine_ratio(refined_id)
        
        # Check bank stock
        bank_raw = 0
        bank_refined = 0
        if use_bank_stock:
            raw_id = self.get_raw_material_id(refined_id)
            bank_raw = self.inventory.get_raw_count(raw_id)
            bank_refined = self.inventory.get_refined_count(refined_id)
        
        # Calculate return rate
        return_rate = self.get_return_rate()
        
        # Base materials needed for 1 unit (without returns)
        base_materials_per_unit = ratio
        
        # Effective materials needed (with returns)
        effective_materials = self.calculate_effective_resource_cost(
            base_materials_per_unit, return_rate
        )
        
        # --- SCENARIO 1: Buy refined directly ---
        buy_refined_cost = refined_price * quantity
        
        # --- SCENARIO 2: Craft from raw ---
        # Total raw needed for desired quantity
        total_raw_needed = effective_materials * quantity
        
        # Use bank stock if available
        raw_from_bank = min(bank_raw, total_raw_needed)
        raw_to_buy = total_raw_needed - raw_from_bank
        
        # Cost of raw materials
        raw_cost = raw_to_buy * raw_price
        
        # Setup fee for crafting (based on output value)
        setup_cost = (refined_price * quantity) * self.SETUP_FEE
        
        # Station usage fee
        station_cost = raw_cost * self.params.station_usage_fee
        
        # Total craft cost
        total_craft_cost = raw_cost + setup_cost + station_cost
        
        # --- SCENARIO 3: Use bank refined stock ---
        refined_from_bank = min(bank_refined, quantity)
        refined_to_buy = quantity - refined_from_bank
        mixed_cost = refined_to_buy * refined_price
        
        # --- Determine best option ---
        options = [
            ("buy_refined", buy_refined_cost, refined_price),
            ("craft_from_raw", total_craft_cost, total_craft_cost / quantity if quantity > 0 else 0),
            ("use_bank", mixed_cost, mixed_cost / quantity if quantity > 0 else 0),
        ]
        
        # Sort by cost
        options.sort(key=lambda x: x[1])
        best_method, best_cost, unit_cost = options[0]
        
        # Calculate profit if selling
        tax_rate = self.TAX_PREMIUM if self.params.has_premium else self.TAX_NORMAL
        revenue = refined_price * quantity * (1 - tax_rate)
        profit = revenue - best_cost
        profit_pct = (profit / best_cost * 100) if best_cost > 0 else 0
        
        return {
            "refined_id": refined_id,
            "tier": tier,
            "quantity": quantity,
            "ratio": ratio,
            "return_rate": return_rate,
            "bank_raw_stock": bank_raw,
            "bank_refined_stock": bank_refined,
            
            # Costs
            "buy_refined_cost": round(buy_refined_cost, 0),
            "craft_cost": round(total_craft_cost, 0),
            "use_bank_cost": round(mixed_cost, 0),
            
            # Breakdown
            "raw_needed": round(total_raw_needed, 1),
            "raw_from_bank": round(raw_from_bank, 1),
            "raw_to_buy": round(raw_to_buy, 1),
            "setup_cost": round(setup_cost, 0),
            "station_cost": round(station_cost, 0),
            
            # Recommendation
            "best_method": best_method,
            "best_cost": round(best_cost, 0),
            "unit_cost": round(unit_cost, 0),
            "profit": round(profit, 0),
            "profit_pct": round(profit_pct, 1),
            
            # Comparison
            "savings_vs_buy": round(buy_refined_cost - best_cost, 0),
        }
    
    def get_item_resource_requirements(self, item_id: str) -> List[Tuple[str, int]]:
        """
        Get resource requirements for crafting an item
        Returns list of (resource_id, quantity) tuples
        """
        tier = self.get_tier_from_id(item_id)
        
        # Determine resource type based on item
        if 'PLATE' in item_id or 'SWORD' in item_id or 'AXE' in item_id or 'MACE' in item_id:
            resource_type = f"{tier}_METALBAR"
        elif 'LEATHER' in item_id or 'BOW' in item_id or 'DAGGER' in item_id or 'SPEAR' in item_id:
            resource_type = f"{tier}_LEATHER"
        elif 'CLOTH' in item_id or 'STAFF' in item_id or 'BOOK' in item_id:
            resource_type = f"{tier}_CLOTH"
        else:
            resource_type = f"{tier}_METALBAR"
        
        # Determine quantity based on slot
        if 'HEAD' in item_id or 'SHOES' in item_id:
            quantity = 8
        elif 'ARMOR' in item_id:
            quantity = 16
        elif '2H_' in item_id:
            quantity = 20
        elif 'MAIN_' in item_id:
            quantity = 12
        elif 'OFF_' in item_id:
            quantity = 8
        elif 'BAG' in item_id or 'CAPE' in item_id:
            quantity = 8
        else:
            quantity = 16
        
        return [(resource_type, quantity)]
    
    def analyze_item_crafting(self,
                              item_id: str,
                              item_price: float,
                              resource_prices: Dict[str, float],
                              quantity: int = 1,
                              use_bank_stock: bool = True) -> dict:
        """
        Analyze crafting an item vs buying it
        
        Similar structure to material analysis but for finished items
        """
        requirements = self.get_item_resource_requirements(item_id)
        
        # Get return rate for item crafting
        if self.params.use_focus:
            return_rate = 0.369  # 36.9% with focus
        else:
            return_rate = 0.153  # 15.3% without focus
        
        # Add specialization bonus
        spec_bonus = (self.params.crafting_spec / 100) * 0.039
        return_rate += spec_bonus
        return_rate = min(return_rate, 0.90)
        
        # --- SCENARIO 1: Buy item directly ---
        tax_rate = self.TAX_PREMIUM if self.params.has_premium else self.TAX_NORMAL
        buy_cost = item_price * quantity
        
        # --- SCENARIO 2: Craft item ---
        total_resource_cost = 0
        resource_breakdown = []
        
        for resource_id, base_qty in requirements:
            # Effective quantity with returns
            effective_qty = self.calculate_effective_resource_cost(base_qty, return_rate) * quantity
            
            # Check bank stock
            bank_stock = 0
            if use_bank_stock:
                bank_stock = self.inventory.get_refined_count(resource_id)
            
            from_bank = min(bank_stock, effective_qty)
            to_buy = effective_qty - from_bank
            
            resource_price = resource_prices.get(resource_id, 0)
            cost = to_buy * resource_price
            
            total_resource_cost += cost
            resource_breakdown.append({
                "resource_id": resource_id,
                "base_qty": base_qty,
                "effective_qty": round(effective_qty, 1),
                "from_bank": round(from_bank, 1),
                "to_buy": round(to_buy, 1),
                "unit_price": resource_price,
                "cost": round(cost, 0)
            })
        
        # Setup fee
        setup_cost = item_price * quantity * self.SETUP_FEE
        
        # Station fee
        station_cost = total_resource_cost * self.params.station_usage_fee
        
        total_craft_cost = total_resource_cost + setup_cost + station_cost
        
        # --- Determine best option ---
        if total_craft_cost < buy_cost:
            best_method = "craft"
            best_cost = total_craft_cost
            savings = buy_cost - total_craft_cost
        else:
            best_method = "buy"
            best_cost = buy_cost
            savings = 0
        
        # Calculate profit if selling
        sell_revenue = item_price * quantity * (1 - tax_rate)
        profit = sell_revenue - best_cost
        profit_pct = (profit / best_cost * 100) if best_cost > 0 else 0
        
        return {
            "item_id": item_id,
            "quantity": quantity,
            "return_rate": return_rate,
            "best_method": best_method,
            
            # Costs
            "buy_cost": round(buy_cost, 0),
            "craft_cost": round(total_craft_cost, 0),
            "best_cost": round(best_cost, 0),
            
            # Breakdown
            "resources": resource_breakdown,
            "setup_cost": round(setup_cost, 0),
            "station_cost": round(station_cost, 0),
            
            # Profit
            "profit": round(profit, 0),
            "profit_pct": round(profit_pct, 1),
            "savings_vs_buy": round(savings, 0),
        }
    
    def batch_analyze_materials(self,
                                price_data: pd.DataFrame,
                                tiers: List[str] = None,
                                materials: List[str] = None) -> pd.DataFrame:
        """
        Batch analyze all materials for given tiers
        
        Args:
            price_data: DataFrame with columns: item_id, city, sell_price_min
            tiers: List of tiers to analyze ["T4", "T5", "T6", "T7", "T8"]
            materials: List of material types ["METALBAR", "LEATHER", "CLOTH", "PLANKS"]
        """
        if tiers is None:
            tiers = ["T4", "T5", "T6", "T7", "T8"]
        if materials is None:
            materials = ["METALBAR", "LEATHER", "CLOTH", "PLANKS", "STONEBLOCK"]
        
        results = []
        
        for tier in tiers:
            for material in materials:
                refined_id = f"{tier}_{material}"
                raw_suffix = self.REFINED_TO_RAW.get(f"_{material}", "")
                raw_id = f"{tier}{raw_suffix}"
                
                # Get prices from data
                refined_price = self._get_price_from_data(price_data, refined_id)
                raw_price = self._get_price_from_data(price_data, raw_id)
                
                if refined_price <= 0 or raw_price <= 0:
                    continue
                
                analysis = self.analyze_material_crafting(
                    refined_id, raw_price, refined_price, quantity=1
                )
                results.append(analysis)
        
        return pd.DataFrame(results)
    
    def _get_price_from_data(self, df: pd.DataFrame, item_id: str) -> float:
        """Extract price from DataFrame"""
        if df.empty:
            return 0
        
        # Try exact match first
        mask = df['item_id'] == item_id
        if mask.any():
            price = df.loc[mask, 'sell_price_min'].iloc[0]
            return price if pd.notna(price) and price > 0 else 0
        
        return 0
    
    def generate_shopping_list(self, 
                               analyses: List[dict],
                               target_quantities: Dict[str, int] = None) -> dict:
        """
        Generate optimized shopping list based on multiple analyses
        
        Returns what to buy where for optimal crafting
        """
        shopping_list = {
            "buy_raw": {},      # item_id -> quantity
            "buy_refined": {},  # item_id -> quantity
            "use_from_bank": {}, # item_id -> quantity
            "total_estimated_cost": 0
        }
        
        for analysis in analyses:
            item_id = analysis.get("refined_id") or analysis.get("item_id")
            method = analysis.get("best_method")
            
            if method == "buy_refined":
                shopping_list["buy_refined"][item_id] = analysis.get("quantity", 1)
            elif method == "craft_from_raw":
                raw_id = self.get_raw_material_id(item_id)
                raw_to_buy = analysis.get("raw_to_buy", 0)
                if raw_to_buy > 0:
                    shopping_list["buy_raw"][raw_id] = shopping_list["buy_raw"].get(raw_id, 0) + raw_to_buy
            elif method == "use_bank":
                shopping_list["use_from_bank"][item_id] = analysis.get("quantity", 1)
            
            shopping_list["total_estimated_cost"] += analysis.get("best_cost", 0)
        
        return shopping_list


class BankInventoryManager:
    """Manages bank inventory persistence"""
    
    INVENTORY_FILE = Path(__file__).parent / "bank_inventory.json"
    
    @classmethod
    def load(cls) -> BankInventory:
        """Load inventory from file"""
        try:
            if cls.INVENTORY_FILE.exists():
                with open(cls.INVENTORY_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return BankInventory.from_dict(data)
        except Exception as e:
            print(f"Error loading inventory: {e}")
        return BankInventory()
    
    @classmethod
    def save(cls, inventory: BankInventory):
        """Save inventory to file"""
        try:
            with open(cls.INVENTORY_FILE, 'w', encoding='utf-8') as f:
                json.dump(inventory.to_dict(), f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving inventory: {e}")
            return False


# Convenience functions for UI integration
def get_material_types() -> List[Tuple[str, str, str]]:
    """Get list of material types with translations"""
    return [
        ("METALBAR", "Слиток", "T4_METALBAR"),
        ("LEATHER", "Кожа", "T4_LEATHER"),
        ("CLOTH", "Ткань", "T4_CLOTH"),
        ("PLANKS", "Доски", "T4_PLANKS"),
        ("STONEBLOCK", "Каменный блок", "T4_STONEBLOCK"),
    ]


def get_raw_types() -> List[Tuple[str, str, str]]:
    """Get list of raw material types with translations"""
    return [
        ("ORE", "Руда", "T4_ORE"),
        ("HIDE", "Шкура", "T4_HIDE"),
        ("FIBER", "Волокно", "T4_FIBER"),
        ("WOOD", "Древесина", "T4_WOOD"),
        ("ROCK", "Камень", "T4_ROCK"),
    ]


def format_crafting_result(result: dict) -> str:
    """Format crafting analysis result for display"""
    lines = []
    
    item_id = result.get("refined_id") or result.get("item_id")
    lines.append(f"📦 {item_id}")
    lines.append("-" * 40)
    
    method = result.get("best_method", "")
    if method == "buy_refined":
        lines.append("✅ Рекомендация: КУПИТЬ готовый материал")
    elif method == "craft_from_raw":
        lines.append("🔨 Рекомендация: СКРАФТИТЬ из сырья")
        lines.append(f"   Нужно сырья: {result.get('raw_to_buy', 0):.1f}")
    elif method == "use_bank":
        lines.append("📦 Использовать из БАНКА")
    
    lines.append(f"💰 Лучшая стоимость: {result.get('best_cost', 0):,.0f} серебра")
    lines.append(f"📈 Прибыль: {result.get('profit', 0):+,.0f} ({result.get('profit_pct', 0):+.1f}%)")
    
    return "\n".join(lines)


if __name__ == "__main__":
    # Test
    print("Testing Advanced Crafting Calculator...")
    
    # Create sample inventory
    inv = BankInventory()
    inv.raw_ore = {"T4_ORE": 100, "T5_ORE": 50}
    inv.metal_bars = {"T4_METALBAR": 20}
    
    # Create calculator
    params = CraftingParameters(
        location=CraftingLocation.PROF_CITY,
        has_premium=True,
        use_focus=True,
        refining_spec=100
    )
    
    calc = AdvancedCraftingCalculator(inv, params)
    
    # Test material analysis
    result = calc.analyze_material_crafting(
        "T4_METALBAR",
        raw_price=50,
        refined_price=150,
        quantity=10
    )
    
    print("\nMaterial Analysis Result:")
    print(format_crafting_result(result))
