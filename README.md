# 🫙 Aureum Oil Shop

A full-featured Flask e-commerce application for selling premium oils, with user authentication, shopping cart, order management, and a complete admin panel.

---

## ✨ Features

### Customer
- Browse oils by category (Cooking, Essential, Hair & Skin, Medicinal)
- Search and filter products
- Product detail pages with related products
- Add to cart, update quantities, remove items
- Checkout with order confirmation
- View order history and order details

### Admin
- Dashboard with revenue & stats overview
- Full product CRUD (add, edit, delete, feature toggle)
- User management (promote/demote admin, delete users)
- Order management with status updates

---

## 🚀 Quick Start (Local)

```bash
# 1. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python app.py
```

Open `http://localhost:5000`

**Demo credentials:**
| Role  | Username | Password  |
|-------|----------|-----------|
| Admin | admin    | admin123  |

---

## 📁 Project Structure

```
oilshop/
├── app.py                    # Main Flask app (routes, models, config)
├── application.py            # AWS EB WSGI entry point
├── Procfile                  # Gunicorn process config
├── requirements.txt          # Python dependencies
├── .ebextensions/
│   └── python.config         # Elastic Beanstalk settings
├── static/
│   ├── css/style.css         # Full stylesheet
│   └── js/main.js            # Client-side JS
└── templates/
    ├── base.html             # Base layout with navbar & footer
    ├── index.html            # Homepage (hero, featured, categories)
    ├── shop.html             # Shop listing with filters
    ├── product_detail.html   # Product page with add-to-cart
    ├── login.html            # Login form
    ├── register.html         # Registration form
    ├── cart.html             # Shopping cart
    ├── checkout.html         # Checkout with address form
    ├── orders.html           # Order history
    ├── order_detail.html     # Single order view
    └── admin/
        ├── base.html         # Admin layout with sidebar
        ├── dashboard.html    # Stats & recent orders
        ├── products.html     # Product list
        ├── product_form.html # Add/Edit product
        ├── users.html        # User management
        └── orders.html       # All orders with status update
```

---

## ☁️ Deploy to AWS Elastic Beanstalk

### Prerequisites
- AWS account
- AWS CLI installed and configured (`aws configure`)
- EB CLI installed (`pip install awsebcli`)

### Steps

```bash
# 1. Initialize EB application (one-time)
cd oilshop
eb init -p python-3.11 aureum-oilshop --region ap-south-1

# 2. Create the environment & deploy
eb create aureum-production

# 3. For subsequent deployments
eb deploy

# 4. Open in browser
eb open
```

### Environment Variables (set in EB Console or .ebextensions)
| Variable     | Description                         |
|--------------|-------------------------------------|
| `SECRET_KEY` | Flask secret key (change in prod!)  |
| `DATABASE_URL` | SQLAlchemy DB URI (default: SQLite) |

> **Note:** For production, replace SQLite with RDS PostgreSQL:  
> `DATABASE_URL=postgresql://user:pass@rds-endpoint/dbname`

---

## 🗄️ Database

SQLite is used by default (`oilshop.db` created automatically).  
The database is seeded on first run with:
- 1 admin user
- 12 sample oil products across 4 categories

For production deployments, switch to PostgreSQL (AWS RDS) by setting the `DATABASE_URL` environment variable.

---

## 🔑 Admin Access

Go to `/admin` after logging in with an admin account.

To promote a user to admin via Python shell:
```python
from app import app, db, User
with app.app_context():
    user = User.query.filter_by(username='youruser').first()
    user.is_admin = True
    db.session.commit()
```

---

## 🛠️ Tech Stack

| Layer       | Technology                      |
|-------------|----------------------------------|
| Backend     | Flask 3.0, Python 3.11          |
| Database    | SQLite / PostgreSQL via SQLAlchemy |
| Auth        | Werkzeug password hashing, Flask session |
| Templates   | Jinja2                          |
| Frontend    | Vanilla CSS + JS (no framework) |
| Fonts       | Cormorant Garamond + DM Sans    |
| Server      | Gunicorn                        |
| Deployment  | AWS Elastic Beanstalk           |
