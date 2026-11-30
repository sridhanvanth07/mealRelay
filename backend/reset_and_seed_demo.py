import uuid
from datetime import datetime, timezone, timedelta
from app.database.base import Base
from app.database.session import engine, SessionLocal
from app.models import Provider, Donation, Recipient, Volunteer, Allocation, Pickup, PickupEvent
from app.services.pickups import _new_codes

DEMO_PROVIDER_ID = uuid.UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01001")

def reset_and_seed():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    
    with SessionLocal() as db:
        now = datetime.now(timezone.utc)
        
        # 1. Provider (Matches Script: Marriage Hall in Chennai)
        provider = Provider(
            id=DEMO_PROVIDER_ID,
            organization_name="Royal Palace Marriage Hall & Banquets",
            contact_name="Ramesh Kumar (Manager)",
            email="manager@royalpalacebanquets.local",
            phone="+91 90000 00000",
            pickup_address="12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
            demo_identity=True,
            created_at=now - timedelta(days=30),
        )
        db.add(provider)
        
        # 2. Recipients (Sister Anitha at Annai Illam, Sunrise Kitchen, etc.)
        r1_id = uuid.UUID("6a99097a-9eb9-44a2-850b-229a9d4d0001") # Annai Illam (Cap: 40)
        r2_id = uuid.UUID("6a99097a-9eb9-44a2-850b-229a9d4d0002") # Thozhamai (Cap: 60)
        r3_id = uuid.UUID("6a99097a-9eb9-44a2-850b-229a9d4d0003") # Little Plates (Cap: 25)
        r4_id = uuid.UUID("6a99097a-9eb9-44a2-850b-229a9d4d0004") # Sunrise Kitchen (Cap: 50)
        
        recipients = [
            Recipient(
                id=r1_id, organization_name="Annai Illam Community Kitchen", contact_name="Sister Anitha",
                email="sister.anitha@annaiillam.local", phone="+91 90000 10001",
                address="4 Teynampet Main Road, Chennai, Tamil Nadu 600018",
                latitude=13.0401, longitude=80.2402, accepted_food_categories=["cooked_meal", "rice_grains", "curry"],
                max_receiving_capacity_meals=40.0, max_pickup_distance_km=12, availability_status="accepting",
                is_active=True, demo_identity=True, created_at=now - timedelta(days=20)
            ),
            Recipient(
                id=r4_id, organization_name="Sunrise Neighbourhood Kitchen", contact_name="Rajesh S.",
                email="sunrise-kitchen@mealrelay.local", phone="+91 90000 10004",
                address="9 Saidapet West, Chennai, Tamil Nadu 600015",
                latitude=13.0213, longitude=80.2255, accepted_food_categories=["cooked_meal", "rice_grains", "curry", "bakery"],
                max_receiving_capacity_meals=50.0, max_pickup_distance_km=15, availability_status="accepting",
                is_active=True, demo_identity=True, created_at=now - timedelta(days=20)
            ),
            Recipient(
                id=r2_id, organization_name="Thozhamai Food Collective", contact_name="Murugan P.",
                email="thozhamai@mealrelay.local", phone="+91 90000 10002",
                address="18 Triplicane High Road, Chennai, Tamil Nadu 600005",
                latitude=13.0588, longitude=80.2750, accepted_food_categories=["cooked_meal", "bakery", "produce", "curry"],
                max_receiving_capacity_meals=60.0, max_pickup_distance_km=20, availability_status="accepting",
                is_active=True, demo_identity=True, created_at=now - timedelta(days=20)
            ),
            Recipient(
                id=r3_id, organization_name="Little Plates Foundation", contact_name="Dr. Kavitha",
                email="little-plates@mealrelay.local", phone="+91 90000 10003",
                address="22 Gandhi Nagar, Adyar, Chennai, Tamil Nadu 600020",
                latitude=13.0067, longitude=80.2572, accepted_food_categories=["cooked_meal", "rice_grains"],
                max_receiving_capacity_meals=25.0, max_pickup_distance_km=10, availability_status="accepting",
                is_active=True, demo_identity=True, created_at=now - timedelta(days=20)
            ),
        ]
        db.add_all(recipients)
        
        # 3. Volunteers (Arun Kumar matches the script)
        v1_id = uuid.UUID("50000000-0000-4000-8000-000000000001") # Arun Kumar
        v2_id = uuid.UUID("50000000-0000-4000-8000-000000000002") # Meera Ravi
        v3_id = uuid.UUID("50000000-0000-4000-8000-000000000003") # Karthik S
        
        volunteers = [
            Volunteer(
                id=v1_id, name="Arun Kumar", email="arun.kumar@volunteer.mealrelay.local", phone="+91 90000 55501",
                address="Mylapore, Chennai", latitude=13.0330, longitude=80.2690,
                max_pickup_distance_km=18, availability_status="available",
                max_simultaneous_assignments=3, is_active=True, demo_identity=True
            ),
            Volunteer(
                id=v2_id, name="Meera Ravi", email="meera.ravi@volunteer.mealrelay.local", phone="+91 90000 55502",
                address="T. Nagar, Chennai", latitude=13.0418, longitude=80.2341,
                max_pickup_distance_km=15, availability_status="available",
                max_simultaneous_assignments=2, is_active=True, demo_identity=True
            ),
            Volunteer(
                id=v3_id, name="Karthik S", email="karthik.s@volunteer.mealrelay.local", phone="+91 90000 55503",
                address="Adyar, Chennai", latitude=13.0067, longitude=80.2570,
                max_pickup_distance_km=22, availability_status="available",
                max_simultaneous_assignments=3, is_active=True, demo_identity=True
            ),
        ]
        db.add_all(volunteers)
        db.commit()

        # 4. THE HERO DONATION: 60 Surplus Meals from Marriage Hall (Status: AVAILABLE)
        # Matches script: "For this demonstration, we have 60 surplus meals available at a marriage hall in Chennai."
        # When matched -> splits into exactly 40 meals (Annai Illam) + 20 meals (Sunrise Kitchen)!
        d1 = Donation(
            id=uuid.UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01060"),
            provider_id=DEMO_PROVIDER_ID,
            food_name="Marriage Hall Surplus Feast",
            food_category="cooked_meal",
            quantity=60.0,
            quantity_unit="meals",
            preparation_at=now - timedelta(minutes=45),
            pickup_address="12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
            latitude=13.0418,
            longitude=80.2341,
            collection_deadline=now + timedelta(hours=4),
            input_method="voice",
            language_code="en-IN",
            status="available",
            allocation_cycle=0,
            additional_notes="Fresh wedding lunch: Steamed rice, sambar, aviyal, vadai, and payasam. Packed in insulated containers.",
            created_at=now - timedelta(minutes=10),
            updated_at=now - timedelta(minutes=10)
        )
        db.add(d1)

        # 5. Historical Completed Rescues (Delivered yesterday - populates Admin Analytics metrics)
        d_hist1 = Donation(
            id=uuid.UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01040"),
            provider_id=DEMO_PROVIDER_ID,
            food_name="Reception Dinner Surplus",
            food_category="cooked_meal",
            quantity=40.0,
            quantity_unit="meals",
            preparation_at=now - timedelta(days=1, hours=3),
            pickup_address="12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
            latitude=13.0418,
            longitude=80.2341,
            collection_deadline=now - timedelta(days=1),
            input_method="voice",
            language_code="ta-IN",
            status="delivered",
            allocation_cycle=1,
            created_at=now - timedelta(days=1, hours=3),
            updated_at=now - timedelta(days=1, hours=1)
        )
        db.add(d_hist1)
        
        alloc_hist1 = Allocation(
            id=uuid.UUID("a2000000-0000-4000-8000-000000000001"),
            donation_id=d_hist1.id,
            recipient_id=r2_id, # Thozhamai
            allocated_quantity=40.0,
            status="delivered",
            offered_at=now - timedelta(days=1, hours=3),
            response_deadline=now - timedelta(days=1, hours=2),
            responded_at=now - timedelta(days=1, hours=2, minutes=30),
            accepted_at=now - timedelta(days=1, hours=2, minutes=30),
            cycle_number=1
        )
        db.add(alloc_hist1)
        
        pickup_hist1 = Pickup(
            id=uuid.UUID("b3000000-0000-4000-8000-000000000001"),
            allocation_id=alloc_hist1.id,
            donation_id=d_hist1.id,
            volunteer_id=v1_id, # Arun Kumar
            status="delivered",
            code_nonce=str(uuid.uuid4()),
            provider_code_hash="",
            recipient_code_hash="",
            assigned_at=now - timedelta(days=1, hours=2, minutes=20),
            collected_at=now - timedelta(days=1, hours=1, minutes=45),
            pickup_verified_at=now - timedelta(days=1, hours=1, minutes=45),
            delivered_at=now - timedelta(days=1, hours=1, minutes=10),
            delivery_verified_at=now - timedelta(days=1, hours=1, minutes=10)
        )
        _new_codes(pickup_hist1)
        db.add(pickup_hist1)

        # Historical donation 2 (Little Plates)
        d_hist2 = Donation(
            id=uuid.UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01025"),
            provider_id=DEMO_PROVIDER_ID,
            food_name="Breakfast Idli & Pongal Packets",
            food_category="cooked_meal",
            quantity=25.0,
            quantity_unit="meals",
            preparation_at=now - timedelta(days=2),
            pickup_address="12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
            latitude=13.0418,
            longitude=80.2341,
            collection_deadline=now - timedelta(days=2, hours=-3),
            input_method="manual",
            status="delivered",
            allocation_cycle=1,
            created_at=now - timedelta(days=2),
            updated_at=now - timedelta(days=2, hours=-2)
        )
        db.add(d_hist2)
        
        alloc_hist2 = Allocation(
            id=uuid.UUID("a2000000-0000-4000-8000-000000000002"),
            donation_id=d_hist2.id,
            recipient_id=r3_id, # Little Plates
            allocated_quantity=25.0,
            status="delivered",
            offered_at=now - timedelta(days=2),
            response_deadline=now - timedelta(days=2, minutes=-30),
            responded_at=now - timedelta(days=2, minutes=-15),
            accepted_at=now - timedelta(days=2, minutes=-15),
            cycle_number=1
        )
        db.add(alloc_hist2)
        
        pickup_hist2 = Pickup(
            id=uuid.UUID("b3000000-0000-4000-8000-000000000002"),
            allocation_id=alloc_hist2.id,
            donation_id=d_hist2.id,
            volunteer_id=v2_id, # Meera Ravi
            status="delivered",
            code_nonce=str(uuid.uuid4()),
            provider_code_hash="",
            recipient_code_hash="",
            assigned_at=now - timedelta(days=2, minutes=-20),
            collected_at=now - timedelta(days=2, minutes=-45),
            pickup_verified_at=now - timedelta(days=2, minutes=-45),
            delivered_at=now - timedelta(days=2, minutes=-75),
            delivery_verified_at=now - timedelta(days=2, minutes=-75)
        )
        _new_codes(pickup_hist2)
        db.add(pickup_hist2)

        db.commit()
        print("Database populated with exact script matching data: 60 meals available, 0 reserved capacity for Annai Illam (40) and Sunrise Kitchen (20)!")

if __name__ == "__main__":
    reset_and_seed()
