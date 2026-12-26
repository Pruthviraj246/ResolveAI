import json
import os
from collections import Counter

import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="ResolveAI · Incident lab", layout="wide", page_icon="◈")
st.markdown(
    """<style>
.block-container {max-width:1200px;padding-top:3.5rem}
[data-testid=stMetric]{background:linear-gradient(120deg,#162538,#121b29);border:1px solid #28364a;border-radius:14px;padding:16px}
h1,h2,h3{letter-spacing:-.035em}
.eyebrow{font:600 12px monospace;color:#51deca;letter-spacing:2px}
</style>""",
    unsafe_allow_html=True,
)


def request(path, body=None):
    try:
        r = httpx.request(
            "POST" if body is not None else "GET",
            os.getenv("RESOLVE_API", "http://127.0.0.1:8710") + path,
            json=body,
            timeout=650,
            trust_env=False,
        )
        if r.status_code == 404 and path.startswith("/evaluations"):
            return None
        r.raise_for_status()
        return r.json()
    except httpx.HTTPError as exc:
        st.error(
            f"API unavailable or request failed ({type(exc).__name__}). Check the server and refresh."
        )
        st.stop()


def go(page, key=None):
    st.session_state.page = page
    if key:
        st.session_state.active = key


def metrics(items):
    for col, (label, value) in zip(st.columns(len(items)), items.items()):
        col.metric(label, value)


def pct(v):
    return f"{v:.1%}"


pages = [
    "Overview",
    "New investigation",
    "Workspace",
    "Resolution",
    "Knowledge base",
    "Evaluation",
]
if "pending" in st.session_state:
    go(pages[2], st.session_state.pop("pending"))
with st.sidebar:
    st.title("◈ ResolveAI")
    st.caption("ORDER SERVICE   /   INCIDENT LAB")
    st.radio("Navigation", pages, key="page", label_visibility="collapsed")
    st.divider()
    st.caption("Synthetic data only · No production writes")
    st.button("Refresh", icon=":material/refresh:")
page = st.session_state.page
st.markdown(
    f'<div class="eyebrow">PARCEL &nbsp; / &nbsp; OPS &nbsp; / &nbsp; 0{pages.index(page) + 1}</div>',
    unsafe_allow_html=True,
)
st.title(page)
if page == "Overview":
    rows = request("/incidents")
    counts = Counter(r["status"] for r in rows)
    result = request("/evaluations")
    metrics(
        {
            "Investigations": len(rows),
            "Awaiting review": counts["review"],
            "Approved": counts["approved"],
            "Offline accuracy": pct(result["metrics"]["correct"]) if result else "—",
        }
    )
    st.subheader("Incident queue")
    st.caption(
        "Latest 100 cases · "
        + "   /   ".join(f"{k.upper()}  {v}" for k, v in counts.items())
    )
    st.button("New investigation", type="primary", on_click=go, args=(pages[1],))
    for r in rows:
        with st.container(border=True):
            a, b, c = st.columns([6, 2, 1])
            a.text(r["ticket"][:110])
            b.caption(r["status"].upper() + " · " + r["mode"])
            c.button("Open", key=r["id"], on_click=go, args=(pages[2], r["id"]))
    if not rows:
        st.info("Choose a simulated failure to populate this queue.")
elif page == pages[1]:
    tickets = request("/scenarios")
    case = st.selectbox(
        "Replay fixture",
        range(1, len(tickets) + 1),
        format_func=lambda n: f"{n:02}  /  {tickets[n - 1]}",
    )
    ticket = st.text_area(
        "Support ticket", tickets[case - 1], key=f"ticket{case}", max_chars=3000
    )
    mode = st.radio("Investigator", ["offline", "llm"], horizontal=True)
    st.caption(
        "Offline uses deterministic rules. LLM sends synthetic evidence to the configured provider. The selected fixture controls the failure."
    )
    if st.button("Start investigation", type="primary", disabled=not ticket.strip()):
        key = request("/incidents", dict(case=case, ticket=ticket, mode=mode))["id"]
        with st.spinner("Replaying request and checking evidence…"):
            request(f"/incidents/{key}/execute", {})
        st.session_state.pending = key
        st.rerun()
elif page in pages[2:4]:
    rows = {r["id"]: r for r in request("/incidents")}
    if not rows:
        st.info("Start an investigation to review evidence.")
        st.stop()
    if st.session_state.get("active") not in rows:
        st.session_state.active = next(iter(rows))
    key = st.selectbox(
        "Incident",
        list(rows),
        key="active",
        format_func=lambda k: k[:8] + " · " + rows[k]["ticket"][:72],
    )
    r = rows[key]
    h = r["hypothesis"]
    st.caption(
        "  /  ".join([r["status"].upper(), r["mode"], r["category"], *r["stages"][-1:]])
    )
    st.text(r["ticket"])
    for message in r["missing"]:
        st.warning(message)
    if h:
        with st.container(border=True):
            st.caption("HYPOTHESIS   /   " + h["confidence"].upper())
            st.subheader(h["cause"])
            st.write(h["proposal"])
            st.caption(h["source"] + " · " + ", ".join(h["references"]))
    if r["validation"]:
        v = r["validation"]
        metrics(
            {
                "Before": str(v["before"]["status"] or "Timeout"),
                "After": str(v["after"]["status"] or "Timeout"),
                "Sandbox": "Passed" if v["passed"] else "Failed",
            }
        )
    if page == pages[2]:
        st.button("Review resolution", type="primary", on_click=go, args=(pages[3],))
        st.write(" → ".join(r["stages"]))
        st.dataframe(r["trace"], hide_index=True, width="stretch")
        for name, data in r["evidence"].items():
            with st.expander(name.upper()):
                st.json(data)
    else:
        if r["status"] == "review":
            st.caption(
                "Approval adds this resolution to local search. No production changes."
            )
            a, b = st.columns(2)
            for col, label, flag in [(a, "Approve", True), (b, "Reject", False)]:
                if col.button(label, type="primary" if flag else "secondary"):
                    request(f"/incidents/{key}/decision", {"approve": flag})
                    st.rerun()
        st.json(r["validation"], expanded=False)
        st.text(r["report"])
        st.download_button(
            "Export incident JSON",
            json.dumps(r, indent=2),
            key + ".json",
            "application/json",
        )
elif page == pages[4]:
    q = st.text_input(
        "Search runbooks and approved incidents", "inventory", max_chars=200
    )
    if q.strip():
        for d in request("/knowledge?" + str(httpx.QueryParams(q=q))):
            with st.expander(d["source"], expanded=True):
                st.json(d)
    st.subheader("Verified resolutions")
    history = request("/history")
    if not history:
        st.caption("No approved resolutions yet.")
    for item in history:
        st.write(item["source"], item["text"])
else:
    mode = st.radio("Benchmark", ["offline", "llm"], horizontal=True)
    if mode == "llm":
        st.warning("This run can incur provider charges.")
    path = "/evaluations?mode=" + mode
    if st.button("Run evaluation", type="primary"):
        with st.spinner("Running 13 isolated scenarios…"):
            request(path, {})
    result = request(path)
    if result:
        m = result["metrics"]
        metrics(
            {
                "Root cause": pct(m["correct"]),
                "Evidence": pct(m["relevant"]),
                "Sandbox": pct(m["validated"]),
                "Mean latency": f"{m['mean_ms']} ms",
            }
        )
        st.caption(
            f"Tool success {pct(m['tools'])} · Unsupported {pct(m['unsupported'])} · Correct escalation {pct(m['escalation'])} · Tokens {m['tokens'] or '—'}"
        )
        st.dataframe(result["rows"], hide_index=True, width="stretch")
        for row in result["rows"]:
            if not row["success"]:
                st.error(f"Case {row['case']} · {row['analysis']}")
    else:
        st.info("No results yet for this mode.")
