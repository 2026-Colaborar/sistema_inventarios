from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError
from flask_login import (
    LoginManager, UserMixin,
    login_user, logout_user,
    login_required
)

# ================= CONFIGURACIÓN =================
app = Flask(__name__)
app.secret_key = "clave_secreta_segura"

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "mysql+pymysql://root:@localhost/sisedagbd"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# ================= MODELOS =================

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(100))
    quantity = db.Column(db.Integer, default=0)
    price = db.Column(db.Float, default=0)
    location = db.Column(db.String(50))

class Supplier(db.Model):
    __tablename__ = "suppliers"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact = db.Column(db.String(100))


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(50), nullable=False)

# =======  Esta es para escalar el proyecto =======

# == class Client(db.Model):
# ==    __tablename__ = "clients"

# ==   id = db.Column(db.Integer, primary_key=True)
# ==   nombre = db.Column(db.String(100), nullable=False)
# ==    telefono = db.Column(db.String(50))
# ==    nit = db.Column(db.String(50))
# ==    direccion = db.Column(db.String(150))
#   email = db.Column(db.String(100))

# ================= USER LOADER =================
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ================= LOGIN =================
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(
            username=request.form["username"],
            password=request.form["password"]
        ).first()

        if user:
            login_user(user)
            return redirect(url_for("dashboard"))

    return render_template("login.html")


# ================= REGISTRO =================

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        # Verificar si el usuario ya existe
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return "El usuario ya existe"

        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()

        return redirect(url_for("login"))

    return render_template("register.html")



# ================= LOGOUT =================
@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


# ================= DASHBOARD =================
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")

# ================= ÓRDENES DE SERVICIO =================

@app.route("/orders")
@login_required
def orders():
    orders = Order.query.all()
    return render_template("orders.html", orders=orders)


@app.route("/orders/add", methods=["POST"])
@login_required
def add_order():
    description = request.form["description"]
    status = request.form["status"]

    new_order = Order(description=description, status=status)
    db.session.add(new_order)
    db.session.commit()

    return redirect(url_for("orders"))


@app.route("/orders/edit/<int:id>", methods=["POST"])
@login_required
def edit_order(id):
    order = Order.query.get_or_404(id)
    order.description = request.form["description"]
    order.status = request.form["status"]

    db.session.commit()
    return redirect(url_for("orders"))


@app.route("/orders/delete/<int:id>")
@login_required
def delete_order(id):
    order = Order.query.get_or_404(id)
    db.session.delete(order)
    db.session.commit()
    return redirect(url_for("orders"))

# ================= INVENTARIO =================

@app.route("/inventory")
@login_required
def inventory():
    products = Product.query.all()
    return render_template("inventory.html", products=products)


@app.route("/inventory/add", methods=["POST"])
@login_required
def add_product():
    try:
        new_product = Product(
            code=request.form["code"],
            name=request.form["name"],
            category=request.form["category"],
            quantity=int(request.form["quantity"]),
            price=float(request.form["price"]),
            location=request.form["location"]
        )

        db.session.add(new_product)
        db.session.commit()
        flash("✅ Producto agregado correctamente", "success")

    except IntegrityError:
        db.session.rollback()
        flash("❌ El código del producto ya existe", "danger")

    return redirect(url_for("inventory"))


@app.route("/inventory/edit/<int:id>", methods=["POST"])
@login_required
def edit_product(id):
    product = Product.query.get_or_404(id)

    product.code = request.form["code"]
    product.name = request.form["name"]
    product.category = request.form["category"]
    product.quantity = int(request.form["quantity"])
    product.price = float(request.form["price"])
    product.location = request.form["location"]

    db.session.commit()
    flash("✏️ Producto actualizado correctamente", "success")
    return redirect(url_for("inventory"))


@app.route("/inventory/delete/<int:id>")
@login_required
def delete_product(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()

    flash("🗑️ Producto eliminado", "success")
    return redirect(url_for("inventory"))

# ================= Base de Datos =================

@app.route("/debug/products")
@login_required
def debug_products():
    products = Product.query.all()
    return {
        "products": [
            {
                "id": p.id,
                "code": p.code,
                "name": p.name,
                "category": p.category,
                "quantity": p.quantity,
                "price": p.price,
                "location": p.location
            } for p in products
        ]
    }

# ================= PROVEEDORES =================

@app.route("/suppliers")
@login_required
def suppliers():
    suppliers = Supplier.query.all()
    return render_template("suppliers.html", suppliers=suppliers)


@app.route("/suppliers/add", methods=["POST"])
@login_required
def add_supplier():
    name = request.form["name"]
    contact = request.form["contact"]

    supplier = Supplier(name=name, contact=contact)
    db.session.add(supplier)
    db.session.commit()

    return redirect(url_for("suppliers"))


@app.route("/suppliers/edit/<int:id>", methods=["POST"])
@login_required
def edit_supplier(id):
    supplier = Supplier.query.get_or_404(id)
    supplier.name = request.form["name"]
    supplier.contact = request.form["contact"]

    db.session.commit()
    return redirect(url_for("suppliers"))


@app.route("/suppliers/delete/<int:id>")
@login_required
def delete_supplier(id):
    supplier = Supplier.query.get_or_404(id)
    db.session.delete(supplier)
    db.session.commit()
    return redirect(url_for("suppliers"))

# ================= REPORTES =================

@app.route("/reports")
@login_required
def reports():
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_suppliers = Supplier.query.count()
    low_stock = Product.query.filter(Product.quantity < 5).count()

    return render_template(
        "reports.html",
        total_products=total_products,
        total_orders=total_orders,
        total_suppliers=total_suppliers,
        low_stock=low_stock
    )

# ================= INICIO APP =================
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)


