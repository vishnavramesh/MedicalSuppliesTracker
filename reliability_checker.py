import requests
from bs4 import BeautifulSoup
from typing import Dict, List
from datetime import datetime, timedelta
import json
import logging

logger = logging.getLogger(__name__)

# Cache reliability data for 1 hour
_reliability_cache = {}
_cache_timestamp = None
CACHE_DURATION = timedelta(hours=1)

def scrape_port_congestion() -> Dict[str, float]:
    """
    Scrape real-time port congestion data from gocomet.com
    Returns: Dict mapping carrier/port to congestion factor (0.0 = no congestion, 1.0 = high congestion)
    """
    global _reliability_cache, _cache_timestamp

    # Check cache
    if _cache_timestamp and datetime.utcnow() - _cache_timestamp < CACHE_DURATION:
        logger.info("Using cached reliability data")
        return _reliability_cache

    try:
        url = "https://www.gocomet.com/real-time-port-congestion/usa"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }

        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, 'lxml')

        # Parse congestion data
        # NOTE: Actual parsing depends on site structure - this is a template
        congestion_data = {}

        # Example parsing (adjust based on actual HTML structure):
        # Look for port names and congestion indicators
        port_elements = soup.find_all(class_='port-info')  # Adjust selector

        for element in port_elements:
            try:
                port_name_elem = element.find(class_='port-name')
                congestion_level_elem = element.find(class_='congestion-level')

                if not port_name_elem or not congestion_level_elem:
                    continue

                port_name = port_name_elem.text.strip()
                congestion_level = congestion_level_elem.text.strip()

                # Convert congestion level to factor
                if 'high' in congestion_level.lower():
                    congestion_data[port_name] = 0.7
                elif 'medium' in congestion_level.lower():
                    congestion_data[port_name] = 0.4
                else:
                    congestion_data[port_name] = 0.1
            except Exception as e:
                logger.warning(f"Error parsing port element: {e}")
                continue

        # Update cache
        _reliability_cache = congestion_data
        _cache_timestamp = datetime.utcnow()

        logger.info(f"Scraped congestion data for {len(congestion_data)} ports")
        return congestion_data

    except Exception as e:
        logger.error(f"Error scraping port congestion: {e}")
        # Return empty dict on error (use default reliability)
        return {}

def calculate_carrier_reliability(carrier: str, origin_port: str = None, dest_port: str = None) -> float:
    """
    Calculate dynamic reliability score for a carrier based on:
    1. Base reliability (from SHIPPING_COMPANIES)
    2. Real-time port congestion data
    3. Historical performance (future enhancement)

    Returns: Reliability score between 0.0 and 1.0
    """
    from main import SHIPPING_COMPANIES

    # Get base reliability
    base_reliability = SHIPPING_COMPANIES.get(carrier, {}).get("reliability", 0.85)

    # Get real-time congestion data
    congestion_data = scrape_port_congestion()

    # Adjust reliability based on congestion
    congestion_penalty = 0.0

    if origin_port and origin_port in congestion_data:
        congestion_penalty += congestion_data[origin_port] * 0.1  # Max 10% penalty for origin

    if dest_port and dest_port in congestion_data:
        congestion_penalty += congestion_data[dest_port] * 0.1  # Max 10% penalty for dest

    # Calculate final reliability
    adjusted_reliability = base_reliability - congestion_penalty

    # Clamp between 0.5 and 1.0
    return max(0.5, min(1.0, adjusted_reliability))

def get_congestion_report() -> Dict:
    """Get formatted congestion report for frontend display"""
    congestion_data = scrape_port_congestion()

    return {
        "timestamp": datetime.utcnow().isoformat(),
        "ports": [
            {
                "name": port,
                "congestion_level": factor,
                "status": "High" if factor > 0.6 else "Medium" if factor > 0.3 else "Low"
            }
            for port, factor in congestion_data.items()
        ],
        "total_ports": len(congestion_data)
    }
