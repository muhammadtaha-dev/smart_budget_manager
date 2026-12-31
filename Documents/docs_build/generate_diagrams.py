# -*- coding: utf-8 -*-
"""Generate all diagrams for the Smart Budget Manager documentation."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, Circle, Rectangle
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams")
os.makedirs(OUT, exist_ok=True)

C_EXT_F,  C_EXT_E  = "#FDEBD0", "#B77821"   # external entity (amber)
C_PROC_F, C_PROC_E = "#D4E6F1", "#2E6DA4"   # process (blue)
C_STORE_F, C_STORE_E = "#E5E7E9", "#566573" # data store (grey)
C_ENT_F,  C_ENT_E  = "#D5F5E3", "#1E8449"   # entity (green)
C_REL_F,  C_REL_E  = "#F4ECF7", "#7D3C98"   # relationship (purple)
C_ATT_F,  C_ATT_E  = "#FFFFFF", "#34495E"   # attribute (white)
C_CON_F,  C_CON_E  = "#EBF5FB", "#2E86C1"   # concept (light blue)
INK = "#1B2631"
EDGE = "#4D5656"

plt.rcParams["font.family"] = "DejaVu Sans"


def new_ax(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def box(ax, cx, cy, w, h, text, fc=C_ENT_F, ec=C_ENT_E, fs=10, bold=True,
        rounded=True, double=False, lw=1.6, tc=INK, ls="solid"):
    style = "round,pad=0.02,rounding_size=0.12" if rounded else "square,pad=0.02"
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=style,
                                fc=fc, ec=ec, lw=lw, zorder=3, linestyle=ls))
    if double:
        ax.add_patch(FancyBboxPatch((cx - w / 2 + 0.09, cy - h / 2 + 0.09),
                                    w - 0.18, h - 0.18, boxstyle=style,
                                    fc="none", ec=ec, lw=1.1, zorder=3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", color=tc, zorder=4)
    return (cx, cy, w, h)


def oval(ax, cx, cy, w, h, text, fs=9.5, underline=False, dashed=False,
         fc=C_ATT_F, ec=C_ATT_E):
    ax.add_patch(Ellipse((cx, cy), w, h, fc=fc, ec=ec, lw=1.5,
                         ls=(0, (4, 3)) if dashed else "solid", zorder=3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if underline else "normal",
            color=INK, zorder=4)
    return (cx, cy, w, h)


def diamond(ax, cx, cy, w, h, text, fs=9.5, double=False):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    ax.add_patch(plt.Polygon(pts, closed=True, fc=C_REL_F, ec=C_REL_E, lw=1.6, zorder=3))
    if double:
        s = 0.86
        pts2 = [(cx, cy + h / 2 * s), (cx + w / 2 * s, cy),
                (cx, cy - h / 2 * s), (cx - w / 2 * s, cy)]
        ax.add_patch(plt.Polygon(pts2, closed=True, fc="none", ec=C_REL_E, lw=1.2, zorder=3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs,
            fontweight="bold", color=INK, zorder=4)
    return (cx, cy, w, h)


def process(ax, cx, cy, r, num, text, fs=9.5):
    ax.add_patch(Circle((cx, cy), r, fc=C_PROC_F, ec=C_PROC_E, lw=1.8, zorder=3))
    ax.text(cx, cy + r * 0.48, num, ha="center", va="center", fontsize=11.5,
            fontweight="bold", color=C_PROC_E, zorder=4)
    ax.text(cx, cy - r * 0.22, text, ha="center", va="center", fontsize=fs,
            fontweight="bold", color=INK, zorder=4)
    return (cx, cy, 2 * r, 2 * r)


def store(ax, cx, cy, w, h, code, name, fs=9.5):
    x, y = cx - w / 2, cy - h / 2
    ax.add_patch(Rectangle((x, y), w, h, fc=C_STORE_F, ec=C_STORE_E, lw=1.6, zorder=3))
    ax.plot([x + 0.55, x + 0.55], [y, y + h], color=C_STORE_E, lw=1.6, zorder=4)
    ax.text(x + 0.27, cy, code, ha="center", va="center", fontsize=fs,
            fontweight="bold", color=C_STORE_E, zorder=4)
    ax.text(x + 0.55 + (w - 0.55) / 2, cy, name, ha="center", va="center",
            fontsize=fs, fontweight="bold", color=INK, zorder=4)
    return (cx, cy, w, h)


def arrow(ax, p1, p2, label=None, rad=0.0, lab_dx=0.0, lab_dy=0.0, fs=9,
          color=EDGE, ls="solid", lab_ha="center", lw=1.5):
    ax.annotate("", xy=p2, xytext=p1,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, ls=ls,
                                connectionstyle=f"arc3,rad={rad}",
                                shrinkA=3, shrinkB=3, mutation_scale=15),
                zorder=2)
    if label:
        mx, my = (p1[0] + p2[0]) / 2 + lab_dx, (p1[1] + p2[1]) / 2 + lab_dy
        ax.text(mx, my, label, ha=lab_ha, va="center", fontsize=fs,
                color="#154360", style="italic", zorder=5,
                bbox=dict(fc="white", ec="none", alpha=0.8, pad=0.6))


def link(ax, p1, p2, lab=None, lab_x=None, lab_y=None, fs=11, bold=True,
         double=False):
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=EDGE, lw=1.5, zorder=1)
    if double:
        off = 0.06
        if abs(p1[0] - p2[0]) < 0.01:
            ax.plot([p1[0] + off, p2[0] + off], [p1[1], p2[1]], color=EDGE, lw=1.1, zorder=1)
        else:
            ax.plot([p1[0], p2[0]], [p1[1] + off, p2[1] + off], color=EDGE, lw=1.1, zorder=1)
    if lab:
        ax.text(lab_x if lab_x is not None else (p1[0] + p2[0]) / 2,
                lab_y if lab_y is not None else (p1[1] + p2[1]) / 2,
                lab, ha="center", va="center", fontsize=fs,
                fontweight="bold" if bold else "normal", color="#154360",
                bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.5), zorder=5)


def anchor(s, side):
    cx, cy, w, h = s
    return {"l": (cx - w / 2, cy), "r": (cx + w / 2, cy),
            "t": (cx, cy + h / 2), "b": (cx, cy - h / 2),
            "tl": (cx - w / 2.8, cy + h / 2), "tr": (cx + w / 2.8, cy + h / 2),
            "bl": (cx - w / 2.8, cy - h / 2), "br": (cx + w / 2.8, cy - h / 2)}[side]


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight",
                facecolor="white", pad_inches=0.15)
    plt.close(fig)
    print("saved", name)


# ================= 1. THREE-TIER ARCHITECTURE =================
fig, ax = new_ax(16, 8.6)
for cx, title, sub, items, itemc, iteme, note, bfc, bec in [
    (2.9, "PRESENTATION TIER", "Web Browser",
     ["Profile Form", "Add Expense Form", "Dashboard & Stats", "Expense List"],
     "#D4E6F1", "#5499C7",
     "index (1).html\nHTML5 · Tailwind CSS · JavaScript (fetch API)", "#F8FAFC", "#2E86C1"),
    (8.0, "APPLICATION TIER", "Flask Web Server (Python)",
     ["REST API Routes", "Server-side Validation", "Monthly Budget Logic", "JSON Error Handling"],
     "#FDEBD0", "#CA8A1E",
     "app.py — Flask + python-dotenv\nhttp://127.0.0.1:5000 (same-origin /api)", "#FDFBF6", "#CA8A1E"),
    (13.1, "DATA TIER", "PostgreSQL 18 Server",
     ["users  |  budgets", "categories  |  expenses", "View: monthly_summary", "2 triggers + 4 indexes"],
     "#D5F5E3", "#45B39D",
     "database: budget_db\npersistent storage", "#F6FBF7", "#1E8449")]:
    box(ax, cx, 4.3, 4.6, 7.4, "", fc=bfc, ec=bec, lw=2)
    ax.text(cx, 7.75, title, ha="center", fontsize=12, fontweight="bold", color=bec)
    ax.text(cx, 7.25, sub, ha="center", fontsize=10, color=INK)
    for i, t in enumerate(items):
        box(ax, cx, 6.3 - i * 1.15, 3.7, 0.85, t, fc=itemc, ec=iteme, fs=9.5)
    ax.text(cx, 0.85, note, ha="center", fontsize=8.5, color="#5D6D7E", style="italic")

for x1, x2, up, dn in [(5.2, 5.78, "HTTP request (JSON / fetch)", "HTTP response (JSON)"),
                        (10.3, 10.86, "SQL query (psycopg2 driver)", "result rows")]:
    ax.annotate("", xy=(x2, 4.9), xytext=(x1, 4.9),
                arrowprops=dict(arrowstyle="-|>", color="#2E4053", lw=2.2))
    ax.annotate("", xy=(x1, 3.7), xytext=(x2, 3.7),
                arrowprops=dict(arrowstyle="-|>", color="#2E4053", lw=2.2))
    ax.text((x1 + x2) / 2, 5.6, up, ha="center", fontsize=8.8, color="#154360",
            fontweight="bold")
    ax.text((x1 + x2) / 2, 2.9, dn, ha="center", fontsize=8.8, color="#154360",
            fontweight="bold")
save(fig, "architecture.png")

# ================= 2. DFD LEVEL 0 (CONTEXT) =================
fig, ax = new_ax(14, 7.6)
usr = box(ax, 2.6, 3.8, 2.7, 1.3, "USER\n(budget owner)", fc=C_EXT_F, ec=C_EXT_E, fs=10.5)
process(ax, 9.2, 3.8, 2.25, "0", "Smart Budget\nManager\nSystem")
arrow(ax, anchor(usr, "tr"), (7.35, 4.95),
      "profile data · expense records\ndelete / clear commands",
      rad=0.10, lab_dx=0.5, lab_dy=0.75, fs=9.5)
arrow(ax, (7.35, 2.65), anchor(usr, "br"),
      "budget status · alerts\nexpense list · monthly summary",
      rad=0.10, lab_dx=0.5, lab_dy=-0.8, fs=9.5)
save(fig, "dfd_level0.png")

# ================= 3. DFD LEVEL 1 =================
fig, ax = new_ax(17, 11.8)
usr = box(ax, 8.5, 10.6, 2.4, 1.1, "USER", fc=C_EXT_F, ec=C_EXT_E, fs=11)

p1 = process(ax, 3.3, 6.8, 1.05, "1.0", "Manage Profile\n& Budget")
p2 = process(ax, 7.8, 6.8, 1.05, "2.0", "Add\nExpense")
p3 = process(ax, 11.9, 6.8, 1.05, "3.0", "Delete /\nClear\nExpenses")
p4 = process(ax, 15.0, 6.8, 1.15, "4.0", "Dashboard &\nMonthly\nSummary")

d1 = store(ax, 2.6, 2.2, 2.8, 0.85, "D1", "Users")
d4 = store(ax, 6.0, 2.2, 2.8, 0.85, "D4", "Budgets")
d2 = store(ax, 9.4, 2.2, 2.8, 0.85, "D2", "Categories")
d3 = store(ax, 13.4, 2.2, 3.0, 0.85, "D3", "Expenses")

arrow(ax, anchor(usr, "bl"), anchor(p1, "t"), None, rad=0.10)
ax.text(3.0, 9.1, "name, age,\nmonthly budget,\nyear / month", ha="center", fontsize=9,
        color="#154360", style="italic")
arrow(ax, anchor(usr, "b"), anchor(p2, "t"), None)
ax.text(9.25, 9.05, "category, item,\namount, expense date", ha="center", fontsize=9,
        color="#154360", style="italic")
arrow(ax, anchor(usr, "br"), anchor(p3, "t"), None, rad=-0.10)
ax.text(11.05, 9.0, "delete by ID /\nclear month", ha="center", fontsize=9,
        color="#154360", style="italic")

arrow(ax, (3.1, 5.75), (2.8, 2.65))
ax.text(2.0, 4.2, "insert / update\nprofile", ha="center", fontsize=9,
        color="#154360", style="italic")
arrow(ax, (3.6, 5.75), (5.75, 2.65))
ax.text(5.3, 4.35, "upsert monthly\nbudget", ha="center", fontsize=9,
        color="#154360", style="italic")
arrow(ax, (8.9, 2.65), (8.0, 5.75))
ax.text(8.7, 4.35, "category_id\nlookup", ha="center", fontsize=9,
        color="#154360", style="italic")

# p2 -> D3 via elbow (down, right, down into store top)
ax.plot([8.5, 8.5], [5.75, 4.25], color=EDGE, lw=1.5, zorder=1)
ax.plot([8.5, 13.0], [4.25, 4.25], color=EDGE, lw=1.5, zorder=1)
arrow(ax, (13.0, 4.25), (13.0, 2.65))
ax.text(10.6, 4.55, "insert expense (with entered date)", ha="center", fontsize=9,
        color="#154360", style="italic")

arrow(ax, anchor(p3, "b"), (13.8, 2.65), None)
ax.text(13.75, 4.95, "delete by ID / clear month", ha="center", fontsize=9,
        color="#154360", style="italic")

# data stores -> dashboard process via bottom rail
ax.plot([2.6, 2.6], [1.775, 1.0], color=EDGE, lw=1.5, zorder=1)
ax.plot([2.6, 15.6], [1.0, 1.0], color=EDGE, lw=1.5, zorder=1)
arrow(ax, (15.6, 1.0), (15.6, 5.65))
ax.text(8.7, 1.3, "profile + monthly budget + monthly expense totals (monthly_summary)",
        ha="center", fontsize=9, color="#154360", style="italic")

arrow(ax, anchor(p4, "t"), anchor(usr, "r"), None, rad=0.15)
ax.text(12.5, 10.15, "budget status · dashboard data\nmonthly summary",
        ha="center", fontsize=9, color="#154360", style="italic")
save(fig, "dfd_level1.png")

# ================= 4. DFD LEVEL 2 (PROCESS 2.0) =================
fig, ax = new_ax(16.5, 8.5)
usr = box(ax, 1.7, 5.2, 2.2, 1.1, "USER", fc=C_EXT_F, ec=C_EXT_E, fs=11)

p21 = process(ax, 4.9, 5.2, 1.0, "2.1", "Validate\nExpense\nInput")
p22 = process(ax, 8.3, 5.2, 1.0, "2.2", "Resolve\nCategory")
p23 = process(ax, 11.7, 5.2, 1.0, "2.3", "Store\nExpense\nRecord")
p24 = process(ax, 14.9, 5.2, 1.0, "2.4", "Compute\nBudget\nStatus")

d2 = store(ax, 7.0, 1.8, 2.6, 0.8, "D2", "Categories")
d4 = store(ax, 11.7, 1.8, 2.6, 0.8, "D4", "Budgets")
d3 = store(ax, 14.9, 2.9, 2.4, 0.8, "D3", "Expenses")

arrow(ax, anchor(usr, "r"), anchor(p21, "l"), "category, item,\namount, date", lab_dy=0.62, fs=9)
arrow(ax, anchor(p21, "b"), anchor(usr, "b"), "rejection\n(invalid data)", rad=0.25,
      lab_dx=0.1, lab_dy=-0.5, fs=9)
arrow(ax, anchor(p21, "r"), anchor(p22, "l"), "validated data", lab_dy=0.42, fs=9)
arrow(ax, (7.55, 2.22), (8.2, 4.28), "category_id", lab_dx=-0.75, lab_dy=0, fs=9)
arrow(ax, anchor(p22, "r"), anchor(p23, "l"), "expense +\ncategory_id", lab_dy=0.55, fs=9)
arrow(ax, anchor(p23, "b"), (13.7, 2.9), "INSERT row", lab_dx=-1.0, lab_dy=0.1, fs=9)
arrow(ax, (12.2, 2.22), (13.3, 4.45), "expense month total", lab_dx=-0.4, lab_dy=-0.7, fs=9)
arrow(ax, anchor(d4, "t"), (14.4, 4.3), "monthly budget\n(year, month)", lab_dx=-0.9, lab_dy=0.45, fs=9)
arrow(ax, anchor(p24, "t"), anchor(usr, "t"), "confirmation + budget status\n(none / ok / warning / danger)",
      rad=-0.22, lab_dx=0.2, lab_dy=0.55, fs=9)
save(fig, "dfd_level2.png")

# ================= 5. ERD (CHEN NOTATION) =================
fig, ax = new_ax(17, 10.4)
ax.set_xlim(0, 17.2)
ax.set_ylim(0, 10.3)

e_user = box(ax, 3.0, 6.7, 2.2, 1.0, "USER")
e_bud = box(ax, 8.4, 6.7, 2.4, 1.0, "BUDGET")
e_exp = box(ax, 8.4, 2.5, 2.4, 1.0, "EXPENSE")
e_cat = box(ax, 14.1, 2.5, 2.2, 1.0, "CATEGORY")

r_set = diamond(ax, 5.7, 6.7, 1.8, 1.25, "sets")
r_cov = diamond(ax, 8.4, 4.6, 1.8, 1.25, "covers")
r_rec = diamond(ax, 5.0, 4.1, 1.8, 1.25, "records")
r_cls = diamond(ax, 11.25, 2.5, 1.9, 1.3, "classified\nunder")

link(ax, anchor(e_user, "r"), anchor(r_set, "l"), "1", lab_x=4.42, lab_y=6.92)
link(ax, anchor(r_set, "r"), anchor(e_bud, "l"), "N", lab_x=6.95, lab_y=6.92)
link(ax, anchor(e_bud, "b"), anchor(r_cov, "t"), "1", lab_x=8.95, lab_y=5.78)
link(ax, anchor(r_cov, "b"), anchor(e_exp, "t"), "N", lab_x=8.95, lab_y=3.45)
link(ax, anchor(e_user, "b"), anchor(r_rec, "tl"), "1", lab_x=3.05, lab_y=5.35)
link(ax, anchor(r_rec, "br"), anchor(e_exp, "l"), "N", lab_x=6.35, lab_y=3.2)
link(ax, anchor(e_exp, "r"), anchor(r_cls, "l"), "N", lab_x=9.95, lab_y=2.72)
link(ax, anchor(r_cls, "r"), anchor(e_cat, "l"), "1", lab_x=12.52, lab_y=2.72)

# USER attributes
a_uid = oval(ax, 1.15, 9.55, 1.75, 0.72, "user_id", underline=True)
a_name = oval(ax, 1.0, 8.45, 1.45, 0.68, "name")
a_age = oval(ax, 1.0, 5.65, 1.3, 0.68, "age")
a_created = oval(ax, 1.45, 4.55, 1.95, 0.68, "created_at")
a_updated = oval(ax, 1.45, 3.45, 1.95, 0.68, "updated_at")
link(ax, (1.55, 9.2), anchor(e_user, "tl"))
link(ax, (1.45, 8.8), anchor(e_user, "tl"))
link(ax, (1.6, 6.0), anchor(e_user, "bl"))
link(ax, (1.95, 4.9), anchor(e_user, "bl"))
link(ax, (1.95, 3.8), anchor(e_user, "bl"))

# BUDGET attributes
a_bid = oval(ax, 6.7, 9.55, 1.9, 0.72, "budget_id", underline=True)
a_byear = oval(ax, 8.75, 9.9, 1.9, 0.68, "budget_year")
a_bmonth = oval(ax, 10.75, 9.4, 2.05, 0.68, "budget_month")
a_bamt = oval(ax, 11.25, 8.3, 1.55, 0.68, "amount")
a_bcrt = oval(ax, 6.45, 8.3, 1.85, 0.68, "created_at")
a_bupd = oval(ax, 8.55, 8.25, 1.95, 0.68, "updated_at")
link(ax, (7.1, 9.2), anchor(e_bud, "tl"))
link(ax, (8.6, 9.56), anchor(e_bud, "t"))
link(ax, (9.9, 9.1), anchor(e_bud, "t"))
link(ax, (10.6, 8.65), anchor(e_bud, "tr"))
link(ax, (6.9, 8.64), anchor(e_bud, "tl"))
link(ax, (8.5, 8.6), anchor(e_bud, "t"))

# EXPENSE attributes
a_eid = oval(ax, 5.8, 0.85, 1.85, 0.72, "expense_id", underline=True)
a_item = oval(ax, 7.75, 0.45, 1.35, 0.68, "item")
a_amt = oval(ax, 9.65, 0.5, 1.5, 0.68, "amount")
a_dt = oval(ax, 11.55, 0.85, 1.9, 0.68, "expense_date")
a_ecrt = oval(ax, 12.55, 1.7, 1.9, 0.68, "created_at")
link(ax, (6.2, 1.2), anchor(e_exp, "bl"))
link(ax, (7.7, 0.8), anchor(e_exp, "b"))
link(ax, (9.4, 0.85), anchor(e_exp, "b"))
link(ax, (11.1, 1.2), anchor(e_exp, "b"))
link(ax, (11.9, 1.8), anchor(e_exp, "br"))

# CATEGORY attributes
a_cid = oval(ax, 14.25, 4.25, 1.9, 0.72, "category_id", underline=True)
a_cnm = oval(ax, 14.3, 0.75, 2.05, 0.72, "category_name")
link(ax, (14.15, 3.9), anchor(e_cat, "t"))
link(ax, (14.2, 1.1), anchor(e_cat, "b"))
save(fig, "erd.png")

# ================= 6. EER =================
fig, ax = new_ax(17, 12)
ax.set_ylim(2.9, 12)
e_user = box(ax, 3.0, 10.4, 2.3, 1.0, "USER")
e_exp = box(ax, 12.8, 10.4, 2.5, 1.0, "EXPENSE")
r1 = diamond(ax, 7.9, 10.4, 2.0, 1.3, "records")
link(ax, anchor(e_user, "r"), anchor(r1, "l"), "1", lab_x=4.75, lab_y=10.62)
link(ax, anchor(r1, "r"), anchor(e_exp, "l"), "N", lab_x=11.05, lab_y=10.62)

# aggregation frame
ax.add_patch(Rectangle((1.5, 9.5), 13.2, 1.9, fill=False, ec="#C0392B",
                       lw=1.8, ls=(0, (6, 4)), zorder=1))
ax.text(8.1, 11.2, "AGGREGATION  (monthly spending context)", ha="center",
        fontsize=9.5, color="#C0392B", fontweight="bold", zorder=5,
        bbox=dict(fc="white", ec="none", pad=0.5))

r_gen = diamond(ax, 7.9, 8.1, 2.0, 1.25, "generates")
e_rep = box(ax, 7.9, 5.9, 2.3, 1.0, "REPORT")
link(ax, (7.9, 9.5), (7.9, 8.72), "1", lab_x=8.45, lab_y=9.15)
link(ax, (7.9, 7.48), anchor(e_rep, "t"), "N", lab_x=8.2, lab_y=6.9)
oval(ax, 6.3, 3.9, 1.7, 0.72, "report_id", underline=True)
oval(ax, 9.55, 3.9, 1.6, 0.72, "period")
link(ax, (6.65, 4.26), (7.35, 5.4))
link(ax, (9.2, 4.26), (8.6, 5.4))

# weak entity
r_al = diamond(ax, 3.0, 8.1, 2.1, 1.3, "allocates", double=True)
link(ax, anchor(e_user, "b"), anchor(r_al, "t"), "1", lab_x=3.32, lab_y=9.85)
link(ax, anchor(r_al, "b"), (3.0, 6.42), "N", lab_x=3.32, lab_y=7.2)
e_mb = box(ax, 3.0, 5.9, 2.9, 1.05, "MONTHLY\nBUDGET", double=True)
a_my = oval(ax, 1.5, 4.4, 3.15, 0.78, "budget_year, budget_month")
ax.plot([0.35, 2.65], [4.18, 4.18], color=INK, lw=1.1, zorder=6)  # partial key underline
a_bl = oval(ax, 4.85, 4.4, 1.5, 0.72, "amount")
link(ax, (2.65, 4.6), (2.7, 5.4))
link(ax, (4.35, 4.72), (3.6, 5.42))
ax.text(0.45, 5.02, "weak entity (implemented as budgets)", fontsize=8.5, color="#7D3C98", style="italic",
        fontweight="bold")

# specialization
circ = Circle((12.8, 8.25), 0.34, fc="#FDEBD0", ec="#B03A2E", lw=1.6, zorder=3)
ax.add_patch(circ)
ax.text(12.8, 8.25, "d", ha="center", va="center", fontsize=12,
        fontweight="bold", color="#B03A2E", zorder=4)
ax.plot([12.8, 12.8], [9.9, 8.6], color=EDGE, lw=1.5, zorder=1)
ax.text(13.45, 8.95, "{expense_type}", fontsize=9.5, color="#B03A2E",
        style="italic", fontweight="bold")
sub1 = box(ax, 10.9, 6.5, 2.7, 0.95, "RECURRING\nEXPENSE")
sub2 = box(ax, 14.6, 6.5, 2.5, 0.95, "ONE-TIME\nEXPENSE")
ax.plot([12.55, 11.35], [8.05, 6.98], color=EDGE, lw=1.5, zorder=1)
ax.plot([13.05, 14.15], [8.05, 6.98], color=EDGE, lw=1.5, zorder=1)
oval(ax, 9.9, 5.0, 1.75, 0.72, "frequency")
oval(ax, 11.95, 5.0, 1.95, 0.72, "next_due_date")
oval(ax, 14.6, 5.0, 1.95, 0.72, "payment_method")
link(ax, (10.35, 5.36), (10.6, 6.05))
link(ax, (11.85, 5.36), (11.3, 6.05))
link(ax, (14.6, 5.36), (14.6, 6.02))
save(fig, "eer.png")

# ================= 7. SEMANTIC NET =================
fig, ax = new_ax(16.5, 11.2)
ACT, CON, ATTn, INS = (C_EXT_F, C_EXT_E), (C_CON_F, C_CON_E), ("#FFFFFF", "#7F8C8D"), ("#EAEEEEn".replace("n", ""), "#95A5A6")

n_user = box(ax, 2.4, 9.9, 2.1, 1.0, "User", fc=ACT[0], ec=ACT[1], fs=11)
n_prof = box(ax, 2.4, 7.9, 2.1, 1.0, "Profile", fc=CON[0], ec=CON[1], fs=11)
n_bud = box(ax, 2.4, 5.9, 2.1, 1.0, "Budget", fc=CON[0], ec=CON[1], fs=11)
n_exp = box(ax, 7.4, 9.9, 2.2, 1.0, "Expense", fc=CON[0], ec=CON[1], fs=11)
n_amt = oval(ax, 5.35, 10.9, 1.7, 0.75, "Amount")
n_date = oval(ax, 9.5, 10.9, 1.6, 0.75, "Date")
n_month = oval(ax, 12.1, 10.9, 1.6, 0.75, "Month")
n_cat = box(ax, 11.9, 9.9, 2.2, 1.0, "Category", fc=CON[0], ec=CON[1], fs=11)
inst_y = {"Food": 11.0, "Transport": 10.1, "Shopping": 9.2,
          "Bills": 8.3, "Entertainment": 7.4, "Other": 6.5}
for name, y in inst_y.items():
    b = box(ax, 15.0, y, 2.0, 0.72, name, fc=INS[0], ec=INS[1], fs=9, bold=False)
    arrow(ax, (13.02, 9.9), (13.97, y), None, rad=0.0,
          color="#95A5A6", lw=1.2)
ax.text(13.45, 6.1, "instance of", fontsize=8.5, color="#7F8C8D", style="italic")
n_tot = box(ax, 7.4, 7.9, 2.4, 1.0, "TotalSpending", fc=CON[0], ec=CON[1], fs=10)
n_stat = box(ax, 7.4, 5.6, 2.2, 1.0, "Status", fc=CON[0], ec=CON[1], fs=11)
n_uc = box(ax, 4.9, 3.6, 2.0, 0.8, "Under\nControl", fc=INS[0], ec=INS[1], fs=9, bold=False)
n_w = box(ax, 7.4, 3.2, 1.9, 0.8, "Warning", fc=INS[0], ec=INS[1], fs=9, bold=False)
n_d = box(ax, 9.9, 3.6, 1.9, 0.8, "Danger", fc=INS[0], ec=INS[1], fs=9, bold=False)
n_dash = box(ax, 12.3, 5.5, 2.1, 1.0, "Dashboard", fc=CON[0], ec=CON[1], fs=11)

arrow(ax, anchor(n_user, "b"), anchor(n_prof, "t"), "has", lab_dx=0.45, fs=10)
arrow(ax, anchor(n_prof, "b"), anchor(n_bud, "t"), "includes", lab_dx=0.62, fs=10)
arrow(ax, anchor(n_user, "r"), anchor(n_exp, "l"), "records", lab_dy=0.34, fs=10)
arrow(ax, (6.9, 10.3), (5.95, 10.75), "has", lab_dx=-0.28, lab_dy=0.05, fs=10)
arrow(ax, (8.0, 10.3), (9.0, 10.75), "has", lab_dx=0.25, lab_dy=0.05, fs=10)
arrow(ax, (10.3, 10.9), (11.3, 10.9), "determines", lab_dy=0.3, fs=10)
arrow(ax, anchor(n_exp, "r"), anchor(n_cat, "l"), "belongs to", lab_dy=0.34, fs=10)
arrow(ax, anchor(n_exp, "b"), anchor(n_tot, "t"), "aggregates\ninto", lab_dx=0.75, fs=10)
arrow(ax, (3.2, 5.4), (6.35, 5.5), "sets limit for", lab_dy=0.35, fs=10)
arrow(ax, anchor(n_tot, "b"), anchor(n_stat, "t"), "evaluated\nin", lab_dx=0.7, fs=10)
arrow(ax, (6.55, 5.25), (5.35, 4.05), "can be", lab_dx=-0.25, lab_dy=0, fs=10)
arrow(ax, anchor(n_stat, "b"), anchor(n_w, "t"), "can be", lab_dx=0.5, fs=10)
arrow(ax, (8.3, 5.25), (9.45, 4.05), "can be", lab_dx=0.3, lab_dy=0, fs=10)
arrow(ax, anchor(n_stat, "r"), anchor(n_dash, "l"), "displayed on", lab_dy=0.36, fs=10)
save(fig, "semantic_net.png")

print("ALL DIAGRAMS DONE")
