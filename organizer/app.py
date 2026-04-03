"""
Organizador Personal — app de escritorio con tareas y notas.
Requiere: pip install customtkinter
"""

import json
import os
from datetime import date
from pathlib import Path

import customtkinter as ctk

# ── Configuración de apariencia ──────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

DATA_FILE = Path.home() / ".organizer_data.json"

PRIORIDADES = {"Alta": "#ef4444", "Media": "#f59e0b", "Baja": "#6bcb77"}


# ── Persistencia ─────────────────────────────────────────────────────────────

def load_data() -> dict:
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"tareas": [], "notas": ""}


def save_data(data: dict) -> None:
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ── Aplicación principal ─────────────────────────────────────────────────────

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Organizador Personal")
        self.geometry("900x620")
        self.minsize(720, 500)

        self.data = load_data()

        self._build_ui()
        self._render_tasks()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── UI ───────────────────────────────────────────────────────────────────

    def _build_ui(self):
        # Sidebar izquierda
        self.sidebar = ctk.CTkFrame(self, width=260, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(
            self.sidebar, text="📋 Organizador",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(24, 4), padx=16)

        ctk.CTkLabel(
            self.sidebar,
            text=f"📅 {date.today().strftime('%d %b %Y')}",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        ).pack(pady=(0, 20))

        # Formulario nueva tarea
        ctk.CTkLabel(self.sidebar, text="Nueva tarea", font=ctk.CTkFont(weight="bold")).pack(
            padx=16, anchor="w"
        )

        self.entry_task = ctk.CTkEntry(
            self.sidebar, placeholder_text="¿Qué necesitas hacer?", height=36
        )
        self.entry_task.pack(padx=16, pady=(6, 8), fill="x")
        self.entry_task.bind("<Return>", lambda _: self._add_task())

        self.priority_var = ctk.StringVar(value="Media")
        ctk.CTkSegmentedButton(
            self.sidebar,
            values=list(PRIORIDADES),
            variable=self.priority_var,
            font=ctk.CTkFont(size=12),
        ).pack(padx=16, fill="x")

        ctk.CTkButton(
            self.sidebar, text="+ Agregar tarea", height=36,
            command=self._add_task,
        ).pack(padx=16, pady=12, fill="x")

        ctk.CTkSeparator(self.sidebar, orientation="horizontal").pack(
            padx=16, fill="x", pady=4
        )

        # Filtros
        ctk.CTkLabel(self.sidebar, text="Filtrar", font=ctk.CTkFont(weight="bold")).pack(
            padx=16, pady=(8, 4), anchor="w"
        )

        self.filter_var = ctk.StringVar(value="Todas")
        for label in ["Todas", "Pendientes", "Completadas"]:
            ctk.CTkRadioButton(
                self.sidebar, text=label, variable=self.filter_var,
                value=label, command=self._render_tasks,
            ).pack(padx=24, anchor="w", pady=2)

        ctk.CTkButton(
            self.sidebar, text="🗑 Borrar completadas",
            fg_color="transparent", border_width=1,
            border_color="#555", text_color="#aaa",
            hover_color="#2a2a2a", height=32,
            command=self._delete_completed,
        ).pack(padx=16, pady=(16, 8), fill="x", side="bottom")

        # Contenido derecho
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True, padx=16, pady=16)

        # Tabs
        self.tabs = ctk.CTkTabview(right)
        self.tabs.pack(fill="both", expand=True)

        self.tab_tasks = self.tabs.add("Tareas")
        self.tab_notes = self.tabs.add("Notas")

        # Tab Tareas
        self.task_scroll = ctk.CTkScrollableFrame(self.tab_tasks, label_text="")
        self.task_scroll.pack(fill="both", expand=True)

        # Tab Notas
        ctk.CTkLabel(
            self.tab_notes, text="Notas rápidas",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", pady=(0, 8))

        self.notes_box = ctk.CTkTextbox(self.tab_notes, font=ctk.CTkFont(size=14))
        self.notes_box.pack(fill="both", expand=True)
        self.notes_box.insert("end", self.data.get("notas", ""))

    # ── Tareas ───────────────────────────────────────────────────────────────

    def _add_task(self):
        text = self.entry_task.get().strip()
        if not text:
            return
        self.data["tareas"].append({
            "text": text,
            "done": False,
            "priority": self.priority_var.get(),
        })
        self.entry_task.delete(0, "end")
        save_data(self.data)
        self._render_tasks()

    def _render_tasks(self):
        for widget in self.task_scroll.winfo_children():
            widget.destroy()

        filtro = self.filter_var.get()
        tareas = self.data["tareas"]

        if filtro == "Pendientes":
            tareas = [t for t in tareas if not t["done"]]
        elif filtro == "Completadas":
            tareas = [t for t in tareas if t["done"]]

        # Ordenar: pendientes primero, luego por prioridad
        order = {"Alta": 0, "Media": 1, "Baja": 2}
        tareas = sorted(tareas, key=lambda t: (t["done"], order.get(t["priority"], 1)))

        if not tareas:
            ctk.CTkLabel(
                self.task_scroll,
                text="No hay tareas aquí 🎉",
                text_color="gray",
                font=ctk.CTkFont(size=13),
            ).pack(pady=40)
            return

        for idx, task in enumerate(tareas):
            real_idx = self.data["tareas"].index(task)
            self._task_row(self.task_scroll, task, real_idx)

    def _task_row(self, parent, task: dict, idx: int):
        color = PRIORIDADES.get(task["priority"], "#6bcb77")

        row = ctk.CTkFrame(parent, fg_color="#1e1e2e", corner_radius=10)
        row.pack(fill="x", pady=4, padx=2)

        # Barra de color de prioridad
        bar = ctk.CTkFrame(row, width=5, fg_color=color, corner_radius=3)
        bar.pack(side="left", fill="y", padx=(6, 0), pady=6)

        # Checkbox
        var = ctk.BooleanVar(value=task["done"])

        def toggle(v=var, i=idx):
            self.data["tareas"][i]["done"] = v.get()
            save_data(self.data)
            self._render_tasks()

        cb = ctk.CTkCheckBox(
            row, text="", variable=var, command=toggle,
            width=24, checkbox_width=22, checkbox_height=22,
        )
        cb.pack(side="left", padx=8, pady=10)

        # Texto
        label = ctk.CTkLabel(
            row,
            text=task["text"],
            font=ctk.CTkFont(size=13, overstrike=task["done"]),
            text_color="gray" if task["done"] else "white",
            anchor="w",
            wraplength=420,
        )
        label.pack(side="left", fill="x", expand=True, pady=10)

        # Badge prioridad
        ctk.CTkLabel(
            row, text=task["priority"],
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=color,
            fg_color="#2a2a3e",
            corner_radius=6,
            padx=6, pady=2,
        ).pack(side="right", padx=4)

        # Botón eliminar
        ctk.CTkButton(
            row, text="✕", width=28, height=28,
            fg_color="transparent", text_color="#666",
            hover_color="#3a1a1a",
            command=lambda i=idx: self._delete_task(i),
        ).pack(side="right", padx=(0, 6))

    def _delete_task(self, idx: int):
        self.data["tareas"].pop(idx)
        save_data(self.data)
        self._render_tasks()

    def _delete_completed(self):
        self.data["tareas"] = [t for t in self.data["tareas"] if not t["done"]]
        save_data(self.data)
        self._render_tasks()

    # ── Cierre ───────────────────────────────────────────────────────────────

    def _on_close(self):
        self.data["notas"] = self.notes_box.get("1.0", "end-1c")
        save_data(self.data)
        self.destroy()


# ── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    App().mainloop()
