"""
Simple Streamlit frontend for the Self+Web RAG agent.

Calls the FastAPI backend at http://localhost:8000/query
"""
import streamlit as st
import requests

BACKEND_URL = "http://localhost:8000"

st.set_page_config(page_title="Self+Web RAG", page_icon="🔍", layout="wide")

st.title("🔍 Self+Web RAG Agent")
st.markdown("""
Ask any question. The agent decides whether to:
- Answer from general knowledge (no retrieval needed)
- Search the FAISS vector store (your PDF documents)
- Fall back to Tavily web search if no relevant docs are found
""")

question = st.text_input("Your question:", placeholder="e.g. Who won the Aus vs Zim World T20 match 2026?")

if st.button("Ask") or question:
    if not question:
        st.warning("Please enter a question.")
    else:
        with st.spinner("Thinking..."):
            try:
                resp = requests.post(
                    f"{BACKEND_URL}/query",
                    json={"q": question, "thread_id": "streamlit_user"},
                    timeout=120,
                )
                data = resp.json()

                st.subheader("Answer")
                st.write(data.get("answer", "No answer returned."))

                with st.expander("🔧 Agent Details", expanded=False):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Need Retrieval", str(data.get("need_retrieval", "N/A")))
                    with col2:
                        st.metric("Relevant Docs", str(data.get("relevant_docs_count", "N/A")))
                    with col3:
                        st.metric("Web Query", str(data.get("web_query", "—"))[:50])

                sources = data.get("sources", [])
                if sources:
                    with st.expander(f"📚 Sources ({len(sources)})", expanded=False):
                        for i, src in enumerate(sources, 1):
                            st.markdown(f"**Source {i}:**")
                            st.text(src[:500] + ("..." if len(src) > 500 else ""))
                            st.divider()

                if data.get("error"):
                    st.error(f"Error: {data['error']}")

            except requests.exceptions.ConnectionError:
                st.error(f"Could not connect to backend at {BACKEND_URL}. Make sure the server is running.")
            except Exception as e:
                st.error(f"Error: {e}")
