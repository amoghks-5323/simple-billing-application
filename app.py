"""SmartBill • offline desktop billing."""
import json
import re
import sqlite3
import tkinter as tk
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from tkinter import ttk, messagebox, filedialog
from xml.sax.saxutils import escape

from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

DB = Path(__file__).with_name("bills.db")


def number(value, limit=100):
    if not re.fullmatch(r"[0-9]{1,8}(?:[.][0-9]{1,2})?", value.strip()):
        raise ValueError("Enter a positive number or zero with at most two decimal places.")
    result = Decimal(value)
    if result > limit:
        raise ValueError(f"Maximum allowed value is {limit}.")
    return result


def totals(items, discount, gst):
    def percent(amount, rate):
        return (amount * number(rate) / 100).quantize(Decimal("0.01"), ROUND_HALF_UP)

    subtotal = sum((Decimal(price) * qty for _, qty, price in items), Decimal(0))
    saving = percent(subtotal, discount)
    tax = percent(subtotal - saving, gst)
    return subtotal, saving, tax, subtotal - saving + tax


def save(db, bill):
    with db:
        return db.execute("INSERT INTO bills(data) VALUES (?)", (json.dumps(bill),)).lastrowid


def connect(path):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS bills(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT)")
    return db


def export(path, key, bill):
    name, phone, date, items, discount, gst = bill
    styles = getSampleStyleSheet()
    def paragraph(value):
        return Paragraph(escape(value), styles["BodyText"])

    rows = [["Product", "Qty", "Unit (INR)", "Amount (INR)"]]
    for product, qty, price in items:
        rows.append([paragraph(product), qty, price, f"{qty * Decimal(price):,.2f}"])
    table = Table(rows, colWidths=[175, 50, 95, 130], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#18334B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF6F6")]),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story = [Paragraph(f"SmartBill   /   Invoice SB-{key:05}", styles["Title"]),
             paragraph(date), paragraph(f"Customer: {name}   {phone}"), Spacer(1, 18), table,
             Spacer(1, 16)]
    labels = ["Subtotal", f"Discount ({discount}%)", f"GST ({gst}%)", "Total due"]
    for label, amount in zip(labels, totals(items, discount, gst)):
        story.append(Paragraph(f"{label}   INR {amount:,.2f}",
                               styles["Heading2" if label == "Total due" else "BodyText"]))
    SimpleDocTemplate(str(path), leftMargin=45, rightMargin=45).build(story)


def main():
    root = tk.Tk()
    root.title("SmartBill | Retail billing")
    root.minsize(820, 570)
    db = connect(DB)
    style = ttk.Style()
    style.theme_use("clam")
    style.configure(".", font=("Segoe UI", 11))
    style.configure("Treeview", rowheight=30, background="white")
    style.configure("TButton", padding=7)
    style.configure("Primary.TButton", background="#08766e", foreground="white")
    style.map("Primary.TButton", background=[("active", "#095951")])
    tk.Label(root, text="SmartBill    /    New invoice", anchor="w", bg="#18334B",
             fg="white", padx=22, pady=14, font=("Segoe UI", 17, "bold")).pack(fill="x")

    def row():
        frame = ttk.Frame(root)
        frame.pack(fill="x", padx=20, pady=7)
        return frame

    def field(parent, label, width, default=""):
        box = ttk.Frame(parent)
        box.pack(side="left", fill="x", expand=True, padx=4)
        ttk.Label(box, text=label).pack(anchor="w")
        entry = ttk.Entry(box, width=width)
        entry.pack(fill="x", ipady=4)
        entry.insert(0, default)
        return entry

    def button(parent, label, command, primary=False):
        ttk.Button(parent, text=label, command=command,
                   style="Primary.TButton" if primary else "TButton").pack(
                       side="left", anchor="s", padx=4)

    customer = row()
    name = field(customer, "Customer (optional)", 30)
    phone = field(customer, "Phone (optional)", 20)
    products = row()
    product = field(products, "Product", 26)
    qty = field(products, "Quantity", 7, "1")
    price = field(products, "Unit price (INR)", 13)
    grid = ttk.Treeview(root, columns=("Product", "Qty", "Unit price", "Amount"),
                        show="headings", height=7)
    for col, width in zip(grid["columns"], (310, 75, 135, 175)):
        grid.heading(col, text=col)
        grid.column(col, width=width, anchor="w" if col == "Product" else "e")
    grid.pack(fill="both", expand=True, padx=24, pady=8)
    rates = row()
    discount = field(rates, "Discount (%)", 9, "0")
    gst = field(rates, "GST (%)", 9, "0")
    summary = ttk.Label(row(), foreground="#075F59", font=("Segoe UI", 12, "bold"))
    summary.pack(anchor="e")
    actions = row()

    def items():
        return [(grid.set(i, "Product"), int(grid.set(i, "Qty")), grid.set(i, "Unit price"))
                for i in grid.get_children()]

    def refresh(event=None):
        try:
            a, b, c, d = totals(items(), discount.get(), gst.get())
            summary.config(text=f"Subtotal {a:,.2f}    Discount {b:,.2f}    GST {c:,.2f}    Total INR {d:,.2f}")
        except ValueError:
            summary.config(text="Enter rates between 0 and 100.")

    def add(event=None):
        try:
            title = product.get().strip()
            if not 1 <= len(title) <= 65 or not re.fullmatch("[1-9][0-9]{0,4}", qty.get()):
                raise ValueError("Enter a product (1–65 characters) and a quantity from 1 to 99999.")
            unit = number(price.get(), 99999999)
            count = int(qty.get())
            item = grid.insert("", "end", values=(title, count, f"{unit:.2f}", f"{unit*count:,.2f}"))
            grid.see(item)
            for entry in (product, qty, price):
                entry.delete(0, "end")
            qty.insert(0, "1")
            product.focus()
            refresh()
        except ValueError as error:
            messagebox.showwarning("Check product", str(error))

    def remove():
        grid.delete(*grid.selection())
        refresh()

    def reset():
        grid.delete(*grid.get_children())
        for entry in (name, phone, product, price, qty, discount, gst):
            entry.delete(0, "end")
        qty.insert(0, "1")
        for entry in (discount, gst):
            entry.insert(0, "0")
        refresh()

    def pdf(key, bill):
        path = filedialog.asksaveasfilename(initialfile=f"SB-{key:05}.pdf",
            defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if path:
            try:
                export(path, key, bill)
            except Exception as error:
                messagebox.showerror("Invoice saved • retry PDF from History", str(error))

    def finish():
        try:
            if product.get() or price.get():
                raise ValueError("Add the pending product or clear its fields first.")
            if not items():
                raise ValueError("Add at least one product.")
            totals(items(), discount.get(), gst.get())
            bill = [name.get().strip() or "Walk-in", phone.get().strip(),
                    datetime.now().strftime("%Y-%m-%d %H:%M"), items(),
                    discount.get().strip(), gst.get().strip()]
            key = save(db, bill)
        except (ValueError, sqlite3.Error) as error:
            return messagebox.showerror("Cannot save", str(error))
        reset()
        pdf(key, bill)

    def history():
        window = tk.Toplevel(root)
        window.title("Saved invoices • select one to export")
        listing = tk.Listbox(window, width=70, height=14, font=("Segoe UI", 11))
        listing.pack(fill="both", expand=True)
        records = []
        for key, data in db.execute("SELECT id,data FROM bills ORDER BY id DESC"):
            bill = json.loads(data)
            records.append((key, bill))
            listing.insert("end", f"SB-{key:05}     {bill[2]}     {bill[0]}     INR {totals(*bill[3:])[-1]:,.2f}")
        button(window, "Export PDF", lambda: listing.curselection() and pdf(*records[listing.curselection()[0]]))

    button(products, "Add product", add, True)
    button(rates, "Remove selected", remove)
    button(actions, "Save invoice & export PDF", finish, True)
    button(actions, "History", history)
    button(actions, "Clear", lambda: messagebox.askyesno("Clear", "Discard this draft?") and reset())
    price.bind("<Return>", add)
    for entry in (discount, gst):
        entry.bind("<KeyRelease>", refresh)
    refresh()
    root.mainloop()
    db.close()


if __name__ == "__main__":
    main()
