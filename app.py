from flask import Flask, render_template, request, redirect
import mysql.connector
from datetime import datetime

app = Flask(__name__)

# ✅ Connect to MySQL
db = mysql.connector.connect(
    host="localhost",
    user="root",        # change to your MySQL username
    password="root@123", # change to your MySQL password
    database="medical_inventory"  # make sure this matches your DB name
)
cursor = db.cursor(dictionary=True)

# ✅ Inventory page: only add medicine form
@app.route("/")
def home():
    return render_template("inventory.html")

# ✅ Add new medicine (with barcode)
@app.route("/add", methods=["POST"])
def add_item():
    barcode = request.form["barcode"]
    name = request.form["name"]
    batch = request.form["batch"]
    expiry = request.form["expiry"]
    qty = int(request.form["qty"])
    price = float(request.form["price"])

    cursor.execute(
        "INSERT INTO inventory (barcode, name, batch_no, expiry_date, quantity, price) VALUES (%s, %s, %s, %s, %s, %s)",
        (barcode, name, batch, expiry, qty, price)
    )
    db.commit()
    return redirect("/")

# ✅ Medicines page: view all medicines
@app.route("/medicines")
def medicines():
    cursor.execute("SELECT * FROM inventory ORDER BY name ASC")
    meds = cursor.fetchall()
    return render_template("medicines.html", meds=meds)

# ✅ Sell medicine
@app.route("/sell/<int:item_id>", methods=["POST"])
def sell_item(item_id):
    qty = int(request.form["qty"])
    # reduce stock
    cursor.execute("UPDATE inventory SET quantity = quantity - %s WHERE id = %s", (qty, item_id))
    db.commit()
    # log sale
    cursor.execute("INSERT INTO sales (item_id, qty) VALUES (%s, %s)", (item_id, qty))
    db.commit()
    return redirect("/medicines")

# ✅ Alerts: expiring soon + low stock
@app.route("/alerts")
def alerts():
    today = datetime.today().strftime('%Y-%m-%d')
    cursor.execute("SELECT * FROM inventory WHERE expiry_date <= DATE_ADD(%s, INTERVAL 30 DAY)", (today,))
    expiring = cursor.fetchall()

    cursor.execute("SELECT * FROM inventory WHERE quantity < 5")
    low_stock = cursor.fetchall()

    return render_template("alerts.html", expiring=expiring, low_stock=low_stock)

# ✅ Reports: sales summary + top items
@app.route("/reports")
def reports():
    cursor.execute("SELECT SUM(qty) as total_sales FROM sales")
    total_sales = cursor.fetchone()["total_sales"]

    cursor.execute("""
        SELECT name, SUM(qty) as sold 
        FROM sales 
        JOIN inventory ON sales.item_id=inventory.id 
        GROUP BY name 
        ORDER BY sold DESC LIMIT 5
    """)
    top_items = cursor.fetchall()

    return render_template("reports.html", total_sales=total_sales, top_items=top_items)

if __name__ == "__main__":
    app.run(debug=True)