import customtkinter as ctk
import db_manager as db

ctk.set_appearance_mode("Dark")

class VisorApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Visor Poker")
        self.geometry("1000x700")
        self.attributes("-fullscreen", False) # Pon True para pantalla completa
        self.bind("<Escape>", lambda e: self.attributes("-fullscreen", False))
        
        # Selector
        self.fr_sel = ctk.CTkFrame(self); self.fr_sel.pack(expand=True, fill="both")
        self.c_t = ctk.CTkOptionMenu(self.fr_sel, values=["Cargando..."]); self.c_t.pack(pady=20)
        ctk.CTkButton(self.fr_sel, text="Lanzar", command=self.launch).pack()
        
        # Visor
        self.fr_vis = ctk.CTkFrame(self, fg_color="black")
        
        self.lbl_tit = ctk.CTkLabel(self.fr_vis, text="TITULO", font=("Impact", 50), text_color="#555"); self.lbl_tit.pack(pady=20)
        self.lbl_lvl = ctk.CTkLabel(self.fr_vis, text="NIVEL", font=("Arial", 60, "bold"), text_color="#3498DB"); self.lbl_lvl.pack()
        self.lbl_bl = ctk.CTkLabel(self.fr_vis, text="-/-", font=("Arial", 140, "bold"), text_color="white"); self.lbl_bl.pack(pady=10)
        self.lbl_tim = ctk.CTkLabel(self.fr_vis, text="00:00", font=("Courier", 160, "bold"), text_color="#00FF00"); self.lbl_tim.pack(pady=10)
        
        fr_bot = ctk.CTkFrame(self.fr_vis, fg_color="#222", height=100); fr_bot.pack(fill="x", side="bottom", padx=20, pady=20)
        self.lbl_pot = ctk.CTkLabel(fr_bot, text="POZO: $0", font=("Arial", 40, "bold"), text_color="gold"); self.lbl_pot.pack(side="left", padx=50)
        self.lbl_avg = ctk.CTkLabel(fr_bot, text="AVG: 0", font=("Arial", 30), text_color="white"); self.lbl_avg.pack(side="right", padx=50)
        
        self.load_list()

    def load_list(self):
        ts = db.obtener_torneos()
        self.map_t = {f"{t['nombre']}": t for t in ts}
        self.c_t.configure(values=list(self.map_t.keys()) or ["-"])

    def launch(self):
        if self.c_t.get() in self.map_t:
            self.tid = self.map_t[self.c_t.get()]['id']
            self.fr_sel.pack_forget(); self.fr_vis.pack(expand=True, fill="both")
            self.lbl_tit.configure(text=self.map_t[self.c_t.get()]['nombre'])
            self.lvls = {l['id']: l for l in db.obtener_niveles(self.tid)}
            self.upd()

    def upd(self):
        try:
            ctrl = db.obtener_datos_control(self.tid)
            fin = db.obtener_finanzas(self.tid)
            if ctrl:
                inf = ctrl['torneo']
                # Timer
                m, s = divmod(inf['segundos_restantes'], 60); h, m = divmod(m, 60)
                self.lbl_tim.configure(text=f"{h:02}:{m:02}:{s:02}" if h else f"{m:02}:{s:02}")
                # Blinds
                if inf['nivel_actual_id'] in self.lvls:
                    l = self.lvls[inf['nivel_actual_id']]
                    self.lbl_lvl.configure(text="DESCANSO" if l['es_descanso'] else f"NIVEL {l['numero_nivel']}")
                    self.lbl_bl.configure(text="BREAK" if l['es_descanso'] else f"{l['ciega_pequena']}/{l['ciega_grande']}")
                # Finances
                self.lbl_pot.configure(text=f"POZO: ${fin['pot']:,.0f}")
                tot_chips = (inf['fichas_partida'] or 0) * fin['jugadores']
                vivos = ctrl['stats']['vivos'] or 1
                self.lbl_avg.configure(text=f"AVG: {int(tot_chips/vivos):,}")
        except: pass
        self.after(1000, self.upd)

if __name__ == "__main__":
    app = VisorApp()
    app.mainloop()