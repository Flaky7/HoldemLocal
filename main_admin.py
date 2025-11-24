# main_admin.py
import customtkinter as ctk
import db_manager as db
from tkinter import messagebox, filedialog
import csv
import datetime
import os

# Configuración visual
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

# ==================================================================
# --- VENTANA EMERGENTE: EDITOR DE NIVELES ---
# ==================================================================
class VentanaNiveles(ctk.CTkToplevel):
    def __init__(self, parent, torneo_id, nombre_torneo):
        super().__init__(parent)
        self.torneo_id = torneo_id
        self.title(f"Editor de Niveles: {nombre_torneo}")
        self.geometry("900x600")
        self.attributes("-topmost", True)
        
        self.nivel_en_edicion_id = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # --- PARTE SUPERIOR: FORMULARIO ---
        frame_form = ctk.CTkFrame(self)
        frame_form.grid(row=0, column=0, padx=10, pady=10, sticky="ew")

        ctk.CTkLabel(frame_form, text="Configuración de Nivel", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, columnspan=6, pady=5)

        self.entry_minutos = ctk.CTkEntry(frame_form, placeholder_text="Mins", width=80)
        self.entry_minutos.grid(row=1, column=0, padx=5, pady=5)
        
        self.entry_sb = ctk.CTkEntry(frame_form, placeholder_text="SB", width=80)
        self.entry_sb.grid(row=1, column=1, padx=5, pady=5)
        
        self.entry_bb = ctk.CTkEntry(frame_form, placeholder_text="BB", width=80)
        self.entry_bb.grid(row=1, column=2, padx=5, pady=5)
        
        self.entry_ante = ctk.CTkEntry(frame_form, placeholder_text="Ante", width=80)
        self.entry_ante.grid(row=1, column=3, padx=5, pady=5)
        
        self.check_descanso = ctk.CTkCheckBox(frame_form, text="Descanso")
        self.check_descanso.grid(row=1, column=4, padx=5, pady=5)

        self.btn_accion = ctk.CTkButton(frame_form, text="Agregar Nivel", command=self.guardar_o_actualizar, fg_color="green")
        self.btn_accion.grid(row=1, column=5, padx=10)
        
        self.btn_cancelar = ctk.CTkButton(frame_form, text="Cancelar Edición", command=self.limpiar_formulario, fg_color="gray", state="disabled")
        self.btn_cancelar.grid(row=1, column=6, padx=5)

        # --- PARTE INFERIOR: LISTA ---
        self.frame_lista = ctk.CTkScrollableFrame(self, label_text="Estructura de Ciegas (Cargada)")
        self.frame_lista.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        self.cargar_niveles()

    def cargar_niveles(self):
        for widget in self.frame_lista.winfo_children(): widget.destroy()
        
        encabezados = ctk.CTkFrame(self.frame_lista, fg_color="transparent")
        encabezados.pack(fill="x", pady=2)
        labels = ["#", "Dur", "SB", "BB", "Ante", "     Acciones     "]
        anchos = [30, 50, 80, 80, 60, 150]
        for i, txt in enumerate(labels):
            ctk.CTkLabel(encabezados, text=txt, width=anchos[i], anchor="center", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=2)

        niveles = db.obtener_niveles(self.torneo_id)
        self.ultimo_numero = niveles[-1]['numero_nivel'] if niveles else 0

        for n in niveles:
            fila = ctk.CTkFrame(self.frame_lista)
            fila.pack(fill="x", pady=2)
            
            datos = [n['numero_nivel'], f"{n['duracion_minutos']}m", 
                     "DESCANSO" if n['es_descanso'] else n['ciega_pequena'],
                     "-" if n['es_descanso'] else n['ciega_grande'],
                     n['ante']]
            
            anchos_fila = [30, 50, 80, 80, 60]
            for i, dato in enumerate(datos):
                ctk.CTkLabel(fila, text=str(dato), width=anchos_fila[i], anchor="center").pack(side="left", padx=2)
            
            btn_edit = ctk.CTkButton(fila, text="✎", width=40, command=lambda x=n: self.preparar_edicion(x))
            btn_edit.pack(side="left", padx=2)
            
            btn_del = ctk.CTkButton(fila, text="X", width=40, fg_color="red", command=lambda x=n['id']: self.borrar_nivel(x))
            btn_del.pack(side="left", padx=2)

    def guardar_o_actualizar(self):
        try:
            duracion = int(self.entry_minutos.get())
            sb = int(self.entry_sb.get()) if self.entry_sb.get() else 0
            bb = int(self.entry_bb.get()) if self.entry_bb.get() else 0
            ante = int(self.entry_ante.get()) if self.entry_ante.get() else 0
            es_descanso = self.check_descanso.get()

            if not es_descanso and (sb == 0 or bb == 0):
                messagebox.showerror("Error", "Define las ciegas.")
                return

            datos = {
                'torneo_id': self.torneo_id,
                'numero_nivel': self.ultimo_numero + 1,
                'duracion_minutos': duracion,
                'ciega_pequena': sb, 'ciega_grande': bb, 'ante': ante,
                'es_descanso': bool(es_descanso)
            }

            if self.nivel_en_edicion_id:
                if db.actualizar_nivel(self.nivel_en_edicion_id, datos):
                    messagebox.showinfo("Guardado", "Nivel actualizado.")
            else:
                db.agregar_nivel(datos)
            
            self.limpiar_formulario()
            self.cargar_niveles()

        except ValueError:
            messagebox.showerror("Error", "Solo números válidos.")

    def preparar_edicion(self, nivel):
        self.limpiar_formulario()
        self.nivel_en_edicion_id = nivel['id']
        self.entry_minutos.insert(0, nivel['duracion_minutos'])
        self.entry_sb.insert(0, nivel['ciega_pequena'])
        self.entry_bb.insert(0, nivel['ciega_grande'])
        self.entry_ante.insert(0, nivel['ante'])
        if nivel['es_descanso']: self.check_descanso.select()
        self.btn_accion.configure(text="Guardar Cambios", fg_color="#E67E22")
        self.btn_cancelar.configure(state="normal")

    def borrar_nivel(self, id_nivel):
        if messagebox.askyesno("Confirmar", "¿Eliminar este nivel?"):
            db.eliminar_nivel(id_nivel)
            self.cargar_niveles()

    def limpiar_formulario(self):
        self.nivel_en_edicion_id = None
        self.entry_minutos.delete(0, 'end')
        self.entry_sb.delete(0, 'end')
        self.entry_bb.delete(0, 'end')
        self.entry_ante.delete(0, 'end')
        self.check_descanso.deselect()
        self.btn_accion.configure(text="Agregar Nivel", fg_color="green")
        self.btn_cancelar.configure(state="disabled")

# ==================================================================
# --- APP PRINCIPAL ---
# ==================================================================
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("kHold'em Local - Admin")
        self.geometry("1100x750")
        
        self.tab_view = ctk.CTkTabview(self)
        self.tab_view.pack(expand=True, fill="both", padx=10, pady=10)

        self.tab_control = self.tab_view.add("Control en Vivo")
        self.tab_torneos = self.tab_view.add("Gestión de Torneos")
        self.tab_jugadores = self.tab_view.add("Gestión de Jugadores")
        
        self.crear_tab_control()
        self.crear_tab_torneos()
        self.crear_tab_jugadores()
        
        # Tab por defecto
        self.tab_view.set("Control en Vivo")
        
        self.reloj_corriendo = False
        self.timer_job = None

    # --- GESTIÓN DE JUGADORES (MEJORADA) ---
    def crear_tab_jugadores(self):
        self.tab_jugadores.grid_columnconfigure(0, weight=1)
        self.tab_jugadores.grid_rowconfigure(1, weight=1)

        # 1. Barra de Búsqueda y Agregar
        frame_top = ctk.CTkFrame(self.tab_jugadores)
        frame_top.grid(row=0, column=0, sticky="ew", padx=10, pady=10)

        self.entry_busqueda = ctk.CTkEntry(frame_top, placeholder_text="Buscar por nombre...", width=300)
        self.entry_busqueda.pack(side="left", padx=10, pady=10)
        
        ctk.CTkButton(frame_top, text="Buscar", command=self.buscar_jugador, fg_color="#2980B9").pack(side="left", padx=5)
        ctk.CTkButton(frame_top, text="Mostrar Todos", command=self.cargar_todos_jugadores, fg_color="gray").pack(side="left", padx=5)

        ctk.CTkLabel(frame_top, text="|").pack(side="left", padx=10)

        # Formulario rápido en línea para agregar
        self.entry_nuevo_nombre = ctk.CTkEntry(frame_top, placeholder_text="Nombre Nuevo", width=200)
        self.entry_nuevo_nombre.pack(side="left", padx=5)
        ctk.CTkButton(frame_top, text="+ Nuevo Jugador", command=self.agregar_jugador_manual, fg_color="green").pack(side="left", padx=5)

        # 2. Lista de Resultados (Editable)
        self.scroll_jugadores = ctk.CTkScrollableFrame(self.tab_jugadores, label_text="Resultados de Búsqueda")
        self.scroll_jugadores.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)

        self.cargar_todos_jugadores()

    def cargar_lista_jugadores_ui(self, lista_datos):
        # Limpiar lista
        for w in self.scroll_jugadores.winfo_children(): w.destroy()

        if not lista_datos:
            ctk.CTkLabel(self.scroll_jugadores, text="No se encontraron jugadores.").pack(pady=20)
            return

        # Encabezados
        headers = ctk.CTkFrame(self.scroll_jugadores, fg_color="transparent")
        headers.pack(fill="x", pady=2)
        ctk.CTkLabel(headers, text="ID", width=30, anchor="w", font=("Arial", 12, "bold")).pack(side="left", padx=5)
        ctk.CTkLabel(headers, text="Nombre Completo", width=200, anchor="w", font=("Arial", 12, "bold")).pack(side="left", padx=5)
        ctk.CTkLabel(headers, text="Email", width=150, anchor="w", font=("Arial", 12, "bold")).pack(side="left", padx=5)
        ctk.CTkLabel(headers, text="Teléfono", width=100, anchor="w", font=("Arial", 12, "bold")).pack(side="left", padx=5)

        for j in lista_datos:
            row = ctk.CTkFrame(self.scroll_jugadores)
            row.pack(fill="x", pady=2)

            # Campos editables (inicialmente deshabilitados o solo lectura si prefieres)
            # Aquí los haré Entries para poder editar directo
            lbl_id = ctk.CTkLabel(row, text=str(j['id']), width=30, anchor="w")
            lbl_id.pack(side="left", padx=5)

            ent_nom = ctk.CTkEntry(row, width=200); ent_nom.insert(0, j['nombre_completo'])
            ent_nom.pack(side="left", padx=5)

            ent_email = ctk.CTkEntry(row, width=150); ent_email.insert(0, j['email'] or "")
            ent_email.pack(side="left", padx=5)

            ent_tel = ctk.CTkEntry(row, width=100); ent_tel.insert(0, j['telefono'] or "")
            ent_tel.pack(side="left", padx=5)

            # Botón Guardar
            btn_save = ctk.CTkButton(row, text="💾", width=40, fg_color="#E67E22",
                                     command=lambda pid=j['id'], n=ent_nom, e=ent_email, t=ent_tel: self.guardar_edicion_jugador(pid, n, e, t))
            btn_save.pack(side="left", padx=5)

    def buscar_jugador(self):
        txt = self.entry_busqueda.get()
        if txt:
            res = db.buscar_jugadores(txt)
            self.cargar_lista_jugadores_ui(res)

    def cargar_todos_jugadores(self):
        self.entry_busqueda.delete(0, 'end')
        res = db.obtener_jugadores()
        self.cargar_lista_jugadores_ui(res)

    def agregar_jugador_manual(self):
        nombre = self.entry_nuevo_nombre.get()
        if nombre:
            if db.agregar_jugador(nombre, "", ""):
                self.entry_nuevo_nombre.delete(0, 'end')
                self.cargar_todos_jugadores()
                messagebox.showinfo("Éxito", "Jugador agregado.")

    def guardar_edicion_jugador(self, pid, ent_nom, ent_email, ent_tel):
        nombre = ent_nom.get()
        email = ent_email.get()
        tel = ent_tel.get()
        
        if db.actualizar_jugador(pid, nombre, email, tel):
            messagebox.showinfo("Actualizado", f"Datos de {nombre} guardados.")
        else:
            messagebox.showerror("Error", "No se pudo actualizar.")

    # --- GESTIÓN DE TORNEOS ---
    def crear_tab_torneos(self):
        self.tab_torneos.grid_columnconfigure(0, weight=3)
        self.tab_torneos.grid_columnconfigure(1, weight=7)
        self.tab_torneos.grid_rowconfigure(0, weight=1)

        frame_lista = ctk.CTkFrame(self.tab_torneos)
        frame_lista.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        
        ctk.CTkLabel(frame_lista, text="Seleccionar Torneo", font=ctk.CTkFont(weight="bold")).pack(pady=10)
        self.selector_torneos = ctk.CTkOptionMenu(frame_lista, values=["Cargando..."])
        self.selector_torneos.pack(pady=10, padx=10, fill="x")

        self.btn_niveles = ctk.CTkButton(frame_lista, text="Gestionar Ciegas/Niveles", 
                                         command=self.abrir_editor_niveles, fg_color="green")
        self.btn_niveles.pack(pady=10, padx=10, fill="x")

        self.btn_eliminar = ctk.CTkButton(frame_lista, text="Eliminar Torneo", 
                                          command=self.borrar_torneo_seleccionado, 
                                          fg_color="darkred", hover_color="red")
        self.btn_eliminar.pack(pady=30, padx=10, fill="x")

        frame_form = ctk.CTkScrollableFrame(self.tab_torneos)
        frame_form.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        
        ctk.CTkLabel(frame_form, text="Crear Nuevo Torneo", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10, anchor="w")
        self.t_nombre = ctk.CTkEntry(frame_form, placeholder_text="Nombre (Único)"); self.t_nombre.pack(fill="x", pady=5)
        self.t_fecha = ctk.CTkEntry(frame_form, placeholder_text="Fecha"); self.t_fecha.pack(fill="x", pady=5)
        self.t_buyin = ctk.CTkEntry(frame_form, placeholder_text="Buy-in"); self.t_buyin.pack(fill="x", pady=5)
        
        ctk.CTkButton(frame_form, text="Guardar Torneo", command=self.guardar_torneo).pack(pady=20, fill="x")
        
        self.actualizar_lista_torneos()

    def guardar_torneo(self):
        nombre = self.t_nombre.get()
        if not nombre: 
            messagebox.showerror("Error", "Nombre obligatorio"); return

        if db.existe_nombre_torneo(nombre):
            messagebox.showerror("Error", f"Ya existe un torneo llamado '{nombre}'.")
            return

        datos = {
            'nombre': nombre,
            'fecha_torneo': self.t_fecha.get(),
            'valor_buyin': self.t_buyin.get() or 0,
            'fichas_partida': 10000, 'premio_garantizado': 0, 'modalidad': 'Freezeout',
            'jugadores_por_mesa': 9, 'torneo_cap': 0, 'tasa_comision': 0, 'tasa_house': 0,
            'es_ko': False, 'valor_ko': 0, 'es_pko': False, 'permite_rebuy': False, 
            'valor_rebuy': 0, 'fichas_rebuy': 0, 'max_nivel_rebuy': 0, 'permite_addon': False,
            'valor_addon': 0, 'fichas_addon': 0, 'nivel_addon': 0
        }
        
        if db.agregar_torneo(datos):
            messagebox.showinfo("Éxito", "Torneo creado"); self.actualizar_lista_torneos()
            self.t_nombre.delete(0, 'end')

    def borrar_torneo_seleccionado(self):
        seleccion = self.selector_torneos.get()
        if not seleccion or seleccion == "Sin Torneos": return
        
        nombre_torneo = seleccion.split(" - ")[1] if " - " in seleccion else seleccion
        torneo_id = self.lista_torneos_dict[seleccion]

        if messagebox.askyesno("¡PELIGRO!", f"¿Seguro que quieres eliminar '{nombre_torneo}'?\nSe borrarán todos sus niveles e inscripciones."):
            db.eliminar_torneo(torneo_id)
            self.actualizar_lista_torneos()
            messagebox.showinfo("Eliminado", "Torneo eliminado correctamente.")

    def actualizar_lista_torneos(self):
        torneos = db.obtener_torneos()
        self.lista_torneos_dict = {f"{t['id']} - {t['nombre']}": t['id'] for t in torneos} if torneos else {}
        valores = list(self.lista_torneos_dict.keys())
        self.selector_torneos.configure(values=valores if valores else ["Sin Torneos"])
        if valores: self.selector_torneos.set(valores[0])

    def abrir_editor_niveles(self):
        sel = self.selector_torneos.get()
        if sel and sel != "Sin Torneos":
            VentanaNiveles(self, self.lista_torneos_dict[sel], sel)

    # --- CONTROL EN VIVO ---
    def crear_tab_control(self):
        self.tab_control.grid_columnconfigure(0, weight=2) 
        self.tab_control.grid_columnconfigure(1, weight=1) 
        self.tab_control.grid_rowconfigure(1, weight=1)

        # TOP
        frame_top = ctk.CTkFrame(self.tab_control)
        frame_top.grid(row=0, column=0, columnspan=2, padx=10, pady=5, sticky="ew")
        
        ctk.CTkLabel(frame_top, text="Torneo Activo:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10)
        self.ctrl_combo_torneo = ctk.CTkOptionMenu(frame_top, command=self.cargar_datos_control)
        self.ctrl_combo_torneo.pack(side="left", padx=10)
        
        self.lbl_jugadores_vivos = ctk.CTkLabel(frame_top, text="Jugadores: 0/0", font=ctk.CTkFont(size=14, weight="bold"), text_color="cyan")
        self.lbl_jugadores_vivos.pack(side="right", padx=20)

        # RELOJ
        frame_reloj = ctk.CTkFrame(self.tab_control, fg_color="black")
        frame_reloj.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        
        self.lbl_nivel_titulo = ctk.CTkLabel(frame_reloj, text="ESPERANDO", font=ctk.CTkFont(size=30, weight="bold"), text_color="gray")
        self.lbl_nivel_titulo.pack(pady=(20, 0))
        
        self.lbl_ciegas = ctk.CTkLabel(frame_reloj, text="- / -", font=ctk.CTkFont(size=40), text_color="white")
        self.lbl_ciegas.pack(pady=5)

        self.lbl_reloj = ctk.CTkLabel(frame_reloj, text="00:00:00", font=ctk.CTkFont(size=100, weight="bold"), text_color="#00FF00")
        self.lbl_reloj.pack(pady=10, expand=True)

        frame_btns_reloj = ctk.CTkFrame(frame_reloj, fg_color="transparent")
        frame_btns_reloj.pack(pady=20)
        
        self.btn_wait = ctk.CTkButton(frame_btns_reloj, text="⏳ Cuenta (5m)", 
                                      command=lambda: self.iniciar_espera(5), fg_color="#D35400", width=100)
        self.btn_wait.pack(side="left", padx=5)

        self.btn_play_pause = ctk.CTkButton(frame_btns_reloj, text="▶ INICIAR", 
                                            command=self.toggle_reloj, fg_color="green", width=150)
        self.btn_play_pause.pack(side="left", padx=5)
        
        ctk.CTkButton(frame_btns_reloj, text="Siguiente >>", 
                      command=self.avanzar_nivel, fg_color="#2980B9", width=100).pack(side="left", padx=5)

        # GESTIÓN
        frame_gestion = ctk.CTkFrame(self.tab_control)
        frame_gestion.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")

        ctk.CTkLabel(frame_gestion, text="💰 FINANZAS", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15,5))
        self.lbl_pot = ctk.CTkLabel(frame_gestion, text="POZO: $0", font=ctk.CTkFont(size=24, weight="bold"), text_color="#2ECC71")
        self.lbl_pot.pack()
        self.lbl_rake = ctk.CTkLabel(frame_gestion, text="RAKE: $0", font=ctk.CTkFont(size=14), text_color="#E74C3C")
        self.lbl_rake.pack()
        
        ctk.CTkFrame(frame_gestion, height=2, fg_color="gray").pack(fill="x", padx=20, pady=15)

        # Inscripción Rápida
        ctk.CTkLabel(frame_gestion, text="⚡ Inscripción Rápida", font=ctk.CTkFont(weight="bold")).pack()
        self.entry_fast_name = ctk.CTkEntry(frame_gestion, placeholder_text="Nombre Nuevo Jugador")
        self.entry_fast_name.pack(pady=5, padx=20, fill="x")
        ctk.CTkButton(frame_gestion, text="Inscribir Ahora", command=self.inscripcion_rapida, fg_color="#27AE60").pack(pady=5, padx=20, fill="x")

        ctk.CTkFrame(frame_gestion, height=2, fg_color="gray").pack(fill="x", padx=20, pady=15)

        # Eliminación
        ctk.CTkLabel(frame_gestion, text="💀 Eliminar Jugador", font=ctk.CTkFont(weight="bold")).pack()
        self.combo_vivos = ctk.CTkOptionMenu(frame_gestion, values=["-"])
        self.combo_vivos.pack(pady=5, padx=20, fill="x")
        ctk.CTkButton(frame_gestion, text="ELIMINAR", command=self.eliminar_rapido, fg_color="#C0392B").pack(pady=5, padx=20, fill="x")

        ctk.CTkFrame(frame_gestion, height=2, fg_color="gray").pack(fill="x", padx=20, pady=15)

        # FINALIZAR (Con CSV y Reinicio)
        ctk.CTkLabel(frame_gestion, text="🏁 Gestión Final", font=ctk.CTkFont(weight="bold")).pack()
        self.btn_finalizar = ctk.CTkButton(frame_gestion, text="TERMINAR, EXPORTAR CSV\nY REINICIAR TORNEO", 
                                           command=self.accion_finalizar_reboot, 
                                           fg_color="#5B2C6F", hover_color="#4A235A", height=50)
        self.btn_finalizar.pack(pady=10, padx=20, fill="x")

        self.id_torneo_activo = None
        self.segundos_actuales = 0
        self.niveles_cache = []
        self.indice_nivel_actual = -1 
        self.estado_actual = "Registro"
        self.reloj_corriendo = False
        self.mapa_vivos = {} 

        self.actualizar_lista_torneos_control()

    def actualizar_lista_torneos_control(self):
        torneos = db.obtener_torneos()
        mapa = {f"{t['id']} - {t['nombre']}": t['id'] for t in torneos} if torneos else {}
        if mapa:
            self.ctrl_combo_torneo.configure(values=list(mapa.keys()))
            self.ctrl_combo_torneo.set(list(mapa.keys())[0])
            self.cargar_datos_control(list(mapa.keys())[0])
        else:
            self.ctrl_combo_torneo.configure(values=["Sin Torneos"])

    def cargar_datos_control(self, seleccion):
        if seleccion == "Sin Torneos": return
        try:
            self.id_torneo_activo = int(seleccion.split(" - ")[0])
        except: return

        self.niveles_cache = db.obtener_niveles(self.id_torneo_activo)
        data = db.obtener_datos_control(self.id_torneo_activo)
        if not data: return

        info = data['torneo']
        stats = data['stats']
        
        total = stats['total'] or 0
        vivos = stats['vivos'] or 0
        self.lbl_jugadores_vivos.configure(text=f"Jugadores: {vivos}/{total}")

        self.estado_actual = info['estado']
        self.segundos_actuales = info['segundos_restantes']
        
        nid = info['nivel_actual_id']
        self.indice_nivel_actual = 0
        if nid:
            for i, n in enumerate(self.niveles_cache):
                if n['id'] == nid:
                    self.indice_nivel_actual = i
                    break
        
        self.actualizar_ui_reloj()
        self.actualizar_datos_financieros_y_jugadores()

    def iniciar_espera(self, minutos):
        self.estado_actual = "Esperando"
        self.segundos_actuales = minutos * 60
        self.indice_nivel_actual = -1 
        self.reloj_corriendo = True
        self.ciclo_reloj()

    def toggle_reloj(self):
        if self.reloj_corriendo:
            self.reloj_corriendo = False
            self.estado_actual = "Pausado"
            self.btn_play_pause.configure(text="▶ REANUDAR", fg_color="green")
        else:
            if self.indice_nivel_actual == -1 and self.estado_actual != "Esperando":
                self.indice_nivel_actual = 0
                if self.niveles_cache:
                    self.segundos_actuales = self.niveles_cache[0]['duracion_minutos'] * 60
            
            self.reloj_corriendo = True
            self.estado_actual = "Jugando"
            self.btn_play_pause.configure(text="⏸ PAUSAR", fg_color="orange")
            self.ciclo_reloj()

    def avanzar_nivel(self):
        if self.indice_nivel_actual < len(self.niveles_cache) - 1:
            self.indice_nivel_actual += 1
            nuevo_nivel = self.niveles_cache[self.indice_nivel_actual]
            self.segundos_actuales = nuevo_nivel['duracion_minutos'] * 60
            self.actualizar_ui_reloj()
        else:
            self.reloj_corriendo = False
            self.lbl_nivel_titulo.configure(text="TORNEO FINALIZADO")

    def ciclo_reloj(self):
        if not self.reloj_corriendo: return

        if self.segundos_actuales > 0:
            self.segundos_actuales -= 1
        else:
            if self.estado_actual == "Esperando":
                self.estado_actual = "Jugando"
                self.indice_nivel_actual = 0
                if self.niveles_cache:
                    self.segundos_actuales = self.niveles_cache[0]['duracion_minutos'] * 60
            else:
                self.avanzar_nivel()

        self.actualizar_ui_reloj()
        
        if self.segundos_actuales % 5 == 0:
             nid = self.niveles_cache[self.indice_nivel_actual]['id'] if self.indice_nivel_actual >= 0 and self.niveles_cache else None
             db.actualizar_estado_torneo(self.id_torneo_activo, self.estado_actual, self.segundos_actuales, nid)
             self.actualizar_datos_financieros_y_jugadores()

        self.after(1000, self.ciclo_reloj)

    def actualizar_ui_reloj(self):
        mins, secs = divmod(self.segundos_actuales, 60)
        horas, mins = divmod(mins, 60)
        texto_tiempo = f"{horas:02d}:{mins:02d}:{secs:02d}" if horas > 0 else f"{mins:02d}:{secs:02d}"
        
        self.lbl_reloj.configure(text=texto_tiempo)

        if self.estado_actual == "Esperando":
            self.lbl_nivel_titulo.configure(text="CUENTA REGRESIVA", text_color="orange")
            self.lbl_ciegas.configure(text="Prepárense...")
            self.lbl_reloj.configure(text_color="orange")
        elif self.indice_nivel_actual >= 0 and self.niveles_cache:
            nivel = self.niveles_cache[self.indice_nivel_actual]
            if nivel['es_descanso']:
                self.lbl_nivel_titulo.configure(text="DESCANSO", text_color="#3498DB")
                self.lbl_ciegas.configure(text="Relax...")
            else:
                self.lbl_nivel_titulo.configure(text=f"NIVEL {nivel['numero_nivel']}", text_color="gray")
                ante_txt = f" (+{nivel['ante']})" if nivel['ante'] > 0 else ""
                self.lbl_ciegas.configure(text=f"{nivel['ciega_pequena']} / {nivel['ciega_grande']}{ante_txt}")
            
            self.lbl_reloj.configure(text_color="#00FF00" if self.estado_actual == "Jugando" else "yellow")

    def inscripcion_rapida(self):
        if not self.id_torneo_activo: return
        nombre = self.entry_fast_name.get()
        if not nombre: return
        
        nuevo_id_jug = db.agregar_jugador(nombre, None, None)
        if nuevo_id_jug:
            if db.inscribir_jugador(self.id_torneo_activo, nuevo_id_jug):
                self.entry_fast_name.delete(0, 'end')
                self.actualizar_datos_financieros_y_jugadores()
                messagebox.showinfo("Rápido", f"{nombre} inscrito.")
            else:
                messagebox.showerror("Error", "Error al inscribir.")

    def eliminar_rapido(self):
        seleccion = self.combo_vivos.get()
        if not seleccion or seleccion == "-" or seleccion == "Sin jugadores": return
        
        id_inscripcion = self.mapa_vivos.get(seleccion)
        if not id_inscripcion: return
        
        if messagebox.askyesno("Confirmar", f"¿Confirmar eliminación de {seleccion}?"):
            query = "UPDATE Inscripciones SET eliminado = TRUE WHERE id = %s"
            db.ejecutar_modificacion(query, (id_inscripcion,))
            self.actualizar_datos_financieros_y_jugadores()

    def actualizar_datos_financieros_y_jugadores(self):
        if not self.id_torneo_activo: return

        finanzas = db.obtener_finanzas(self.id_torneo_activo)
        self.lbl_pot.configure(text=f"POZO: ${finanzas['pot']:,.0f}") 
        self.lbl_rake.configure(text=f"RAKE: ${finanzas['rake']:,.0f}")
        
        data = db.obtener_datos_control(self.id_torneo_activo)
        if data:
            stats = data['stats']
            self.lbl_jugadores_vivos.configure(text=f"Jugadores: {stats['vivos']} (Vivos) / {stats['total']} (Total)")

        vivos = db.obtener_jugadores_vivos(self.id_torneo_activo)
        self.mapa_vivos = {j['nombre_completo']: j['inscripcion_id'] for j in vivos} if vivos else {}
        if self.mapa_vivos:
            nuevos_valores = list(self.mapa_vivos.keys())
            self.combo_vivos.configure(values=nuevos_valores)
            self.combo_vivos.set(nuevos_valores[0])
        else:
            self.combo_vivos.configure(values=["-"])
            self.combo_vivos.set("-")

    # --- FINALIZAR, CSV Y REBOOT ---
    def accion_finalizar_reboot(self):
        if not self.id_torneo_activo: return

        if not messagebox.askyesno("Finalizar y Reiniciar", 
            "¿Estás seguro?\n\n1. Se generará un reporte CSV.\n2. Se borrarán TODOS los jugadores inscritos.\n3. El torneo quedará limpio para usarse de nuevo."):
            return

        # 1. Obtener datos
        datos = db.obtener_reporte_completo(self.id_torneo_activo)
        
        # 2. Generar CSV
        if datos:
            # Crear carpeta si no existe
            carpeta = "Historial Torneos"
            if not os.path.exists(carpeta):
                os.makedirs(carpeta)

            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            nombre_archivo = f"Reporte_{datos['nombre_torneo']}_{timestamp}.csv"
            
            # Limpiar nombre archivo
            nombre_limpio = "".join([c for c in nombre_archivo if c.isalnum() or c in (' ', '.', '_')]).strip()
            
            # Ruta completa
            ruta_archivo = os.path.join(carpeta, nombre_limpio)

            try:
                with open(ruta_archivo, mode='w', newline='', encoding='utf-8') as file:
                    writer = csv.writer(file)
                    # Encabezado Torneo
                    writer.writerow(["REPORTE DE TORNEO FINALIZADO"])
                    writer.writerow(["Torneo:", datos['nombre_torneo']])
                    writer.writerow(["Total Inscritos:", datos['total_inscritos']])
                    writer.writerow(["Pozo Premios:", datos['pozo_premios']])
                    writer.writerow(["Rake:", datos['rake_total']])
                    writer.writerow([]) # Espacio
                    # Tabla Jugadores
                    writer.writerow(["POSICION", "NOMBRE", "ESTADO"])
                    for i, jug in enumerate(datos['lista_jugadores'], 1):
                        estado = "Eliminado" if jug['eliminado'] else "Activo/Ganador"
                        writer.writerow([i, jug['nombre_completo'], estado])
                
                msg_csv = f"Reporte guardado en: {ruta_archivo}"
            except Exception as e:
                msg_csv = f"Error al guardar CSV: {e}"
        else:
            msg_csv = "Error al obtener datos para el reporte."

        # 3. Reiniciar Torneo en BD
        db.reiniciar_torneo(self.id_torneo_activo)
        
        # 4. Resetear UI Local
        self.reloj_corriendo = False
        self.estado_actual = "Registro"
        self.segundos_actuales = 0
        self.lbl_nivel_titulo.configure(text="TORNEO REINICIADO", text_color="green")
        self.lbl_ciegas.configure(text="Listo para iniciar")
        self.lbl_reloj.configure(text="00:00:00")
        self.btn_play_pause.configure(text="▶ INICIAR", state="normal", fg_color="green")
        
        self.actualizar_datos_financieros_y_jugadores()

        messagebox.showinfo("Proceso Completo", f"Torneo finalizado y reiniciado con éxito.\n\n{msg_csv}")

if __name__ == "__main__":
    app = App()
    app.mainloop()