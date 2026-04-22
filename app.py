from flask import Flask, render_template, redirect, url_for, flash, request, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'oilshop-dev-secret-2024')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:////tmp/oilshop.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    orders = db.relationship('Order', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=0)
    image_url = db.Column(db.String(300), default='')
    featured = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    order_items = db.relationship('OrderItem', backref='product', lazy=True)


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), default='Pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship('OrderItem', backref='order', lazy=True)


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in.', 'warning')
            return redirect(url_for('login'))
        user = db.session.get(User, session['user_id'])
        if not user or not user.is_admin:
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated

@app.context_processor
def inject_globals():
    user = None
    cart_count = 0
    if 'user_id' in session:
        user = db.session.get(User, session['user_id'])
        cart = session.get('cart', {})
        cart_count = sum(cart.values())
    return dict(current_user=user, cart_count=cart_count)

@app.route('/')
def index():
    featured = Product.query.filter_by(featured=True).limit(6).all()
    categories = db.session.query(Product.category).distinct().all()
    categories = [c[0] for c in categories]
    return render_template('index.html', featured=featured, categories=categories)

@app.route('/shop')
def shop():
    category = request.args.get('category', '')
    search = request.args.get('search', '')
    query = Product.query
    if category:
        query = query.filter_by(category=category)
    if search:
        query = query.filter(Product.name.ilike(f'%{search}%'))
    products = query.all()
    categories = db.session.query(Product.category).distinct().all()
    categories = [c[0] for c in categories]
    return render_template('shop.html', products=products, categories=categories,
                           selected_category=category, search=search)

@app.route('/product/<int:id>')
def product_detail(id):
    product = db.session.get(Product, id)
    if not product:
        return render_template('404.html'), 404
    related = Product.query.filter_by(category=product.category).filter(Product.id != id).limit(3).all()
    return render_template('product_detail.html', product=product, related=related)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        if not all([username, email, password, confirm]):
            flash('All fields are required.', 'danger')
        elif password != confirm:
            flash('Passwords do not match.', 'danger')
        elif len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
        elif User.query.filter_by(username=username).first():
            flash('Username already taken.', 'danger')
        elif User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            flash(f'Welcome back, {user.username}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/cart')
@login_required
def cart():
    cart = session.get('cart', {})
    items = []
    total = 0
    for pid, qty in cart.items():
        product = db.session.get(Product, int(pid))
        if product:
            subtotal = product.price * qty
            total += subtotal
            items.append({'product': product, 'quantity': qty, 'subtotal': subtotal})
    return render_template('cart.html', items=items, total=total)

@app.route('/cart/add/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return redirect(url_for('shop'))
    qty = int(request.form.get('quantity', 1))
    cart = session.get('cart', {})
    key = str(product_id)
    cart[key] = cart.get(key, 0) + qty
    if cart[key] > product.stock:
        cart[key] = product.stock
    session['cart'] = cart
    session.modified = True
    flash(f'"{product.name}" added to cart.', 'success')
    return redirect(request.referrer or url_for('shop'))

@app.route('/cart/remove/<int:product_id>')
@login_required
def remove_from_cart(product_id):
    cart = session.get('cart', {})
    cart.pop(str(product_id), None)
    session['cart'] = cart
    session.modified = True
    flash('Item removed from cart.', 'info')
    return redirect(url_for('cart'))

@app.route('/cart/update', methods=['POST'])
@login_required
def update_cart():
    cart = session.get('cart', {})
    for key in list(cart.keys()):
        qty = request.form.get(f'qty_{key}', 0, type=int)
        if qty <= 0:
            cart.pop(key, None)
        else:
            product = db.session.get(Product, int(key))
            if product:
                cart[key] = min(qty, product.stock)
    session['cart'] = cart
    session.modified = True
    flash('Cart updated.', 'success')
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart = session.get('cart', {})
    if not cart:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('shop'))
    items = []
    total = 0
    for pid, qty in cart.items():
        product = db.session.get(Product, int(pid))
        if product:
            subtotal = product.price * qty
            total += subtotal
            items.append({'product': product, 'quantity': qty, 'subtotal': subtotal})
    if request.method == 'POST':
        order = Order(user_id=session['user_id'], total=total, status='Confirmed')
        db.session.add(order)
        db.session.flush()
        for item in items:
            oi = OrderItem(
                order_id=order.id,
                product_id=item['product'].id,
                quantity=item['quantity'],
                unit_price=item['product'].price
            )
            item['product'].stock = max(0, item['product'].stock - item['quantity'])
            db.session.add(oi)
        db.session.commit()
        session.pop('cart', None)
        flash(f'Order #{order.id} placed successfully!', 'success')
        return redirect(url_for('order_detail', order_id=order.id))
    return render_template('checkout.html', items=items, total=total)

@app.route('/orders')
@login_required
def orders():
    user_orders = Order.query.filter_by(user_id=session['user_id']).order_by(Order.created_at.desc()).all()
    return render_template('orders.html', orders=user_orders)

@app.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        return redirect(url_for('orders'))
    if order.user_id != session['user_id'] and not db.session.get(User, session['user_id']).is_admin:
        flash('Access denied.', 'danger')
        return redirect(url_for('orders'))
    return render_template('order_detail.html', order=order)

@app.route('/admin')
@admin_required
def admin_dashboard():
    stats = {
        'users': User.query.count(),
        'products': Product.query.count(),
        'orders': Order.query.count(),
        'revenue': db.session.query(db.func.sum(Order.total)).scalar() or 0
    }
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
    return render_template('admin/dashboard.html', stats=stats, recent_orders=recent_orders)

@app.route('/admin/products')
@admin_required
def admin_products():
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template('admin/products.html', products=products)

@app.route('/admin/products/new', methods=['GET', 'POST'])
@admin_required
def admin_product_new():
    if request.method == 'POST':
        p = Product(
            name=request.form['name'],
            category=request.form['category'],
            description=request.form['description'],
            price=float(request.form['price']),
            stock=int(request.form['stock']),
            image_url=request.form.get('image_url', ''),
            featured='featured' in request.form
        )
        db.session.add(p)
        db.session.commit()
        flash('Product added successfully.', 'success')
        return redirect(url_for('admin_products'))
    return render_template('admin/product_form.html', product=None, action='Add')

@app.route('/admin/products/<int:id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_product_edit(id):
    p = db.session.get(Product, id)
    if not p:
        return redirect(url_for('admin_products'))
    if request.method == 'POST':
        p.name = request.form['name']
        p.category = request.form['category']
        p.description = request.form['description']
        p.price = float(request.form['price'])
        p.stock = int(request.form['stock'])
        p.image_url = request.form.get('image_url', '')
        p.featured = 'featured' in request.form
        db.session.commit()
        flash('Product updated.', 'success')
        return redirect(url_for('admin_products'))
    return render_template('admin/product_form.html', product=p, action='Edit')

@app.route('/admin/products/<int:id>/delete', methods=['POST'])
@admin_required
def admin_product_delete(id):
    p = db.session.get(Product, id)
    if p:
        db.session.delete(p)
        db.session.commit()
        flash('Product deleted.', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/users')
@admin_required
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/<int:id>/toggle-admin', methods=['POST'])
@admin_required
def admin_toggle_admin(id):
    user = db.session.get(User, id)
    if not user:
        return redirect(url_for('admin_users'))
    if user.id == session['user_id']:
        flash("You can't change your own admin status.", 'warning')
    else:
        user.is_admin = not user.is_admin
        db.session.commit()
        flash(f"Admin status updated for {user.username}.", 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/users/<int:id>/delete', methods=['POST'])
@admin_required
def admin_user_delete(id):
    user = db.session.get(User, id)
    if not user:
        return redirect(url_for('admin_users'))
    if user.id == session['user_id']:
        flash("You can't delete your own account here.", 'warning')
    else:
        db.session.delete(user)
        db.session.commit()
        flash(f'User {user.username} deleted.', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/orders')
@admin_required
def admin_orders():
    all_orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=all_orders)

@app.route('/admin/orders/<int:id>/status', methods=['POST'])
@admin_required
def admin_order_status(id):
    order = db.session.get(Order, id)
    if order:
        order.status = request.form['status']
        db.session.commit()
        flash('Order status updated.', 'success')
    return redirect(url_for('admin_orders'))


def seed_db():
    if User.query.first():
        return
    admin = User(username='admin', email='admin@oilshop.com', is_admin=True)
    admin.set_password('admin123')
    db.session.add(admin)
    oils = [
        ('Extra Virgin Olive Oil', 'Cooking Oils', 'Cold-pressed from handpicked Mediterranean olives. Rich in antioxidants and healthy monounsaturated fats. Perfect for salads, drizzling, and light sauteing.', 18.99, 50, True, 'https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?w=400'),
        ('Pure Coconut Oil', 'Cooking Oils', 'Unrefined, cold-pressed virgin coconut oil with a natural tropical aroma. Excellent for high-heat cooking, baking, and skin care.', 14.99, 40, True, 'https://images.unsplash.com/photo-1590779033100-9f60a05a013d?w=400'),
        ('Avocado Oil', 'Cooking Oils', 'Premium refined avocado oil with a high smoke point. Neutral flavor makes it ideal for grilling, roasting, and stir-frying.', 22.50, 30, False, 'https://images.unsplash.com/photo-1601039641847-7857b994d704?w=400'),
        ('Sesame Oil', 'Cooking Oils', 'Toasted sesame oil with a rich, nutty flavor. A staple in Asian cuisine, great for finishing dishes, marinades, and dressings.', 12.99, 60, False, 'https://images.unsplash.com/photo-1562155847-c05f7386b204?w=400'),
        ('Lavender Essential Oil', 'Essential Oils', 'Pure steam-distilled lavender oil. Known for its calming and relaxing properties. Ideal for aromatherapy, diffusers, and topical use.', 16.00, 25, True, 'https://images.unsplash.com/photo-1515377905703-c4788e51af15?w=400'),
        ('Peppermint Essential Oil', 'Essential Oils', 'High-menthol peppermint oil with a cool, invigorating scent. Supports focus, energy, and headache relief in aromatherapy blends.', 13.50, 35, False, 'https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=400'),
        ('Tea Tree Essential Oil', 'Essential Oils', 'Pharmaceutical-grade tea tree oil with powerful antimicrobial properties. Widely used in skincare, DIY cleaning products, and hair care.', 11.99, 45, False, 'https://images.unsplash.com/photo-1608248597279-f99d160bfcbc?w=400'),
        ('Argan Oil', 'Hair & Skin Oils', 'Liquid gold from Morocco. Rich in Vitamin E and fatty acids. Deeply nourishes hair, reduces frizz, and brightens skin complexion.', 28.00, 20, True, 'https://images.unsplash.com/photo-1526763120768-eff70c6aa9bc?w=400'),
        ('Jojoba Oil', 'Hair & Skin Oils', 'A lightweight, non-comedogenic wax ester that mimics the skin natural sebum. Perfect for moisturizing, makeup removal, and beard care.', 19.99, 30, False, 'https://images.unsplash.com/photo-1627467959547-215b6e8d2dda?w=400'),
        ('Rosehip Seed Oil', 'Hair & Skin Oils', 'Cold-pressed rosehip oil rich in retinol and Vitamin C. Proven to reduce scars, fine lines, and hyperpigmentation.', 24.99, 25, False, 'https://images.unsplash.com/photo-1556909048-9a25e9e80d25?w=400'),
        ('Black Seed Oil', 'Medicinal Oils', 'Also called Nigella Sativa oil, used for centuries in traditional medicine. Supports immunity, digestion, and overall wellness.', 20.00, 40, True, 'https://images.unsplash.com/photo-1607623814075-e51df1bdc82f?w=400'),
        ('Castor Oil', 'Hair & Skin Oils', 'Cold-pressed pure castor oil with high ricinoleic acid content. Promotes hair growth, thickens eyebrows, and softens skin.', 10.99, 55, False, 'https://images.unsplash.com/photo-1571781926291-c477ebfd024b?w=400'),
    ]
    for name, cat, desc, price, stock, featured, img in oils:
        p = Product(name=name, category=cat, description=desc, price=price,
                    stock=stock, featured=featured, image_url=img)
        db.session.add(p)
    db.session.commit()


with app.app_context():
    db.create_all()
    seed_db()

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000)
