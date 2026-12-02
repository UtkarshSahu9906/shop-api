# Shop API

A basic e-commerce backend built with FastAPI, SQLAlchemy (SQLite) and JWT auth.

## Run

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs

## Flow

1. `POST /auth/register`: the **first** user registered becomes admin
2. Click **Authorize** in /docs (username = your email) or `POST /auth/login`
3. Admin: `POST /products/` to add products
4. Anyone: `GET /products/`, then `POST /orders/` with `{"items":[{"product_id":1,"quantity":2}]}`
5. `POST /orders/{id}/pay` (mock) or `/cancel` (restores stock)

## Config

Set `SECRET_KEY` as an environment variable before deploying.
