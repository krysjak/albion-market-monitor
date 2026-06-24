"""
Albion Online API Client
Handles all API requests to albion-online-data.com
"""

import requests
from typing import Optional
from datetime import datetime
import time


class AlbionAPI:
    """Client for Albion Online Data API"""
    
    BASE_URL = "https://www.albion-online-data.com/api/v2/stats"
    ICON_URL = "https://render.albiononline.com/v1/item/{item_id}.png"
    
    CITIES = [
        "Caerleon",
        "Bridgewatch", 
        "Fort Sterling",
        "Lymhurst",
        "Martlock",
        "Thetford",
        "Black Market"
    ]
    
    QUALITIES = [1, 2, 3]  # Normal, Good, Outstanding
    
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "AlbionPriceMonitor/1.0",
            "Accept": "application/json"
        })
    
    def get_prices(
        self, 
        items: list[str], 
        cities: Optional[list[str]] = None,
        qualities: Optional[list[int]] = None
    ) -> list[dict]:
        """
        Fetch current prices for items (with batching for large requests)
        
        Args:
            items: List of item IDs (e.g., ['T4_HEAD_PLATE_SET1', 'T5_ARMOR_PLATE_SET1'])
            cities: List of cities to query (default: all cities)
            qualities: List of quality levels (default: [1, 2, 3])
        
        Returns:
            List of price data dictionaries
        """
        if not items:
            return []
        
        cities = cities or self.CITIES
        qualities = qualities or self.QUALITIES
        
        locations_str = ",".join(cities)
        qualities_str = ",".join(map(str, qualities))
        
        # Batch items to avoid 414 URI Too Long error (max ~50 items per request)
        BATCH_SIZE = 50
        RETRY_DELAY = 1.0  # seconds between retries
        BATCH_DELAY = 0.3  # seconds between batches to avoid rate limiting
        MAX_RETRIES = 3
        all_results = []
        
        for i in range(0, len(items), BATCH_SIZE):
            batch = items[i:i + BATCH_SIZE]
            items_str = ",".join(batch)
            
            url = f"{self.BASE_URL}/prices/{items_str}"
            params = {
                "locations": locations_str,
                "qualities": qualities_str
            }
            
            # Retry logic for rate limiting
            for retry in range(MAX_RETRIES):
                try:
                    response = self.session.get(url, params=params, timeout=self.timeout)
                    
                    if response.status_code == 429:
                        # Rate limited - wait and retry
                        wait_time = RETRY_DELAY * (2 ** retry)  # Exponential backoff
                        print(f"Rate limited, waiting {wait_time}s...")
                        time.sleep(wait_time)
                        continue
                    
                    response.raise_for_status()
                    all_results.extend(response.json())
                    break  # Success, exit retry loop
                    
                except requests.RequestException as e:
                    if retry < MAX_RETRIES - 1:
                        time.sleep(RETRY_DELAY)
                    else:
                        print(f"API Error (batch {i//BATCH_SIZE + 1}): {e}")
            
            # Delay between batches to avoid rate limiting
            if i + BATCH_SIZE < len(items):
                time.sleep(BATCH_DELAY)
        
        return all_results
    
    def get_history(
        self,
        item_id: str,
        city: str,
        days: int = 7,
        time_scale: int = 24
    ) -> list[dict]:
        """
        Fetch historical price data
        
        Args:
            item_id: Item ID
            city: City name
            days: Number of days of history
            time_scale: Time scale in hours (1, 6, 24)
        
        Returns:
            List of historical data points
        """
        url = f"{self.BASE_URL}/history/{item_id}"
        params = {
            "locations": city,
            "date": datetime.now().strftime("%m-%d-%Y"),
            "time-scale": time_scale
        }
        
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"History API Error: {e}")
            return []
    
    def get_history_batch(
        self,
        items: list[str],
        cities: list[str],
        days: int = 7,
        qualities: list[int] = None
    ) -> dict:
        """
        Fetch historical price data for multiple items
        
        Args:
            items: List of item IDs
            cities: List of cities
            days: Number of days of history
            qualities: Quality levels to fetch
        
        Returns:
            Dict mapping item_id -> list of history data
        """
        if not items:
            return {}
        
        qualities = qualities or self.QUALITIES
        results = {}
        
        # Batch items to avoid too long URLs
        BATCH_SIZE = 20
        
        for i in range(0, len(items), BATCH_SIZE):
            batch = items[i:i + BATCH_SIZE]
            items_str = ",".join(batch)
            
            url = f"{self.BASE_URL}/history/{items_str}"
            params = {
                "locations": ",".join(cities),
                "qualities": ",".join(map(str, qualities)),
                "time-scale": 1  # hourly data for more granularity
            }
            
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
                response.raise_for_status()
                data = response.json()
                
                for entry in data:
                    item_id = entry.get("item_id")
                    if item_id not in results:
                        results[item_id] = []
                    results[item_id].append(entry)
                    
            except requests.RequestException as e:
                print(f"History batch API Error: {e}")
                continue
        
        return results
    
    def get_crafting_requirements(self, item_id: str) -> dict:
        """
        Fetch crafting requirements from game info API
        
        Args:
            item_id: Item ID (e.g., 'T4_ARMOR_PLATE_SET1')
        
        Returns:
            Dict with crafting requirements
        """
        url = f"https://gameinfo.albiononline.com/api/gameinfo/items/{item_id}/data"
        
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            result = {
                "item_id": item_id,
                "tier": data.get("tier", 0),
                "crafting_requirements": data.get("craftingRequirements", {}),
                "enchantments": data.get("enchantments", {})
            }
            
            return result
            
        except requests.RequestException as e:
            print(f"Crafting API Error: {e}")
            return {}
    
    @classmethod
    def get_icon_url(cls, item_id: str, quality: int = 1, size: int = 64) -> str:
        """
        Get URL for item icon
        
        Args:
            item_id: Item ID
            quality: Quality level (1-5)
            size: Icon size in pixels
        
        Returns:
            URL string for the item icon
        """
        # The Albion render API expects the item_id directly in the URL
        # For enchanted items like T4_SWORD@1, the @ is part of the item name
        url = cls.ICON_URL.format(item_id=item_id)
        params = []
        if quality > 1:
            params.append(f"quality={quality}")
        if size != 64:
            params.append(f"size={size}")
        
        if params:
            url += "?" + "&".join(params)
        
        return url


# Example usage
if __name__ == "__main__":
    api = AlbionAPI()
    
    # Test price fetch
    items = ["T4_HEAD_PLATE_SET1", "T4_ARMOR_PLATE_SET1", "T4_SHOES_PLATE_SET1"]
    prices = api.get_prices(items, cities=["Caerleon", "Black Market"])
    
    for price in prices:
        print(f"{price['item_id']} @ {price['city']}: {price['sell_price_min']}")
