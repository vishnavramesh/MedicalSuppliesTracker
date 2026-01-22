from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime, timedelta, date
import math
import json
import secrets
import random
import csv
import io

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./medical_supplies.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Models
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)  # Simple hash for demo (use proper hashing in production)
    full_name = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    comments = relationship("PackageComment", back_populates="user")

class Location(Base):
    __tablename__ = "locations"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    address = Column(String)
    latitude = Column(Float)
    longitude = Column(Float)
    location_type = Column(String)  # 'university', 'hospital', 'warehouse', 'distribution_center'
    
    packages_from = relationship("Package", foreign_keys="Package.origin_id", back_populates="origin")
    packages_to = relationship("Package", foreign_keys="Package.destination_id", back_populates="destination")
    inventory_items = relationship("InventoryItem", back_populates="location")
    warehouse = relationship("Warehouse", back_populates="location", uselist=False)

class Package(Base):
    __tablename__ = "packages"
    id = Column(Integer, primary_key=True, index=True)
    tracking_number = Column(String, unique=True, index=True)
    origin_id = Column(Integer, ForeignKey("locations.id"))
    destination_id = Column(Integer, ForeignKey("locations.id"))
    current_latitude = Column(Float)
    current_longitude = Column(Float)
    status = Column(String)  # 'pending', 'in_transit', 'delayed', 'delivered'
    created_at = Column(DateTime, default=datetime.utcnow)
    estimated_arrival = Column(DateTime)
    actual_arrival = Column(DateTime, nullable=True)
    items = Column(String)  # JSON string of item IDs or descriptions
    item_quantities = Column(Text)  # JSON string of exact quantities: {"item_name": quantity, ...}
    delay_hours = Column(Float, default=0.0)
    color_code = Column(String, nullable=True)  # Color code for map visualization
    
    origin = relationship("Location", foreign_keys=[origin_id], back_populates="packages_from")
    destination = relationship("Location", foreign_keys=[destination_id], back_populates="packages_to")
    comments = relationship("PackageComment", back_populates="package", cascade="all, delete-orphan")

class InventoryItem(Base):
    __tablename__ = "inventory_items"
    id = Column(Integer, primary_key=True, index=True)
    item_name = Column(String, index=True)
    item_type = Column(String)  # 'equipment', 'supplies', 'devices'
    quantity = Column(Integer, default=1)
    location_id = Column(Integer, ForeignKey("locations.id"))
    ready_to_ship = Column(Boolean, default=False)
    marked_by = Column(String, nullable=True)  # User who marked it
    marked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    description = Column(String, nullable=True)
    
    location = relationship("Location", back_populates="inventory_items")

class Warehouse(Base):
    __tablename__ = "warehouses"
    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), unique=True)
    supplies = Column(Text)  # JSON string: {"item_name": quantity, ...}
    
    location = relationship("Location", back_populates="warehouse")

class PackageComment(Base):
    __tablename__ = "package_comments"
    id = Column(Integer, primary_key=True, index=True)
    package_id = Column(Integer, ForeignKey("packages.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    comment = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    package = relationship("Package", back_populates="comments")
    user = relationship("User", back_populates="comments")

# Create tables
Base.metadata.create_all(bind=engine)

# Security
security = HTTPBasic()

# Simple user storage (in production, use proper database)
users_db = {
    "admin": {"password": "admin123", "full_name": "Admin User"},
    "user1": {"password": "user123", "full_name": "User One"},
}

def verify_user(credentials: HTTPBasicCredentials = Depends(security)):
    user = users_db.get(credentials.username)
    if not user or user["password"] != credentials.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return {"username": credentials.username, "full_name": user["full_name"]}

def get_current_user_optional(credentials: Optional[HTTPBasicCredentials] = Depends(HTTPBasic(auto_error=False))):
    if not credentials:
        return None
    user = users_db.get(credentials.username)
    if not user or user["password"] != credentials.password:
        return None
    return {"username": credentials.username, "full_name": user["full_name"]}

# Pydantic models for API
class LocationCreate(BaseModel):
    name: str
    address: str
    latitude: float
    longitude: float
    location_type: str

class LocationResponse(BaseModel):
    id: int
    name: str
    address: str
    latitude: float
    longitude: float
    location_type: str
    
    class Config:
        from_attributes = True

class PackageResponse(BaseModel):
    id: int
    tracking_number: str
    origin_id: int
    destination_id: int
    current_latitude: Optional[float]
    current_longitude: Optional[float]
    status: str
    created_at: datetime
    estimated_arrival: Optional[datetime]
    actual_arrival: Optional[datetime]
    items: str
    item_quantities: Optional[str]
    delay_hours: float
    color_code: Optional[str]
    
    class Config:
        from_attributes = True

class PackageCreate(BaseModel):
    origin_id: int
    destination_id: int
    items: str
    item_quantities: Optional[Dict[str, int]] = None

class InventoryItemCreate(BaseModel):
    item_name: str
    item_type: str
    quantity: int
    location_id: int
    description: Optional[str] = None

class InventoryItemResponse(BaseModel):
    id: int
    item_name: str
    item_type: str
    quantity: int
    location_id: int
    ready_to_ship: bool
    marked_by: Optional[str]
    marked_at: Optional[datetime]
    created_at: datetime
    description: Optional[str]
    
    class Config:
        from_attributes = True

class MarkItemRequest(BaseModel):
    ready_to_ship: bool
    marked_by: str
    comment: Optional[str] = None

class WarehouseResponse(BaseModel):
    id: int
    location_id: int
    supplies: str
    
    class Config:
        from_attributes = True

class PackageCommentCreate(BaseModel):
    comment: str

class PackageCommentResponse(BaseModel):
    id: int
    package_id: int
    user_id: int
    comment: str
    created_at: datetime
    username: Optional[str] = None
    
    class Config:
        from_attributes = True

class ShipmentItem(BaseModel):
    material_name: str
    quantity: int
    expiration_date: str  # ISO format date
    weight_per_unit: Optional[float] = 0.1  # kg per unit, default 0.1kg

class ShipmentEstimateRequest(BaseModel):
    origin_id: int
    destination_id: int
    items: List[ShipmentItem]
    budget: float
    shipping_date: str  # ISO format date
    arrival_date: str  # ISO format date
    priority: Optional[str] = "cost"  # "cost", "speed", "reliability", "balanced"

class ShippingOption(BaseModel):
    carrier: str
    service_type: str
    estimated_cost: float
    estimated_days: int
    reliability_score: float
    best_ship_date: Optional[str] = None
    expires_before_arrival: List[str] = []

# FastAPI app
app = FastAPI(title="Medical Supplies Tracker API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Helper function to calculate distance (Haversine formula)
def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    return R * c

# Helper function to estimate travel time (assumes 60 km/h average speed)
def estimate_travel_time(distance_km):
    speed_kmh = 60
    hours = distance_km / speed_kmh
    return timedelta(hours=hours)

# Initialize with University of Michigan location and warehouses
@app.on_event("startup")
def init_db():
    db = SessionLocal()
    try:
        import random
        from datetime import datetime, timedelta
        
        # Check if database is empty - if so, insert sample data
        location_count = db.query(Location).count()
        
        if location_count == 0:
            print("Database is empty. Inserting sample data...")
            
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
            
            # Insert locations
            location_objects = []
            for loc_data in locations_data:
                location = Location(**loc_data)
                db.add(location)
                location_objects.append(location)
            
            db.commit()
            
            # Refresh to get IDs
            for loc in location_objects:
                db.refresh(loc)
            
            # Sample inventory items - comprehensive medical supplies
            # Find University of Michigan location (ID should be 6)
            uofm_location = next((loc for loc in location_objects if "University of Michigan" in loc.name and "Headquarters" not in loc.name), location_objects[0])

            inventory_items = [
                # Personal Protective Equipment
                {"item_name": "N95 Surgical Masks", "item_type": "supplies", "quantity": 5000, "description": "N95 respirator masks, NIOSH certified"},
                {"item_name": "Surgical Masks (Level 1)", "item_type": "supplies", "quantity": 10000, "description": "ASTM Level 1 procedure masks"},
                {"item_name": "Nitrile Gloves (Small)", "item_type": "supplies", "quantity": 8000, "description": "Powder-free nitrile gloves, small"},
                {"item_name": "Nitrile Gloves (Medium)", "item_type": "supplies", "quantity": 12000, "description": "Powder-free nitrile gloves, medium"},
                {"item_name": "Nitrile Gloves (Large)", "item_type": "supplies", "quantity": 10000, "description": "Powder-free nitrile gloves, large"},
                {"item_name": "Face Shields", "item_type": "supplies", "quantity": 2000, "description": "Disposable face shields with headband"},
                {"item_name": "Isolation Gowns", "item_type": "supplies", "quantity": 3000, "description": "Level 2 isolation gowns, yellow"},

                # Medical Equipment
                {"item_name": "Portable Ventilators", "item_type": "equipment", "quantity": 15, "description": "Portable ICU ventilators with batteries"},
                {"item_name": "Patient Monitors", "item_type": "equipment", "quantity": 25, "description": "Multi-parameter vital signs monitors"},
                {"item_name": "AED Defibrillators", "item_type": "equipment", "quantity": 10, "description": "Automated external defibrillators"},
                {"item_name": "Infusion Pumps", "item_type": "equipment", "quantity": 30, "description": "Smart infusion pump systems"},
                {"item_name": "Pulse Oximeters", "item_type": "devices", "quantity": 150, "description": "Fingertip pulse oximeters"},
                {"item_name": "Blood Pressure Monitors", "item_type": "devices", "quantity": 80, "description": "Automatic BP monitors with cuffs"},
                {"item_name": "Digital Thermometers", "item_type": "devices", "quantity": 200, "description": "Fast-read digital thermometers"},
                {"item_name": "Stethoscopes", "item_type": "devices", "quantity": 60, "description": "Cardiology-grade stethoscopes"},

                # Disposable Supplies
                {"item_name": "Disposable Syringes (1ml)", "item_type": "supplies", "quantity": 15000, "description": "1ml tuberculin syringes"},
                {"item_name": "Disposable Syringes (3ml)", "item_type": "supplies", "quantity": 20000, "description": "3ml general purpose syringes"},
                {"item_name": "Disposable Syringes (10ml)", "item_type": "supplies", "quantity": 10000, "description": "10ml large volume syringes"},
                {"item_name": "IV Catheters (20G)", "item_type": "supplies", "quantity": 5000, "description": "20 gauge IV catheters"},
                {"item_name": "IV Catheters (22G)", "item_type": "supplies", "quantity": 6000, "description": "22 gauge IV catheters"},
                {"item_name": "Normal Saline IV Bags", "item_type": "supplies", "quantity": 8000, "description": "1000ml 0.9% sodium chloride"},
                {"item_name": "Lactated Ringers IV Bags", "item_type": "supplies", "quantity": 5000, "description": "1000ml lactated ringers solution"},
                {"item_name": "Oxygen Masks", "item_type": "supplies", "quantity": 4000, "description": "Non-rebreather oxygen masks"},
                {"item_name": "Nasal Cannulas", "item_type": "supplies", "quantity": 6000, "description": "Adult nasal cannulas for oxygen"},

                # Wound Care
                {"item_name": "Sterile Gauze Pads (4x4)", "item_type": "supplies", "quantity": 20000, "description": "4x4 inch sterile gauze pads"},
                {"item_name": "Adhesive Bandages", "item_type": "supplies", "quantity": 30000, "description": "Assorted adhesive bandages"},
                {"item_name": "Medical Tape (1 inch)", "item_type": "supplies", "quantity": 5000, "description": "1 inch silk medical tape"},
                {"item_name": "Elastic Bandages", "item_type": "supplies", "quantity": 3000, "description": "3-inch elastic compression bandages"},
                {"item_name": "Antiseptic Wipes", "item_type": "supplies", "quantity": 25000, "description": "Alcohol prep pads"},

                # Oxygen and Respiratory
                {"item_name": "Portable Oxygen Tanks", "item_type": "equipment", "quantity": 100, "description": "D-size oxygen cylinders with regulators"},
                {"item_name": "Oxygen Concentrators", "item_type": "equipment", "quantity": 20, "description": "5L/min oxygen concentrators"},
                {"item_name": "Nebulizers", "item_type": "equipment", "quantity": 40, "description": "Portable nebulizer machines"},
                {"item_name": "CPAP Machines", "item_type": "equipment", "quantity": 12, "description": "BiPAP/CPAP respiratory devices"},
            ]

            # Insert inventory items at University of Michigan
            for item_data in inventory_items:
                item = InventoryItem(
                    **item_data,
                    location_id=uofm_location.id,
                    ready_to_ship=False  # Start with all items not ready
                )
                db.add(item)

            # Also add a smaller set to other locations for variety
            distributed_items = [
                {"item_name": "Surgical Masks", "item_type": "supplies", "quantity": 500, "description": "General surgical masks"},
                {"item_name": "Nitrile Gloves", "item_type": "supplies", "quantity": 2000, "description": "Assorted sizes"},
                {"item_name": "Hand Sanitizer", "item_type": "supplies", "quantity": 1000, "description": "70% alcohol hand sanitizer"},
            ]

            for item_data in distributed_items:
                # Add to 3 random locations
                for _ in range(3):
                    location = random.choice(location_objects)
                    item = InventoryItem(
                        **item_data,
                        location_id=location.id,
                        ready_to_ship=random.choice([True, False])
                    )
                    db.add(item)
            
            db.commit()
            
            # Create some sample packages
            if len(location_objects) >= 2:
                colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E2', '#F8B739', '#52BE80']
                for i in range(5):
                    origin = random.choice(location_objects)
                    destination = random.choice([loc for loc in location_objects if loc.id != origin.id])
                    
                    distance = calculate_distance(origin.latitude, origin.longitude, 
                                                destination.latitude, destination.longitude)
                    travel_time = estimate_travel_time(distance)
                    eta = datetime.utcnow() + travel_time
                    
                    tracking_number = f"UM-MED-{datetime.utcnow().strftime('%Y%m%d')}-{i+1:04d}"
                    color_index = destination.id % len(colors)
                    color_code = colors[color_index]
                    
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
            
            db.commit()
            print("✅ Sample data inserted successfully!")
        
        # Medical supplies list for warehouses
        supplies = ["Surgical Masks", "Gloves", "Syringes", "IV Bags", "Bandages"]
        
        # Get all university locations
        universities = db.query(Location).filter(Location.location_type == "university").all()
        
        for university in universities:
            # Check if warehouse already exists
            existing_warehouse = db.query(Warehouse).filter(Warehouse.location_id == university.id).first()
            if not existing_warehouse:
                # UofM gets 100-1000, others get 100-500
                if "Michigan" in university.name and "Headquarters" not in university.name:
                    quantities = {supply: random.randint(100, 1000) for supply in supplies}
                else:
                    quantities = {supply: random.randint(100, 500) for supply in supplies}
                
                warehouse = Warehouse(
                    location_id=university.id,
                    supplies=json.dumps(quantities)
                )
                db.add(warehouse)
        
        db.commit()
    except Exception as e:
        print(f"Init error: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

# Location endpoints
@app.post("/api/locations", response_model=LocationResponse)
def create_location(location: LocationCreate, db: Session = Depends(get_db)):
    db_location = Location(**location.dict())
    db.add(db_location)
    db.commit()
    db.refresh(db_location)
    return db_location

@app.get("/api/locations", response_model=List[LocationResponse])
def get_locations(db: Session = Depends(get_db)):
    return db.query(Location).all()

@app.get("/api/locations/{location_id}", response_model=LocationResponse)
def get_location(location_id: int, db: Session = Depends(get_db)):
    location = db.query(Location).filter(Location.id == location_id).first()
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    return location

# Package tracking endpoints
@app.post("/api/packages", response_model=PackageResponse)
def create_package(package: PackageCreate, db: Session = Depends(get_db)):
    origin = db.query(Location).filter(Location.id == package.origin_id).first()
    destination = db.query(Location).filter(Location.id == package.destination_id).first()
    
    if not origin or not destination:
        raise HTTPException(status_code=404, detail="Origin or destination not found")
    
    # Calculate distance and ETA
    distance = calculate_distance(origin.latitude, origin.longitude, 
                                  destination.latitude, destination.longitude)
    travel_time = estimate_travel_time(distance)
    eta = datetime.utcnow() + travel_time
    
    # Generate tracking number
    tracking_number = f"UM-MED-{datetime.utcnow().strftime('%Y%m%d')}-{db.query(Package).count() + 1:04d}"
    
    # Generate color code based on destination
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E2', '#F8B739', '#52BE80']
    color_index = destination.id % len(colors)
    color_code = colors[color_index]
    
    # Convert item_quantities to JSON string
    item_quantities_json = json.dumps(package.item_quantities) if package.item_quantities else None
    
    db_package = Package(
        tracking_number=tracking_number,
        origin_id=package.origin_id,
        destination_id=package.destination_id,
        current_latitude=origin.latitude,
        current_longitude=origin.longitude,
        status="pending",
        estimated_arrival=eta,
        items=package.items,
        item_quantities=item_quantities_json,
        color_code=color_code
    )
    db.add(db_package)
    db.commit()
    db.refresh(db_package)
    return db_package

@app.get("/api/packages", response_model=List[PackageResponse])
def get_packages(status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Package)
    if status:
        query = query.filter(Package.status == status)
    return query.order_by(Package.created_at.desc()).all()

@app.get("/api/packages/{tracking_number}", response_model=PackageResponse)
def get_package(tracking_number: str, db: Session = Depends(get_db)):
    package = db.query(Package).filter(Package.tracking_number == tracking_number).first()
    if not package:
        raise HTTPException(status_code=404, detail="Package not found")
    
    # Update status if delayed
    if package.estimated_arrival and datetime.utcnow() > package.estimated_arrival and package.status == "in_transit":
        package.status = "delayed"
        time_diff = datetime.utcnow() - package.estimated_arrival
        package.delay_hours = time_diff.total_seconds() / 3600
        db.commit()
    
    return package

@app.put("/api/packages/{tracking_number}/location")
def update_package_location(tracking_number: str, latitude: float, longitude: float, db: Session = Depends(get_db)):
    package = db.query(Package).filter(Package.tracking_number == tracking_number).first()
    if not package:
        raise HTTPException(status_code=404, detail="Package not found")
    
    package.current_latitude = latitude
    package.current_longitude = longitude
    if package.status == "pending":
        package.status = "in_transit"
    
    # Check if arrived
    destination = package.destination
    distance = calculate_distance(latitude, longitude, destination.latitude, destination.longitude)
    if distance < 0.5:  # Within 500m
        package.status = "delivered"
        package.actual_arrival = datetime.utcnow()
    
    db.commit()
    return {"status": "updated"}

@app.put("/api/packages/{tracking_number}/status")
def update_package_status(tracking_number: str, status: str, db: Session = Depends(get_db)):
    package = db.query(Package).filter(Package.tracking_number == tracking_number).first()
    if not package:
        raise HTTPException(status_code=404, detail="Package not found")
    
    package.status = status
    if status == "delivered":
        package.actual_arrival = datetime.utcnow()
    
    db.commit()
    return {"status": "updated"}

# Inventory endpoints
@app.post("/api/inventory", response_model=InventoryItemResponse)
def create_inventory_item(item: InventoryItemCreate, db: Session = Depends(get_db)):
    db_item = InventoryItem(**item.dict())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

@app.get("/api/inventory", response_model=List[InventoryItemResponse])
def get_inventory(location_id: Optional[int] = None, ready_to_ship: Optional[bool] = None, db: Session = Depends(get_db)):
    query = db.query(InventoryItem)
    if location_id:
        query = query.filter(InventoryItem.location_id == location_id)
    if ready_to_ship is not None:
        query = query.filter(InventoryItem.ready_to_ship == ready_to_ship)
    return query.all()

@app.get("/api/inventory/{item_id}", response_model=InventoryItemResponse)
def get_inventory_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    return item

@app.put("/api/inventory/{item_id}/mark")
def mark_inventory_item(item_id: int, mark_request: MarkItemRequest, db: Session = Depends(get_db)):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    item.ready_to_ship = mark_request.ready_to_ship
    item.marked_by = mark_request.marked_by
    item.marked_at = datetime.utcnow() if mark_request.ready_to_ship else None
    db.commit()

    return {"status": "updated"}

@app.post("/api/inventory/upload-csv")
async def upload_inventory_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload CSV file to bulk create inventory items for a warehouse"""

    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")

    try:
        # Read CSV content
        contents = await file.read()
        csv_file = io.StringIO(contents.decode('utf-8'))
        csv_reader = csv.reader(csv_file)

        # Parse first line for warehouse ID
        first_line = next(csv_reader)
        if first_line[0] != "WAREHOUSE_ID":
            raise HTTPException(status_code=400, detail="First line must be WAREHOUSE_ID,{id}")

        location_id = int(first_line[1])

        # Verify location exists
        location = db.query(Location).filter(Location.id == location_id).first()
        if not location:
            raise HTTPException(status_code=404, detail=f"Location {location_id} not found")

        # Skip header row
        headers = next(csv_reader)
        expected_headers = ['item_name', 'item_type', 'quantity', 'description']
        if headers != expected_headers:
            raise HTTPException(status_code=400, detail=f"Headers must be: {', '.join(expected_headers)}")

        # Parse and create inventory items
        items_created = []
        valid_types = ['equipment', 'supplies', 'devices']

        for idx, row in enumerate(csv_reader, start=3):
            if len(row) != 4:
                raise HTTPException(status_code=400, detail=f"Row {idx} has wrong number of columns")

            item_name, item_type, quantity, description = row

            # Validate item_type
            if item_type not in valid_types:
                raise HTTPException(status_code=400, detail=f"Row {idx}: item_type must be one of {valid_types}")

            # Create inventory item
            try:
                quantity_int = int(quantity)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Row {idx}: quantity must be an integer")

            db_item = InventoryItem(
                item_name=item_name.strip(),
                item_type=item_type.strip(),
                quantity=quantity_int,
                location_id=location_id,
                description=description.strip() if description else None,
                ready_to_ship=False
            )
            db.add(db_item)
            items_created.append(db_item)

        db.commit()

        return {
            "status": "success",
            "location_id": location_id,
            "location_name": location.name,
            "items_created": len(items_created),
            "items": [
                {
                    "id": item.id,
                    "item_name": item.item_name,
                    "quantity": item.quantity
                }
                for item in items_created
            ]
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error processing CSV: {str(e)}")

# Warehouse endpoints
@app.get("/api/warehouses", response_model=List[WarehouseResponse])
def get_warehouses(db: Session = Depends(get_db)):
    return db.query(Warehouse).all()

@app.get("/api/warehouses/{location_id}", response_model=WarehouseResponse)
def get_warehouse(location_id: int, db: Session = Depends(get_db)):
    warehouse = db.query(Warehouse).filter(Warehouse.location_id == location_id).first()
    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    return warehouse

# Package comment endpoints
@app.post("/api/packages/{package_id}/comments", response_model=PackageCommentResponse)
def create_package_comment(package_id: int, comment: PackageCommentCreate, current_user: dict = Depends(verify_user), db: Session = Depends(get_db)):
    package = db.query(Package).filter(Package.id == package_id).first()
    if not package:
        raise HTTPException(status_code=404, detail="Package not found")
    
    # Get or create user
    user = db.query(User).filter(User.username == current_user["username"]).first()
    if not user:
        user = User(
            username=current_user["username"],
            full_name=current_user["full_name"],
            password_hash=""
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    
    db_comment = PackageComment(
        package_id=package_id,
        user_id=user.id,
        comment=comment.comment
    )
    db.add(db_comment)
    db.commit()
    db.refresh(db_comment)
    
    # Create response with username
    response_data = {
        "id": db_comment.id,
        "package_id": db_comment.package_id,
        "user_id": db_comment.user_id,
        "comment": db_comment.comment,
        "created_at": db_comment.created_at,
        "username": user.username
    }
    return PackageCommentResponse(**response_data)

@app.get("/api/packages/{package_id}/comments", response_model=List[PackageCommentResponse])
def get_package_comments(package_id: int, db: Session = Depends(get_db)):
    comments = db.query(PackageComment).filter(PackageComment.package_id == package_id).order_by(PackageComment.created_at.desc()).all()
    result = []
    for comment in comments:
        response_data = {
            "id": comment.id,
            "package_id": comment.package_id,
            "user_id": comment.user_id,
            "comment": comment.comment,
            "created_at": comment.created_at,
            "username": comment.user.username if comment.user else "Unknown"
        }
        result.append(PackageCommentResponse(**response_data))
    return result

@app.delete("/api/comments/{comment_id}")
def delete_comment(comment_id: int, db: Session = Depends(get_db)):
    comment = db.query(PackageComment).filter(PackageComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    db.delete(comment)
    db.commit()
    return {"status": "deleted"}

# Get shipment details with comments and quantities
@app.get("/api/shipments/detailed")
def get_detailed_shipments(db: Session = Depends(get_db)):
    packages = db.query(Package).all()
    result = []
    for pkg in packages:
        comments = db.query(PackageComment).filter(PackageComment.package_id == pkg.id).all()
        origin = db.query(Location).filter(Location.id == pkg.origin_id).first()
        destination = db.query(Location).filter(Location.id == pkg.destination_id).first()
        
        # Get items marked ready for this package
        ready_items = db.query(InventoryItem).filter(
            InventoryItem.ready_to_ship == True
        ).all()
        
        result.append({
            "id": pkg.id,
            "tracking_number": pkg.tracking_number,
            "destination": destination.name if destination else "Unknown",
            "origin": origin.name if origin else "Unknown",
            "status": pkg.status,
            "item_quantities": json.loads(pkg.item_quantities) if pkg.item_quantities else {},
            "color_code": pkg.color_code,
            "created_at": pkg.created_at.isoformat(),
            "estimated_arrival": pkg.estimated_arrival.isoformat() if pkg.estimated_arrival else None,
            "comments": [
                {
                    "id": c.id,
                    "username": c.user.username if c.user else "Unknown",
                    "comment": c.comment,
                    "created_at": c.created_at.isoformat()
                }
                for c in comments
            ],
            "marked_by": [item.marked_by for item in ready_items if item.marked_by],
            "ready_items": [
                {
                    "item_name": item.item_name,
                    "quantity": item.quantity,
                    "marked_by": item.marked_by,
                    "marked_at": item.marked_at.isoformat() if item.marked_at else None
                }
                for item in ready_items
            ]
        })
    return result

# Mock shipping companies data
SHIPPING_COMPANIES = {
    "UPS": {"base_cost": 25, "cost_per_kg": 2.5, "base_days": 3, "reliability": 0.95},
    "FedEx": {"base_cost": 30, "cost_per_kg": 2.8, "base_days": 2, "reliability": 0.93},
    "USPS": {"base_cost": 20, "cost_per_kg": 2.0, "base_days": 5, "reliability": 0.88},
    "Old Dominion": {"base_cost": 150, "cost_per_kg": 1.5, "base_days": 4, "reliability": 0.92},
    "Estes": {"base_cost": 140, "cost_per_kg": 1.4, "base_days": 5, "reliability": 0.90},
    "FedEx Freight": {"base_cost": 200, "cost_per_kg": 1.2, "base_days": 3, "reliability": 0.94}
}

def calculate_total_weight(items: List[ShipmentItem]) -> float:
    """Calculate total weight in kg"""
    total = 0.0
    for item in items:
        total += item.quantity * item.weight_per_unit
    return total

def mock_shipping_quote(carrier: str, weight_kg: float, distance_km: float, shipping_date: datetime, arrival_date: datetime) -> Dict:
    """Mock web scraper - simulates getting quote from shipping company"""
    company = SHIPPING_COMPANIES[carrier]
    
    # Calculate base cost
    base_cost = company["base_cost"]
    weight_cost = weight_kg * company["cost_per_kg"]
    
    # Distance factor (longer distances cost more)
    distance_factor = 1 + (distance_km / 1000) * 0.1
    distance_cost = distance_km * 0.05
    
    # Time urgency factor (shorter time windows cost more)
    days_available = (arrival_date - shipping_date).days
    urgency_factor = max(1.0, 5.0 / max(1, days_available))
    
    # Calculate estimated cost
    estimated_cost = (base_cost + weight_cost + distance_cost) * urgency_factor
    
    # Add some randomness to simulate real-world variation
    estimated_cost *= random.uniform(0.9, 1.1)
    
    # Calculate estimated days (base + distance factor)
    distance_days = max(1, int(distance_km / 800))  # ~800km per day
    estimated_days = company["base_days"] + distance_days
    
    # Adjust for urgency (can be faster but costs more)
    if days_available < estimated_days:
        estimated_days = days_available
        estimated_cost *= 1.5  # Rush fee
    
    return {
        "carrier": carrier,
        "estimated_cost": round(estimated_cost, 2),
        "estimated_days": estimated_days,
        "reliability": company["reliability"]
    }

def calculate_best_ship_date(arrival_date: datetime, estimated_days: int) -> datetime:
    """Calculate the best date to ship to arrive on time"""
    return arrival_date - timedelta(days=estimated_days + 1)  # Add 1 day buffer

def check_expiration(items: List[ShipmentItem], arrival_date: datetime) -> List[str]:
    """Check which items will expire before arrival"""
    expiring = []
    for item in items:
        try:
            exp_date = datetime.fromisoformat(item.expiration_date.replace('Z', '+00:00'))
            if exp_date.date() < arrival_date.date():
                expiring.append(f"{item.material_name} (expires {exp_date.date()})")
        except:
            pass
    return expiring

def calculate_weighted_score(option: Dict, priority: str) -> float:
    """Calculate weighted score based on user priority"""
    cost_score = 1000 / max(1, option["estimated_cost"])  # Lower cost = higher score
    speed_score = 100 / max(1, option["estimated_days"])  # Faster = higher score
    reliability_score = option["reliability"] * 100
    
    if priority == "cost":
        return cost_score * 0.6 + speed_score * 0.2 + reliability_score * 0.2
    elif priority == "speed":
        return speed_score * 0.6 + reliability_score * 0.3 + cost_score * 0.1
    elif priority == "reliability":
        return reliability_score * 0.6 + speed_score * 0.2 + cost_score * 0.2
    else:  # balanced
        return (cost_score + speed_score + reliability_score) / 3

@app.post("/api/shipments/estimate")
def estimate_shipment(request: ShipmentEstimateRequest, db: Session = Depends(get_db)):
    """Mock shipment tracker - estimates shipping options"""
    from reliability_checker import calculate_carrier_reliability

    origin = db.query(Location).filter(Location.id == request.origin_id).first()
    destination = db.query(Location).filter(Location.id == request.destination_id).first()

    if not origin or not destination:
        raise HTTPException(status_code=404, detail="Origin or destination not found")

    # Parse dates
    try:
        shipping_date = datetime.fromisoformat(request.shipping_date.replace('Z', '+00:00'))
        arrival_date = datetime.fromisoformat(request.arrival_date.replace('Z', '+00:00'))
    except:
        raise HTTPException(status_code=400, detail="Invalid date format. Use ISO format (YYYY-MM-DD)")

    if arrival_date <= shipping_date:
        raise HTTPException(status_code=400, detail="Arrival date must be after shipping date")

    # Calculate distance and weight
    distance_km = calculate_distance(origin.latitude, origin.longitude,
                                    destination.latitude, destination.longitude)
    total_weight = calculate_total_weight(request.items)

    # Get quotes from all shipping companies (mock web scraper)
    options = []
    for carrier in SHIPPING_COMPANIES.keys():
        quote = mock_shipping_quote(carrier, total_weight, distance_km, shipping_date, arrival_date)

        # Calculate dynamic reliability based on real-time port congestion
        dynamic_reliability = calculate_carrier_reliability(
            carrier=carrier,
            origin_port=origin.name,  # Use location name as proxy for port
            dest_port=destination.name
        )
        quote["reliability"] = dynamic_reliability

        # Calculate best ship date for this option
        best_ship_date = calculate_best_ship_date(arrival_date, quote["estimated_days"])

        # Check for expiring items
        expires_before_arrival = check_expiration(request.items, arrival_date)

        # Calculate weighted score
        score = calculate_weighted_score(quote, request.priority)

        options.append({
            "carrier": quote["carrier"],
            "service_type": f"{quote['carrier']} Standard",
            "estimated_cost": quote["estimated_cost"],
            "estimated_days": quote["estimated_days"],
            "reliability_score": quote["reliability"],
            "best_ship_date": best_ship_date.isoformat(),
            "expires_before_arrival": expires_before_arrival,
            "weighted_score": score
        })
    
    # Sort by weighted score (highest first)
    options.sort(key=lambda x: x["weighted_score"], reverse=True)
    best_option = options[0] if options else None
    
    # Budget analysis
    over_budget_options = [opt for opt in options if opt["estimated_cost"] > request.budget]
    under_budget_options = [opt for opt in options if opt["estimated_cost"] <= request.budget]
    
    # Suggestions for reducing cost if over budget
    suggestions = []
    if not under_budget_options:
        cheapest = min(options, key=lambda x: x["estimated_cost"])
        needed_reduction = cheapest["estimated_cost"] - request.budget
        
        # Suggest reducing quantities to lower weight
        if total_weight > 0:
            weight_reduction_needed = (needed_reduction / cheapest["estimated_cost"]) * total_weight
            suggestions.append({
                "action": "Reduce total weight",
                "current_weight": f"{total_weight:.2f} kg",
                "suggested_reduction": f"{weight_reduction_needed:.2f} kg",
                "estimated_savings": f"${needed_reduction:.2f}"
            })
    
    return {
        "total_weight_kg": round(total_weight, 2),
        "distance_km": round(distance_km, 2),
        "options": options,
        "best_option": best_option,
        "budget": request.budget,
        "over_budget_count": len(over_budget_options),
        "under_budget_count": len(under_budget_options),
        "suggestions": suggestions,
        "all_items_expire_before_arrival": check_expiration(request.items, arrival_date)
    }

@app.get("/api/shipments/congestion-report")
def get_port_congestion_report():
    """Get real-time port congestion data"""
    from reliability_checker import get_congestion_report
    return get_congestion_report()

@app.get("/")
def root():
    return {"message": "Medical Supplies Tracker API", "version": "1.0"}
