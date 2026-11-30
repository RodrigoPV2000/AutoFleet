"""FlotaCore: interfaz Tkinter (toda la lógica de negocio permanece en C++)."""
from datetime import date
import tkinter as tk
from tkinter import ttk, messagebox

from motor_flota import MotorFlotaPy, ErrorMotor

FONDO = "#f3f5f9"
AZUL = "#172c55"


class Aplicacion(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("FlotaCore | Gestión de flotas")
        self.geometry("1130x790")
        self.minsize(940, 650)
        self.configure(bg=FONDO)
        self.protocol("WM_DELETE_WINDOW", self.al_cerrar)
        estilo = ttk.Style(self)
        estilo.theme_use("clam")
        estilo.configure("TFrame", background=FONDO)
        estilo.configure("TLabel", background=FONDO, foreground="#243147", font=("Segoe UI", 10))
        estilo.configure("Title.TLabel", background=FONDO, foreground=AZUL, font=("Segoe UI", 20, "bold"))
        estilo.configure("Subtitle.TLabel", background=FONDO, foreground="#5c6980", font=("Segoe UI", 10))
        estilo.configure("TLabelframe", background=FONDO, bordercolor="#d9e0eb")
        estilo.configure("TLabelframe.Label", background=FONDO, foreground=AZUL, font=("Segoe UI", 11, "bold"))
        estilo.configure("TNotebook", background=FONDO, borderwidth=0)
        estilo.configure("TNotebook.Tab", padding=(17, 11), font=("Segoe UI", 10, "bold"))
        estilo.configure("TButton", padding=(11, 7), font=("Segoe UI", 10))
        estilo.configure("Treeview", rowheight=26, font=("Segoe UI", 9))
        estilo.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        self.motor = MotorFlotaPy()
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self._cabecera()
        self._pestanas()
        self._pie()
        self.actualizar_todo()
        if self.motor.advertencia_carga:
            self.after(200, lambda: messagebox.showwarning(
                "Archivos con advertencias",
                "Algunas líneas de datos no pudieron cargarse. Revisa data/errores_carga.log."))

    def _cabecera(self):
        top = ttk.Frame(self, padding=(23, 17, 23, 10))
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        ttk.Label(top, text="FLOTACORE", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(top, text="Gestión de transporte  ·  Motor C++ + interfaz Python", style="Subtitle.TLabel").grid(row=1, column=0, sticky="w", pady=(0, 4))
        ttk.Button(top, text="Guardar datos", command=self.guardar).grid(row=0, column=1, rowspan=2, padx=(10, 0))

    def _pestanas(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=1, column=0, sticky="nsew", padx=22, pady=(0, 8))
        self.veh_tab = ttk.Frame(self.notebook, padding=13)
        self.con_tab = ttk.Frame(self.notebook, padding=13)
        self.via_tab = ttk.Frame(self.notebook, padding=13)
        self.rep_tab = ttk.Frame(self.notebook, padding=13)
        for pestaña, nombre in [(self.veh_tab, "Vehículos"), (self.con_tab, "Conductores"),
                                (self.via_tab, "Viajes"), (self.rep_tab, "Reportes y mantenimiento")]:
            self.notebook.add(pestaña, text=nombre)
            pestaña.columnconfigure(0, weight=1)
        self._vehiculos()
        self._conductores()
        self._viajes()
        self._reportes()

    def _pie(self):
        self.estado = tk.StringVar(value="Listo")
        ttk.Label(self, textvariable=self.estado, style="Subtitle.TLabel", padding=(24, 5)).grid(row=2, column=0, sticky="w")

    def _campos(self, parent, campos):
        variables = {}
        for i, (clave, etiqueta, inicial) in enumerate(campos):
            ttk.Label(parent, text=etiqueta).grid(row=i, column=0, sticky="w", pady=5, padx=6)
            variable = tk.StringVar(value=inicial)
            ttk.Entry(parent, textvariable=variable).grid(row=i, column=1, sticky="ew", pady=5, padx=6)
            variables[clave] = variable
        parent.columnconfigure(1, weight=1)
        return variables

    def _tabla(self, padre, columnas, pesos=None):
        cont = ttk.Frame(padre)
        cont.columnconfigure(0, weight=1)
        cont.rowconfigure(0, weight=1)
        tabla = ttk.Treeview(cont, columns=tuple(x[0] for x in columnas), show="headings", height=11, selectmode="browse")
        for id_, titulo, ancho in columnas:
            tabla.heading(id_, text=titulo)
            tabla.column(id_, width=ancho, minwidth=60, stretch=True)
        vertical = ttk.Scrollbar(cont, orient="vertical", command=tabla.yview)
        horizontal = ttk.Scrollbar(cont, orient="horizontal", command=tabla.xview)
        tabla.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        tabla.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        return cont, tabla

    def _rellenar(self, tabla, filas):
        tabla.delete(*tabla.get_children())
        for fila in filas:
            tabla.insert("", "end", values=fila)

    def _accion(self, fn, exito="Operación realizada correctamente"):
        try:
            resultado = fn()
            self.estado.set(exito)
            self.actualizar_todo()
            return resultado
        except (ErrorMotor, ValueError, TypeError) as exc:
            messagebox.showerror("No se pudo completar", str(exc))
            self.estado.set("Operación rechazada: " + str(exc))
        except OSError as exc:
            messagebox.showerror("Error de archivos", str(exc))

    def _vehiculos(self):
        tab = self.veh_tab
        form = ttk.LabelFrame(tab, text="Registrar nuevo vehículo", padding=12)
        form.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        form.columnconfigure(3, weight=1)
        self.tipo = tk.StringVar(value="Camión")
        ttk.Label(form, text="Tipo").grid(row=0, column=0, sticky="w", padx=5)
        tipo = ttk.Combobox(form, values=["Camión", "Autobús", "Utilitario"], textvariable=self.tipo, state="readonly", width=17)
        tipo.grid(row=0, column=1, sticky="w", padx=5)
        self.vdatos = {}
        for indice, (clave, titulo, valor) in enumerate([
            ("placa", "Placa", "ABC-123"), ("marca", "Marca", "Kenworth"), ("modelo", "Modelo", "T680"),
            ("extra1", "Capacidad (kg)", "18000"), ("extra2", "Número de ejes", "3")]):
            fila = indice // 3 + 1
            col = (indice % 3) * 2
            if indice == 4: col = 2
            ttk.Label(form, text=titulo).grid(row=fila, column=col, sticky="w", pady=5, padx=5)
            v = tk.StringVar(value=valor)
            ttk.Entry(form, textvariable=v, width=17).grid(row=fila, column=col+1, sticky="ew", pady=5, padx=5)
            self.vdatos[clave] = v
        self.extra1_label = form.grid_slaves(row=2, column=0)[0]
        self.extra2_label = form.grid_slaves(row=2, column=2)[0]
        tipo.bind("<<ComboboxSelected>>", lambda _evt: self._cambiar_tipo())
        ttk.Button(form, text="+ Registrar vehículo", command=self.registrar_vehiculo).grid(row=3, column=0, columnspan=6, sticky="e", pady=(12, 0))
        ttk.Label(tab, text="Inventario de vehículos").grid(row=1, column=0, sticky="w", pady=(3, 6))
        cont, self.tv = self._tabla(tab, [("id", "ID", 48), ("tipo", "Tipo", 110), ("placa", "Placa", 110),
                                          ("marca", "Marca", 140), ("modelo", "Modelo", 120), ("km", "Km", 105), ("estado", "Estado", 180)])
        cont.grid(row=2, column=0, sticky="nsew")
        tab.rowconfigure(2, weight=1)

    def _cambiar_tipo(self):
        t = self.tipo.get()
        self.extra1_label.configure(text={"Camión": "Capacidad (kg)", "Autobús": "Número de asientos", "Utilitario": "Volumen (m³)"}[t])
        self.extra2_label.configure(text={"Camión": "Número de ejes", "Autobús": "Clima (1=sí, 0=no)", "Utilitario": "Reservado (0)"}[t])
        vals = {"Camión": ("18000", "3"), "Autobús": ("42", "1"), "Utilitario": ("9.5", "0")}
        self.vdatos["extra1"].set(vals[t][0])
        self.vdatos["extra2"].set(vals[t][1])

    def registrar_vehiculo(self):
        v = self.vdatos
        tipo = {"Camión": 1, "Autobús": 2, "Utilitario": 3}[self.tipo.get()]
        self._accion(lambda: self.motor.registrar_vehiculo(tipo, v["placa"].get(), v["marca"].get(),
                     v["modelo"].get(), float(v["extra1"].get()), float(v["extra2"].get())), "Vehículo registrado")

    def _conductores(self):
        tab = self.con_tab
        form = ttk.LabelFrame(tab, text="Registrar conductor", padding=12)
        form.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self.cdatos = self._campos(form, [("nombre", "Nombre completo", ""), ("licencia", "Licencia", "")])
        ttk.Button(form, text="+ Registrar conductor", command=lambda: self._accion(
            lambda: self.motor.registrar_conductor(self.cdatos["nombre"].get(), self.cdatos["licencia"].get()),
            "Conductor registrado")).grid(row=2, column=0, columnspan=2, sticky="e", pady=10)
        ttk.Label(tab, text="Conductores registrados").grid(row=1, column=0, sticky="w", pady=(3, 6))
        cont, self.tc = self._tabla(tab, [("id", "ID", 65), ("nombre", "Nombre", 270), ("licencia", "Licencia", 250),
                                         ("disp", "Disponible", 125)])
        cont.grid(row=2, column=0, sticky="nsew")
        tab.rowconfigure(2, weight=1)

    def _viajes(self):
        tab = self.via_tab
        form = ttk.LabelFrame(tab, text="Asignar nuevo viaje", padding=12)
        form.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        form.columnconfigure(1, weight=1)
        self.vveh = tk.StringVar()
        self.vcon = tk.StringVar()
        self.vorigen = tk.StringVar(value="Puebla")
        self.vdestino = tk.StringVar(value="Ciudad de México")
        for fila, (texto, variable) in enumerate([("Vehículo disponible", self.vveh), ("Conductor disponible", self.vcon)]):
            ttk.Label(form, text=texto).grid(row=fila, column=0, sticky="w", padx=5, pady=5)
            combo = ttk.Combobox(form, textvariable=variable, state="readonly")
            combo.grid(row=fila, column=1, sticky="ew", padx=5, pady=5)
            if fila == 0: self.lista_vehiculos = combo
            else: self.lista_conductores = combo
        for fila, (texto, var) in enumerate([("Origen", self.vorigen), ("Destino", self.vdestino)], start=2):
            ttk.Label(form, text=texto).grid(row=fila, column=0, sticky="w", padx=5, pady=5)
            ttk.Entry(form, textvariable=var).grid(row=fila, column=1, sticky="ew", padx=5, pady=5)
        ttk.Button(form, text="Asignar viaje", command=self.asignar_viaje).grid(row=4, column=0, columnspan=2, sticky="e", pady=8)
        fin = ttk.LabelFrame(tab, text="Finalizar viaje activo", padding=10)
        fin.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.vviaje = tk.StringVar()
        self.vkm = tk.StringVar(value="135")
        ttk.Label(fin, text="Viaje").grid(row=0, column=0, padx=5)
        self.lista_viajes = ttk.Combobox(fin, textvariable=self.vviaje, state="readonly", width=45)
        self.lista_viajes.grid(row=0, column=1, sticky="ew", padx=5)
        ttk.Label(fin, text="Kilómetros recorridos").grid(row=0, column=2, padx=5)
        ttk.Entry(fin, width=15, textvariable=self.vkm).grid(row=0, column=3, padx=5)
        ttk.Button(fin, text="Finalizar", command=self.finalizar_viaje).grid(row=0, column=4, padx=5)
        fin.columnconfigure(1, weight=1)
        cont, self.tvia = self._tabla(tab, [("id", "ID", 46), ("vehiculo", "Vehículo ID", 105),
                                            ("conductor", "Conductor ID", 105), ("origen", "Origen", 150),
                                            ("destino", "Destino", 150), ("km", "Kilómetros", 100), ("estado", "Estado", 100), ("consumo", "Litros estimados", 130)])
        cont.grid(row=2, column=0, sticky="nsew")
        tab.rowconfigure(2, weight=1)

    @staticmethod
    def _id_combo(variable):
        valor = variable.get()
        if not valor:
            raise ValueError("Selecciona una opción de la lista.")
        return int(valor.split(" — ")[0])

    def asignar_viaje(self):
        self._accion(lambda: self.motor.asignar_viaje(self._id_combo(self.vveh), self._id_combo(self.vcon),
                                                      self.vorigen.get(), self.vdestino.get()), "Viaje asignado")

    def finalizar_viaje(self):
        self._accion(lambda: self.motor.finalizar_viaje(self._id_combo(self.vviaje), float(self.vkm.get())), "Viaje finalizado")

    def _reportes(self):
        tab = self.rep_tab
        caja = ttk.LabelFrame(tab, text="Reporte por vehículo", padding=12)
        caja.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        caja.columnconfigure(1, weight=1)
        ttk.Label(caja, text="Vehículo").grid(row=0, column=0, padx=5, sticky="w")
        self.repv = tk.StringVar()
        self.lista_reportes = ttk.Combobox(caja, textvariable=self.repv, state="readonly")
        self.lista_reportes.grid(row=0, column=1, sticky="ew", padx=5)
        ttk.Button(caja, text="Consultar", command=self.consultar_reporte).grid(row=0, column=2, padx=5)
        self.detalles = tk.StringVar(value="Selecciona un vehículo y presiona Consultar.")
        ttk.Label(caja, textvariable=self.detalles, justify="left", wraplength=950).grid(row=1, column=0, columnspan=3, sticky="w", pady=12, padx=5)
        self.total_var = tk.StringVar(value="Costo total estimado de la flota: $0.00 MXN")
        ttk.Label(caja, textvariable=self.total_var).grid(row=2, column=0, columnspan=3, sticky="w", padx=5)
        acciones = ttk.Frame(caja)
        acciones.grid(row=3, column=0, columnspan=3, sticky="w", pady=(12, 0))
        ttk.Button(acciones, text="Marcar en mantenimiento", command=lambda: self._cambiar_mantenimiento(True)).pack(side="left", padx=(0, 10))
        ttk.Button(acciones, text="Marcar disponible", command=lambda: self._cambiar_mantenimiento(False)).pack(side="left")
        mantenimiento = ttk.LabelFrame(tab, text="Registrar servicio de mantenimiento", padding=10)
        mantenimiento.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.rfecha = tk.StringVar(value=date.today().isoformat())
        self.rdescripcion = tk.StringVar(value="Cambio de aceite")
        self.rcosto = tk.StringVar(value="1850")
        for i, (nombre, variable, ancho) in enumerate([("Fecha (AAAA-MM-DD)", self.rfecha, 14),
                                                          ("Servicio", self.rdescripcion, 28), ("Costo MXN", self.rcosto, 13)]):
            ttk.Label(mantenimiento, text=nombre).grid(row=0, column=i*2, padx=5, pady=5)
            ttk.Entry(mantenimiento, textvariable=variable, width=ancho).grid(row=0, column=i*2+1, padx=5, pady=5, sticky="ew")
        ttk.Button(mantenimiento, text="+ Registrar mantenimiento", command=self.registrar_mantenimiento).grid(row=1, column=0, columnspan=6, sticky="e", pady=5)
        mantenimiento.columnconfigure(3, weight=1)
        ttk.Label(tab, text="Historial de mantenimientos").grid(row=2, column=0, sticky="w")
        cont, self.tm = self._tabla(tab, [("id", "Vehículo ID", 100), ("fecha", "Fecha", 120),
                                          ("desc", "Descripción", 340), ("costo", "Costo MXN", 130), ("km", "Km al servicio", 145)])
        cont.grid(row=3, column=0, sticky="nsew")
        tab.rowconfigure(3, weight=1)

    def consultar_reporte(self):
        try:
            r = self.motor.reporte_vehiculo(self._id_combo(self.repv))
            self.detalles.set(f"ID: {r[0]}    |    Tipo: {r[1]}    |    Placa: {r[2]}    |    Estado: {r[6]}\n"
                              f"Kilometraje: {r[3]} km    |    Costo de mantenimiento calculado: ${float(r[4]):,.2f} MXN\n"
                              f"¿Requiere servicio preventivo?: {r[5]}    |    Consumo estimado en 100 km: {r[7]} litros")
        except (ErrorMotor, ValueError, IndexError) as exc:
            messagebox.showerror("Reporte", str(exc))

    def registrar_mantenimiento(self):
        self._accion(lambda: self.motor.registrar_mantenimiento(self._id_combo(self.repv), self.rfecha.get(),
                                                                self.rdescripcion.get(), float(self.rcosto.get())), "Servicio registrado")
        if self.repv.get(): self.consultar_reporte()

    def _cambiar_mantenimiento(self, en_mantenimiento):
        self._accion(lambda: self.motor.cambiar_estado_vehiculo(self._id_combo(self.repv), en_mantenimiento), "Estado actualizado")
        if self.repv.get(): self.consultar_reporte()

    def actualizar_todo(self):
        vehiculos = self.motor.listar_vehiculos()
        conductores = self.motor.listar_conductores()
        viajes = self.motor.listar_viajes()
        self._rellenar(self.tv, vehiculos)
        self._rellenar(self.tc, [[*f[:3], "Sí" if f[3] == "1" else "No"] for f in conductores])
        self._rellenar(self.tvia, [fila + [f"{self.motor.consumo_viaje(int(fila[0])):.2f}"] for fila in viajes])
        self._rellenar(self.tm, self.motor.listar_mantenimientos())
        opciones_vehiculos = [f"{v[0]} — {v[2]} ({v[1]})" for v in vehiculos if v[6] == "DISPONIBLE"]
        opciones_conductores = [f"{c[0]} — {c[1]}" for c in conductores if c[3] == "1"]
        opciones_viajes = [f"{v[0]} — {v[3]} → {v[4]}" for v in viajes if v[6] == "ACTIVO"]
        opciones_reportes = [f"{v[0]} — {v[2]} ({v[1]})" for v in vehiculos]
        for combo, variable, opciones in [(self.lista_vehiculos, self.vveh, opciones_vehiculos),
                                         (self.lista_conductores, self.vcon, opciones_conductores),
                                         (self.lista_viajes, self.vviaje, opciones_viajes),
                                         (self.lista_reportes, self.repv, opciones_reportes)]:
            anterior = variable.get()
            combo["values"] = opciones
            variable.set(anterior if anterior in opciones else (opciones[0] if opciones else ""))
        self.total_var.set(f"Costo total estimado de la flota: ${self.motor.costo_total():,.2f} MXN")

    def guardar(self):
        self._accion(self.motor.guardar, "Datos guardados en archivos .dat")

    def al_cerrar(self):
        try:
            self.motor.guardar()
        except (ErrorMotor, OSError) as e:
            if not messagebox.askyesno("No se pudieron guardar los datos", f"{e}\n¿Cerrar sin guardar?"):
                return
        self.motor.cerrar()
        self.destroy()


if __name__ == "__main__":
    try:
        app = Aplicacion()
        app.mainloop()
    except Exception as exc:
        try:
            messagebox.showerror("FlotaCore no pudo iniciar", str(exc))
        except Exception:
            print("FlotaCore no pudo iniciar:", exc)
        raise
