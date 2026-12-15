"""Demo data: python -m app.seed

Safe to run more than once. It does nothing when users already exist.
"""

import random
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal, utc_now
from app.core.security import hash_password
from app.models import (
    Approval,
    ApprovalStatus,
    Customer,
    MovementType,
    Order,
    OrderEvent,
    OrderItem,
    OrderStatus,
    Product,
    Role,
    StockMovement,
    User,
)

DEMO_PASSWORD = "Demo@1234"
HISTORY_DAYS = 60

USERS = [
    ("Meera Nair", "manager@godown.example", Role.MANAGER),
    ("Arvind Rao", "manager2@godown.example", Role.MANAGER),
    ("Karthik Subramanian", "sales@godown.example", Role.SALES),
    ("Divya Prakash", "sales2@godown.example", Role.SALES),
]

# sku, name, unit, price, tax %, final stock, reorder level, usual order quantity
PRODUCTS = [
    ("WIR-15-RD", "Copper wire 1.5 sq mm, red, 90 m", "coil", 1680, 18, 84, 25, 5),
    ("WIR-25-BL", "Copper wire 2.5 sq mm, blue, 90 m", "coil", 2640, 18, 61, 25, 5),
    ("MCB-16A-SP", "MCB 16 A single pole", "pcs", 189, 18, 340, 100, 24),
    ("MCB-32A-DP", "MCB 32 A double pole", "pcs", 648, 18, 46, 50, 10),
    ("DBX-08W", "Distribution box, 8 way", "pcs", 1290, 18, 22, 15, 4),
    ("SWT-6A-1W", "Switch 6 A one way", "pcs", 42, 18, 1250, 300, 80),
    ("SKT-16A", "Socket 16 A with shutter", "pcs", 138, 18, 415, 120, 30),
    ("LED-BLB-9W", "LED bulb 9 W, cool white", "pcs", 95, 12, 18, 200, 60),
    ("LED-PNL-18W", "LED panel 18 W, round", "pcs", 465, 12, 132, 40, 12),
    ("LED-STR-5M", "LED strip 5 m with driver", "set", 720, 12, 0, 12, 4),
    ("FAN-CLG-12", "Ceiling fan 1200 mm, brown", "pcs", 2150, 18, 37, 15, 4),
    ("FAN-EXH-09", "Exhaust fan 230 mm", "pcs", 1340, 18, 9, 10, 3),
    ("CND-PVC-25", "PVC conduit 25 mm, 3 m", "length", 88, 18, 620, 150, 50),
    ("TAP-INS-10", "Insulation tape, pack of 10", "pack", 120, 18, 205, 60, 12),
    ("INV-900VA", "Home inverter 900 VA", "pcs", 6450, 18, 16, 5, 2),
    ("BAT-150AH", "Tubular battery 150 Ah", "pcs", 14800, 18, 21, 6, 2),
]

CUSTOMERS = [
    (
        "Sri Balaji Electricals",
        "orders@balajielectricals.example",
        "+91 98400 11220",
        "33ABCDE1234F1Z5",
        "14 Ritchie Street, Chennai 600002",
    ),
    (
        "Coastal Builders LLP",
        "purchase@coastalbuilders.example",
        "+91 98840 22331",
        "33PQRSX5678L1Z2",
        "Plot 7, OMR, Sholinganallur, Chennai 600119",
    ),
    (
        "Annai Hardware Mart",
        None,
        "+91 94440 33442",
        None,
        "22 Big Bazaar Street, Tiruchirappalli 620008",
    ),
    (
        "Green Leaf Interiors",
        "accounts@greenleaf.example",
        "+91 99620 44553",
        "29LMNOP4321K1Z8",
        "80 Feet Road, Indiranagar, Bengaluru 560038",
    ),
    (
        "Vasantham Apartments Association",
        "office@vasantham.example",
        "044 2434 5566",
        None,
        "5th Avenue, Anna Nagar, Chennai 600040",
    ),
    (
        "Deccan Power Contractors",
        "stores@deccanpower.example",
        "+91 90000 55664",
        "36GHIJK8765M1Z3",
        "Balanagar Industrial Area, Hyderabad 500037",
    ),
]

REJECTION_REASONS = [
    "Last invoice is still unpaid.",
    "Quantity looks too high for this site. Check with the customer first.",
]


def _build_order(
    rng: random.Random, products: list[Product], usual: dict[int, int], large: bool
) -> tuple[list[OrderItem], Decimal, Decimal]:
    chosen = rng.sample(products, rng.randint(3, 5) if large else rng.randint(1, 4))
    items, subtotal, tax = [], Decimal(0), Decimal(0)
    for product in chosen:
        quantity = max(1, round(usual[product.id] * rng.uniform(0.5, 1.6) * (3 if large else 1)))
        line_total = product.price * quantity
        items.append(
            OrderItem(
                product=product,
                quantity=quantity,
                unit_price=product.price,
                tax_rate=product.tax_rate,
                line_total=line_total,
            )
        )
        subtotal += line_total
        tax += (line_total * product.tax_rate / 100).quantize(Decimal("0.01"))
    return items, subtotal, tax


def seed(db: Session) -> bool:
    if db.scalar(select(User.id).limit(1)):
        return False

    rng = random.Random(10)  # same demo data every time
    limit = get_settings().approval_limit
    now = utc_now()
    start = now - timedelta(days=HISTORY_DAYS)

    password_hash = hash_password(DEMO_PASSWORD)
    users = [
        User(name=name, email=email, role=role, password_hash=password_hash, created_at=start)
        for name, email, role in USERS
    ]
    managers, sales = users[:2], users[2:]
    customers = [
        Customer(name=n, email=e, phone=p, gstin=g, address=a, created_at=start)
        for n, e, p, g, a in CUSTOMERS
    ]
    products, usual, final_stock = [], {}, {}
    for sku, name, unit, price, tax_rate, _, reorder, _ in PRODUCTS:
        products.append(
            Product(
                sku=sku,
                name=name,
                unit=unit,
                price=Decimal(price),
                tax_rate=Decimal(tax_rate),
                reorder_level=reorder,
                on_hand=0,
                reserved=0,
                created_at=start,
            )
        )
    db.add_all([*users, *customers, *products])
    db.flush()
    for product, row in zip(products, PRODUCTS, strict=True):
        final_stock[product.id], usual[product.id] = row[5], row[7]

    # 1. Past orders. Remember what was sold, because opening stock must cover it.
    sales_log: list[tuple[datetime, OrderItem, Order, User]] = []
    sold = dict.fromkeys(final_stock, 0)
    for day in range(1, HISTORY_DAYS):
        minutes = sorted(rng.sample(range(480), rng.choice([0, 1, 1, 2, 2, 3])))
        for minute in minutes:  # 04:00 to 12:00 UTC is 9:30 am to 5:30 pm in India
            opening = (start + timedelta(days=day)).replace(hour=4, minute=0)
            created = opening + timedelta(minutes=minute)
            items, subtotal, tax = _build_order(rng, products, usual, large=rng.random() < 0.15)
            creator, manager = rng.choice(sales), rng.choice(managers)
            total = subtotal + tax
            needs_approval = total > limit
            rejected = needs_approval and rng.random() < 0.2
            decided = created + timedelta(minutes=rng.randint(15, 200)) if needs_approval else None
            finished = decided or created

            order = Order(
                customer=rng.choice(customers),
                created_by=creator,
                items=items,
                status=OrderStatus.REJECTED if rejected else OrderStatus.COMPLETED,
                subtotal=subtotal,
                tax=tax,
                total=total,
                created_at=created,
                completed_at=None if rejected else finished,
            )
            if needs_approval:
                order.approval = Approval(
                    status=ApprovalStatus.REJECTED if rejected else ApprovalStatus.APPROVED,
                    limit_amount=limit,
                    requested_at=created,
                    decided_by=manager,
                    decided_at=decided,
                    comment=rng.choice(REJECTION_REASONS) if rejected else "",
                )
            order.events = _events(order, creator, manager if needs_approval else creator, finished)
            db.add(order)
            db.flush()
            if not rejected:
                actor = manager if needs_approval else creator
                for item in items:
                    sold[item.product_id] += item.quantity
                    sales_log.append((finished, item, order, actor))

    # 2. Stock ledger: opening stock first, then every sale in time order.
    for product in products:
        product.on_hand = final_stock[product.id] + sold[product.id]
        if product.on_hand:
            db.add(
                StockMovement(
                    product=product,
                    type=MovementType.OPENING,
                    quantity=product.on_hand,
                    balance_after=product.on_hand,
                    user=managers[0],
                    note="Opening stock",
                    created_at=start,
                )
            )
    db.flush()
    for when, item, order, actor in sorted(sales_log, key=lambda row: row[0]):
        item.product.on_hand -= item.quantity
        db.add(
            StockMovement(
                product=item.product,
                type=MovementType.SALE,
                quantity=-item.quantity,
                balance_after=item.product.on_hand,
                user=actor,
                note=order.number,
                order_id=order.id,
                created_at=when,
            )
        )
        db.flush()

    # 3. Two orders that are waiting for a manager right now, with their stock on hold.
    by_sku = {product.sku: product for product in products}
    waiting = [
        (
            sales[0],
            customers[1],
            [("BAT-150AH", 4), ("INV-900VA", 4)],
            5,
            "Site handover on Friday.",
        ),
        (sales[1], customers[5], [("WIR-25-BL", 20), ("MCB-32A-DP", 20)], 3, ""),
    ]
    for creator, customer, lines, hours, notes in waiting:
        created = now - timedelta(hours=hours)
        items = []
        for sku, quantity in lines:
            product = by_sku[sku]
            product.reserved += quantity
            items.append(
                OrderItem(
                    product=product,
                    quantity=quantity,
                    unit_price=product.price,
                    tax_rate=product.tax_rate,
                    line_total=product.price * quantity,
                )
            )
        subtotal = sum(item.line_total for item in items)
        tax = sum(item.line_total * item.tax_rate / 100 for item in items)
        order = Order(
            customer=customer,
            created_by=creator,
            items=items,
            notes=notes,
            status=OrderStatus.PENDING_APPROVAL,
            subtotal=subtotal,
            tax=tax,
            total=subtotal + tax,
            created_at=created,
        )
        order.approval = Approval(limit_amount=limit, requested_at=created)
        order.events = _events(order, creator, creator, created)
        db.add(order)

    db.commit()
    return True


def _events(order: Order, creator: User, actor: User, finished: datetime) -> list[OrderEvent]:
    def event(user: User, message: str, when: datetime) -> OrderEvent:
        return OrderEvent(user=user, message=message, created_at=when)

    if order.approval is None:
        return [
            event(
                creator,
                "Created the order. It is within the limit, so no approval needed.",
                order.created_at,
            ),
            event(creator, "Stock updated and order completed.", finished),
        ]
    events = [
        event(
            creator,
            "Created the order and sent it for approval. Stock is on hold.",
            order.created_at,
        )
    ]
    if order.status == OrderStatus.REJECTED:
        events.append(
            event(
                actor,
                f"Rejected the order and released the stock. Reason: {order.approval.comment}",
                finished,
            )
        )
    elif order.status == OrderStatus.COMPLETED:
        events.append(event(actor, "Approved the order.", finished))
        events.append(event(actor, "Stock updated and order completed.", finished))
    return events


if __name__ == "__main__":
    with SessionLocal() as session:
        created = seed(session)
    print(
        f"Demo data added. Password for every demo user: {DEMO_PASSWORD}"
        if created
        else "Users already exist, so no demo data was added."
    )
