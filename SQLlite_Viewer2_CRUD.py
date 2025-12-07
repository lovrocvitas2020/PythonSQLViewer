import sqlite3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import datetime  # Import for logging purposes

class SQLiteViewer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SQLite Vjeverica by LC")
        self.geometry("900x600")
        self.conn = None
        self.create_widgets()

    def create_widgets(self):
        # Top controls
        top_frame = ttk.Frame(self)
        top_frame.pack(fill="x", padx=8, pady=6)
        open_btn = ttk.Button(top_frame, text="Open DB", command=self.open_db)
        open_btn.pack(side="left")
        self.path_label = ttk.Label(top_frame, text="No database opened", anchor="w")
        self.path_label.pack(side="left", padx=8, fill="x", expand=True)
        refresh_btn = ttk.Button(top_frame, text="Refresh Tables", command=self.load_tables)
        refresh_btn.pack(side="right")

        # Main panes
        main_pane = ttk.Panedwindow(self, orient="horizontal")
        main_pane.pack(fill="both", expand=True, padx=8, pady=6)

        # Left: tables list
        left_frame = ttk.Frame(main_pane, width=200)
        main_pane.add(left_frame, weight=1)
        ttk.Label(left_frame, text="Tables").pack(anchor="w", padx=4, pady=(0, 4))
        self.tables_list = tk.Listbox(left_frame, exportselection=False)
        self.tables_list.pack(fill="both", expand=True, padx=4, pady=4)
        self.tables_list.bind("<<ListboxSelect>>", self.on_table_select)

        # Right: results and query
        right_frame = ttk.Frame(main_pane)
        main_pane.add(right_frame, weight=4)
        # Query area
        query_frame = ttk.Frame(right_frame)
        query_frame.pack(fill="x", padx=4, pady=(0, 6))
        ttk.Label(query_frame, text="SQL Queries").pack(anchor="w")
        self.query_text = tk.Text(query_frame, height=4)
        self.query_text.pack(fill="x", pady=4)
        qbtn_frame = ttk.Frame(query_frame)
        qbtn_frame.pack(fill="x")
        run_btn = ttk.Button(qbtn_frame, text="Run Query", command=self.run_query)
        run_btn.pack(side="left")
        clear_btn = ttk.Button(qbtn_frame, text="Clear", command=lambda: self.query_text.delete("1.0", "end"))
        clear_btn.pack(side="left", padx=6)

        # Results treeview
        results_frame = ttk.Frame(right_frame)
        results_frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(results_frame, show="headings")
        self.tree.pack(side="left", fill="both", expand=True)
        vsb = ttk.Scrollbar(results_frame, orient="vertical", command=self.tree.yview)
        vsb.pack(side="right", fill="y")
        hsb = ttk.Scrollbar(right_frame, orient="horizontal", command=self.tree.xview)
        hsb.pack(fill="x")
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        # Status bar
        self.status = ttk.Label(self, text="Ready", relief="sunken", anchor="w")
        self.status.pack(fill="x", side="bottom")

        # Load and place logo image
        try:
            self.logo = tk.PhotoImage(file=r"C:\Users\LKP8791\Documents\10. Python scripts\SQLViewerLC\WeidmannLogo.png")  # Update with your logo's path
            logo_label = ttk.Label(self, image=self.logo)
            logo_label.place(relx=1.0, rely=1.0, anchor='se', padx=8, pady=8)
        except Exception as e:
            messagebox.showerror("Image Error", f"Could not load logo image:\n{e}")

    def set_status(self, text):
        self.status.config(text=text)
        self.update_idletasks()

    def open_db(self):
        path = filedialog.askopenfilename(title="Open SQLite DB", filetypes=[("SQLite DB", "*.db *.sqlite *.sqlite3"), ("All files", "*.*")])
        if not path:
            return
        try:
            if self.conn:
                self.conn.close()
            self.conn = sqlite3.connect(path)
            self.path_label.config(text=path)
            self.set_status(f"Opened {path}")
            self.load_tables()
        except Exception as e:
            messagebox.showerror("Error", f"Could not open database:\n{e}")
            self.set_status("Failed to open database")

    def load_tables(self):
        self.tables_list.delete(0, tk.END)
        if not self.conn:
            self.set_status("No database opened")
            return
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
            rows = cur.fetchall()
            for r in rows:
                self.tables_list.insert(tk.END, r[0])
            self.set_status(f"Loaded {len(rows)} tables")
        except Exception as e:
            messagebox.showerror("Error", f"Could not list tables:\n{e}")
            self.set_status("Failed to load tables")

    def on_table_select(self, event):
        sel = self.tables_list.curselection()
        if not sel:
            return
        table = self.tables_list.get(sel[0])
        self.query_text.delete("1.0", "end")
        self.query_text.insert("1.0", f"SELECT * FROM \"{table}\" LIMIT 200;")
        self.run_query()

    def run_query(self):
        if not self.conn:
            messagebox.showwarning("No DB", "Open a database first.")
            return

        sql = self.query_text.get("1.0", "end").strip()
        if not sql:
            return

        # Allowed query types
        allowed_keywords = ["select", "update", "delete", "alter", "drop", "insert", "create", "modify"]
        destructive_keywords = ["update", "delete", "alter", "drop"]

        if not any(sql.lower().lstrip().startswith(keyword) for keyword in allowed_keywords):
            messagebox.showwarning("Allowed Queries", "Only specific operations are allowed.")
            return

        # Extra confirmation for potentially destructive queries
        if any(sql.lower().lstrip().startswith(keyword) for keyword in destructive_keywords):
            if not messagebox.askyesno("Confirm Action", "Executing this query might alter or delete data. Are you sure you want to proceed?"):
                return

        try:
            cur = self.conn.cursor()
            cur.execute(sql)
            if sql.lower().lstrip().startswith("select"):
                cols = [d[0] for d in cur.description] if cur.description else []
                rows = cur.fetchall()
                self.show_results(cols, rows)
                self.set_status(f"Query returned {len(rows)} rows")
            else:
                self.conn.commit()
                self.set_status("Query executed successfully")

            # Log the action for accountability
            self.log_query(sql)

        except Exception as e:
            messagebox.showerror("Query Error", str(e))
            self.set_status("Query failed")

    def show_results(self, columns, rows):
        # Clear existing
        for c in self.tree.get_children():
            self.tree.delete(c)
        self.tree["columns"] = columns
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor="w")

        # Insert rows
        for r in rows:
            # Convert non-string values to string for display
            display = ["" if v is None else str(v) for v in r]
            self.tree.insert("", "end", values=display)
    
    def log_query(self, sql):
        # Implement logging logic (e.g., writing to a log file)
        with open("query_log.txt", "a") as log_file:
            log_file.write(f"{datetime.datetime.now()}: {sql}\n")

if __name__ == "__main__":
    app = SQLiteViewer()
    app.mainloop()
