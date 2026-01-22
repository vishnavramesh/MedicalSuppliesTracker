#!/usr/bin/env python3
"""
Script to insert sample location data into the medical supplies tracker database.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from main import Base, Location, InventoryItem, Package
from datetime import datetime, timedelta
import random

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./medical_supplies.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Sample locations data
locations_data = [
    # User-specified locations
    {"name": "Damascus Hospital", "address": "Damascus, Syria", "latitude": 33.5138, "longitude": 36.2765, "location_type": "hospital"},
    {"name": "Al Razi Hospital", "address": "Damascus, Syria", "latitude": 33.5100, "longitude": 36.2800, "location_type": "hospital"},
    {"name": "Mayo Clinic", "address": "200 First St SW, Rochester, MN 55905, USA", "latitude": 44.0225, "longitude": -92.4697, "location_type": "hospital"},
    {"name": "University of Southern California", "address": "Los Angeles, CA 90089, USA", "latitude": 34.0224, "longitude": -118.2851, "location_type": "university"},
    {"name": "Washington University of St. Louis", "address": "1 Brookings Dr, St. Louis, MO 63130, USA", "latitude": 38.6488, "longitude": -90.3108, "location_type": "university"},
    {"name": "University of Michigan", "address": "500 S State St, Ann Arbor, MI 48109, USA", "latitude": 42.2808, "longitude": -83.7430, "location_type": "university"},
    {"name": "University of Michigan (Headquarters)", "address": "500 S State St, Ann Arbor, MI 48109, USA", "latitude": 42.2808, "longitude": -83.7430, "location_type": "distribution_center"},
    {"name": "Greater New Jersey", "address": "Newark, NJ, USA", "latitude": 40.7357, "longitude": -74.1724, "location_type": "distribution_center"},
    {"name": "Michigan State University", "address": "East Lansing, MI 48824, USA", "latitude": 42.7018, "longitude": -84.4822, "location_type": "university"},
    {"name": "Ohio State University", "address": "Columbus, OH 43210, USA", "latitude": 40.0063, "longitude": -83.0116, "location_type": "university"},
    {"name": "Wayne State University", "address": "Detroit, MI 48202, USA", "latitude": 42.3594, "longitude": -83.0662, "location_type": "university"},
    {"name": "Santa Clara University", "address": "500 El Camino Real, Santa Clara, CA 95053, USA", "latitude": 37.3496, "longitude": -121.9390, "location_type": "university"},
    {"name": "New York University", "address": "New York, NY 10012, USA", "latitude": 40.7295, "longitude": -73.9965, "location_type": "university"},
    {"name": "University of Miami Medical School", "address": "Miami, FL 33136, USA", "latitude": 25.7907, "longitude": -80.1300, "location_type": "university"},
    {"name": "University of Nebraska Omaha", "address": "Omaha, NE 68182, USA", "latitude": 41.2586, "longitude": -96.0103, "location_type": "university"},
    
    # South America - 2 major hospitals
    {"name": "Hospital das Clínicas", "address": "São Paulo, Brazil", "latitude": -23.5505, "longitude": -46.6333, "location_type": "hospital"},
    {"name": "Hospital Universitario San Ignacio", "address": "Bogotá, Colombia", "latitude": 4.6097, "longitude": -74.0817, "location_type": "hospital"},
    
    # Europe - 2 major hospitals
    {"name": "Charité - Universitätsmedizin Berlin", "address": "Berlin, Germany", "latitude": 52.5200, "longitude": 13.4050, "location_type": "hospital"},
    {"name": "Great Ormond Street Hospital", "address": "London, UK", "latitude": 51.5234, "longitude": -0.1206, "location_type": "hospital"},
    
    # Asia - 2 major hospitals (besides Syria)
    {"name": "Bumrungrad International Hospital", "address": "Bangkok, Thailand", "latitude": 13.7367, "longitude": 100.5231, "location_type": "hospital"},
    {"name": "Apollo Hospitals", "address": "Chennai, India", "latitude": 13.0827, "longitude": 80.2707, "location_type": "hospital"},
    
    # Africa - 2 major hospitals
    {"name": "Groote Schuur Hospital", "address": "Cape Town, South Africa", "latitude": -33.9372, "longitude": 18.4614, "location_type": "hospital"},
    {"name": "Aga Khan University Hospital", "address": "Nairobi, Kenya", "latitude": -1.2921, "longitude": 36.8219, "location_type": "hospital"},
    
    # Australia/Oceania - 2 major hospitals
    {"name": "Royal Melbourne Hospital", "address": "Melbourne, Australia", "latitude": -37.7981, "longitude": 144.9560, "location_type": "hospital"},
    {"name": "Auckland City Hospital", "address": "Auckland, New Zealand", "latitude": -36.8485, "longitude": 174.7633, "location_type": "hospital"},
]

# Sample inventory items
inventory_items = [
    {"item_name": "Surgical Masks", "item_type": "supplies", "quantity": 1000, "description": "N95 surgical masks"},
    {"item_name": "Ventilators", "item_type": "equipment", "quantity": 5, "description": "Portable ventilators"},
    {"item_name": "Syringes", "item_type": "supplies", "quantity": 5000, "description": "Disposable syringes"},
    {"item_name": "Gloves", "item_type": "supplies", "quantity": 10000, "description": "Nitrile gloves"},
    {"item_name": "Defibrillators", "item_type": "equipment", "quantity": 3, "description": "AED defibrillators"},
    {"item_name": "Blood Pressure Monitors", "item_type": "devices", "quantity": 20, "description": "Digital BP monitors"},
    {"item_name": "Oxygen Tanks", "item_type": "equipment", "quantity": 50, "description": "Portable oxygen tanks"},
    {"item_name": "IV Bags", "item_type": "supplies", "quantity": 2000, "description": "Saline IV bags"},
    {"item_name": "Stethoscopes", "item_type": "devices", "quantity": 30, "description": "Medical stethoscopes"},
    {"item_name": "Thermometers", "item_type": "devices", "quantity": 100, "description": "Digital thermometers"},
]

def insert_sample_data():
    db = SessionLocal()
    try:
        # Clear existing data (optional - comment out if you want to keep existing data)
        print("Clearing existing data...")
        db.query(Package).delete()
        db.query(InventoryItem).delete()
        db.query(Location).delete()
        db.commit()
        
        # Insert locations
        print("Inserting locations...")
        location_objects = []
        for loc_data in locations_data:
            # Check if location already exists
            existing = db.query(Location).filter(Location.name == loc_data["name"]).first()
            if not existing:
                location = Location(**loc_data)
                db.add(location)
                location_objects.append(location)
                print(f"  Added: {loc_data['name']}")
            else:
                location_objects.append(existing)
                print(f"  Skipped (exists): {loc_data['name']}")
        
        db.commit()
        
        # Refresh to get IDs
        for loc in location_objects:
            db.refresh(loc)
        
        # Insert sample inventory items at random locations
        print("\nInserting inventory items...")
        for item_data in inventory_items:
            # Randomly assign to a location
            location = random.choice(location_objects)
            item = InventoryItem(
                **item_data,
                location_id=location.id,
                ready_to_ship=random.choice([True, False])
            )
            db.add(item)
            print(f"  Added: {item_data['item_name']} at {location.name}")
        
        db.commit()
        
        # Create some sample packages
        print("\nCreating sample packages...")
        if len(location_objects) >= 2:
            # Create 5 sample packages
            for i in range(5):
                origin = random.choice(location_objects)
                destination = random.choice([loc for loc in location_objects if loc.id != origin.id])
                
                # Calculate distance and ETA
                from main import calculate_distance, estimate_travel_time
                distance = calculate_distance(origin.latitude, origin.longitude, 
                                            destination.latitude, destination.longitude)
                travel_time = estimate_travel_time(distance)
                eta = datetime.utcnow() + travel_time
                
                # Generate tracking number
                tracking_number = f"UM-MED-{datetime.utcnow().strftime('%Y%m%d')}-{i+1:04d}"
                
                # Generate color code
                colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E2', '#F8B739', '#52BE80']
                color_index = destination.id % len(colors)
                color_code = colors[color_index]
                
                # Sample item quantities
                import json
                sample_quantities = {"Surgical Masks": random.randint(50, 200), "Gloves": random.randint(100, 500)}
                item_quantities_json = json.dumps(sample_quantities)
                
                package = Package(
                    tracking_number=tracking_number,
                    origin_id=origin.id,
                    destination_id=destination.id,
                    current_latitude=origin.latitude,
                    current_longitude=origin.longitude,
                    status=random.choice(["pending", "in_transit", "delivered"]),
                    estimated_arrival=eta,
                    items=f"Sample items {i+1}",
                    item_quantities=item_quantities_json,
                    delay_hours=0.0,
                    color_code=color_code
                )
                
                if package.status == "delivered":
                    package.actual_arrival = datetime.utcnow() - timedelta(hours=random.randint(1, 24))
                
                db.add(package)
                print(f"  Created package: {tracking_number} from {origin.name} to {destination.name}")
        
        db.commit()
        
        print("\n✅ Sample data inserted successfully!")
        print(f"   - {len(location_objects)} locations")
        print(f"   - {len(inventory_items)} inventory items")
        print(f"   - 5 sample packages")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Error inserting data: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    insert_sample_data()
