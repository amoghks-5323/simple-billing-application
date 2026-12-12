# SmartBill

An offline Python desktop app for creating retail invoices in INR. Tkinter provides the interface, SQLite stores invoice history and ReportLab generates PDFs.

## Run on Windows

Install Python 3.10 or later with Tk support. In Command Prompt, open the project folder and run the following commands. Skip environment creation if you already have a venv.

```cmd
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

After setup, double-click Start.bat to launch the app.

## Try a bill

1. Enter a customer or leave the fields blank for a walk-in.
2. Add two notebooks at INR 100 each. Press Enter in the price field to add a line.
3. Enter 10% discount and 18% GST. The discount is INR 20 and tax on INR 180 is INR 32.40. The total is INR 212.40.
4. Select **Save invoice & export PDF**. The invoice is saved before the PDF dialog opens. Cancel the dialog to keep only the local record. Use History to export it later.

Prices exclude tax. The app rounds the discount and then tax to two decimal places using half-up rounding. One rate applies to the entire bill. This portfolio demo does not implement statutory GST invoicing. Use Latin text for PDF output.

## Data and tests

Saved invoices include customer details in an unencrypted bills.db beside app.py. Keep this file private and back it up with the app closed. Unsaved drafts disappear on exit. The included .gitignore excludes databases, PDFs and the virtual environment.

Run `python -m unittest -v` in the activated environment to check calculations, validation, saved history and PDF generation.
