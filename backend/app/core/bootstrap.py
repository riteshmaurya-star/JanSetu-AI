from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.department import Department
from app.models.officer_profile import OfficerProfile
from app.models.user import User

DEFAULT_DEPARTMENTS = [
    (
        "Roads & Transport",
        "Potholes, damaged roads, street signage, traffic signals, and public transport infrastructure.",
    ),
    (
        "Water Supply",
        "Drinking water shortages, pipeline leaks, contamination, and pressure issues.",
    ),
    (
        "Electricity",
        "Power outages, streetlight faults, transformer sparks, and exposed electrical wiring.",
    ),
    (
        "Sanitation",
        "Waste collection, clogged drains, sewage overflow, and public cleanliness.",
    ),
    (
        "Public Safety",
        "Structural hazards, gas leaks, missing safety barriers, and emergency access issues.",
    ),
]


def seed_database(db: Session, verbose: bool = False) -> None:
    """Idempotently seed default departments, admin, and officer accounts."""
    dept_map: dict[str, Department] = {}
    for name, description in DEFAULT_DEPARTMENTS:
        dept = db.query(Department).filter(Department.name == name).first()
        if not dept:
            dept = Department(
                id=str(uuid.uuid4()),
                name=name,
                description=description,
            )
            db.add(dept)
            db.flush()
            if verbose:
                print(f"Created department: {name}")
        elif verbose:
            print(f"Department exists: {name}")
        dept_map[name] = dept

    admin_email = "admin@jansetu.ai"
    admin = db.query(User).filter(User.email == admin_email).first()
    if not admin:
        admin = User(
            id=str(uuid.uuid4()),
            email=admin_email,
            display_name="System Administrator",
            password_hash=hash_password("Admin@123456"),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.flush()
        if verbose:
            print(f"Created admin user: {admin_email}")
    elif verbose:
        print(f"Admin user exists: {admin_email}")

    officer_email = "officer@jansetu.ai"
    officer = db.query(User).filter(User.email == officer_email).first()
    if not officer:
        officer = User(
            id=str(uuid.uuid4()),
            email=officer_email,
            display_name="Field Grievance Officer",
            password_hash=hash_password("Officer@123456"),
            role="officer",
            is_active=True,
        )
        db.add(officer)
        db.flush()
        if verbose:
            print(f"Created officer user: {officer_email}")
    elif verbose:
        print(f"Officer user exists: {officer_email}")

    roads_dept = dept_map["Roads & Transport"]
    profile = db.query(OfficerProfile).filter(OfficerProfile.user_id == officer.id).first()
    if not profile:
        profile = OfficerProfile(
            id=str(uuid.uuid4()),
            user_id=officer.id,
            department_id=roads_dept.id,
            designation="Senior Field Officer",
        )
        db.add(profile)
        if verbose:
            print(f"Assigned officer {officer_email} to {roads_dept.name}")

    db.commit()
