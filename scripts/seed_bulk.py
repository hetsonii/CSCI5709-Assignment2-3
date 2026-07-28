"""
Bulk load-test data generator for Assignment 3.

Creates ~20 demo users and one large "Load Test" group with thousands of
expenses and expense_shares, so that the *existing* missing indexes on
expenses.group_id / group_members.group_id / group_members.user_id /
expense_shares.expense_id manifest as measurable query latency under
JMeter load (see the report's baseline-vs-optimized comparison).

Run against the dockerized stack with:
    DATABASE_URL=postgresql://ledgr:ledgr@localhost:5432/ledgr python scripts/seed_bulk.py

Idempotent: re-running skips users/group that already exist, but will
top up expenses until EXPENSE_COUNT is reached.
"""

import csv
import os
import random
import sys
import time
import uuid
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, Base, engine
from app.models import User, UserRole, Group, GroupMember, Expense, ExpenseShare
from app.security import hash_password

USER_COUNT = 20
EXPENSE_COUNT = 5000
GROUP_NAME = "Load Test"

DESCRIPTIONS = [
    "Groceries", "Electricity bill", "Internet", "Uber ride", "Dinner out",
    "Movie night", "Concert tickets", "Gas", "Coffee run", "Streaming subscription",
    "Gym membership", "Weekend trip", "Pizza night", "Office supplies", "Cleaning supplies",
]


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    print("Hashing shared demo password once...")
    shared_hash = hash_password("Password123")

    users = []
    for i in range(USER_COUNT):
        email = f"loadtest{i}@test.com"
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            users.append(existing)
            continue
        user = User(
            full_name=f"Load Test User {i}",
            email=email,
            password_hash=shared_hash,
            role=UserRole.member,
        )
        db.add(user)
        db.flush()
        users.append(user)
    db.commit()
    print(f"Users ready: {len(users)}")

    jmeter_csv_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "monitoring", "jmeter", "users.csv",
    )
    os.makedirs(os.path.dirname(jmeter_csv_path), exist_ok=True)
    with open(jmeter_csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["email", "password", "user_id"])
        for u in users:
            writer.writerow([u.email, "Password123", u.id])
    print(f"Wrote JMeter credentials CSV to {jmeter_csv_path}")

    group = db.query(Group).filter(Group.name == GROUP_NAME).first()
    if not group:
        group = Group(name=GROUP_NAME, created_by=users[0].id)
        db.add(group)
        db.flush()
        for i, user in enumerate(users):
            db.add(GroupMember(group_id=group.id, user_id=user.id, is_group_admin=(i == 0)))
        db.commit()
        print(f"Created group '{GROUP_NAME}' with id: {group.id}")
    else:
        print(f"Group '{GROUP_NAME}' already exists with id: {group.id}")

    group_id_path = os.path.join(os.path.dirname(jmeter_csv_path), "group_id.txt")
    with open(group_id_path, "w") as f:
        f.write(group.id)

    existing_expense_count = db.query(Expense).filter(Expense.group_id == group.id).count()
    to_create = EXPENSE_COUNT - existing_expense_count
    if to_create <= 0:
        print(f"Already have {existing_expense_count} expenses, nothing to do.")
        db.close()
        return

    print(f"Creating {to_create} expenses ({to_create * USER_COUNT} shares)...")
    user_ids = [u.id for u in users]
    now = datetime.utcnow()
    start = time.time()

    batch_size = 200
    created = 0
    while created < to_create:
        n = min(batch_size, to_create - created)
        expense_rows = []
        for _ in range(n):
            total = round(random.uniform(8, 400), 2)
            paid_by = random.choice(user_ids)
            created_at = now - timedelta(days=random.uniform(0, 180))
            expense_rows.append({
                "id": str(uuid.uuid4()),
                "group_id": group.id,
                "description": random.choice(DESCRIPTIONS),
                "total_amount": total,
                "paid_by": paid_by,
                "split_mode": "equal",
                "tax_amount": 0.0,
                "tip_amount": 0.0,
                "discount_amount": 0.0,
                "created_at": created_at,
            })

        db.bulk_insert_mappings(Expense, expense_rows)

        share_rows = []
        for row in expense_rows:
            share_amount = round(row["total_amount"] / USER_COUNT, 2)
            for uid in user_ids:
                share_rows.append({
                    "id": str(uuid.uuid4()),
                    "expense_id": row["id"],
                    "user_id": uid,
                    "share_amount": share_amount,
                    "settled": False,
                })
        db.bulk_insert_mappings(ExpenseShare, share_rows)
        db.commit()

        created += n
        elapsed = time.time() - start
        print(f"  {created}/{to_create} expenses ({elapsed:.1f}s elapsed)", end="\r")

    print(f"\nDone. Created {created} expenses, {created * USER_COUNT} shares in {time.time() - start:.1f}s.")
    print(f"\nDemo accounts (all use password: Password123):")
    for u in users[:3]:
        print(f"  {u.email}  ->  user_id: {u.id}")
    print(f"  ... and {len(users) - 3} more (loadtest0..loadtest{USER_COUNT-1}@test.com)")
    print(f"\nLoad Test group id: {group.id}")

    db.close()


if __name__ == "__main__":
    main()
