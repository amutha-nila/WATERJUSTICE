from __future__ import annotations

from pathlib import Path
import pandas as pd
import networkx as nx


def load_verified_connections(path: Path):
    df = pd.read_csv(path)
    required = {"source_id", "target_id", "verification_status"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Connection registry missing columns: {sorted(missing)}")
    if df.empty:
        return df
    df = df[df["verification_status"].astype(str).str.lower().eq("verified")]
    url_column = "source_url" if "source_url" in df else "evidence_url"
    if url_column not in df:
        raise ValueError("Connection registry missing evidence URL.")
    valid_url = df[url_column].astype(str).str.startswith("https://")
    return df[valid_url].copy()


def build_graph(connections: pd.DataFrame):
    graph = nx.DiGraph()
    if connections is None or connections.empty:
        return graph
    for row in connections.itertuples(index=False):
        source_name = getattr(row, "source_name", row.source_id)
        target_name = getattr(row, "target_name", row.target_id)
        relation = getattr(row, "relation", getattr(row, "connection_type", "documented"))
        graph.add_node(row.source_id, name=source_name)
        graph.add_node(row.target_id, name=target_name)
        graph.add_edge(row.source_id, row.target_id, relation=relation)
    return graph
