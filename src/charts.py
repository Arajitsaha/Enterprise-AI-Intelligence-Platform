"""Plotly charts for the dashboard. Each returns None when there is no real data yet."""
import plotly.graph_objects as go

COLORS = ["#8B5CF6", "#22D3EE", "#3B82F6", "#EC4899", "#F59E0B", "#10B981"]


def _style(fig, height=300, legend=True):
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#CBD5E1", family="Inter, Segoe UI, sans-serif"),
        showlegend=legend, legend=dict(orientation="h", y=-0.1, font=dict(size=11)),
        hoverlabel=dict(bgcolor="#111A3E", font_color="#E5E7EB"),
    )
    return fig


def _pie(rows, hole):
    if not rows or sum(n for _, n in rows) == 0:
        return None
    fig = go.Figure(go.Pie(labels=[r[0] for r in rows], values=[r[1] for r in rows], hole=hole,
                           marker=dict(colors=COLORS, line=dict(color="#0B1230", width=2)),
                           textinfo="percent", sort=False))
    return _style(fig)


def usage_pie(rows):
    return _pie(rows, 0)


def doctype_donut(rows):
    return _pie(rows, 0.6)


def daily_bar(rows):
    if not rows or sum(n for _, n in rows) == 0:
        return None
    fig = go.Figure(go.Bar(x=[d.strftime("%d %b") for d, _ in rows], y=[n for _, n in rows],
                           marker=dict(color="#8B5CF6", line=dict(color="#22D3EE", width=0)),
                           hovertemplate="%{x}: %{y} actions<extra></extra>"))
    fig.update_xaxes(showgrid=False, tickangle=-45)
    fig.update_yaxes(gridcolor="rgba(255,255,255,.07)", rangemode="tozero", dtick=1 if max(n for _, n in rows) < 6 else None)
    return _style(fig, legend=False)


def weekly_line(rows):
    if not rows or sum(n for _, n in rows) == 0:
        return None
    fig = go.Figure(go.Scatter(x=[d.strftime("%d %b") for d, _ in rows], y=[n for _, n in rows],
                               mode="lines+markers", line=dict(color="#22D3EE", width=3, shape="spline"),
                               marker=dict(size=8, color="#8B5CF6"), fill="tozeroy",
                               fillcolor="rgba(34,211,238,.12)",
                               hovertemplate="Week of %{x}: %{y} queries<extra></extra>"))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(255,255,255,.07)", rangemode="tozero")
    return _style(fig, legend=False)
