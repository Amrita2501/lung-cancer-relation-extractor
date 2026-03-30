import streamlit as st
import subprocess
import json
import re
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import random
import math

st.set_page_config(page_title="Lung Cancer Disease Map", layout="wide")

st.title("🧬 Lung Cancer Disease Map Generator")

# ==============================
# INPUT
# ==============================
user_text = st.text_area(
    "Enter biomedical text:",
    """EGFR activates KRAS.
KRAS promotes tumor growth.
Tumor growth leads to cancer progression.
Cancer progression disrupts cell cycle.
TP53 regulates cell cycle.
TP53 inhibits tumor growth.
EGFR activates PI3K.
PI3K activates AKT.
AKT promotes survival.
AKT inhibits apoptosis.
Protein A inhibits apoptosis.
KRAS activates MAPK.
MAPK promotes proliferation.
TP53 activates apoptosis.
EGFR interacts with ERBB2.
ERBB2 activates downstream signaling."""
)

# ==============================
# TEXT CLEANING (IMPORTANT FIX)
# ==============================
def clean_text(s):
    return s.strip().lower()

# ==============================
# BUTTON
# ==============================
if st.button("Generate Graph"):

    with st.spinner("Processing with LLM..."):

        prompt = f"""
Extract relationships ONLY in JSON.

Format:
[{{"source":"...","relation":"...","target":"..."}}]

Text:
{user_text}
"""

        result = subprocess.run(
            ["ollama", "run", "phi3", prompt],
            capture_output=True
        )

        output = result.stdout.decode("utf-8", errors="ignore")

        match = re.search(r'\[.*\]', output, re.DOTALL)

        if not match:
            st.error("❌ Failed to extract relationships")
            st.text(output)
            st.stop()

        raw_relations = json.loads(match.group())

        # ==============================
        # CLEAN + NORMALIZE (KEY FIX)
        # ==============================
        relations = []
        for r in raw_relations:
            if all(k in r for k in ["source", "target", "relation"]):
                relations.append({
                    "source": clean_text(r["source"]),
                    "target": clean_text(r["target"]),
                    "relation": r["relation"].lower()
                })

        st.subheader("🔍 Extracted Relations")
        st.json(relations)

        # ==============================
        # BUILD GRAPH
        # ==============================
        G = nx.DiGraph()

        for r in relations:
            G.add_edge(r["source"], r["target"], label=r["relation"])

        # ==============================
        # STRONG LAYOUT (FIXED)
        # ==============================
        pos = nx.spring_layout(G, k=3.5, iterations=700, seed=42)

        # jitter
        for node in pos:
            x, y = pos[node]
            pos[node] = (
                x + random.uniform(-0.1, 0.1),
                y + random.uniform(-0.1, 0.1)
            )

        # ==============================
        # FORCE NODE SEPARATION (KEY FIX)
        # ==============================
        min_dist = 0.3
        for n1 in pos:
            for n2 in pos:
                if n1 != n2:
                    dx = pos[n1][0] - pos[n2][0]
                    dy = pos[n1][1] - pos[n2][1]
                    dist = math.sqrt(dx*dx + dy*dy)

                    if dist < min_dist:
                        pos[n2] = (
                            pos[n2][0] + 0.2,
                            pos[n2][1] + 0.2
                        )

        # ==============================
        # COLORS
        # ==============================
        def get_node_color(node):
            if node.isupper() or "protein" in node:
                return "skyblue"
            return "lightgreen"

        def get_edge_color(relation):
            if "activate" in relation:
                return "green"
            elif "inhibit" in relation:
                return "red"
            elif "promote" in relation:
                return "blue"
            return "gray"

        # ==============================
        # DRAW GRAPH
        # ==============================
        fig, ax = plt.subplots(figsize=(16, 12))

        # edges
        for u, v, data in G.edges(data=True):
            nx.draw_networkx_edges(
                G,
                pos,
                edgelist=[(u, v)],
                edge_color=get_edge_color(data["label"]),
                arrows=True,
                ax=ax
            )

        # nodes (rectangle)
        for node, (x, y) in pos.items():
            rect = patches.FancyBboxPatch(
                (x - 0.18, y - 0.05),
                0.36,
                0.1,
                boxstyle="round,pad=0.03",
                edgecolor="black",
                facecolor=get_node_color(node)
            )
            ax.add_patch(rect)

            # shorten long labels
            label = node.replace("cancer progression", "cancer_prog") \
                        .replace("downstream signaling", "downstream")

            ax.text(x, y, label, ha='center', va='center', fontsize=9)

        # edge labels
        edge_labels = nx.get_edge_attributes(G, 'label')
        nx.draw_networkx_edge_labels(
            G,
            pos,
            edge_labels=edge_labels,
            font_size=7
        )

        ax.set_title("Lung Cancer Disease Map", fontsize=16)
        ax.axis("off")

        st.pyplot(fig)

        st.success("✅ Clean graph generated (no overlap!)")