"""
INVENTORY STOCK TRACKER
A desktop inventory management system using Python, Tkinter and SQLite.

Run:
python inventory_stock_tracker.py
"""

import csv
import sqlite3
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk


APP_TITLE = "Inventory Stock Tracker"
DB_PATH = Path(__file__).with_name("inventory.db")


class InventoryStockTracker:

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1100x700")
        self.root.minsize(900, 600)

        # Connect to SQLite database
        self.connection = sqlite3.connect(DB_PATH)
        self.connection.row_factory = sqlite3.Row

        self.create_table()

        self.selected_product_id = None
        self.low_stock_only = False

        # Variables
        self.name_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self.quantity_var = tk.StringVar(value="0")
        self.price_var = tk.StringVar(value="0.00")
        self.reorder_var = tk.StringVar(value="5")
        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")

        self.configure_style()
        self.build_interface()
        self.refresh_products()

        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

    # CREATE DATABASE TABLE

    def create_table(self):
        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    quantity INTEGER NOT NULL DEFAULT 0
                        CHECK(quantity >= 0),
                    price REAL NOT NULL DEFAULT 0
                        CHECK(price >= 0),
                    reorder_level INTEGER NOT NULL DEFAULT 5
                        CHECK(reorder_level >= 0),
                    updated_at TEXT NOT NULL
                )
            """)

    # DESIGN AND STYLE

    def configure_style(self):
        style = ttk.Style()

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Title.TLabel",
            font=("Segoe UI", 20, "bold")
        )

        style.configure(
            "Subtitle.TLabel",
            font=("Segoe UI", 10)
        )

        style.configure(
            "Treeview",
            rowheight=28,
            font=("Segoe UI", 10)
        )

        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 10, "bold")
        )

        style.configure("TButton", padding=(9, 6))

        style.configure(
            "Summary.TLabel",
            font=("Segoe UI", 10, "bold")
        )

    # CREATE GUI INTERFACE

    def build_interface(self):

        outer = ttk.Frame(self.root, padding=16)
        outer.pack(fill=tk.BOTH, expand=True)

        # Heading
        header = ttk.Frame(outer)
        header.pack(fill=tk.X, pady=(0, 14))

        ttk.Label(
            header,
            text="Inventory Stock Tracker",
            style="Title.TLabel"
        ).pack(anchor=tk.W)

        ttk.Label(
            header,
            text="Manage products, monitor stock levels, and keep inventory records in one place.",
            style="Subtitle.TLabel"
        ).pack(anchor=tk.W, pady=(3, 0))

        # Product details section
        form = ttk.LabelFrame(
            outer,
            text="Product Details",
            padding=12
        )

        form.pack(fill=tk.X, pady=(0, 12))

        fields = [
            ("Product Name", self.name_var, 24),
            ("Category", self.category_var, 18),
            ("Quantity", self.quantity_var, 10),
            ("Unit Price (₹)", self.price_var, 12),
            ("Low Stock Level", self.reorder_var, 12)
        ]

        for column, (label, variable, width) in enumerate(fields):

            field_frame = ttk.Frame(form)

            field_frame.grid(
                row=0,
                column=column,
                padx=6,
                sticky="ew"
            )

            ttk.Label(
                field_frame,
                text=label
            ).pack(anchor=tk.W, pady=(0, 4))

            ttk.Entry(
                field_frame,
                textvariable=variable,
                width=width
            ).pack(fill=tk.X)

            form.columnconfigure(column, weight=1)

        # Buttons
        actions = ttk.Frame(form)

        actions.grid(
            row=1,
            column=0,
            columnspan=5,
            sticky="w",
            padx=6,
            pady=(12, 0)
        )

        ttk.Button(
            actions,
            text="Add Product",
            command=self.add_product
        ).pack(side=tk.LEFT, padx=(0, 6))

        ttk.Button(
            actions,
            text="Update Selected",
            command=self.update_product
        ).pack(side=tk.LEFT, padx=6)

        ttk.Button(
            actions,
            text="Delete Selected",
            command=self.delete_product
        ).pack(side=tk.LEFT, padx=6)

        ttk.Button(
            actions,
            text="Clear Form",
            command=self.clear_form
        ).pack(side=tk.LEFT, padx=6)

        # Search and stock management
        tools = ttk.Frame(outer)
        tools.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(
            tools,
            text="Search:"
        ).pack(side=tk.LEFT, padx=(0, 6))

        search_entry = ttk.Entry(
            tools,
            textvariable=self.search_var,
            width=30
        )

        search_entry.pack(side=tk.LEFT)

        search_entry.bind(
            "<KeyRelease>",
            lambda event: self.refresh_products()
        )

        ttk.Button(
            tools,
            text="Show All",
            command=self.show_all_products
        ).pack(side=tk.LEFT, padx=6)

        ttk.Button(
            tools,
            text="Low Stock Only",
            command=self.show_low_stock
        ).pack(side=tk.LEFT, padx=6)

        ttk.Button(
            tools,
            text="Stock In",
            command=lambda: self.change_stock("in")
        ).pack(side=tk.LEFT, padx=(18, 6))

        ttk.Button(
            tools,
            text="Stock Out",
            command=lambda: self.change_stock("out")
        ).pack(side=tk.LEFT, padx=6)

        ttk.Button(
            tools,
            text="Export CSV",
            command=self.export_csv
        ).pack(side=tk.RIGHT)

        # Product table
        table_frame = ttk.Frame(outer)

        table_frame.pack(
            fill=tk.BOTH,
            expand=True
        )

        columns = (
            "id",
            "name",
            "category",
            "quantity",
            "price",
            "value",
            "reorder",
            "updated"
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )

        headings = {
            "id": "ID",
            "name": "Product Name",
            "category": "Category",
            "quantity": "Quantity",
            "price": "Unit Price (₹)",
            "value": "Stock Value (₹)",
            "reorder": "Low Stock Level",
            "updated": "Last Updated"
        }

        widths = {
            "id": 48,
            "name": 190,
            "category": 130,
            "quantity": 85,
            "price": 110,
            "value": 125,
            "reorder": 115,
            "updated": 145
        }

        for column in columns:

            self.tree.heading(
                column,
                text=headings[column]
            )

            self.tree.column(
                column,
                width=widths[column],
                anchor=(
                    tk.CENTER
                    if column not in ("name", "category")
                    else tk.W
                )
            )

        self.tree.tag_configure(
            "low_stock",
            background="#fff0d6"
        )

        # Scrollbars
        vertical_scroll = ttk.Scrollbar(
            table_frame,
            orient=tk.VERTICAL,
            command=self.tree.yview
        )

        horizontal_scroll = ttk.Scrollbar(
            table_frame,
            orient=tk.HORIZONTAL,
            command=self.tree.xview
        )

        self.tree.configure(
            yscrollcommand=vertical_scroll.set,
            xscrollcommand=horizontal_scroll.set
        )

        self.tree.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        vertical_scroll.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        horizontal_scroll.grid(
            row=1,
            column=0,
            sticky="ew"
        )

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree.bind(
            "<<TreeviewSelect>>",
            self.on_product_select
        )

        # Summary
        summary = ttk.Frame(
            outer,
            padding=(0, 12, 0, 4)
        )

        summary.pack(fill=tk.X)

        self.summary_label = ttk.Label(
            summary,
            text="Products: 0    Total Units: 0    Inventory Value: ₹0.00",
            style="Summary.TLabel"
        )

        self.summary_label.pack(side=tk.LEFT)

        ttk.Label(
            summary,
            textvariable=self.status_var
        ).pack(side=tk.RIGHT)

    # GET AND VALIDATE INPUT VALUES

    def get_form_values(self):

        name = self.name_var.get().strip()
        category = self.category_var.get().strip()

        if not name:
            messagebox.showwarning(
                "Missing Product Name",
                "Please enter a product name."
            )
            return None

        if not category:
            messagebox.showwarning(
                "Missing Category",
                "Please enter a product category."
            )
            return None

        try:
            quantity = int(self.quantity_var.get())
            price = float(self.price_var.get())
            reorder_level = int(self.reorder_var.get())

        except ValueError:

            messagebox.showerror(
                "Invalid Input",
                "Quantity and low stock level must be whole numbers. Unit price must be a number."
            )

            return None

        if quantity < 0 or price < 0 or reorder_level < 0:

            messagebox.showerror(
                "Invalid Input",
                "Quantity, unit price, and low stock level cannot be negative."
            )

            return None

        return (
            name,
            category,
            quantity,
            price,
            reorder_level
        )

    # ADD PRODUCT

    def add_product(self):

        values = self.get_form_values()

        if values is None:
            return

        name, category, quantity, price, reorder_level = values

        try:

            with self.connection:

                self.connection.execute(
                    """
                    INSERT INTO products
                    (name, category, quantity, price, reorder_level, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        name,
                        category,
                        quantity,
                        price,
                        reorder_level,
                        datetime.now().strftime("%Y-%m-%d %H:%M")
                    )
                )

            self.clear_form()
            self.refresh_products()

            self.status_var.set(
                f"Added '{name}' successfully"
            )

        except sqlite3.IntegrityError as error:

            messagebox.showerror(
                "Database Error",
                f"Could not add the product. Details: {error}"
            )

    # UPDATE PRODUCT

    def update_product(self):

        if self.selected_product_id is None:

            messagebox.showinfo(
                "Select a Product",
                "Please select a product from the table first."
            )

            return

        values = self.get_form_values()

        if values is None:
            return

        name, category, quantity, price, reorder_level = values

        with self.connection:

            self.connection.execute(
                """
                UPDATE products
                SET name=?, category=?, quantity=?, price=?,
                    reorder_level=?, updated_at=?
                WHERE id=?
                """,
                (
                    name,
                    category,
                    quantity,
                    price,
                    reorder_level,
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                    self.selected_product_id
                )
            )

        self.clear_form()
        self.refresh_products()

        self.status_var.set(
            "Product updated successfully"
        )

    # DELETE PRODUCT

    def delete_product(self):

        if self.selected_product_id is None:

            messagebox.showinfo(
                "Select a Product",
                "Please select a product from the table first."
            )

            return

        answer = messagebox.askyesno(
            "Confirm Delete",
            "Are you sure you want to delete the selected product?"
        )

        if not answer:
            return

        with self.connection:

            self.connection.execute(
                "DELETE FROM products WHERE id=?",
                (self.selected_product_id,)
            )

        self.clear_form()
        self.refresh_products()

        self.status_var.set(
            "Product deleted successfully"
        )

    # STOCK IN AND STOCK OUT

    def change_stock(self, operation):

        selected = self.tree.selection()

        if not selected:

            messagebox.showinfo(
                "Select a Product",
                "Please select a product from the table first."
            )

            return

        product_id = int(selected[0])

        row = self.connection.execute(
            "SELECT name, quantity FROM products WHERE id=?",
            (product_id,)
        ).fetchone()

        if row is None:
            self.refresh_products()
            return

        action = (
            "add to stock"
            if operation == "in"
            else "remove from stock"
        )

        amount = simpledialog.askinteger(
            "Update Stock",
            f"How many units do you want to {action} for {row['name']}?",
            minvalue=1
        )

        if amount is None:
            return

        if operation == "in":
            new_quantity = row["quantity"] + amount
        else:
            new_quantity = row["quantity"] - amount

        if new_quantity < 0:

            messagebox.showerror(
                "Insufficient Stock",
                f"Only {row['quantity']} unit(s) are available."
            )

            return

        with self.connection:

            self.connection.execute(
                """
                UPDATE products
                SET quantity=?, updated_at=?
                WHERE id=?
                """,
                (
                    new_quantity,
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                    product_id
                )
            )

        self.refresh_products()

        self.status_var.set(
            f"Stock {'added' if operation == 'in' else 'removed'} successfully"
        )

    # DISPLAY AND SEARCH PRODUCTS

    def refresh_products(self):

        search_text = self.search_var.get().strip()

        query = "SELECT * FROM products"

        conditions = []
        parameters = []

        if search_text:

            conditions.append(
                "(name LIKE ? OR category LIKE ? OR CAST(id AS TEXT) LIKE ?)"
            )

            pattern = f"%{search_text}%"

            parameters.extend(
                (pattern, pattern, pattern)
            )

        if self.low_stock_only:

            conditions.append(
                "quantity <= reorder_level"
            )

        if conditions:

            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY name COLLATE NOCASE"

        rows = self.connection.execute(
            query,
            parameters
        ).fetchall()

        # Clear old table records
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Insert updated records
        for row in rows:

            stock_value = row["quantity"] * row["price"]

            tags = (
                ("low_stock",)
                if row["quantity"] <= row["reorder_level"]
                else ()
            )

            self.tree.insert(
                "",
                tk.END,
                iid=str(row["id"]),
                values=(
                    row["id"],
                    row["name"],
                    row["category"],
                    row["quantity"],
                    f"{row['price']:.2f}",
                    f"{stock_value:.2f}",
                    row["reorder_level"],
                    row["updated_at"]
                ),
                tags=tags
            )

        # Calculate summary
        totals = self.connection.execute(
            """
            SELECT
                COUNT(*) AS product_count,
                COALESCE(SUM(quantity), 0) AS total_units,
                COALESCE(SUM(quantity * price), 0) AS inventory_value
            FROM products
            """
        ).fetchone()

        self.summary_label.config(
            text=(
                f"Products: {totals['product_count']}    "
                f"Total Units: {totals['total_units']}    "
                f"Inventory Value: ₹{totals['inventory_value']:.2f}"
            )
        )

        self.status_var.set(
            f"Showing {len(rows)} product(s)"
            + (
                " — low stock filter active"
                if self.low_stock_only
                else ""
            )
        )

    # SELECT PRODUCT FROM TABLE

    def on_product_select(self, event):

        selected = self.tree.selection()

        if not selected:
            return

        product_id = int(selected[0])

        row = self.connection.execute(
            "SELECT * FROM products WHERE id=?",
            (product_id,)
        ).fetchone()

        if row is None:
            return

        self.selected_product_id = product_id

        self.name_var.set(row["name"])
        self.category_var.set(row["category"])
        self.quantity_var.set(str(row["quantity"]))
        self.price_var.set(f"{row['price']:.2f}")
        self.reorder_var.set(str(row["reorder_level"]))

    # CLEAR INPUT FORM

    def clear_form(self):

        self.selected_product_id = None

        self.name_var.set("")
        self.category_var.set("")
        self.quantity_var.set("0")
        self.price_var.set("0.00")
        self.reorder_var.set("5")

        for item in self.tree.selection():
            self.tree.selection_remove(item)

    # SHOW ALL PRODUCTS

    def show_all_products(self):

        self.low_stock_only = False
        self.refresh_products()

    # SHOW LOW STOCK PRODUCTS

    def show_low_stock(self):

        self.low_stock_only = True
        self.refresh_products()

    # EXPORT INVENTORY TO CSV

    def export_csv(self):

        rows = self.connection.execute(
            "SELECT * FROM products ORDER BY id"
        ).fetchall()

        if not rows:

            messagebox.showinfo(
                "No Data",
                "There are no products to export yet."
            )

            return

        file_path = filedialog.asksaveasfilename(
            title="Save Inventory CSV",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="inventory_report.csv"
        )

        if not file_path:
            return

        with open(
            file_path,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as csv_file:

            writer = csv.writer(csv_file)

            writer.writerow([
                "ID",
                "Product Name",
                "Category",
                "Quantity",
                "Unit Price",
                "Stock Value",
                "Low Stock Level",
                "Last Updated"
            ])

            for row in rows:

                writer.writerow([
                    row["id"],
                    row["name"],
                    row["category"],
                    row["quantity"],
                    row["price"],
                    row["quantity"] * row["price"],
                    row["reorder_level"],
                    row["updated_at"]
                ])

        messagebox.showinfo(
            "Export Complete",
            f"Inventory data exported successfully to:\n{file_path}"
        )

        self.status_var.set(
            "CSV export completed"
        )

    # CLOSE APPLICATION

    def close_app(self):

        self.connection.close()
        self.root.destroy()


# MAIN FUNCTION

def main():

    root = tk.Tk()

    InventoryStockTracker(root)

    root.mainloop()


# START THE PROGRAM

if __name__ == "__main__":
    main()