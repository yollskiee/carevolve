"""Charts for the prototype (Altair, drawn by Streamlit).

Style (kept the same on every screen; colours from the Phase 10 redesign): the observed years in green, a 2px line,
an end dot instead of a legend, hairline solid gridlines, grey axis text, the y axis from 0, a hover crosshair with a
tooltip. The 2027 projection is a violet dotted line to an open violet dot with its likely range as a short vertical
bar (green and violet were checked to stay apart for colour-blind readers). Every value a chart shows is also given in
words next to it, so nothing depends on hovering or on colour. The career charts on My careers are drawn by the demand
explorer (ui.py, assets/demand_explorer.html) in the same style.
"""
import altair as alt
import pandas as pd

GREEN = "#09875a"      # observed years (app_helpers.OBSERVED_COLOUR)
VIOLET = "#6554A4"     # the 2027 projection (app_helpers.PROJECTED_COLOUR)
INK = "#666666"        # axis and label text
GRID = "#e6e6e6"       # hairline gridlines
RULE = "#9a9a9a"       # hover crosshair
PROJ_YEAR = 2027


def demand_chart(d, height=210, compact=False):
    """Yearly share of IT job ads (2015-2025) and, when there is one, the 2027 projection with its likely range.

    d       : dict from app_helpers.career_demand or app_helpers.skill_demand ('outlook' None = no projection).
    compact : a small chart for a list (no axes or labels; same x range for every row so the years line up).
    """
    has_proj = d.get("outlook") is not None
    actual = d["yearly"].rename(columns={"share_%": "share"}).assign(low=float("nan"), high=float("nan"))
    actual["text"] = [f"{s:.1f}%" for s in actual.share]
    last = actual.iloc[[-1]]
    points = actual
    if has_proj:
        proj = pd.DataFrame({"year": [PROJ_YEAR], "share": [d["outlook"]], "low": [d["low"]], "high": [d["high"]],
                             "text": [f"about {d['outlook']:.1f}% (likely {d['low']:.1f}% to {d['high']:.1f}%), a projection"]})
        points = pd.concat([actual, proj], ignore_index=True)
    top = max(float(actual.share.max()), d["high"] if has_proj else 0) * (1.1 if compact else 1.15) or 1.0

    # every layer gets the same scale and axis settings: Vega-Lite fails to merge an axis that is hidden in one layer
    # and left at its default in another (the range bar uses the fields low/high)
    if compact:
        x = alt.X("year:Q", scale=alt.Scale(domain=[2014.6, PROJ_YEAR + 0.4], nice=False), axis=None)
        y_scale, y_axis = alt.Scale(domain=[0, top], nice=False, zero=True), None
    else:
        x = alt.X("year:Q", scale=alt.Scale(domain=[2014.5, PROJ_YEAR + 1.3], nice=False),
                  axis=alt.Axis(values=list(range(2015, PROJ_YEAR + 1, 2)), format="d", title=None, grid=False,
                                labelColor=INK, domainColor=GRID, tickColor=GRID, labelFontSize=12))
        y_scale = alt.Scale(domain=[0, top], nice=True, zero=True)
        y_axis = alt.Axis(title=None, tickCount=4, labelExpr="datum.value + '%'", gridColor=GRID, gridWidth=1,
                          domain=False, ticks=False, labelColor=INK, labelFontSize=12)
    y = alt.Y("share:Q", scale=y_scale, axis=y_axis)
    y_low = alt.Y("low:Q", scale=y_scale, axis=y_axis)
    dot = 50 if compact else 80

    layers = []
    if compact:   # a hairline baseline at 0 instead of axes
        layers.append(alt.Chart(pd.DataFrame({"share": [0.0]})).mark_rule(color=GRID, strokeWidth=1).encode(y=y))
    layers.append(alt.Chart(actual).mark_line(color=GREEN, strokeWidth=2, strokeCap="round", strokeJoin="round").encode(x=x, y=y))
    if has_proj:
        link = pd.DataFrame({"year": [int(last.year.iloc[0]), PROJ_YEAR], "share": [float(last.share.iloc[0]), d["outlook"]]})
        layers.append(alt.Chart(link).mark_line(color=VIOLET, strokeWidth=2.5, strokeDash=[0.1, 4.5], strokeCap="round").encode(x=x, y=y))
        layers.append(alt.Chart(proj).mark_rule(color=VIOLET, strokeWidth=2, opacity=0.55).encode(x=x, y=y_low, y2="high:Q"))
        if not compact:
            caps = pd.DataFrame({"year": [PROJ_YEAR, PROJ_YEAR], "share": [d["low"], d["high"]]})
            layers.append(alt.Chart(caps).mark_tick(color=VIOLET, thickness=2, size=10, opacity=0.55, orient="horizontal").encode(x=x, y=y))
    layers.append(alt.Chart(last).mark_circle(color=GREEN, size=dot, opacity=1, stroke="white", strokeWidth=2).encode(x=x, y=y))
    if has_proj:
        layers.append(alt.Chart(proj).mark_point(shape="circle", filled=True, fill="white", stroke=VIOLET, size=dot + 10,
                                                 strokeWidth=2, opacity=1).encode(x=x, y=y))
    if not compact:
        layers.append(alt.Chart(last).transform_calculate(t="format(datum.share, '.1f') + '%'").mark_text(
            dy=-14, color=INK, fontSize=12, fontWeight="bold").encode(x=x, y=y, text="t:N"))
        if has_proj:
            layers.append(alt.Chart(proj).mark_text(dy=-10, color=INK, fontSize=11, align="center").encode(
                x=x, y=alt.Y("high:Q", scale=y_scale, axis=y_axis), text=alt.value("projection")))

    hover = alt.selection_point(name="hover", nearest=True, on="pointerover", fields=["year"], empty=False, clear="pointerout")
    layers.append(alt.Chart(points).mark_rule(color=RULE, strokeWidth=1).encode(
        x=x, opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        tooltip=[alt.Tooltip("year:Q", title="Year", format="d"), alt.Tooltip("text:N", title="Share of IT job ads")]
    ).add_params(hover))
    layers.append(alt.Chart(points).mark_circle(size=dot, stroke="white", strokeWidth=2).encode(
        x=x, y=y, opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        color=alt.condition(f"datum.year == {PROJ_YEAR}", alt.value(VIOLET), alt.value(GREEN))))

    chart = alt.layer(*layers).properties(height=height)
    if compact:   # Streamlit adds about 20px of bottom padding to a chart that sets none; a small chart needs all its height
        chart = chart.properties(padding={"top": 5, "bottom": 5, "left": 5, "right": 6})
    return chart.configure_view(strokeWidth=0)


def inline_spec(chart):
    """The chart as a Vega-Lite dict with its data written inline (draw it with st.vega_lite_chart).

    Altair puts each data table in a named dataset. When a new chart arrives in the place of an old one, Streamlit tries to
    swap the named datasets inside the old chart and fails if the layers differ (for example one skill has a 2027
    projection and the next has none), leaving the chart blank. With the data inline, any change is a new spec, so
    Streamlit draws the chart afresh.
    """
    spec = chart.to_dict()
    datasets = spec.pop("datasets", {})

    def walk(node):
        if isinstance(node, dict):
            data = node.get("data")
            if isinstance(data, dict) and set(data) == {"name"} and data["name"] in datasets:
                node["data"] = {"values": datasets[data["name"]]}
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(spec)
    return spec
