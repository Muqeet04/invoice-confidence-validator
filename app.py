"""Local invoice inspection and benchmark explorer."""

import json
from datetime import date

import pandas as pd
import streamlit as st

from benchmark import ROOT, by_band, load, summarize
from validator import FIELDS, assess, parse_fields

st.set_page_config(
    page_title="Invoice Confidence Validator", page_icon="🔎", layout="wide"
)
st.html((ROOT / "style.html").read_text())
st.html(
    """<div class="brand"><div class="seal">✓</div><div><b>Invoice Confidence Validator</b><div class="muted">Extraction quality &nbsp; / &nbsp; Field-level review</div></div><div class="local">● &nbsp; No API calls</div></div>"""
)
mode = st.radio(
    "Workspace",
    ["Benchmark", "Inspect a run", "Validate JSON"],
    horizontal=True,
    label_visibility="collapsed",
)
data = load()
received = date(2026, 12, 22)
sample = "enhanced5-2.pdf"


def controls():
    a, b, c = st.columns([2, 1, 1])
    cutoff = a.slider("Review scores below (%)", 0, 100, 80, 1) / 100
    delivery = b.date_input(
        "Receipt date", received if mode != "Validate JSON" else date.today()
    )
    days = c.number_input("Allowed days ahead", 0, 3650, 0)
    return delivery, cutoff, days


def table(obj, opts, simple, known):
    flags, route = assess(obj, *opts, simple)
    records = []
    for k in FIELDS:
        field = obj.get(k, {})
        scores = field.get("score", {})
        row = {"Field": k, "Extracted": field.get("value", "")}
        if known:
            row.update(
                {
                    "Expected": field["expected"],
                    "Match": "Yes" if field["value"] == field["expected"] else "No",
                }
            )
        row.update(
            {
                "Extraction": scores.get("extraction_score"),
                "Grounding": scores.get("grounding_score"),
                "Checks": ", ".join(flags[k]) or "No flag",
            }
        )
        records.append(row)
    count = sum(bool(v) for v in flags.values())
    st.subheader(f"{count} of 8 fields flagged")
    if flags["date"]:
        st.warning("Date • " + " · ".join(flags["date"]))
    st.dataframe(
        pd.DataFrame(records),
        hide_index=True,
        width="stretch",
        column_config={
            x: st.column_config.ProgressColumn(
                x, min_value=0, max_value=1, format="%.2f"
            )
            for x in ["Extraction", "Grounding"]
        },
    )
    st.write("**Handling**  ·  " + route.capitalize())
    st.caption(
        "Corroborated means the amounts balance. Even unflagged fields can be wrong. Verify disputed values against the source."
    )
    payload = {
        "fields": records,
        "handling": route,
        "received": opts[0].isoformat(),
        "cutoff": opts[1],
        "days_ahead": opts[2],
    }
    st.download_button(
        "Download review JSON",
        json.dumps(payload, indent=2),
        "review.json",
        "application/json",
    )


if mode == "Benchmark":
    st.title("How many errors slip through?")
    st.caption(
        "Unsiloed Basic Extract   •   37 runs across 11 synthetic invoices   •   Includes retries and image variants"
    )
    with st.expander("Adjust score threshold and date policy"):
        opts = controls()
    df = pd.DataFrame(summarize(data, *opts))
    errors = df[df.Error]
    hits = int(errors["Score flag"].sum())
    caught = int((errors["Score flag"] | errors["Window flag"]).sum())
    missed = len(errors) - caught
    cards = [
        (
            "Field matches",
            sum(
                v["expected"] == v["value"]
                for obj in data.values()
                for v in obj.values()
            ),
            "of 296 extracted values",
        ),
        ("Incorrect dates", len(errors), "one underlying invoice"),
        (
            "Caught by score",
            f"{hits} / {len(errors)}",
            f"below {opts[1]:.0%} confidence",
        ),
        (
            "With date policy",
            f"{caught} / {len(errors)}",
            f"{missed} missed · {int(((df['Window flag'] | df['Score flag']) & ~df.Error).sum())} false alarms",
        ),
    ]
    st.html(
        '<div class="stats">'
        + "".join(
            f'<div class="tile"><small>{k}</small><strong>{v}</strong><span>{s}</span></div>'
            for k, v, s in cards
        )
        + "</div>"
    )
    left, right = st.columns([1.65, 1])
    with left:
        with st.container(border=True):
            st.subheader("Confidence on incorrect dates")
            st.caption(
                "Each bar represents one extraction of invoice OP-005. The line marks the review threshold."
            )
            bars = ""
            for _, r in errors.sort_values("Score", ascending=False).iterrows():
                color = "#08796f" if r["Score flag"] else "#c74729"
                bars += f"""<div class="bar"><span>{r.File.removesuffix(".pdf")}</span><div class="track"><div style="width:{r.Score * 100}%;background:{color}"></div><i style="left:{opts[1] * 100}%"></i></div><b>{r.Score:.0%}</b></div>"""
            st.html(
                '<div class="plot">'
                + bars
                + '</div><div class="legend"><span>● &nbsp; Flagged by score</span><span>● &nbsp; Missed by score</span></div>'
            )
    with right:
        with st.container(border=True):
            st.html(
                """<div class="eyebrow">CASE STUDY &nbsp; / &nbsp; OP-005</div><h3>Wrong date at 96%</h3><div class="pair">Printed date <b>2026-11-15</b></div><div class="pair">Extracted date <b style="color:#b83b21">2028-11-13</b></div>"""
            )
            st.write(
                "Sharpening the degraded scan still produced an error. Both 150 dpi renders from the original source returned the correct date at 99%."
            )
            st.caption("Select Inspect a run to examine enhanced5-2.pdf.")
    st.subheader("Handling charge review")
    st.write(
        f"Score alone flags **{int(df['Handling score flag'].sum())}** runs. The arithmetic rule flags **{int(df['Handling check'].sum())}** for review. All 37 handling charges were correct, so this test cannot estimate missed handling errors."
    )
    st.caption(
        "The date policy was chosen after observing the error. These repeated, related examples cannot establish general calibration or production accuracy."
    )
    with st.expander("Compare confidence with observed matches"):
        field = st.selectbox("Field", ["All fields", *FIELDS], index=2)
        bands = by_band(data, field)
        st.dataframe(
            bands,
            hide_index=True,
            width="stretch",
            column_config={
                k: st.column_config.ProgressColumn(
                    k, min_value=0, max_value=1, format="%.3f"
                )
                for k in ("Mean score", "Observed match rate")
            },
        )
        st.caption(
            "Extraction confidence scores the value. Grounding scores the location of the evidence. Repeated runs count separately. Empty bands are omitted."
        )
    st.caption(
        "Benchmark date checks use extraction confidence and the allowed date window. The individual inspector also highlights uncertain grounding."
    )
    with st.expander("Explore decisions and export"):
        only = st.checkbox("Only incorrect dates")
        view = df[df.Error] if only else df
        st.dataframe(view, hide_index=True, width="stretch")
        st.download_button(
            "Download decision CSV",
            view.to_csv(index=False),
            "decisions.csv",
            "text/csv",
        )
elif mode == "Inspect a run":
    st.title("Inspect a run")
    name = st.selectbox(
        "Saved extraction", sorted(data), index=sorted(data).index(sample)
    )
    with st.expander("Review settings"):
        opts = controls()
    obj = data[name]
    left, right = st.columns([1, 2])
    with left:
        path = ROOT / "data/invoices" / name
        st.image(str(ROOT / "data/previews" / (path.stem + ".png")), width="stretch")
        st.download_button(
            "Download source PDF", path.read_bytes(), name, "application/pdf"
        )
    with right:
        table(obj, opts, True, True)
        with st.expander("Compare handling scores for this invoice"):
            rows = [
                {
                    "File": k,
                    "Value": v["handling"]["value"],
                    "Extraction": v["handling"]["score"]["extraction_score"],
                    "Grounding": v["handling"]["score"]["grounding_score"],
                }
                for k, v in data.items()
                if v["invoice_id"]["expected"] == obj["invoice_id"]["expected"]
            ]
            st.dataframe(rows, hide_index=True)
else:
    st.title("Validate an extraction")
    st.write(
        "Use the eight-field JSON format shown below. Processing happens on the Streamlit server. Use synthetic data here. Run locally for private data."
    )
    example = (ROOT / "data/example.json").read_text()
    st.download_button(
        "Download example JSON", example, "example.json", "application/json"
    )
    upload = st.file_uploader("Upload JSON to replace the example", type=["json"])
    raw = (
        upload.getvalue()
        if upload
        else st.text_area("Paste or edit JSON", example, height=155)
    )
    simple = st.checkbox(
        "I verified one USD product line plus handling, with no tax, discounts or other adjustments."
    )
    opts = controls()
    try:
        obj = parse_fields(raw)
    except ValueError as exc:
        st.error(str(exc))
    else:
        table(obj, opts, simple, False)
