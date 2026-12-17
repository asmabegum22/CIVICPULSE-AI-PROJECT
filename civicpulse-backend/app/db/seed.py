import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models import (
    AiAnalysisResult,
    Assignment,
    Category,
    Grievance,
    Officer,
    ResolutionNote,
    StatusHistory,
    User,
    Ward,
)
from app.services.ai_engine import (
    CATEGORY_DEPARTMENT_MAP,
    ExistingGrievanceSnippet,
    analyze_grievance_text,
)


def seed_demo_data(db: Session, reset: bool = False) -> dict[str, int]:
    """
    Populate CivicPulse AI with clearly labeled fictional demo data.
    When reset=True, clears existing rows and re-seeds cleanly.
    """
    if reset:
        db.query(ResolutionNote).delete()
        db.query(Assignment).delete()
        db.query(StatusHistory).delete()
        db.query(AiAnalysisResult).delete()
        db.query(Grievance).delete()
        db.query(Officer).delete()
        db.query(Category).delete()
        db.query(Ward).delete()
        db.query(User).delete()
        db.commit()

    if db.query(Ward).count() > 0:
        return {
            "wards": db.query(Ward).count(),
            "categories": db.query(Category).count(),
            "officers": db.query(Officer).count(),
            "grievances": db.query(Grievance).count(),
        }

    settings = get_settings()
    demo_pwd_hash = hash_password(settings.demo_user_password)
    now = datetime.now(timezone.utc)

    # 1. Wards
    ward_defs = [
        ("WARD-01", "Ward 01", "Ward 01 — Fort & Town Hall", "Central Zone", 41200),
        ("WARD-04", "Ward 04", "Ward 04 — Anna Nagar", "South Zone", 38500),
        ("WARD-07", "Ward 07", "Ward 07 — Gandhi Road", "Central Zone", 44800),
        ("WARD-09", "Ward 09", "Ward 09 — Bagayam", "West Zone", 36100),
        ("WARD-12", "Ward 12", "Ward 12 — Katpadi Junction", "North Zone", 52400),
        ("WARD-14", "Ward 14", "Ward 14 — Sathuvachari", "East Zone", 47900),
        ("WARD-18", "Ward 18", "Ward 18 — Thorapadi", "South-West Zone", 33700),
        ("WARD-21", "Ward 21", "Ward 21 — Vellore East", "East Zone", 39600),
    ]
    ward_map: dict[str, Ward] = {}
    for wid, code, name, zone, pop in ward_defs:
        w = Ward(id=wid, code=code, name=name, zone=zone, population_estimate=pop)
        db.add(w)
        ward_map[name] = w

    # 2. Categories
    cat_defs = [
        ("CAT-WATER", "Water Supply", "Municipal Water Works", 12, "Drinking water quality, supply timing, pipeline leaks"),
        ("CAT-ROADS", "Roads", "Public Works & Highways", 24, "Potholes, cave-ins, footpaths, pedestrian crossings"),
        ("CAT-ELEC", "Electricity", "Urban Electrical Grid", 6, "Live wires, transformers, power outages, voltage faults"),
        ("CAT-SANIT", "Sanitation", "Solid Waste & Public Health", 24, "Garbage pickup, market waste, mosquito fogging, hygiene"),
        ("CAT-DRAIN", "Drainage", "Stormwater & Drainage Cell", 12, "Stormwater flooding, blocked culverts, sewage overflow"),
        ("CAT-SAFE", "Public Safety", "Civic Enforcement & Safety", 12, "CCTV, illegal dumping, dark transit zones, encroachment"),
        ("CAT-LIGHT", "Streetlights", "Smart Streetlighting Division", 24, "Non-functional LED poles, flickering lights, dark lanes"),
        ("CAT-OTHER", "Other", "General Municipal Cell", 48, "Parks, civic facilities, miscellaneous municipal requests"),
    ]
    for cid, name, dept, sla, desc in cat_defs:
        db.add(Category(id=cid, name=name, department=dept, default_sla_hours=sla, description=desc))

    # 3. Demo Users
    admin_user = User(
        id="USR-ADMIN-01",
        full_name="Meera Krishnan (Demo Admin)",
        email="admin@civicpulse.demo",
        password_hash=demo_pwd_hash,
        role="Administrator",
    )
    officer_water_user = User(
        id="USR-OFF-101",
        full_name="Rajeshwari Sundaram",
        email="officer.water@civicpulse.demo",
        password_hash=demo_pwd_hash,
        role="Municipal Officer",
    )
    officer_grid_user = User(
        id="USR-OFF-104",
        full_name="Arvind Subramanian",
        email="officer.grid@civicpulse.demo",
        password_hash=demo_pwd_hash,
        role="Municipal Officer",
    )
    citizen_user = User(
        id="USR-CIT-01",
        full_name="Ananya Krishnan (Demo Citizen)",
        email="citizen@civicpulse.demo",
        password_hash=demo_pwd_hash,
        role="Citizen",
    )
    db.add_all([admin_user, officer_water_user, officer_grid_user, citizen_user])

    # 4. Demo Officers
    officer_defs = [
        ("OFF-101", "USR-OFF-101", "Rajeshwari Sundaram", "Executive Engineer", "Municipal Water Works", ["Ward 12 — Katpadi Junction", "Ward 01 — Fort & Town Hall"], "officer.water@civicpulse.demo", "+91 90000 10101", "Active", 8, 34, 14.2, 94),
        ("OFF-102", None, "Karthik Narayanan", "Senior Road Inspector", "Public Works & Highways", ["Ward 04 — Anna Nagar", "Ward 07 — Gandhi Road"], "k.narayanan@civicpulse.demo", "+91 90000 10102", "Field Duty", 8, 28, 26.5, 86),
        ("OFF-103", None, "Meenakshi Iyer", "Sanitation Nodal Officer", "Solid Waste & Public Health", ["Ward 07 — Gandhi Road", "Ward 14 — Sathuvachari"], "m.iyer@civicpulse.demo", "+91 90000 10103", "Active", 9, 49, 9.8, 97),
        ("OFF-104", "USR-OFF-104", "Arvind Subramanian", "Assistant Electrical Engineer", "Urban Electrical Grid", ["Ward 09 — Bagayam", "Ward 18 — Thorapadi"], "officer.grid@civicpulse.demo", "+91 90000 10104", "Overloaded", 8, 22, 19.4, 81),
        ("OFF-105", None, "Prakash Deshmukh", "Stormwater Operations Lead", "Stormwater & Drainage Cell", ["Ward 01 — Fort & Town Hall", "Ward 14 — Sathuvachari", "Ward 21 — Vellore East"], "p.deshmukh@civicpulse.demo", "+91 90000 10105", "Field Duty", 8, 25, 17.8, 89),
        ("OFF-106", None, "Sangeetha Mohan", "Civic Safety Inspector", "Civic Enforcement & Safety", ["Ward 04 — Anna Nagar", "Ward 09 — Bagayam", "Ward 18 — Thorapadi"], "s.mohan@civicpulse.demo", "+91 90000 10106", "Active", 8, 38, 8.4, 98),
        ("OFF-107", None, "Dinesh Kumar", "Streetlight Maintenance Lead", "Smart Streetlighting Division", ["Ward 12 — Katpadi Junction", "Ward 18 — Thorapadi", "Ward 21 — Vellore East"], "d.kumar@civicpulse.demo", "+91 90000 10107", "Active", 8, 31, 12.1, 93),
    ]
    for oid, uid, name, desig, dept, wards_cov, email, phone, st, max_cap, res_mo, avg_h, sla in officer_defs:
        db.add(
            Officer(
                id=oid,
                user_id=uid,
                name=name,
                designation=desig,
                department=dept,
                ward_coverage=wards_cov,
                email=email,
                phone=phone,
                status=st,
                max_capacity=max_cap,
                resolved_this_month=res_mo,
                avg_resolution_hours=avg_h,
                sla_compliance_pct=sla,
            )
        )

    db.flush()

    # 5. Demo Grievances (with realistic spread across 7 days, 8 categories, 4 sentiments, and duplicate clusters)
    samples = [
        {
            "id": "CP-2026-1001",
            "title": "Severe drinking water contamination near Katpadi Main Pipeline",
            "description": "Tap water has turned foul-smelling and muddy since yesterday morning across 4 streets near Katpadi Railway Underpass. Elderly residents and children reported stomach illness. Immediate testing and tanker supply needed!",
            "category": "Water Supply",
            "ward": "Ward 12 — Katpadi Junction",
            "location": "3rd Cross Street, Near Katpadi Underpass",
            "alias": "Ananya Krishnan (Demo Citizen)",
            "user_id": "USR-CIT-01",
            "anon": False,
            "status": "In Progress",
            "escalated": True,
            "officer": "OFF-101",
            "days_ago": 0,
            "hours_offset": 5,
            "upvotes": 64,
            "note": "Water sample collected for lab turbidity check; 2 interim tankers dispatched.",
        },
        {
            "id": "CP-2026-1002",
            "title": "Muddy foul-smelling tap water in Katpadi 4th Cross homes",
            "description": "Drinking water from the municipal pipeline is muddy and foul-smelling since yesterday near Katpadi Underpass. Children cannot drink this contaminated water, immediate flushing required!",
            "category": "Water Supply",
            "ward": "Ward 12 — Katpadi Junction",
            "location": "4th Cross Street, Katpadi Underpass Area",
            "alias": "Suresh Babu",
            "user_id": None,
            "anon": False,
            "status": "Under Review",
            "escalated": True,
            "officer": "OFF-101",
            "days_ago": 0,
            "hours_offset": 3,
            "upvotes": 28,
            "note": None,
        },
        {
            "id": "CP-2026-1003",
            "title": "Live overhead electric cable sparking outside Bagayam School",
            "description": "An exposed 11kV cable junction pole outside Govt Girls High School is sparking continuously since 6 AM. Children walk past this footpath in 1 hour. Extreme electrocution risk!",
            "category": "Electricity",
            "ward": "Ward 09 — Bagayam",
            "location": "Opp. Govt High School Gate, Bagayam Main Rd",
            "alias": "Vigneshwaran R",
            "user_id": None,
            "anon": False,
            "status": "In Progress",
            "escalated": True,
            "officer": "OFF-104",
            "days_ago": 0,
            "hours_offset": 6,
            "upvotes": 51,
            "note": "Feeder line isolated; lineman team replacing burnt insulator.",
        },
        {
            "id": "CP-2026-1004",
            "title": "Deep cave-in pothole causing two-wheeler accidents at Anna Nagar Circle",
            "description": "A 4-foot wide road cave-in has formed near the bus bay after pipe laying work. Two commuters skidded last evening and the hazard is dangerous at night.",
            "category": "Roads",
            "ward": "Ward 04 — Anna Nagar",
            "location": "Anna Nagar East Bus Bay, Junction Rd",
            "alias": "Harishankar Babu",
            "user_id": None,
            "anon": False,
            "status": "Assigned",
            "escalated": False,
            "officer": "OFF-102",
            "days_ago": 1,
            "hours_offset": 12,
            "upvotes": 39,
            "note": "Safety cones placed; patching crew scheduled for tonight.",
        },
        {
            "id": "CP-2026-1005",
            "title": "Overflowing storm drain flooding Sathuvachari Phase 2 lane",
            "description": "Blocked culvert near the community park is pushing sewage-mixed rainwater onto residential verandas for 3 days. Mosquito breeding has already started.",
            "category": "Drainage",
            "ward": "Ward 14 — Sathuvachari",
            "location": "Phase 2, 7th Street Park Corner",
            "alias": "Anonymous Citizen",
            "user_id": None,
            "anon": True,
            "status": "Submitted",
            "escalated": False,
            "officer": None,
            "days_ago": 1,
            "hours_offset": 8,
            "upvotes": 29,
            "note": None,
        },
        {
            "id": "CP-2026-1006",
            "title": "Uncollected market garbage behind Gandhi Road Vegetable Market",
            "description": "Waste compactor bin has not been cleared for 4 days. Stray dogs are scattering garbage across stalls and the nearby clinic entrance.",
            "category": "Sanitation",
            "ward": "Ward 07 — Gandhi Road",
            "location": "Gandhi Road Market Rear Gate",
            "alias": "Farhan Ahmed",
            "user_id": None,
            "anon": False,
            "status": "In Progress",
            "escalated": False,
            "officer": "OFF-103",
            "days_ago": 1,
            "hours_offset": 18,
            "upvotes": 34,
            "note": "Additional compactor trip assigned to market zone.",
        },
        {
            "id": "CP-2026-1007",
            "title": "Dengue fogging & stagnant water clearance needed in Vellore East",
            "description": "Three dengue cases reported for 5 days around the abandoned plot on Mosque Street. Residents request immediate mosquito fogging and drainage clearing!",
            "category": "Sanitation",
            "ward": "Ward 21 — Vellore East",
            "location": "Mosque Street Vacant Plot #14",
            "alias": "Lakshmi Narasimhan",
            "user_id": None,
            "anon": False,
            "status": "Assigned",
            "escalated": True,
            "officer": "OFF-103",
            "days_ago": 2,
            "hours_offset": 10,
            "upvotes": 47,
            "note": None,
        },
        {
            "id": "CP-2026-1008",
            "title": "Six LED streetlights out along Thorapadi College Road bus stop",
            "description": "Six consecutive LED streetlights have been off for 10 days along the evening bus stop stretch. Women commuters and students feel unsafe after 7 PM.",
            "category": "Streetlights",
            "ward": "Ward 18 — Thorapadi",
            "location": "College Road Bus Stop to Canal Bridge",
            "alias": "Divya Bharathi",
            "user_id": None,
            "anon": False,
            "status": "Assigned",
            "escalated": False,
            "officer": "OFF-107",
            "days_ago": 2,
            "hours_offset": 14,
            "upvotes": 42,
            "note": None,
        },
        {
            "id": "CP-2026-1009",
            "title": "Non-functional CCTV camera & illegal dumping near Katpadi Lake bund",
            "description": "Tipper trucks are illegally dumping rubble near the lake inlet channel after midnight and the junction CCTV pole is offline.",
            "category": "Public Safety",
            "ward": "Ward 12 — Katpadi Junction",
            "location": "Katpadi Lake North Bund Rd",
            "alias": "Anonymous Citizen",
            "user_id": None,
            "anon": True,
            "status": "Under Review",
            "escalated": False,
            "officer": "OFF-106",
            "days_ago": 3,
            "hours_offset": 11,
            "upvotes": 26,
            "note": None,
        },
        {
            "id": "CP-2026-1010",
            "title": "Low morning water pressure in Fort East Lanes",
            "description": "Water supply pressure has dropped for 5 days between 6 AM and 8 AM. Upper floor tanks are not filling properly. Please check the sluice valve.",
            "category": "Water Supply",
            "ward": "Ward 01 — Fort & Town Hall",
            "location": "Fort East 2nd Lane",
            "alias": "Ananya Krishnan (Demo Citizen)",
            "user_id": "USR-CIT-01",
            "anon": False,
            "status": "In Progress",
            "escalated": False,
            "officer": "OFF-101",
            "days_ago": 3,
            "hours_offset": 16,
            "upvotes": 14,
            "note": "Sluice valve inspection scheduled for morning supply cycle.",
        },
        {
            "id": "CP-2026-1011",
            "title": "Broken manhole cover on Town Hall Clock Tower footpath",
            "description": "Concrete slab on storm drain manhole cracked under a truck. Currently marked only with a branch; dangerous for pedestrians.",
            "category": "Drainage",
            "ward": "Ward 01 — Fort & Town Hall",
            "location": "Town Hall Clock Tower East Footpath",
            "alias": "Mohammed Ismail",
            "user_id": None,
            "anon": False,
            "status": "Submitted",
            "escalated": False,
            "officer": None,
            "days_ago": 4,
            "hours_offset": 9,
            "upvotes": 22,
            "note": None,
        },
        {
            "id": "CP-2026-1012",
            "title": "Appreciation for punctual morning waste van & Sunday pickup request",
            "description": "Thank you to the sanitation team for keeping 4th Main spotless and punctual this week. Requesting an additional Sunday evening pickup near the park.",
            "category": "Sanitation",
            "ward": "Ward 14 — Sathuvachari",
            "location": "4th Main Road, Sathuvachari",
            "alias": "Nithya Balasubramanian",
            "user_id": None,
            "anon": False,
            "status": "Resolved",
            "escalated": False,
            "officer": "OFF-103",
            "days_ago": 4,
            "hours_offset": 20,
            "resolved_hours": 11,
            "upvotes": 19,
            "note": "Added Sunday evening compactor stop at 4th Main Park Gate.",
        },
        {
            "id": "CP-2026-1013",
            "title": "Faded pedestrian zebra crossing near Katpadi VIT Main Gate",
            "description": "Heavy student and bus traffic crosses here daily, but the zebra crossing paint and reflectors have worn off.",
            "category": "Roads",
            "ward": "Ward 12 — Katpadi Junction",
            "location": "VIT Main Gate — Thiruvalam Road",
            "alias": "Siddharth Menon",
            "user_id": None,
            "anon": False,
            "status": "Resolved",
            "escalated": False,
            "officer": "OFF-102",
            "days_ago": 5,
            "hours_offset": 15,
            "resolved_hours": 18,
            "upvotes": 31,
            "note": "Thermoplastic zebra crossing repainted and cat-eye reflectors installed.",
        },
        {
            "id": "CP-2026-1014",
            "title": "Flickering LED streetlights along Anna Nagar jogging park",
            "description": "Four LED lamp posts on the west jogging track flicker after 8 PM. Thank you for fixing the east side earlier!",
            "category": "Streetlights",
            "ward": "Ward 04 — Anna Nagar",
            "location": "Anna Nagar West Jogging Track",
            "alias": "Deepak Raj",
            "user_id": None,
            "anon": False,
            "status": "Resolved",
            "escalated": False,
            "officer": "OFF-107",
            "days_ago": 5,
            "hours_offset": 8,
            "resolved_hours": 9,
            "upvotes": 9,
            "note": "Replaced faulty driver units on poles 4 through 7.",
        },
        {
            "id": "CP-2026-1015",
            "title": "Voltage fluctuations & transformer humming in Bagayam Phase 1",
            "description": "Repeated low voltage and loud transformer sparking sound at night in Bagayam Phase 1 residential lane since yesterday.",
            "category": "Electricity",
            "ward": "Ward 09 — Bagayam",
            "location": "Bagayam Phase 1 Transformer Yard",
            "alias": "Rameshwaram K",
            "user_id": None,
            "anon": False,
            "status": "Assigned",
            "escalated": False,
            "officer": "OFF-104",
            "days_ago": 6,
            "hours_offset": 14,
            "upvotes": 18,
            "note": None,
        },
        {
            "id": "CP-2026-1016",
            "title": "Community park bench repair & shade tree pruning request",
            "description": "Two benches in Gandhi Road Children Park need bolt tightening and low branches trimmed before weekend visitors arrive.",
            "category": "Other",
            "ward": "Ward 07 — Gandhi Road",
            "location": "Gandhi Road Children Park",
            "alias": "Kavitha S",
            "user_id": None,
            "anon": False,
            "status": "Resolved",
            "escalated": False,
            "officer": "OFF-106",
            "days_ago": 6,
            "hours_offset": 10,
            "resolved_hours": 14,
            "upvotes": 11,
            "note": "Park maintenance crew repaired benches and pruned branches.",
        },
    ]

    snippets: list[ExistingGrievanceSnippet] = []
    for item in samples:
        created_at = now - timedelta(days=item["days_ago"], hours=item["hours_offset"])
        resolved_at = (
            created_at + timedelta(hours=item.get("resolved_hours", 12))
            if item["status"] == "Resolved"
            else None
        )
        updated_at = resolved_at or (created_at + timedelta(hours=2))
        ward_obj = ward_map[item["ward"]]

        ai_res = analyze_grievance_text(
            title=item["title"],
            description=item["description"],
            ward_name=ward_obj.name,
            explicit_category=item["category"],
            existing_items=snippets,
        )

        g = Grievance(
            id=item["id"],
            title=item["title"],
            description=item["description"],
            category_name=item["category"],
            ward_id=ward_obj.id,
            location=item["location"],
            submitted_by_user_id=item["user_id"],
            citizen_alias=item["alias"],
            anonymous=item["anon"],
            status=item["status"],
            is_escalated=item["escalated"],
            department=CATEGORY_DEPARTMENT_MAP[item["category"]],
            assigned_officer_id=item["officer"],
            sla_hours=ai_res["estimated_sla_hours"],
            upvotes=item["upvotes"],
            is_demo_data=True,
            created_at=created_at,
            updated_at=updated_at,
            resolved_at=resolved_at,
        )
        db.add(g)
        db.flush()

        db.add(
            AiAnalysisResult(
                id=str(uuid.uuid4()),
                grievance_id=g.id,
                predicted_category=ai_res["predicted_category"],
                category_confidence=ai_res["category_confidence"],
                sentiment=ai_res["sentiment"],
                sentiment_score=ai_res["sentiment_score"],
                emotion_tone=ai_res["emotion_tone"],
                urgency=ai_res["urgency"],
                priority_score=ai_res["priority_score"],
                keywords=ai_res["keywords"],
                explainability_signals=ai_res["explainability_signals"],
                action_recommendations=ai_res["action_recommendations"],
                reasoning=ai_res["reasoning"],
                model_version=ai_res["model_version"],
                analyzed_at=created_at,
            )
        )

        db.add(
            StatusHistory(
                id=str(uuid.uuid4()),
                grievance_id=g.id,
                from_status=None,
                to_status="Submitted",
                changed_by=item["alias"],
                note="Initial demo submission logged.",
                changed_at=created_at,
            )
        )
        if item["status"] != "Submitted":
            db.add(
                StatusHistory(
                    id=str(uuid.uuid4()),
                    grievance_id=g.id,
                    from_status="Submitted",
                    to_status=item["status"],
                    changed_by="CivicPulse Demo Workflow",
                    note=item["note"] or f"Updated to {item['status']}.",
                    changed_at=updated_at,
                )
            )
        if item["officer"]:
            db.add(
                Assignment(
                    id=str(uuid.uuid4()),
                    grievance_id=g.id,
                    officer_id=item["officer"],
                    assigned_by="Meera Krishnan (Demo Admin)",
                    note="Initial demo roster assignment.",
                    assigned_at=created_at + timedelta(minutes=25),
                )
            )
        if item["note"]:
            db.add(
                ResolutionNote(
                    id=str(uuid.uuid4()),
                    grievance_id=g.id,
                    author_name="Assigned Municipal Officer",
                    author_role="Municipal Officer",
                    note=item["note"],
                    created_at=updated_at,
                )
            )

        snippets.append(
            ExistingGrievanceSnippet(
                id=g.id,
                title=g.title,
                description=g.description,
                ward_name=ward_obj.name,
                category_name=g.category_name,
                location=g.location,
                status=g.status,
            )
        )

    db.commit()
    return {
        "wards": db.query(Ward).count(),
        "categories": db.query(Category).count(),
        "officers": db.query(Officer).count(),
        "grievances": db.query(Grievance).count(),
    }
