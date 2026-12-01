"""Deterministic chart renderer.

render(data, variant) draws either the CLEAN reference chart (variant="clean") or the chart with one
trap applied (variant=<trap name>). Both share every other design decision, so the pair is a minimal pair.

Alongside the PNG we return `meta`: the pixel position of every data mark and every piece of text,
plus the data value a reader would get by misjudging each mark by +/- READ_EPS_PX pixels. The
validation gates use this to certify that a task is perceptually solvable.
"""
from __future__ import annotations

import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import ticker  # noqa: E402
import numpy as np  # noqa: E402

DPI = 100
FIG_W, FIG_H = 9.0, 5.4  # -> 900 x 540 px
READ_EPS_PX = 5.0        # how far (in pixels) a careful human might misjudge a mark

CLEAN_COLORS = ["#2563eb", "#dc2626", "#059669", "#9333ea"]
CLEAN_MARKERS = ["o", "s", "^", "D"]
LOOKALIKE_COLORS = ["#1e5bb8", "#2f6fcc", "#3f7fd6", "#5390de"]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 9.5,
    "svg.hashsalt": "misread",
    "path.simplify": False,
})


def _human(v: float, _pos=None) -> str:
    a = abs(v)
    if a >= 1e6:
        s = f"{v / 1e6:.1f}".rstrip("0").rstrip(".")
        return s + "M"
    if a >= 1e4:
        s = f"{v / 1e3:.1f}".rstrip("0").rstrip(".")
        return s + "K"
    if a >= 1000:
        return f"{v:,.0f}"
    if float(v).is_integer():
        return f"{int(v)}"
    return f"{v:g}"


def _nice_floor(v: float) -> float:
    mag = 10 ** np.floor(np.log10(max(abs(v), 1e-9)))
    step = mag / 2 if v / mag < 3 else mag
    return float(np.floor(v / step) * step)


def render(data: dict, variant: str = "clean") -> tuple[bytes, dict]:
    trap = variant if variant != "clean" else None
    chart = data["spec"]["chart"]
    series = data["series"]
    k = len(series)
    x_labels = data["x"]
    nx = len(x_labels)
    V = np.array([s["values"] for s in series], dtype=float)
    xs = np.arange(nx, dtype=float)

    rot = 0 if nx <= 8 else 35
    has_legend = k > 1 or bool(data.get("reference"))
    ax_bottom = 0.12 + (0.07 if rot else 0.0) + (0.06 if has_legend else 0.0)
    fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI, facecolor="white")
    ax = fig.add_axes((0.10, ax_bottom, 0.80 if trap == "dual_axis" else 0.84, 0.87 - ax_bottom))
    ax.set_facecolor("white")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)

    colors = LOOKALIKE_COLORS if trap == "lookalike_colors" else CLEAN_COLORS
    markers = ["o"] * 4 if trap == "lookalike_colors" else CLEAN_MARKERS

    axes_for_series = [ax] * k
    marks = []  # filled after draw
    handles = []

    if chart == "line":
        ax2 = None
        if trap == "dual_axis":
            ax2 = ax.twinx()
            ax2.spines["top"].set_visible(False)
            axes_for_series = [ax, ax2]
        for i, s in enumerate(series):
            a = axes_for_series[i]
            (h,) = a.plot(xs, V[i], color=colors[i], marker=markers[i], markersize=6.5, linewidth=2.2,
                          label=s["name"], zorder=3)
            handles.append(h)
        if trap == "dual_axis":
            for i, a in enumerate((ax, ax2)):
                lo, hi = V[i].min(), V[i].max()
                pad = (hi - lo) * 0.12 + 1e-9
                a.set_ylim(lo - pad, hi + pad)
                a.tick_params(axis="y", colors=colors[i])
                a.set_ylabel(f"{series[i]['name']} — {data['metric']} ({data['unit']})", color=colors[i])
        else:
            lo, hi = V.min(), V.max()
            ref = data.get("reference")
            if ref:
                lo = min(lo, ref.get("lo", ref.get("value", lo)))
                hi = max(hi, ref.get("hi", ref.get("value", hi)))
            if data["value_scale"] == "log":
                if trap == "log_scale":
                    ax.set_yscale("log")
                    ax.set_ylim(lo / 1.6, hi * 1.6)
                else:
                    ax.set_ylim(0, hi * 1.08)
            else:
                pad = (hi - lo) * 0.10 + 1e-9
                ax.set_ylim(lo - pad, hi + pad)
            ax.set_ylabel(data["y_label"])
    elif chart in ("bar", "grouped_bar"):
        width = 0.62 if k == 1 else 0.8 / k
        for i, s in enumerate(series):
            off = (i - (k - 1) / 2) * width
            h = ax.bar(xs + off, V[i], width=width * 0.92, color=colors[i], label=s["name"], zorder=3,
                       edgecolor="white", linewidth=0.6)
            handles.append(h)
        hi = V.max()
        if data["value_scale"] == "log" and trap == "log_scale":
            ax.set_yscale("log")
            ax.set_ylim(V.min() / 2.0, hi * 1.8)
        elif trap == "truncated_axis":
            ax.set_ylim(_nice_floor(V.min() * 0.93), hi * 1.04)
        else:
            ax.set_ylim(0, hi * 1.08)
        ax.set_ylabel(data["y_label"])
    elif chart == "stacked_bar":
        bottom = np.zeros(nx)
        for i, s in enumerate(series):
            h = ax.bar(xs, V[i], bottom=bottom, width=0.62, color=colors[i], label=s["name"], zorder=3,
                       edgecolor="white", linewidth=0.8)
            handles.append(h)
            bottom = bottom + V[i]
        ax.set_ylim(0, bottom.max() * 1.08)
        ax.set_ylabel(data["y_label"])
    else:
        raise ValueError(chart)

    # ---- reference band / target line ------------------------------------------------------
    ref = data.get("reference")
    if ref:
        if ref["kind"] == "band":
            h = ax.axhspan(ref["lo"], ref["hi"], color="#16a34a", alpha=0.12, zorder=1, label=ref["label"])
        else:
            (h,) = ax.plot([-0.5, nx - 0.5], [ref["value"]] * 2, linestyle="--", color="#475569", linewidth=1.6,
                           zorder=2, label=ref["label"])
        handles.append(h)

    # ---- ticks, grid --------------------------------------------------------------------------
    ax.set_xticks(xs)
    ax.set_xticklabels(x_labels, rotation=rot, ha="right" if rot else "center")
    ax.set_xlim(-0.6, nx - 0.4)
    ax.set_xlabel(data["x_label"])
    ys = [ax] + ([axes_for_series[1]] if trap == "dual_axis" else [])
    for a in ys:
        if a.get_yscale() == "log":
            a.yaxis.set_major_locator(ticker.LogLocator(base=10, numticks=12))
            a.yaxis.set_minor_locator(ticker.LogLocator(base=10, subs=(2, 5), numticks=12))
            a.yaxis.set_major_formatter(ticker.FuncFormatter(_human))
            a.yaxis.set_minor_formatter(ticker.FuncFormatter(_human))
        else:
            nb = 3 if trap == "sparse_grid" else 8
            a.yaxis.set_major_locator(ticker.MaxNLocator(nbins=nb, steps=[1, 2, 2.5, 5, 10]))
            a.yaxis.set_major_formatter(ticker.FuncFormatter(_human))
    if trap != "sparse_grid":
        ax.grid(axis="y", color="#e2e8f0", linewidth=0.9, zorder=0)
        if ax.get_yscale() == "log":
            ax.grid(axis="y", which="minor", color="#f1f5f9", linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)
    if trap == "reversed_time":
        ax.invert_xaxis()

    ax.set_title(data["title"], loc="left", pad=12)
    if has_legend:
        # place legend in the band between the x-axis label and the figure bottom
        ax_h_px = (0.87 - ax_bottom) * FIG_H * DPI
        drop_px = 46 if rot == 0 else 72
        ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, -drop_px / ax_h_px),
                  ncol=min(len(handles), 4), frameon=False)

    # ---- draw once, harvest geometry --------------------------------------------------------
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    H = fig.bbox.height

    def to_img(a, xd, yd):
        dx, dy = a.transData.transform((xd, yd))
        return float(dx), float(H - dy)

    def val_at(a, xd, yd, dpx):
        dx, dy = a.transData.transform((xd, yd))
        return float(a.transData.inverted().transform((dx, dy + dpx))[1])

    cum = np.zeros(nx)
    for i, s in enumerate(series):
        a = axes_for_series[i]
        width = 0.62 if k == 1 else 0.8 / k
        off = (i - (k - 1) / 2) * width if chart in ("bar", "grouped_bar") else 0.0
        for j in range(nx):
            v = V[i, j]
            top = cum[j] + v if chart == "stacked_bar" else v
            px, py = to_img(a, xs[j] + off, top)
            m = {
                "series": i, "x": j, "value": float(v), "top": float(top), "px": round(px, 2), "py": round(py, 2),
                "top_lo": val_at(a, xs[j] + off, top, -READ_EPS_PX),
                "top_hi": val_at(a, xs[j] + off, top, +READ_EPS_PX),
            }
            if chart == "stacked_bar":
                m["bottom"] = float(cum[j])
            marks.append(m)
        if chart == "stacked_bar":
            cum = cum + V[i]

    texts = []
    all_text = [ax.title, ax.xaxis.label, ax.yaxis.label] + list(ax.get_xticklabels()) + list(ax.get_yticklabels())
    if trap == "dual_axis":
        all_text += [axes_for_series[1].yaxis.label] + list(axes_for_series[1].get_yticklabels())
    if ax.get_yscale() == "log":
        all_text += list(ax.yaxis.get_minorticklabels())
    leg = ax.get_legend()
    if leg:
        all_text += list(leg.get_texts())
    for t in all_text:
        if not t.get_visible() or not t.get_text():
            continue
        bb = t.get_window_extent(renderer)
        if bb.width <= 0:
            continue
        texts.append({
            "text": t.get_text(),
            "bbox": [round(bb.x0, 1), round(H - bb.y1, 1), round(bb.x1, 1), round(H - bb.y0, 1)],
            "font_px": round(t.get_fontsize() * DPI / 72, 2),
            "rotation": round(float(t.get_rotation()) % 360, 1),
        })

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, facecolor="white", metadata={"Software": None})
    plt.close(fig)

    meta = {
        "variant": variant,
        "size": [int(FIG_W * DPI), int(FIG_H * DPI)],
        "read_eps_px": READ_EPS_PX,
        "colors": colors[:k],
        "marks": marks,
        "texts": texts,
        "y_scale": ax.get_yscale(),
        "y_lim": [float(v) for v in ax.get_ylim()],
    }
    return buf.getvalue(), meta
