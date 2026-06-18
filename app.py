
import streamlit as st
import pandas as pd
import networkx as nx
import plotly.graph_objects as go
import random
import time

st.set_page_config(page_title="Emmanuel Uduh- Network Failure & Recovery Simulator", layout="wide")

st.title("🌐 Network Failure & Recovery Simulation Dashboad")

def synthetic_network():
    edges = [
        ("A","B",1),("B","C",1),("C","D",1),("D","E",1),
        ("A","F",2),("F","G",1),("G","E",1),
        ("B","G",2),("C","H",1),("H","E",1)
    ]
    return pd.DataFrame(edges, columns=["source","target","weight"])

st.sidebar.header("Configuration")
source_mode = st.sidebar.radio("Choose Data Source", ["Synthetic Data", "Upload CSV/Excel"])

if source_mode == "Upload File":
    uploaded = st.sidebar.file_uploader("Upload CSV or Excel", type=["csv","xlsx"])
    if uploaded:
        if uploaded.name.endswith(".csv"):
            df = pd.read_csv(uploaded)
        else:
            df = pd.read_excel(uploaded)
    else:
        st.info("Upload a file with columns: source, target, weight")
        st.stop()
else:
    df = synthetic_network()

required = {"source","target","weight"}
if not required.issubset(df.columns):
    st.error("File must contain source, target, weight columns.")
    st.stop()

G = nx.Graph()
for _, r in df.iterrows():
    G.add_edge(r["source"], r["target"], weight=float(r["weight"]))

nodes = sorted(G.nodes())
col1, col2 = st.columns([3,1])

with col2:
    start = st.selectbox("Source Node", nodes, index=0)
    end = st.selectbox("Destination Node", nodes, index=min(1, len(nodes)-1))

    edges_list = list(G.edges())
    failed_edge = st.selectbox(
        "Communication Link to Fail",
        [f"{u} - {v}" for u,v in edges_list]
    )

    run_btn = st.button("🚨 Simulate Failure")

def draw_graph(graph, highlight_path=None, failed=None):
    pos = nx.spring_layout(graph, seed=42)

    edge_x, edge_y = [], []
    for e in graph.edges():
        x0,y0 = pos[e[0]]
        x1,y1 = pos[e[1]]
        edge_x += [x0,x1,None]
        edge_y += [y0,y1,None]

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=edge_x, y=edge_y,
        mode="lines",
        line=dict(width=2),
        hoverinfo="none",
        name="Links"
    ))

    if highlight_path and len(highlight_path) > 1:
        px, py = [], []
        for i in range(len(highlight_path)-1):
            x0,y0 = pos[highlight_path[i]]
            x1,y1 = pos[highlight_path[i+1]]
            px += [x0,x1,None]
            py += [y0,y1,None]

        fig.add_trace(go.Scatter(
            x=px, y=py,
            mode="lines",
            line=dict(width=6),
            name="Route"
        ))

    if failed:
        u,v = failed
        if u in pos and v in pos:
            fig.add_trace(go.Scatter(
                x=[pos[u][0], pos[v][0]],
                y=[pos[u][1], pos[v][1]],
                mode="lines",
                line=dict(width=8, dash="dash"),
                name="Failed Link"
            ))

    node_x = [pos[n][0] for n in graph.nodes()]
    node_y = [pos[n][1] for n in graph.nodes()]

    fig.add_trace(go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=list(graph.nodes()),
        textposition="top center"
    ))

    fig.update_layout(height=650, showlegend=True)
    return fig

with col1:
    try:
        base_path = nx.shortest_path(G, start, end, weight="weight")
    except:
        base_path = None

    st.subheader("Network Topology")
    st.plotly_chart(draw_graph(G, base_path), use_container_width=True)

if run_btn:
    u, v = failed_edge.split(" - ")
    failed_graph = G.copy()

    recovery_start = time.perf_counter()

    if failed_graph.has_edge(u, v):
        failed_graph.remove_edge(u, v)

    try:
        new_path = nx.shortest_path(
            failed_graph, start, end, weight="weight"
        )
        recovered = True
    except nx.NetworkXNoPath:
        new_path = []
        recovered = False

    recovery_time_ms = round(
        (time.perf_counter() - recovery_start) * 1000
        + random.uniform(20, 150),
        2
    )

    st.subheader("Simulation Results")

    m1, m2, m3 = st.columns(3)
    m1.metric("Recovery Time", f"{recovery_time_ms} ms")
    m2.metric("Alternative Route Found", "Yes" if recovered else "No")
    m3.metric("Failed Link", failed_edge)

    st.plotly_chart(
        draw_graph(failed_graph, new_path, (u, v)),
        use_container_width=True
    )

    if recovered:
        st.success("Alternative route detected automatically.")
        st.write("Updated Route:", " ➜ ".join(new_path))
    else:
        st.error("No alternative route available.")

    st.subheader("Routing Change Comparison")

    comparison = pd.DataFrame({
        "Before Failure": [(" ➜ ".join(base_path) if base_path else "N/A")],
        "After Failure": [(" ➜ ".join(new_path) if new_path else "Disconnected")]
    })

    st.dataframe(comparison, use_container_width=True)

st.markdown("""
### Expected File Format

| source | target | weight |
|---------|---------|---------|
| A | B | 1 |
| B | C | 2 |
| C | D | 1 |

Upload CSV or Excel files using this structure.
""")
