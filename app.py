import streamlit as st
from dotenv import load_dotenv

from graph import run_research

load_dotenv()

st.set_page_config(page_title="Research Assistant", page_icon="🔎", layout="wide")

st.title("🔎 Multi-Agent Research Assistant")
st.caption("Planner → Search → Report → Critic, with automatic re-research on gaps")

question = st.text_input("Ask a research question:", placeholder="How did Alexander the Great die?")

col1, col2 = st.columns([1, 4])
with col1:
    max_iterations = st.number_input("Max refine iterations", min_value=0, max_value=5, value=2)
with col2:
    run_button = st.button("Run Research", type="primary")

if run_button and question.strip():

    status_placeholder = st.empty()

    with st.spinner("Running multi-agent research pipeline..."):
        status_placeholder.info("🧠 Planning → 🔎 Searching → 📝 Writing → ✅ Verifying...")
        result = run_research(question, max_iterations=max_iterations)

    status_placeholder.empty()

    st.success("Research complete.")

    tab1, tab2, tab3 = st.tabs(["📄 Report", "✅ Verification", "🔗 Sources"])

    with tab1:
        st.markdown(result["report"])

    with tab2:
        v = result["verification"] or {}
        confidence = v.get("confidence", "Unknown")

        badge_color = {"High": "green", "Medium": "orange", "Low": "red"}.get(confidence, "gray")
        st.markdown(f"**Confidence:** :{badge_color}[{confidence}]")

        if v.get("supported_claims"):
            st.markdown("**✅ Supported Claims**")
            for c in v["supported_claims"]:
                st.markdown(f"- {c}")

        if v.get("unsupported_claims"):
            st.markdown("**⚠️ Unsupported Claims**")
            for c in v["unsupported_claims"]:
                st.markdown(f"- {c}")

        if v.get("source_conflicts"):
            st.markdown("**🔀 Source Conflicts**")
            for conflict in v["source_conflicts"]:
                st.markdown(f"- **{conflict.get('claim', '')}**")
                for s in conflict.get("conflicting_sources", []):
                    st.markdown(f"  - {s}")

        if v.get("missing_topics"):
            st.markdown("**❓ Missing Topics**")
            for t in v["missing_topics"]:
                st.markdown(f"- {t}")

    with tab3:
        for r in result["processed_results"]:
            with st.expander(f"{r['title']} — {r['domain']} (Reliability {r['reliability']}/5)"):
                st.write(r["snippet"])
                st.markdown(f"[Open source]({r['url']})")

elif run_button:
    st.warning("Please enter a question first.")