#=== själva gui programmet ===#

import customtkinter as ctk
from tkinter import ttk, messagebox
from file_edit import FIELDNAMES, CSV_FILE
from file_edit import load_csv, save_csv, remove_car_by_id
from editor import CarEditor


class CarDealerApp(ctk.CTk):  # kod för graphical user interface
    def __init__(self):
        super().__init__()
        self.title("Car Dealership Inventory")
        self.geometry("1200x800")

        # dark mode + färgtema
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        # laddar in data från csv
        self.data = load_csv(CSV_FILE)

        # variabler för sortering
        self.sort_column = None
        self.sort_reverse = False

        style = ttk.Style()  # utseende för tabellen (1)
        style.theme_use("default")

        style.configure(  # fortfarande utseende för tabellen, bakgrund och sånt (2)
            "Treeview",
            background="#1a1a1a",
            fieldbackground="#1a1a1a",
            foreground="white",
            rowheight=30,
            font=("Segoe UI", 12)
        )
        style.configure(  # rubrikerna i tabellen, stil (3)
            "Treeview.Heading",
            background="#2b2b2b",
            foreground="#00aaff",
            font=("Segoe UI Semibold", 13)
        )
        style.map(
            "Treeview",
            background=[("selected", "#005f87")],
            foreground=[("selected", "white")]
        )

        # huvudframe (allt ligger i denna)
        frame = ctk.CTkFrame(self)
        frame.pack(fill="both", expand=True, padx=15, pady=15)

        # appens titel
        title = ctk.CTkLabel(frame, text="Car Inventory", font=("Segoe UI Black", 28))
        title.pack(pady=10)

        # treeview (själva tabellen)
        self.tree = ttk.Treeview(
            frame,
            columns=FIELDNAMES,
            show="headings",
            selectmode="browse"  # endast en rad kan väljas åt gången
        )

        for col in FIELDNAMES:
            # lägga till rubriker och koppla sortering till klick
            self.tree.heading(col, text=col.upper(), command=lambda c=col: self.sort_by(c))
            self.tree.column(col, width=130)

        self.tree.pack(fill="both", expand=True)

        # scrollbar för tabellen
        yscroll = ttk.Scrollbar(self.tree, orient="vertical", command=self.tree.yview)
        yscroll.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=yscroll.set)

        # bar för knappar
        btn_frame = ctk.CTkFrame(frame)
        btn_frame.pack(fill="x", pady=10)

        # knappar för CRUD-funktioner
        ctk.CTkButton(btn_frame, text="Add Car", command=self.add_window).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Edit Selected", command=self.edit_window).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Delete Selected", command=self.delete_car).pack(side="left", padx=5)

        # fyll tabellen första gången
        self.populate_tree()

    def populate_tree(self):  # fyller tabellen med data
        # töm tabellen först
        for row in self.tree.get_children():
            self.tree.delete(row)

        # lägg in alla bilar igen
        for i, car in enumerate(self.data):
            tag = "odd" if i % 2 else "even"
            # använder get för att undvika KeyError
            values = [car.get(k, "") for k in FIELDNAMES]
            self.tree.insert("", "end", values=values, tags=(tag,))

        # varannan rad får annan färg
        self.tree.tag_configure("even", background="#1a1a1a")
        self.tree.tag_configure("odd", background="#212121")

    # sorteringsfunktion för tabellen (vid klick på kolumnernas rubriker)
    def sort_by(self, column):

        def parse_value(val):
            # hanterar tomma värden
            if val is None:
                return 0

            s = str(val).lower().strip()

            # ta bort enheter så sorteringen blir korrekt
            for unit in ["hp", "nm", "$", "km"]:
                s = s.replace(unit, "").strip()

            # ta bort kommatecken och extra mellanslag
            s = s.replace(",", "").strip()

            # om det är ett nummer, returnera som float
            if s.replace(".", "", 1).isdigit():
                try:
                    return float(s)
                except:
                    return s

            # annars sortera alfabetiskt
            return s

        # växla sorteringsordning om samma kolumn klickas igen
        if self.sort_column == column:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = column
            self.sort_reverse = False

        # sortera listan med hjälp av parse_value
        self.data.sort(
            key=lambda x: parse_value(x.get(column, "")),
            reverse=self.sort_reverse
        )

        self.populate_tree()

    def add_window(self):  # öppnar fönster för att lägga till bil
        CarEditor(self, "Add Car", None)

    def edit_window(self):  # redigerar vald bil
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("No Selection", "Select a car to edit.")
            return

        # hämta värden från vald rad
        values = self.tree.item(sel[0])["values"]
        if not values:
            messagebox.showerror("Error", "Selected row is empty.")
            return
        selected_id = str(values[0])

        # hitta rätt bil i datan via id
        for car in self.data:
            if str(car.get("id", "")) == selected_id:
                # öppna redigeringsfönster
                CarEditor(self, "Edit Car", car)
                return

        messagebox.showerror("Not Found", f"Car with ID {selected_id} not found in data.")

    def delete_car(self):  # tar bort vald bil
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("No Selection", "Select a car to delete.")
            return

        # hämta id från vald rad
        values = self.tree.item(sel[0])["values"]
        if not values:
            messagebox.showerror("Error", "Selected row is empty.")
            return
        car_id = str(values[0])  # ifall id är sträng

        # bekräfta borttagning
        result = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete car with ID: {car_id}?"
        )
        if result:
            # ta bort bilen från listan
            removed = remove_car_by_id(self.data, car_id)
            if removed:
                # spara direkt till csv och uppdatera tabellen
                save_csv(CSV_FILE, self.data, FIELDNAMES)
                self.populate_tree()
                messagebox.showinfo("Success", "Car deleted successfully.")
            else:
                messagebox.showerror("Not Found", f"Could not find car with ID: {car_id}.")
