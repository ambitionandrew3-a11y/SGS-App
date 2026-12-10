import os
import json
import csv
from datetime import datetime, date

from kivy.app import App
from kivy.metrics import dp, sp
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup

BLACK = (0.025, 0.04, 0.03, 1)
GREEN = (0.0, 0.72, 0.38, 1)
WHITE = (1, 1, 1, 1)
GREY = (0.13, 0.17, 0.15, 1)
Window.clearcolor = BLACK


def empty_data():
    return {"products": [], "sales": [], "repairs": [], "expenses": []}


class SGSApp(App):
    def build(self):
        self.title = "SGS"
        # Android private app storage. Data remains available between app launches.
        self.data_file = os.path.join(self.user_data_dir, "sgs_data.json")
        self.data = self.load_data()

        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        root.add_widget(Label(
            text="[b]SGS[/b]\\nSMART GADGET STORE",
            markup=True, color=GREEN, font_size=sp(24),
            size_hint_y=None, height=dp(70)
        ))
        self.content = BoxLayout(orientation="vertical")
        root.add_widget(self.content)
        self.show_dashboard()
        return root

    def load_data(self):
        data = empty_data()
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                for key in data:
                    if isinstance(saved.get(key), list):
                        data[key] = saved[key]
        except Exception:
            pass
        return data

    def save_data(self):
        os.makedirs(self.user_data_dir, exist_ok=True)
        temp = self.data_file + ".tmp"
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)
        os.replace(temp, self.data_file)

    def stamp(self):
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def money(self, value):
        return "₦{:,.2f}".format(float(value))

    def clear(self):
        self.content.clear_widgets()

    def label(self, text, size=15, color=WHITE, height=dp(42)):
        w = Label(text=str(text), color=color, font_size=sp(size),
                  size_hint_y=None, height=height, halign="left", valign="middle")
        w.bind(size=lambda obj, val: setattr(obj, "text_size", (val[0], None)))
        return w

    def btn(self, text, callback, color=GREEN):
        b = Button(text=text, size_hint_y=None, height=dp(47),
                   background_normal="", background_color=color,
                   color=WHITE, font_size=sp(14))
        b.bind(on_release=lambda *_: callback())
        return b

    def field(self, hint):
        return TextInput(hint_text=hint, multiline=False, size_hint_y=None,
                         height=dp(44), background_color=GREY,
                         foreground_color=WHITE, hint_text_color=(.7,.75,.7,1),
                         cursor_color=GREEN)

    def page(self, title):
        self.clear()
        scroll = ScrollView()
        body = BoxLayout(orientation="vertical", spacing=dp(7),
                         padding=dp(5), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))
        body.add_widget(self.label(title, 20, GREEN, dp(48)))
        scroll.add_widget(body)
        self.content.add_widget(scroll)
        return body

    def message(self, title, message):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        box.add_widget(Label(text=str(message), color=WHITE))
        pop = Popup(title=title, content=box, size_hint=(.9,.65))
        box.add_widget(self.btn("CLOSE", pop.dismiss))
        pop.open()

    def form(self, title, hints, callback):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(7))
        inputs = []
        for hint in hints:
            item = self.field(hint)
            inputs.append(item)
            box.add_widget(item)
        pop = Popup(title=title, content=box, size_hint=(.92,.88))

        def submit():
            values = [x.text.strip() for x in inputs]
            if any(not x for x in values):
                self.message("Missing details", "Please complete every field.")
                return
            try:
                callback(values)
                pop.dismiss()
            except (ValueError, TypeError) as e:
                self.message("Check your entry", str(e))
            except Exception as e:
                self.message("Error", str(e))

        box.add_widget(self.btn("SAVE", submit))
        box.add_widget(self.btn("CANCEL", pop.dismiss, GREY))
        pop.open()

    def show_dashboard(self):
        body = self.page("BUSINESS DASHBOARD")
        total_sales = sum(float(x.get("total", 0)) for x in self.data["sales"])
        repair_income = sum(float(x.get("charge", 0)) for x in self.data["repairs"])
        expenses = sum(float(x.get("amount", 0)) for x in self.data["expenses"])
        low = sum(1 for p in self.data["products"] if int(p.get("stock", 0)) <= 3)

        for line in [
            "Product sales: " + self.money(total_sales),
            "Repair income: " + self.money(repair_income),
            "Expenses: " + self.money(expenses),
            "Products listed: " + str(len(self.data["products"])),
            "Low-stock products (3 or fewer): " + str(low),
            "WhatsApp: 07079557956",
            "WhatsApp: 09016498477"
        ]:
            body.add_widget(self.label(line))

        actions = [
            ("PRODUCTS / STOCK", self.show_products),
            ("RECORD A SALE", self.new_sale),
            ("SALES HISTORY", self.show_sales),
            ("SAVED RECEIPTS", self.show_receipts),
            ("PHONE REPAIRS", self.show_repairs),
            ("ADD EXPENSE", self.new_expense),
            ("FINANCE REPORTS", self.show_reports),
            ("EXPORT CSV", self.export_csv),
            ("BACKUP DATA", self.backup_data),
            ("IMPORT BACKUP", self.import_backup)
        ]
        grid = GridLayout(cols=2, spacing=dp(6), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for title, action in actions:
            grid.add_widget(self.btn(title, action))
        body.add_widget(grid)

    def show_products(self):
        body = self.page("PRODUCTS & STOCK")
        body.add_widget(self.btn("ADD PRODUCT", self.new_product))
        for index, p in enumerate(self.data["products"]):
            body.add_widget(self.label(
                "{} | Stock {} | Buy {} | Sell {}".format(
                    p["name"], p["stock"], self.money(p["cost"]), self.money(p["price"])
                ), 13, WHITE, dp(58)))
            body.add_widget(self.btn("EDIT " + p["name"], lambda i=index: self.edit_product(i)))
        body.add_widget(self.btn("BACK", self.show_dashboard, GREY))

    def new_product(self):
        def save(v):
            cost, price, stock = float(v[1]), float(v[2]), int(v[3])
            if min(cost, price, stock) < 0:
                raise ValueError("Values cannot be negative.")
            self.data["products"].append({"name":v[0], "cost":cost, "price":price, "stock":stock})
            self.save_data()
            self.show_products()
        self.form("New Product", ["Product name", "Buying cost (₦)", "Selling price (₦)", "Opening stock"], save)

    def edit_product(self, index):
        p = self.data["products"][index]
        def save(v):
            cost, price, stock = float(v[1]), float(v[2]), int(v[3])
            if min(cost, price, stock) < 0:
                raise ValueError("Values cannot be negative.")
            p.update({"name":v[0], "cost":cost, "price":price, "stock":stock})
            self.save_data()
            self.show_products()
        self.form("Edit Product", ["Product name", "Buying cost (₦)", "Selling price (₦)", "Stock"], save)

    def new_sale(self):
        if not self.data["products"]:
            self.message("No products", "Add a product before recording a sale.")
            return
        def save(v):
            name, customer, phone = v[0], v[1], v[2]
            qty = int(v[3])
            product = next((p for p in self.data["products"] if p["name"].lower() == name.lower()), None)
            if product is None:
                raise ValueError("Enter the exact product name shown in Products.")
            if qty <= 0 or qty > int(product["stock"]):
                raise ValueError("Quantity must be positive and cannot exceed available stock.")
            total = float(product["price"]) * qty
            cost = float(product["cost"]) * qty
            product["stock"] -= qty
            receipt_id = datetime.now().strftime("SGS-%Y%m%d-%H%M%S-%f")
            sale = {
                "receipt_id": receipt_id, "date": self.stamp(),
                "product": product["name"], "customer": customer, "phone": phone,
                "quantity": qty, "total": total, "cost": cost, "profit": total-cost
            }
            self.data["sales"].append(sale)
            self.save_data()
            self.save_receipt_file(sale)
            self.message("Sale saved", self.receipt_text(sale) + "\\n\\nReceipt saved in SGS app storage.")
            self.show_dashboard()
        self.form("Record Sale", ["Exact product name", "Customer name", "Customer phone", "Quantity"], save)

    def receipt_text(self, s):
        return (
            "SMART GADGET STORE\\nSGS SALES RECEIPT\\n"
            "================================\\n"
            "Receipt: " + s.get("receipt_id", "SGS") + "\\n"
            "Date: " + s["date"] + "\\n"
            "Customer: " + s["customer"] + "\\n"
            "Phone: " + s["phone"] + "\\n"
            "Product: " + s["product"] + "\\n"
            "Quantity: " + str(s["quantity"]) + "\\n"
            "TOTAL: " + self.money(s["total"]) + "\\n"
            "================================\\n"
            "Thank you for shopping with SGS!\\n"
            "WhatsApp: 07079557956 / 09016498477\\n"
        )

    def receipts_dir(self):
        path = os.path.join(self.user_data_dir, "SGS_Receipts")
        os.makedirs(path, exist_ok=True)
        return path

    def save_receipt_file(self, sale):
        path = os.path.join(self.receipts_dir(), sale.get("receipt_id", "receipt") + ".txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.receipt_text(sale))

    def show_receipts(self):
        body = self.page("SAVED SALES RECEIPTS")
        sales = list(reversed(self.data["sales"]))
        if not sales:
            body.add_widget(self.label("No receipts saved yet."))
        for s in sales:
            body.add_widget(self.btn(
                "{} | {} | {}".format(s.get("receipt_id","Receipt"), s.get("customer",""), self.money(s.get("total",0))),
                lambda sale=s: self.view_receipt(sale)
            ))
        body.add_widget(self.btn("BACK", self.show_dashboard, GREY))

    def view_receipt(self, sale):
        self.message("SGS Receipt", self.receipt_text(sale))

    def show_sales(self):
        body = self.page("SALES HISTORY")
        if not self.data["sales"]:
            body.add_widget(self.label("No sales recorded."))
        for s in reversed(self.data["sales"]):
            body.add_widget(self.label(
                "{} | {} | Qty {} | {}".format(s["date"], s["product"], s["quantity"], self.money(s["total"])),
                13, WHITE, dp(58)))
        body.add_widget(self.btn("BACK", self.show_dashboard, GREY))

    def show_repairs(self):
        body = self.page("PHONE REPAIRS")
        body.add_widget(self.btn("ADD REPAIR", self.new_repair))
        for r in self.data["repairs"]:
            body.add_widget(self.label(
                "{} | {} | {} | {}".format(r["customer"], r["device"], r["status"], self.money(r["charge"])),
                13, WHITE, dp(55)))
        body.add_widget(self.btn("BACK", self.show_dashboard, GREY))

    def new_repair(self):
        def save(v):
            charge = float(v[3])
            if charge < 0:
                raise ValueError("Charge cannot be negative.")
            self.data["repairs"].append({
                "date":self.stamp(), "customer":v[0], "phone":v[1],
                "device":v[2], "charge":charge, "status":"Pending"
            })
            self.save_data()
            self.show_repairs()
        self.form("New Repair", ["Customer name", "Customer phone", "Device / service", "Repair charge (₦)"], save)

    def new_expense(self):
        def save(v):
            amount = float(v[1])
            if amount <= 0:
                raise ValueError("Enter an amount greater than zero.")
            self.data["expenses"].append({"date":self.stamp(), "description":v[0], "amount":amount})
            self.save_data()
            self.show_dashboard()
        self.form("Business Expense", ["Description", "Amount (₦)"], save)

    def show_reports(self):
        body = self.page("FINANCE & REPORTS")
        today = date.today().isoformat()
        month = date.today().strftime("%Y-%m")
        sales = self.data["sales"]
        daily = sum(float(s["total"]) for s in sales if s["date"].startswith(today))
        monthly = sum(float(s["total"]) for s in sales if s["date"].startswith(month))
        gross = sum(float(s.get("profit",0)) for s in sales)
        repairs = sum(float(r["charge"]) for r in self.data["repairs"])
        expenses = sum(float(e["amount"]) for e in self.data["expenses"])
        for line in [
            "Today's sales: " + self.money(daily),
            "This month's sales: " + self.money(monthly),
            "Product gross profit: " + self.money(gross),
            "Repair income: " + self.money(repairs),
            "Expenses: " + self.money(expenses),
            "Estimated result: " + self.money(gross + repairs - expenses),
            "Repair parts costs are not automatically deducted. Record them as expenses for a more accurate result."
        ]:
            body.add_widget(self.label(line, 14, WHITE, dp(58)))
        body.add_widget(self.btn("BACK", self.show_dashboard, GREY))

    def export_csv(self):
        try:
            path = os.path.join(self.user_data_dir, "sgs_sales.csv")
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=[
                    "receipt_id","date","product","customer","phone","quantity","total","cost","profit"
                ])
                writer.writeheader()
                for sale in self.data["sales"]:
                    writer.writerow({k:sale.get(k,"") for k in writer.fieldnames})
            self.message("CSV exported", "Sales report saved inside SGS app storage as sgs_sales.csv.")
        except Exception as e:
            self.message("Export error", str(e))

    def backup_data(self):
        try:
            path = os.path.join(self.user_data_dir, "sgs_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
            self.message("Backup created", "Backup saved inside SGS app storage. Use Export/Share from a future file-management upgrade to move it outside the app.")
        except Exception as e:
            self.message("Backup error", str(e))

    def import_backup(self):
        self.message("Backup import", "To avoid accidentally overwriting records, backup import will be added with a file picker in a later version.")


if __name__ == "__main__":
    SGSApp().run()
