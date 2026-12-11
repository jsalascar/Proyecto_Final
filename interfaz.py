import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
import requests

API = "http://127.0.0.1:5000"

campos_comunes = [
    ("codigo", "Codigo"),
    ("nombre", "Nombre"),
    ("personeria", "Personeria juridica"),
    ("vencimiento", "Vencimiento de personeria"),
    ("distrito", "Distrito"),
    ("ubicacion", "Ubicacion"),
    ("telefono", "Telefono"),
    ("correo", "Correo electronico"),
    ("banco", "Banco"),
    ("cuenta", "Cuenta bancaria")
]

campos_directiva = [
    ("presidente", "Nombre del presidente"),
    ("telefono_presidente", "Telefono del presidente"),
    ("tesorero", "Nombre del tesorero"),
    ("telefono_tesorero", "Telefono del tesorero")
]

campos_juntas = campos_comunes + [
    ("director", "Nombre del director"),
    ("telefono_director", "Telefono del director"),
    ("anio_matricula", "Anio de matricula"),
    ("estudiantes", "Cantidad de estudiantes")
]

campos_instituciones = campos_comunes + [
    ("funciones", "Funciones de la institucion"),
    ("clasificacion", "Clasificacion")
] + campos_directiva

campos_hogares = campos_comunes + [
    ("tipo_atencion", "Tipo de atencion"),
    ("poblacion", "Poblacion anual"),
    ("puntos", "Puntos del 1 al 5"),
    ("disponibilidad", "Disponibilidad del 1 al 5"),
    ("horario", "Horario de atencion")
] + campos_directiva


def verificar_conexion():
    try:
        respuesta = requests.get(
            API + "/prueba-db",
            timeout=6
        )

        if respuesta.status_code == 200:
            estado.config(
                text="Conexion a MongoDB exitosa",
                fg="green"
            )
        else:
            estado.config(
                text="Error de conexion",
                fg="red"
            )

    except requests.exceptions.RequestException:
        estado.config(
            text="API desconectada",
            fg="red"
        )


def formulario(titulo, coleccion, campos):
    ventana_form = tk.Toplevel(ventana)
    ventana_form.title(titulo)
    ventana_form.geometry("850x650")

    entradas = {}
    registros = {}
    seleccionado = tk.StringVar()

    tk.Label(
        ventana_form,
        text=titulo,
        font=("Arial", 18, "bold")
    ).pack(pady=10)

    panel = tk.Frame(ventana_form)
    panel.pack(pady=10)

    for i, (clave, etiqueta) in enumerate(campos):
        fila = i // 2
        columna = (i % 2) * 2

        tk.Label(
            panel,
            text=etiqueta
        ).grid(
            row=fila,
            column=columna,
            sticky="w",
            padx=5,
            pady=5
        )

        if clave == "tipo_atencion":
            entrada = ttk.Combobox(
                panel,
                values=[
                    "Temporal",
                    "Permanente",
                    "Ambas"
                ],
                state="readonly",
                width=23
            )
        else:
            entrada = tk.Entry(panel, width=26)

        entrada.grid(
            row=fila,
            column=columna + 1,
            padx=5,
            pady=5
        )

        entradas[clave] = entrada

    tabla = ttk.Treeview(
        ventana_form,
        columns=("codigo", "nombre", "distrito"),
        show="headings",
        height=6
    )

    tabla.heading("codigo", text="Codigo")
    tabla.heading("nombre", text="Nombre")
    tabla.heading("distrito", text="Distrito")

    tabla.column("codigo", width=120)
    tabla.column("nombre", width=350)
    tabla.column("distrito", width=200)

    def limpiar():
        seleccionado.set("")

        for entrada in entradas.values():
            if isinstance(entrada, ttk.Combobox):
                entrada.set("")
            else:
                entrada.delete(0, tk.END)

        for item in tabla.selection():
            tabla.selection_remove(item)

    def obtener_datos():
        datos = {
            clave: entrada.get().strip()
            for clave, entrada in entradas.items()
        }

        for clave, etiqueta in campos:
            if not datos[clave]:
                raise ValueError(
                    "Complete el campo: " + etiqueta
                )

        try:
            date.fromisoformat(datos["vencimiento"])
        except ValueError:
            raise ValueError(
                "Use la fecha AAAA-MM-DD"
            )

        numericos = [
            "anio_matricula",
            "estudiantes",
            "poblacion",
            "puntos",
            "disponibilidad"
        ]

        for clave in numericos:
            if clave in datos:
                try:
                    datos[clave] = int(datos[clave])
                except ValueError:
                    raise ValueError(
                        clave + " debe ser un numero entero"
                    )

                if datos[clave] <= 0:
                    raise ValueError(
                        clave + " debe ser mayor que cero"
                    )

        for clave in ["puntos", "disponibilidad"]:
            if clave in datos:
                if not 1 <= datos[clave] <= 5:
                    raise ValueError(
                        clave + " debe estar entre 1 y 5"
                    )

        return datos

    def consultar():
        try:
            respuesta = requests.get(
                API + "/" + coleccion,
                timeout=10
            )

            respuesta.raise_for_status()

            registros.clear()

            for item in tabla.get_children():
                tabla.delete(item)

            for dato in respuesta.json():
                registros[dato["_id"]] = dato

                tabla.insert(
                    "",
                    tk.END,
                    iid=dato["_id"],
                    values=(
                        dato.get("codigo", ""),
                        dato.get("nombre", ""),
                        dato.get("distrito", "")
                    )
                )

        except requests.exceptions.RequestException as e:
            messagebox.showerror("Error", str(e))

    def guardar():
        try:
            datos = obtener_datos()

            respuesta = requests.post(
                API + "/" + coleccion,
                json=datos,
                timeout=10
            )

            respuesta.raise_for_status()

            messagebox.showinfo(
                "Registro",
                respuesta.json()["mensaje"]
            )

            limpiar()
            consultar()

        except (ValueError, requests.exceptions.RequestException) as e:
            messagebox.showerror("Error", str(e))

    def seleccionar(event):
        seleccion = tabla.selection()

        if not seleccion:
            return

        id = seleccion[0]
        seleccionado.set(id)
        dato = registros[id]

        for clave, entrada in entradas.items():
            valor = str(dato.get(clave, ""))

            if isinstance(entrada, ttk.Combobox):
                entrada.set(valor)
            else:
                entrada.delete(0, tk.END)
                entrada.insert(0, valor)

    def modificar():
        if not seleccionado.get():
            messagebox.showwarning(
                "Aviso",
                "Seleccione un registro"
            )
            return

        try:
            datos = obtener_datos()

            respuesta = requests.put(
                API + "/" + coleccion + "/" + seleccionado.get(),
                json=datos,
                timeout=10
            )

            respuesta.raise_for_status()

            messagebox.showinfo(
                "Registro",
                respuesta.json()["mensaje"]
            )

            limpiar()
            consultar()

        except (ValueError, requests.exceptions.RequestException) as e:
            messagebox.showerror("Error", str(e))

    def eliminar():
        if not seleccionado.get():
            messagebox.showwarning(
                "Aviso",
                "Seleccione un registro"
            )
            return

        confirmar = messagebox.askyesno(
            "Confirmar",
            "Desea eliminar el registro?"
        )

        if not confirmar:
            return

        try:
            respuesta = requests.delete(
                API + "/" + coleccion + "/" + seleccionado.get(),
                timeout=10
            )

            respuesta.raise_for_status()

            messagebox.showinfo(
                "Registro",
                respuesta.json()["mensaje"]
            )

            limpiar()
            consultar()

        except requests.exceptions.RequestException as e:
            messagebox.showerror("Error", str(e))

    botones = tk.Frame(ventana_form)
    botones.pack(pady=10)

    acciones = [
        ("Guardar", guardar),
        ("Consultar", consultar),
        ("Modificar", modificar),
        ("Eliminar", eliminar),
        ("Limpiar", limpiar),
        ("Cerrar", ventana_form.destroy)
    ]

    for texto, accion in acciones:
        tk.Button(
            botones,
            text=texto,
            width=12,
            command=accion
        ).pack(side=tk.LEFT, padx=4)

    tabla.pack(padx=10, pady=10)
    tabla.bind("<<TreeviewSelect>>", seleccionar)

    consultar()

def formulario_configuracion(titulo, coleccion, campos):
    nueva = tk.Toplevel(ventana)
    nueva.title(titulo)
    nueva.geometry("750x600")

    entradas = {}
    registros = {}
    seleccionado = tk.StringVar()

    tk.Label(
        nueva,
        text=titulo,
        font=("Arial", 18, "bold")
    ).pack(pady=15)

    panel = tk.Frame(nueva)
    panel.pack(pady=10)

    for i, (clave, etiqueta, valor) in enumerate(campos):
        tk.Label(
            panel,
            text=etiqueta
        ).grid(row=i, column=0, sticky="w", padx=10, pady=5)

        entrada = tk.Entry(panel, width=30)
        entrada.grid(row=i, column=1, padx=10, pady=5)
        entrada.insert(0, valor)

        entradas[clave] = entrada

    tabla = ttk.Treeview(
        nueva,
        columns=("nombre", "anio"),
        show="headings",
        height=5
    )

    tabla.heading("nombre", text="Registro")
    tabla.heading("anio", text="Anio")

    tabla.column("nombre", width=400)
    tabla.column("anio", width=100)

    def limpiar():
        seleccionado.set("")

        for clave, etiqueta, valor in campos:
            entradas[clave].delete(0, tk.END)
            entradas[clave].insert(0, valor)

        for item in tabla.selection():
            tabla.selection_remove(item)

    def obtener_datos():
        datos = {
            clave: entrada.get().strip()
            for clave, entrada in entradas.items()
        }

        if not all(datos.values()):
            raise ValueError("Complete todos los campos")

        datos["anio"] = int(datos["anio"])

        if datos["anio"] < 2000:
            raise ValueError("Anio no valido")

        if coleccion == "parametros":
            numericos = [
                "porcentaje_juntas",
                "porcentaje_hogares",
                "porcentaje_instituciones",
                "porcentaje_personas"
            ]

            for clave in numericos:
                datos[clave] = float(datos[clave])

                if not 0 <= datos[clave] <= 100:
                    raise ValueError("Porcentaje no valido")

            total = (
                datos["porcentaje_juntas"]
                + datos["porcentaje_hogares"]
                + datos["porcentaje_instituciones"]
            )

            if abs(total - 100) > 0.000001:
                raise ValueError(
                    "Los porcentajes deben sumar 100"
                )

            inicio_plan = date.fromisoformat(
                datos["inicio_plan"]
            )

            limite_plan = date.fromisoformat(
                datos["limite_plan"]
            )

            inicio_liquidacion = date.fromisoformat(
                datos["inicio_liquidacion"]
            )

            limite_liquidacion = date.fromisoformat(
                datos["limite_liquidacion"]
            )

            if inicio_plan > limite_plan:
                raise ValueError("Fechas del plan incorrectas")

            if inicio_liquidacion > limite_liquidacion:
                raise ValueError("Fechas de liquidacion incorrectas")

            if inicio_plan.year != datos["anio"] - 1 or limite_plan.year != datos["anio"] - 1:
                raise ValueError(
                    "El plan debe presentarse el anio anterior"
                )

            if inicio_liquidacion.year != datos["anio"] or limite_liquidacion.year != datos["anio"]:
                raise ValueError(
                    "Revise el anio de recepcion de liquidaciones"
                )

            datos["nombre"] = "Parametros " + str(datos["anio"])

        else:
            datos["monto"] = float(datos["monto"])

            if datos["monto"] <= 0:
                raise ValueError(
                    "El monto debe ser mayor que cero"
                )

            datos["nombre"] = "Fondos Ley Caldera " + str(datos["anio"])

        return datos

    def consultar():
        try:
            respuesta = requests.get(
                API + "/" + coleccion,
                timeout=10
            )

            respuesta.raise_for_status()
            registros.clear()

            for item in tabla.get_children():
                tabla.delete(item)

            for dato in respuesta.json():
                registros[dato["_id"]] = dato

                tabla.insert(
                    "",
                    tk.END,
                    iid=dato["_id"],
                    values=(
                        dato["nombre"],
                        dato["anio"]
                    )
                )

        except requests.exceptions.RequestException as e:
            messagebox.showerror("Error", str(e))

    def guardar():
        try:
            datos = obtener_datos()

            respuesta = requests.get(
                API + "/" + coleccion,
                timeout=10
            )

            respuesta.raise_for_status()

            for registro in respuesta.json():
                if registro["anio"] == datos["anio"]:
                    raise ValueError(
                        "Ya existe un registro para ese anio"
                    )

            respuesta = requests.post(
                API + "/" + coleccion,
                json=datos,
                timeout=10
            )

            respuesta.raise_for_status()

            messagebox.showinfo(
                "Registro",
                "Datos guardados correctamente"
            )

            limpiar()
            consultar()

        except (ValueError, requests.exceptions.RequestException) as e:
            messagebox.showerror("Error", str(e))

    def seleccionar(event):
        seleccion = tabla.selection()

        if not seleccion:
            return

        seleccionado.set(seleccion[0])
        dato = registros[seleccion[0]]

        for clave, entrada in entradas.items():
            entrada.delete(0, tk.END)
            entrada.insert(0, str(dato.get(clave, "")))

    def modificar():
        if not seleccionado.get():
            messagebox.showwarning(
                "Aviso",
                "Seleccione un registro"
            )
            return

        try:
            datos = obtener_datos()

            respuesta = requests.get(
                API + "/" + coleccion,
                timeout=10
            )

            respuesta.raise_for_status()

            for registro in respuesta.json():
                if registro["anio"] == datos["anio"] and registro["_id"] != seleccionado.get():
                    raise ValueError(
                        "Ya existe un registro para ese anio"
                    )

            respuesta = requests.put(
                API + "/" + coleccion + "/" + seleccionado.get(),
                json=datos,
                timeout=10
            )

            respuesta.raise_for_status()

            messagebox.showinfo(
                "Registro",
                "Datos modificados correctamente"
            )

            limpiar()
            consultar()

        except (ValueError, requests.exceptions.RequestException) as e:
            messagebox.showerror("Error", str(e))

    def eliminar():
        if not seleccionado.get():
            messagebox.showwarning(
                "Aviso",
                "Seleccione un registro"
            )
            return

        if not messagebox.askyesno(
            "Confirmar",
            "Desea eliminar el registro?"
        ):
            return

        try:
            respuesta = requests.delete(
                API + "/" + coleccion + "/" + seleccionado.get(),
                timeout=10
            )

            respuesta.raise_for_status()

            messagebox.showinfo(
                "Registro",
                "Datos eliminados correctamente"
            )

            limpiar()
            consultar()

        except requests.exceptions.RequestException as e:
            messagebox.showerror("Error", str(e))

    botones = tk.Frame(nueva)
    botones.pack(pady=10)

    acciones = [
        ("Guardar", guardar),
        ("Consultar", consultar),
        ("Modificar", modificar),
        ("Eliminar", eliminar),
        ("Limpiar", limpiar),
        ("Cerrar", nueva.destroy)
    ]

    for texto, accion in acciones:
        tk.Button(
            botones,
            text=texto,
            width=11,
            command=accion
        ).pack(side=tk.LEFT, padx=3)

    tabla.pack(pady=10)
    tabla.bind("<<TreeviewSelect>>", seleccionar)

    consultar()


def parametros_sistema():
    campos = [
        ("anio", "Anio del presupuesto", "2027"),
        ("porcentaje_juntas", "Porcentaje juntas", "50"),
        ("porcentaje_hogares", "Porcentaje hogares", "15"),
        ("porcentaje_instituciones", "Porcentaje instituciones", "35"),
        ("porcentaje_personas", "Porcentaje por personas atendidas", "50"),
        ("inicio_plan", "Inicio recepcion de planes", "2026-01-01"),
        ("limite_plan", "Limite recepcion de planes", "2026-12-31"),
        ("inicio_liquidacion", "Inicio recepcion de liquidaciones", "2027-01-01"),
        ("limite_liquidacion", "Limite recepcion de liquidaciones", "2027-03-31")
    ]

    formulario_configuracion(
        "Parametros del sistema",
        "parametros",
        campos
    )


def registrar_fondos():
    campos = [
        ("anio", "Anio del presupuesto", "2027"),
        ("monto", "Monto recibido de INCOP", "")
    ]

    formulario_configuracion(
        "Registro de fondos anuales",
        "fondos",
        campos
    )

def ventana_carga(titulo, endpoint, coleccion):
    nueva = tk.Toplevel(ventana)
    nueva.title(titulo)
    nueva.geometry("850x500")

    ruta = tk.StringVar()
    fecha = tk.StringVar(value=date.today().isoformat())

    tk.Label(
        nueva,
        text=titulo,
        font=("Arial", 18, "bold")
    ).pack(pady=15)

    tk.Label(
        nueva,
        text="Archivo Excel"
    ).pack()

    tk.Entry(
        nueva,
        textvariable=ruta,
        width=85,
        state="readonly"
    ).pack(pady=5)

    def seleccionar_archivo():
        archivo = filedialog.askopenfilename(
            filetypes=[("Archivos Excel", "*.xlsx")]
        )

        if archivo:
            ruta.set(archivo)

    tk.Button(
        nueva,
        text="Seleccionar archivo",
        command=seleccionar_archivo
    ).pack(pady=5)

    tk.Label(
        nueva,
        text="Fecha de presentacion (AAAA-MM-DD)"
    ).pack(pady=5)

    tk.Entry(
        nueva,
        textvariable=fecha,
        width=25
    ).pack()

    tabla = ttk.Treeview(
        nueva,
        columns=("codigo", "nombre", "anio", "monto"),
        show="headings",
        height=7
    )

    columnas = [
        ("codigo", "Codigo", 100),
        ("nombre", "Beneficiario", 320),
        ("anio", "Anio", 80),
        ("monto", "Monto", 160)
    ]

    for clave, texto, ancho in columnas:
        tabla.heading(clave, text=texto)
        tabla.column(clave, width=ancho)

    def consultar():
        try:
            respuesta = requests.get(
                API + "/" + coleccion,
                timeout=10
            )

            respuesta.raise_for_status()

            for item in tabla.get_children():
                tabla.delete(item)

            for dato in respuesta.json():
                monto = dato.get(
                    "monto_solicitado",
                    dato.get("monto_aplicado", 0)
                )

                tabla.insert(
                    "",
                    tk.END,
                    iid=dato["_id"],
                    values=(
                        dato["codigo"],
                        dato["nombre"],
                        dato["anio"],
                        f"{monto:,.2f}"
                    )
                )

        except requests.exceptions.RequestException as e:
            messagebox.showerror("Error", str(e))

    def cargar():
        try:
            if not ruta.get():
                raise ValueError("Seleccione un archivo")

            date.fromisoformat(fecha.get())

            with open(ruta.get(), "rb") as archivo:
                respuesta = requests.post(
                    API + "/" + endpoint,
                    files={"archivo": archivo},
                    data={
                        "fecha_presentacion": fecha.get()
                    },
                    timeout=30
                )

            resultado = respuesta.json()

            if respuesta.status_code != 201:
                raise ValueError(
                    resultado.get("error", "Error al cargar")
                )

            messagebox.showinfo(
                "Resultado",
                resultado["mensaje"]
            )

            ruta.set("")
            consultar()

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def eliminar():
        seleccion = tabla.selection()

        if not seleccion:
            messagebox.showwarning(
                "Aviso",
                "Seleccione un documento"
            )
            return

        if not messagebox.askyesno(
                "Confirmar",
                "Desea eliminar el documento?"
        ):
            return

        try:
            respuesta = requests.delete(
                API + "/" + coleccion + "/" + seleccion[0],
                timeout=10
            )

            respuesta.raise_for_status()
            consultar()

        except requests.exceptions.RequestException as e:
            messagebox.showerror("Error", str(e))

    botones = tk.Frame(nueva)
    botones.pack(pady=15)

    acciones = [
        ("Cargar Excel", cargar),
        ("Consultar", consultar),
        ("Eliminar", eliminar),
        ("Cerrar", nueva.destroy)
    ]

    for texto, accion in acciones:
        tk.Button(
            botones,
            text=texto,
            width=15,
            command=accion
        ).pack(side=tk.LEFT, padx=5)

    tabla.pack(pady=10)

    consultar()

def cargar_plan():
    ventana_carga(
        "Cargar plan de inversion",
        "cargar-plan",
        "planes_inversion"
    )

def cargar_liquidacion():
    ventana_carga(
        "Cargar informe de liquidacion",
        "cargar-liquidacion",
        "liquidaciones"
    )

def ventana_resultados(titulo, modo):
    nueva = tk.Toplevel(ventana)
    nueva.title(titulo)
    nueva.geometry("1100x550")

    anio = tk.StringVar(value="2027")

    tk.Label(
        nueva,
        text=titulo,
        font=("Arial", 18, "bold")
    ).pack(pady=15)

    panel = tk.Frame(nueva)
    panel.pack(pady=10)

    tk.Label(
        panel,
        text="Anio del presupuesto"
    ).pack(side=tk.LEFT, padx=5)

    tk.Entry(
        panel,
        textvariable=anio,
        width=12
    ).pack(side=tk.LEFT, padx=5)

    if modo == "distribucion":
        columnas = [
            ("tipo", "Tipo", 120),
            ("nombre", "Beneficiario", 300),
            ("monto_solicitado", "Solicitado", 180),
            ("monto_otorgado", "Otorgado", 180)
        ]

    elif modo == "rechazados":
        columnas = [
            ("tipo", "Tipo", 120),
            ("nombre", "Beneficiario", 260),
            ("motivo", "Motivo del rechazo", 650)
        ]

    else:
        columnas = [
            ("tipo", "Tipo", 100),
            ("nombre", "Beneficiario", 240),
            ("solicitado", "Solicitado", 160),
            ("otorgado", "Otorgado", 160),
            ("aplicado", "Aplicado", 160),
            ("sin_usar", "Sin usar", 160)
        ]

    tabla = ttk.Treeview(
        nueva,
        columns=[c[0] for c in columnas],
        show="headings",
        height=13
    )

    for clave, texto, ancho in columnas:
        tabla.heading(clave, text=texto)
        tabla.column(clave, width=ancho)

    resumen = tk.Label(
        nueva,
        text="",
        font=("Arial", 11)
    )

    def mostrar(datos):
        for item in tabla.get_children():
            tabla.delete(item)

        for registro in datos:
            valores = []

            for clave, texto, ancho in columnas:
                valor = registro.get(clave, "")

                if isinstance(valor, (int, float)):
                    valor = f"{valor:,.2f}"

                valores.append(valor)

            tabla.insert(
                "",
                tk.END,
                values=valores
            )

    def mostrar_distribucion(datos):
        mostrar(datos["resultados"])

        resumen.config(
            text=(
                f"Presupuesto: {datos['monto_total']:,.2f}"
                f" | Otorgado: {datos['total_otorgado']:,.2f}"
                f" | Pendiente: {datos['saldo_pendiente']:,.2f}"
            )
        )

    def consultar():
        try:
            periodo = int(anio.get())

            rutas = {
                "distribucion": "distribucion",
                "rechazados": "rechazados",
                "liquidaciones": "consulta-liquidaciones"
            }

            respuesta = requests.get(
                API + "/" + rutas[modo] + "/" + str(periodo),
                timeout=15
            )

            datos = respuesta.json()

            if respuesta.status_code != 200:
                raise ValueError(
                    datos.get("error", "Error de consulta")
                )

            if modo == "distribucion":
                mostrar_distribucion(datos)

            else:
                mostrar(datos)

                resumen.config(
                    text="Total de registros: " + str(len(datos))
                )

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def calcular():
        try:
            periodo = int(anio.get())

            respuesta = requests.post(
                API + "/distribuir/" + str(periodo),
                timeout=30
            )

            datos = respuesta.json()

            if respuesta.status_code != 200:
                raise ValueError(
                    datos.get("error", "Error de distribucion")
                )

            mostrar_distribucion(datos)

            if datos["saldo_pendiente"] > 0:
                messagebox.showwarning(
                    "Distribucion pendiente",
                    "Existen fondos sin distribuir por falta de beneficiarios validos"
                )

            else:
                messagebox.showinfo(
                    "Resultado",
                    "Distribucion realizada correctamente"
                )

        except Exception as e:
            messagebox.showerror("Error", str(e))

    if modo == "distribucion":
        tk.Button(
            panel,
            text="Calcular distribucion",
            command=calcular
        ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        panel,
        text="Consultar",
        command=consultar
    ).pack(side=tk.LEFT, padx=5)

    tabla.pack(padx=10, pady=15)

    resumen.pack(pady=10)

    tk.Button(
        nueva,
        text="Cerrar",
        width=15,
        command=nueva.destroy
    ).pack(pady=10)

def ventana_distribucion():
    ventana_resultados(
        "Distribucion de fondos",
        "distribucion"
    )

def ventana_rechazados():
    ventana_resultados(
        "Beneficiarios rechazados",
        "rechazados"
    )

def ventana_liquidaciones():
    ventana_resultados(
        "Consulta de liquidaciones",
        "liquidaciones"
    )

def abrir_modulo(nombre):
    if nombre == "Registro de juntas":
        formulario(nombre, "juntas", campos_juntas)

    elif nombre == "Registro de instituciones":
        formulario(
            nombre,
            "instituciones",
            campos_instituciones
        )

    elif nombre == "Registro de hogares":
        formulario(nombre, "hogares", campos_hogares)

    elif nombre == "Parametros del sistema":
        parametros_sistema()

    elif nombre == "Registro de fondos anuales":
        registrar_fondos()

    elif nombre == "Cargar plan de inversion":
        cargar_plan()

    elif nombre == "Cargar informe de liquidacion":
        cargar_liquidacion()

    elif nombre == "Distribucion de fondos":
        ventana_distribucion()

    elif nombre == "Consultar liquidaciones":
        ventana_liquidaciones()

    elif nombre == "Beneficiarios rechazados":
        ventana_rechazados()


ventana = tk.Tk()
ventana.title("Sistema Ley Caldera")
ventana.geometry("650x550")
ventana.resizable(False, False)

tk.Label(
    ventana,
    text="Sistema Ley Caldera",
    font=("Arial", 22, "bold")
).pack(pady=15)

tk.Label(
    ventana,
    text="Municipalidad de Puntarenas",
    font=("Arial", 12)
).pack()

menu = tk.Frame(ventana)
menu.pack(pady=25)

opciones = [
    "Registro de juntas",
    "Registro de instituciones",
    "Registro de hogares",
    "Parametros del sistema",
    "Registro de fondos anuales",
    "Cargar plan de inversion",
    "Distribucion de fondos",
    "Cargar informe de liquidacion",
    "Consultar liquidaciones",
    "Beneficiarios rechazados"
]

for i, opcion in enumerate(opciones):
    tk.Button(
        menu,
        text=opcion,
        width=28,
        height=2,
        command=lambda nombre=opcion: abrir_modulo(nombre)
    ).grid(
        row=i // 2,
        column=i % 2,
        padx=8,
        pady=6
    )

tk.Button(
    ventana,
    text="Salir",
    width=20,
    command=ventana.destroy
).pack(pady=10)

estado = tk.Label(
    ventana,
    text="Verificando conexion..."
)

estado.pack(pady=5)

ventana.after(100, verificar_conexion)
ventana.mainloop()