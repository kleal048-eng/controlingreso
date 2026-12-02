import csv
import json
import os
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

ARCHIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "registros.json")
TRANSPORTES = ["A pie", "Bicicleta", "Moto", "Carro", "Camión"]
CON_PLACA = ("Moto", "Carro", "Camión")


class RegistroIngreso:
    def __init__(self, nombre, documento, motivo, transporte, placa,
                 fecha=None, hora_entrada=None, hora_salida="-", estado="Adentro"):
        self.nombre = nombre
        self.documento = documento
        self.motivo = motivo
        self.transporte = transporte
        self.placa = placa
        ahora = datetime.now()
        self.fecha = fecha or ahora.strftime("%Y-%m-%d")
        self.hora_entrada = hora_entrada or ahora.strftime("%H:%M:%S")
        self.hora_salida = hora_salida
        self.estado = estado

    def marcar_salida(self):
        if self.estado == "Salió":
            return False
        self.hora_salida = datetime.now().strftime("%H:%M:%S")
        self.estado = "Salió"
        return True

    def a_dict(self):
        return dict(vars(self))


class VentanaPorteria(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Control de Ingreso - Portería")
        self.geometry("960x600")
        self.minsize(900, 540)
        self.registros = []

        self.nombre_var = tk.StringVar()
        self.documento_var = tk.StringVar()
        self.motivo_var = tk.StringVar()
        self.transporte_var = tk.StringVar(value="A pie")
        self.placa_var = tk.StringVar()
        self.filtro_var = tk.StringVar(value="Todos")
        self.buscar_var = tk.StringVar()
        self.resumen_var = tk.StringVar()

        self._construir_interfaz()
        self.cargar_datos()

        # El filtro y la búsqueda actualizan la tabla al instante
        self.filtro_var.trace_add("write", lambda *a: self.refrescar_tabla())
        self.buscar_var.trace_add("write", lambda *a: self.refrescar_tabla())
        self.refrescar_tabla()

    # ------------------------------------------------------------ interfaz
    def _construir_interfaz(self):
        form = ttk.LabelFrame(self, text="Registrar ingreso", padding=10)
        form.pack(fill="x", padx=12, pady=(10, 6))

        ttk.Label(form, text="Nombre:").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        self.entry_nombre = ttk.Entry(form, textvariable=self.nombre_var, width=24)
        self.entry_nombre.grid(row=0, column=1, padx=4, pady=4)

        ttk.Label(form, text="Documento:").grid(row=0, column=2, sticky="w", padx=4, pady=4)
        ttk.Entry(form, textvariable=self.documento_var, width=18).grid(row=0, column=3, padx=4, pady=4)

        ttk.Label(form, text="Motivo:").grid(row=0, column=4, sticky="w", padx=4, pady=4)
        ttk.Entry(form, textvariable=self.motivo_var, width=22).grid(row=0, column=5, padx=4, pady=4)

        ttk.Label(form, text="Medio transporte:").grid(row=1, column=0, sticky="w", padx=4, pady=4)
        marco_transporte = ttk.Frame(form)
        marco_transporte.grid(row=1, column=1, columnspan=5, sticky="w", padx=4, pady=4)
        for opcion in TRANSPORTES:
            ttk.Radiobutton(marco_transporte, text=opcion, value=opcion,
                            variable=self.transporte_var,
                            command=self._actualizar_estado_placa).pack(side="left", padx=(0, 12))

        ttk.Label(form, text="Placa:").grid(row=2, column=0, sticky="w", padx=4, pady=4)
        self.entry_placa = ttk.Entry(form, textvariable=self.placa_var, width=18)
        self.entry_placa.grid(row=2, column=1, sticky="w", padx=4, pady=4)

        ttk.Button(form, text="Registrar entrada", command=self.registrar_entrada).grid(
            row=2, column=2, padx=6, pady=4)
        ttk.Button(form, text="Limpiar", command=self.limpiar_campos).grid(
            row=2, column=3, padx=4, pady=4, sticky="w")

        self._actualizar_estado_placa()
        self.bind("<Return>", lambda e: self.registrar_entrada())

        # ---- Barra de filtro / búsqueda / acciones
        barra = ttk.Frame(self, padding=(12, 4))
        barra.pack(fill="x")

        ttk.Label(barra, text="Mostrar:").pack(side="left", padx=(0, 6))
        for texto in ("Todos", "Adentro", "Salió"):
            ttk.Radiobutton(barra, text=texto, value=texto,
                            variable=self.filtro_var).pack(side="left", padx=4)

        ttk.Label(barra, text="Buscar:").pack(side="left", padx=(20, 4))
        ttk.Entry(barra, textvariable=self.buscar_var, width=20).pack(side="left")

        ttk.Button(barra, text="Exportar CSV", command=self.exportar_csv).pack(side="right", padx=(6, 0))
        ttk.Button(barra, text="Marcar salida", command=self.marcar_salida).pack(side="right")

        # ---- Tabla
        contenedor = ttk.Frame(self)
        contenedor.pack(fill="both", expand=True, padx=12, pady=(4, 4))

        columnas = ("nombre", "documento", "motivo", "transporte", "placa",
                    "fecha", "entrada", "salida", "estado")
        self.tabla = ttk.Treeview(contenedor, columns=columnas, show="headings",
                                  selectmode="browse")
        encabezados = {
            "nombre": "Nombre", "documento": "Documento", "motivo": "Motivo",
            "transporte": "Transporte", "placa": "Placa", "fecha": "Fecha",
            "entrada": "Entrada", "salida": "Salida", "estado": "Estado",
        }
        anchos = {
            "nombre": 160, "documento": 95, "motivo": 130, "transporte": 90,
            "placa": 75, "fecha": 85, "entrada": 75, "salida": 75, "estado": 70,
        }
        for col in columnas:
            self.tabla.heading(col, text=encabezados[col])
            self.tabla.column(col, width=anchos[col], anchor="center")

        scroll = ttk.Scrollbar(contenedor, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.tabla.tag_configure("adentro", foreground="#1b7a2f")
        self.tabla.tag_configure("salio", foreground="#777777")
        self.tabla.bind("<Double-1>", lambda e: self.marcar_salida())

        ttk.Label(self, textvariable=self.resumen_var, anchor="w").pack(
            fill="x", padx=14, pady=(0, 10))

    def _actualizar_estado_placa(self):
        if self.transporte_var.get() in CON_PLACA:
            self.entry_placa.config(state="normal")
        else:
            self.placa_var.set("")
            self.entry_placa.config(state="disabled")

    # ------------------------------------------------------------ acciones
    def registrar_entrada(self):
        nombre = self.nombre_var.get().strip()
        documento = self.documento_var.get().strip()
        motivo = self.motivo_var.get().strip()
        transporte = self.transporte_var.get().strip()
        placa = self.placa_var.get().strip().upper()

        if not nombre or not documento or not motivo:
            messagebox.showwarning("Campos incompletos", "Completa nombre, documento y motivo.")
            return

        if not documento.isalnum():
            messagebox.showwarning("Documento inválido",
                                   "El documento solo puede tener letras y números (sin espacios ni signos).")
            return

        if any(r.documento == documento and r.estado == "Adentro" for r in self.registros):
            messagebox.showwarning("Ya está adentro",
                                   "Esa persona ya tiene una entrada sin salida registrada.")
            return

        if transporte in CON_PLACA:
            if not placa:
                messagebox.showwarning("Placa requerida", "Ingresa la placa para el medio de transporte.")
                return
            if not placa.isalnum() or not 5 <= len(placa) <= 7:
                messagebox.showwarning("Placa inválida",
                                       "La placa debe tener entre 5 y 7 letras/números (ej: ABC123).")
                return
        else:
            placa = "-"

        self.registros.append(RegistroIngreso(nombre, documento, motivo, transporte, placa))
        self.guardar_datos()
        self.limpiar_campos()
        self.refrescar_tabla()
        self.entry_nombre.focus_set()

    def marcar_salida(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning("Sin selección", "Selecciona un registro en la tabla.")
            return

        registro = self.registros[int(seleccion[0])]
        if not registro.marcar_salida():
            messagebox.showinfo("Aviso", "Ese registro ya tiene salida marcada.")
            return

        self.guardar_datos()
        self.refrescar_tabla()

    def limpiar_campos(self):
        self.nombre_var.set("")
        self.documento_var.set("")
        self.motivo_var.set("")
        self.transporte_var.set("A pie")
        self.placa_var.set("")
        self._actualizar_estado_placa()

    def refrescar_tabla(self):
        seleccion_previa = self.tabla.selection()
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        estado_filtro = self.filtro_var.get()
        texto = self.buscar_var.get().strip().lower()

        for idx, reg in enumerate(self.registros):
            if estado_filtro != "Todos" and reg.estado != estado_filtro:
                continue
            if texto and texto not in f"{reg.nombre} {reg.documento} {reg.placa}".lower():
                continue
            valores = (reg.nombre, reg.documento, reg.motivo, reg.transporte, reg.placa,
                       reg.fecha, reg.hora_entrada, reg.hora_salida, reg.estado)
            tag = "adentro" if reg.estado == "Adentro" else "salio"
            self.tabla.insert("", "end", iid=str(idx), values=valores, tags=(tag,))

        for iid in seleccion_previa:
            if self.tabla.exists(iid):
                self.tabla.selection_set(iid)

        adentro = sum(1 for r in self.registros if r.estado == "Adentro")
        total = len(self.registros)
        self.resumen_var.set(
            f"Adentro: {adentro}   |   Salieron: {total - adentro}   |   Total: {total}"
        )

    # ------------------------------------------------------------ archivos
    def guardar_datos(self):
        try:
            with open(ARCHIVO, "w", encoding="utf-8") as f:
                json.dump([r.a_dict() for r in self.registros], f, ensure_ascii=False, indent=2)
        except OSError as e:
            messagebox.showerror("Error", f"No se pudo guardar los datos:\n{e}")

    def cargar_datos(self):
        if not os.path.exists(ARCHIVO):
            return
        try:
            with open(ARCHIVO, "r", encoding="utf-8") as f:
                self.registros = [RegistroIngreso(**d) for d in json.load(f)]
        except (OSError, ValueError, TypeError) as e:
            messagebox.showerror("Error", f"No se pudo leer {ARCHIVO}:\n{e}")

    def exportar_csv(self):
        if not self.registros:
            messagebox.showinfo("Sin datos", "No hay registros para exportar.")
            return
        ruta = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV", "*.csv")],
            initialfile=f"ingresos_{datetime.now():%Y%m%d}.csv")
        if not ruta:
            return
        try:
            with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["Nombre", "Documento", "Motivo", "Transporte", "Placa",
                            "Fecha", "Entrada", "Salida", "Estado"])
                for r in self.registros:
                    w.writerow([r.nombre, r.documento, r.motivo, r.transporte, r.placa,
                                r.fecha, r.hora_entrada, r.hora_salida, r.estado])
            messagebox.showinfo("Listo", "Archivo exportado correctamente.")
        except OSError as e:
            messagebox.showerror("Error", f"No se pudo exportar:\n{e}")


if __name__ == "__main__":
    VentanaPorteria().mainloop()
