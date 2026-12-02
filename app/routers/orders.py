from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Order, OrderItem, Product, User
from app.schemas import OrderCreate, OrderOut

router = APIRouter(prefix="/orders", tags=["orders"])


def _get_own_order(order_id: int, db: Session, user: User) -> Order:
    order = db.get(Order, order_id)
    # Return 404 (not 403) so users can't probe for other people's order IDs.
    if not order or (order.user_id != user.id and not user.is_admin):
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/", response_model=OrderOut, status_code=201)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Merge duplicate lines for the same product.
    quantities: dict[int, int] = {}
    for line in payload.items:
        quantities[line.product_id] = quantities.get(line.product_id, 0) + line.quantity

    products = db.scalars(
        select(Product).where(Product.id.in_(quantities), Product.is_active.is_(True))
    ).all()
    found = {p.id: p for p in products}

    missing = set(quantities) - set(found)
    if missing:
        raise HTTPException(status_code=404, detail=f"Products not found: {sorted(missing)}")

    order = Order(user_id=user.id)
    total = 0.0
    for product_id, qty in quantities.items():
        product = found[product_id]
        if product.stock < qty:
            raise HTTPException(status_code=400, detail=f"Not enough stock for '{product.name}'")
        product.stock -= qty
        order.items.append(OrderItem(product_id=product_id, quantity=qty, unit_price=product.price))
        total += product.price * qty
    order.total = round(total, 2)

    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.get("/", response_model=list[OrderOut])
def my_orders(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stmt = select(Order).where(Order.user_id == user.id).order_by(Order.id.desc())
    return db.scalars(stmt).all()


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _get_own_order(order_id, db, user)


@router.post("/{order_id}/pay", response_model=OrderOut)
def pay_order(order_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Mock payment. Swap in Stripe/Razorpay here later."""
    order = _get_own_order(order_id, db, user)
    if order.status != "pending":
        raise HTTPException(status_code=400, detail=f"Cannot pay an order that is {order.status}")
    order.status = "paid"
    db.commit()
    db.refresh(order)
    return order


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    order = _get_own_order(order_id, db, user)
    if order.status != "pending":
        raise HTTPException(status_code=400, detail=f"Cannot cancel an order that is {order.status}")
    for item in order.items:
        product = db.get(Product, item.product_id)
        if product:
            product.stock += item.quantity  # put stock back
    order.status = "cancelled"
    db.commit()
    db.refresh(order)
    return order
