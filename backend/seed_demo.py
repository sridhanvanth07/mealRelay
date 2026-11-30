import uuid
from datetime import datetime, timezone, timedelta
from app.database.base import Base
from app.database.session import engine, SessionLocal
from app.models import Provider, Donation, Recipient, Volunteer, Allocation, Pickup, PickupEvent

DEMO_PROVIDER_ID = uuid.UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01001")

def seed():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        now = datetime.now(timezone.utc)
        
        # Seed Provider
        if not db.get(Provider, DEMO_PROVIDER_ID):
            provider = Provider(
                id=DEMO_PROVIDER_ID,
                organization_name="Green Leaf Kitchen",
                contact_name="Demo Provider",
                email="demo-provider@mealrelay.local",
                phone="+91 90000 00000",
                pickup_address="12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
                demo_identity=True,
                created_at=now,
            )
            db.add(provider)
            db.commit()

        # Seed Donations
        d1_id = uuid.UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01011")
        if not db.get(Donation, d1_id):
            donations = [
                Donation(
                    id=d1_id, provider_id=DEMO_PROVIDER_ID,
                    food_name="Rice and sambar", food_category="cooked_meal", quantity=40,
                    quantity_unit="meals", preparation_at=now - timedelta(minutes=45),
                    pickup_address="12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
                    latitude=13.0418, longitude=80.2341,
                    collection_deadline=now + timedelta(hours=4), input_method="manual", language_code=None,
                    status="available", created_at=now - timedelta(minutes=20), updated_at=now - timedelta(minutes=20)
                ),
                Donation(
                    id=uuid.UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01012"), provider_id=DEMO_PROVIDER_ID,
                    food_name="Fresh idli", food_category="cooked_meal", quantity=24,
                    quantity_unit="meals", preparation_at=now - timedelta(hours=2),
                    pickup_address="12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
                    latitude=13.0418, longitude=80.2341,
                    collection_deadline=now + timedelta(hours=2), input_method="manual", language_code=None,
                    status="available", created_at=now - timedelta(hours=1), updated_at=now - timedelta(hours=1)
                ),
                Donation(
                    id=uuid.UUID("cd23e5e7-19f7-4c6a-8c8a-1826e4d01013"), provider_id=DEMO_PROVIDER_ID,
                    food_name="Vegetable pulao", food_category="cooked_meal", quantity=18,
                    quantity_unit="meals", preparation_at=now - timedelta(days=2),
                    pickup_address="12 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
                    latitude=13.0418, longitude=80.2341,
                    collection_deadline=now - timedelta(days=2) + timedelta(hours=3), input_method="manual", language_code=None,
                    status="cancelled", created_at=now - timedelta(days=2), updated_at=now - timedelta(days=2)
                ),
            ]
            db.add_all(donations)
            db.commit()

        # Seed Recipients
        r1_id = uuid.UUID("6a99097a-9eb9-44a2-850b-229a9d4d0001")
        if not db.get(Recipient, r1_id):
            recipients = [
                Recipient(
                    id=r1_id, organization_name="Annai Illam Community Kitchen", contact_name="Demo Coordinator A",
                    email="annai-kitchen@mealrelay.local", phone="+91 90000 10001",
                    address="4 Teynampet Main Road, Chennai, Tamil Nadu 600018",
                    latitude=13.0401, longitude=80.2402, accepted_food_categories=["cooked_meal", "rice_grains", "curry"],
                    max_receiving_capacity_meals=40, max_pickup_distance_km=12, availability_status="accepting",
                    is_active=True, demo_identity=True
                ),
                Recipient(
                    id=uuid.UUID("6a99097a-9eb9-44a2-850b-229a9d4d0002"), organization_name="Thozhamai Food Collective", contact_name="Demo Coordinator B",
                    email="thozhamai@mealrelay.local", phone="+91 90000 10002",
                    address="18 Triplicane High Road, Chennai, Tamil Nadu 600005",
                    latitude=13.0588, longitude=80.2750, accepted_food_categories=["cooked_meal", "bakery", "produce", "curry"],
                    max_receiving_capacity_meals=60, max_pickup_distance_km=20, availability_status="accepting",
                    is_active=True, demo_identity=True
                ),
                Recipient(
                    id=uuid.UUID("6a99097a-9eb9-44a2-850b-229a9d4d0003"), organization_name="Little Plates Foundation", contact_name="Demo Coordinator C",
                    email="little-plates@mealrelay.local", phone="+91 90000 10003",
                    address="22 Gandhi Nagar, Adyar, Chennai, Tamil Nadu 600020",
                    latitude=13.0067, longitude=80.2572, accepted_food_categories=["cooked_meal", "rice_grains"],
                    max_receiving_capacity_meals=25, max_pickup_distance_km=10, availability_status="accepting",
                    is_active=True, demo_identity=True
                ),
                Recipient(
                    id=uuid.UUID("6a99097a-9eb9-44a2-850b-229a9d4d0004"), organization_name="Sunrise Neighbourhood Kitchen", contact_name="Demo Coordinator D",
                    email="sunrise-kitchen@mealrelay.local", phone="+91 90000 10004",
                    address="9 Saidapet West, Chennai, Tamil Nadu 600015",
                    latitude=13.0213, longitude=80.2255, accepted_food_categories=["cooked_meal", "rice_grains", "curry", "bakery"],
                    max_receiving_capacity_meals=50, max_pickup_distance_km=15, availability_status="accepting",
                    is_active=True, demo_identity=True
                ),
            ]
            db.add_all(recipients)
            db.commit()

        # Seed Volunteers
        v1_id = uuid.UUID("50000000-0000-4000-8000-000000000001")
        if not db.get(Volunteer, v1_id):
            volunteers = [
                Volunteer(
                    id=v1_id, name="Arun Kumar", email="arun.volunteer@mealrelay.local", phone="+91 90000 55501",
                    address="Mylapore, Chennai", latitude=13.0330, longitude=80.2690,
                    max_pickup_distance_km=18, availability_status="available",
                    max_simultaneous_assignments=2, is_active=True, demo_identity=True
                ),
                Volunteer(
                    id=uuid.UUID("50000000-0000-4000-8000-000000000002"), name="Meera Ravi", email="meera.volunteer@mealrelay.local", phone="+91 90000 55502",
                    address="T. Nagar, Chennai", latitude=13.0418, longitude=80.2341,
                    max_pickup_distance_km=15, availability_status="available",
                    max_simultaneous_assignments=1, is_active=True, demo_identity=True
                ),
                Volunteer(
                    id=uuid.UUID("50000000-0000-4000-8000-000000000003"), name="Karthik S", email="karthik.volunteer@mealrelay.local", phone="+91 90000 55503",
                    address="Adyar, Chennai", latitude=13.0067, longitude=80.2570,
                    max_pickup_distance_km=22, availability_status="available",
                    max_simultaneous_assignments=2, is_active=True, demo_identity=True
                ),
            ]
            db.add_all(volunteers)
            db.commit()

        print("Database seeded successfully with demo providers, donations, recipients, and volunteers.")

if __name__ == "__main__":
    seed()
