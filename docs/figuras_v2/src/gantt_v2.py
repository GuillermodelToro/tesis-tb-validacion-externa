"""Gantt del proyecto con fila de seguimiento y control y lo ejecutado (ítem 63).
Semana 1 = 2 al 8 de noviembre de 2026. Fechas reales tomadas de git log (repositorio de la tesis).
Uso: python gantt_v2.py salida.png
"""
import sys
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

plt.rcParams["font.family"] = "Times New Roman"
INICIO = date(2026, 11, 2)


def sem(d):  # semana (decimal) de una fecha
    return (d - INICIO).days / 7 + 1


# fase, inicio y fin planificados (semanas, inclusive), tramos ejecutados (fecha_ini, fecha_fin)
FASES = [
    ("Seguimiento y control (transversal)", 1, 24, [(date(2026, 11, 3), date(2026, 11, 29))]),
    ("F1. Planificación y autorizaciones", 1, 12, []),
    ("F2. Auditoría de TBX11K", 1, 4, [(date(2026, 11, 3), date(2026, 11, 21))]),
    ("F3. Desarrollo y selección", 5, 10, [(date(2026, 11, 21), date(2026, 11, 22))]),
    ("F4. Congelamiento y prueba interna", 11, 12, [(date(2026, 11, 22), date(2026, 11, 22))]),
    ("F5. Muestra hospitalaria", 13, 18, []),
    ("F6. Evaluación externa y análisis", 19, 20, []),
    ("F7. Prototipo, redacción y cierre", 9, 24, [(date(2026, 11, 22), date(2026, 11, 23))]),
]
HITOS = [("H1", 12, 1), ("H2", 4, 2), ("H3", 11, 4), ("H4", 18, 5), ("H5", 24, 7)]
HITOS_REALES = [("H2", date(2026, 11, 21), 2)]
HOY = date(2026, 11, 29)

fig, ax = plt.subplots(figsize=(10, 4.6), dpi=300)
n = len(FASES)
for i, (nom, a, b, ejec) in enumerate(FASES):
    y = n - 1 - i
    col = "#B8B8B8" if i == 0 else "#9CC3EE"
    ax.barh(y, b - a + 1, left=a - 0.5, height=0.55, color=col, edgecolor="#6B6B6B", linewidth=0.6, zorder=2)
    for d0, d1 in ejec:
        ax.barh(y, max(sem(d1) - sem(d0) + 1 / 7, 0.15), left=sem(d0) - 0.5, height=0.25,
                color="#1FAF7C", edgecolor="#0F6B4A", linewidth=0.6, zorder=3)
for h, s, fila in HITOS:
    y = n - 1 - fila
    ax.plot(s + 0.5, y + 0.42, marker="D", color="#E86A3A", markersize=6, zorder=4)
    ax.text(s + 0.5, y + 0.62, h, ha="center", va="bottom", fontsize=8, color="#B24A1E")
for h, d, fila in HITOS_REALES:
    y = n - 1 - fila
    ax.plot(sem(d) - 0.5, y - 0.38, marker="D", color="#1FAF7C", markeredgecolor="#0F6B4A", markersize=6, zorder=4)
ax.axvline(sem(HOY) - 0.5, color="#C0392B", linestyle="--", linewidth=1, zorder=1)
ax.text(sem(HOY) - 0.4, n - 0.35, "29/11/2026", fontsize=8, color="#C0392B", va="bottom")
ax.set_yticks(range(n))
ax.set_yticklabels([f[0] for f in FASES][::-1], fontsize=9)
ax.set_xlim(0.5, 24.5)
ax.set_ylim(-0.7, n - 0.1)
ax.set_xticks(range(1, 25))
ax.set_xticklabels(range(1, 25), fontsize=8)
ax.set_xlabel("Semana del proyecto (semana 1: 2 al 8 de noviembre de 2026)", fontsize=9, labelpad=16)
for s, m in ((1, "nov."), (5, "dic."), (9.5, "ene."), (14, "feb."), (18, "mar."), (22.5, "abr.")):
    ax.text(s, -1.35, m, fontsize=8, color="#555555", ha="left")
ax.grid(axis="x", color="#E5E5E5", linewidth=0.6, zorder=0)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
ley = [Patch(facecolor="#9CC3EE", edgecolor="#6B6B6B", label="Planificado"),
       Patch(facecolor="#B8B8B8", edgecolor="#6B6B6B", label="Control transversal (planificado)"),
       Patch(facecolor="#1FAF7C", edgecolor="#0F6B4A", label="Ejecutado (git log)"),
       Line2D([], [], marker="D", color="#E86A3A", linestyle="", label="Hito planificado"),
       Line2D([], [], marker="D", color="#1FAF7C", markeredgecolor="#0F6B4A", linestyle="", label="Hito alcanzado")]
ax.legend(handles=ley, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=5, fontsize=8, frameon=False)
fig.tight_layout()
fig.savefig(sys.argv[1], dpi=300, bbox_inches="tight")
print("ok")
