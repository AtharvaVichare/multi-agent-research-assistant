from utils.env import ensure_env

ensure_env()

import streamlit as st

from graph import run_research

st.set_page_config(
    page_title="Verified Research",
    page_icon="◆",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif&family=JetBrains+Mono:wght@400;500&display=swap');

.block-container { padding-top: 3rem; max-width: 900px; }

h1 {
  font-family: 'Instrument Serif', Georgia, serif !important;
  font-size: 3rem !important; font-weight: 400 !important;
  letter-spacing: -0.01em; margin-bottom: 0.2rem !important;
}

.eyebrow {
  font-family: 'JetBrains Mono', monospace; font-size: 0.7rem;
  letter-spacing: 0.16em; text-transform: uppercase; color: #5A6577;
  margin-bottom: 2rem;
}

.stTabs [data-baseweb="tab"] {
  font-family: 'JetBrains Mono', monospace; font-size: 0.72rem;
  letter-spacing: 0.1em; text-transform: uppercase;
}

.claim {
  display: flex; gap: 0.9rem; padding: 0.7rem 0 0.7rem 1rem;
  border-left: 3px solid #E3DED6; background: #FFFFFF;
  margin-bottom: 3px; font-size: 0.93rem; line-height: 1.55; color: #1B2432;
}
.claim.ok { border-left-color: #2E6F5E; }
.claim.warn { border-left-color: #A63D40; }
.claim.conflict { border-left-color: #B5761F; }
.claim .mark {
  font-family: 'JetBrains Mono', monospace; font-size: 0.7rem;
  color: #5A6577; min-width: 1.8rem; padding-top: 0.15rem;
}
.conflict-source {
  font-family: 'JetBrains Mono', monospace; font-size: 0.8rem;
  color: #5A6577; padding: 0.2rem 0 0.2rem 3.6rem;
}
.ledger-head {
  font-family: 'JetBrains Mono', monospace; font-size: 0.68rem;
  letter-spacing: 0.14em; text-transform: uppercase; color: #5A6577;
  margin: 1.6rem 0 0.6rem; padding-bottom: 0.35rem; border-bottom: 1px solid #E3DED6;
}
.src {
  background: #FFFFFF; border: 1px solid #E3DED6;
  padding: 1rem 1.2rem; margin-bottom: 0.6rem; color: #1B2432;
}
.src .title { font-weight: 600; font-size: 0.97rem; margin-bottom: 0.35rem; }
.src .meta {
  font-family: 'JetBrains Mono', monospace; font-size: 0.72rem;
  color: #5A6577; display: flex; align-items: center; gap: 0.8rem; margin-bottom: 0.6rem;
}
.pips { display: inline-flex; gap: 3px; }
.pip { width: 13px; height: 4px; background: #E3DED6; }
.pip.on { background: #1B2432; }
.src .snip { font-size: 0.9rem; line-height: 1.6; color: #3A4453; }
.src a { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #1B2432; }

.empty {
  font-family: 'JetBrains Mono', monospace; font-size: 0.8rem;
  color: #5A6577; padding: 1.5rem 0;
}
</style>
""", unsafe_allow_html=True)


def esc(t):
    return str(t).replace("<", "&lt;").replace(">", "&gt;")


# --------------------------------------------
# Header + input
# --------------------------------------------

st.title("Verified Research")
st.markdown('<div class="eyebrow">Plan · Search · Synthesise · Verify</div>', unsafe_allow_html=True)

question = st.text_input(
    "Research question",
    placeholder="How did Alexander the Great die?",
)

col1, col2 = st.columns([1, 3])
with col1:
    iterations = st.number_input("Revisions", 0, 5, 2)

run = st.button("Run research", type="primary")


# --------------------------------------------
# Run + results
# --------------------------------------------

if run and question.strip():

    with st.spinner("Planning, searching, drafting, verifying…"):
        result = run_research(question, max_iterations=iterations)

    v = result.get("verification") or {}
    sources = result.get("processed_results") or []
    supported = v.get("supported_claims") or []
    unsupported = v.get("unsupported_claims") or []
    conflicts = v.get("source_conflicts") or []
    missing = v.get("missing_topics") or []
    conf = v.get("confidence", "Unknown")

    flag_count = len(unsupported) + len(conflicts)

    t1, t2, t3 = st.tabs([
        "Report",
        f"Verification ({flag_count})",
        f"Sources ({len(sources)})",
    ])

    # ---- Report ----
    with t1:
        st.markdown(result.get("report", "_No report generated._"))

    # ---- Verification ----
    with t2:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Confidence", conf)
        m2.metric("Supported", len(supported))
        m3.metric("Unsupported", len(unsupported))
        m4.metric("Contested", len(conflicts))

        st.divider()

        if v.get("system_error"):
            st.error(v["system_error"])

        if unsupported:
            st.markdown('<div class="ledger-head">Not supported by retrieved sources</div>', unsafe_allow_html=True)
            for i, c in enumerate(unsupported, 1):
                st.markdown(
                    f'<div class="claim warn"><span class="mark">{i:02d}</span><span>{esc(c)}</span></div>',
                    unsafe_allow_html=True,
                )

        if conflicts:
            st.markdown('<div class="ledger-head">Sources disagree</div>', unsafe_allow_html=True)
            for i, c in enumerate(conflicts, 1):
                st.markdown(
                    f'<div class="claim conflict"><span class="mark">{i:02d}</span>'
                    f'<span>{esc(c.get("claim", ""))}</span></div>',
                    unsafe_allow_html=True,
                )
                for s in c.get("conflicting_sources", []):
                    st.markdown(
                        f'<div class="conflict-source">↳ {esc(s)}</div>',
                        unsafe_allow_html=True,
                    )

        if missing:
            st.markdown('<div class="ledger-head">Evidence gaps</div>', unsafe_allow_html=True)
            for i, m in enumerate(missing, 1):
                st.markdown(
                    f'<div class="claim conflict"><span class="mark">{i:02d}</span><span>{esc(m)}</span></div>',
                    unsafe_allow_html=True,
                )

        if supported:
            st.markdown('<div class="ledger-head">Traced to sources</div>', unsafe_allow_html=True)
            for i, c in enumerate(supported, 1):
                st.markdown(
                    f'<div class="claim ok"><span class="mark">{i:02d}</span><span>{esc(c)}</span></div>',
                    unsafe_allow_html=True,
                )

        if not any([unsupported, conflicts, missing, supported, v.get("system_error")]):
            st.markdown('<div class="empty">No verification data returned.</div>', unsafe_allow_html=True)

    # ---- Sources ----
    with t3:
        if not sources:
            st.markdown('<div class="empty">No sources retrieved.</div>', unsafe_allow_html=True)

        for i, r in enumerate(sources, 1):
            try:
                rel = int(float(r.get("reliability", 0)))
            except (TypeError, ValueError):
                rel = 0

            pips = "".join(
                f'<span class="pip{" on" if n <= rel else ""}"></span>'
                for n in range(1, 6)
            )

            snippet = esc(r.get("snippet", ""))[:340]

            st.markdown(
                f"""
                <div class="src">
                  <div class="title">{esc(r.get("title", ""))}</div>
                  <div class="meta">
                    <span>{i:02d}</span>
                    <span>{esc(r.get("domain", ""))}</span>
                    <span>{esc(r.get("category", ""))}</span>
                    <span class="pips">{pips}</span>
                  </div>
                  <div class="snip">{snippet}…</div>
                  <div style="margin-top:0.6rem">
                    <a href="{r.get("url", "#")}" target="_blank">Open source ↗</a>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

elif run:
    st.markdown('<div class="empty">Enter a question to begin.</div>', unsafe_allow_html=True)