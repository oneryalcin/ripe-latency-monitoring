"""Network visualization helpers for traceroute paths."""

import networkx as nx
import plotly.graph_objects as go
from typing import List, Dict


def build_network_graph(ip_paths: List[List[str]], path_metadata: Dict = None) -> nx.DiGraph:
    """Build a directed graph from IP paths.

    Args:
        ip_paths: List of IP hop paths, e.g., [['10.0.0.1', '10.0.0.2'], ...]
        path_metadata: Optional metadata about the path

    Returns:
        NetworkX DiGraph with nodes and edges
    """
    G = nx.DiGraph()

    # Add edges from path
    for path_idx, path in enumerate(ip_paths):
        # Flatten and filter out None values
        valid_ips = []
        for hop in path:
            # Handle nested arrays (numpy or list)
            try:
                # If hop is iterable (array/list), get first non-None value
                if hasattr(hop, '__iter__') and not isinstance(hop, str):
                    for ip in hop:
                        if ip is not None and str(ip).strip():
                            valid_ips.append(str(ip))
                            break
                elif hop is not None and str(hop).strip():
                    valid_ips.append(str(hop))
            except (TypeError, AttributeError):
                pass

        if len(valid_ips) > 0:
            # Add node for each IP with metadata
            for ip in valid_ips:
                if ip not in G:
                    G.add_node(ip, type="router")

            # Add edges between sequential IPs
            for i in range(len(valid_ips) - 1):
                source = valid_ips[i]
                target = valid_ips[i + 1]
                # Increase weight if edge already exists
                if G.has_edge(source, target):
                    G[source][target]["weight"] += 1
                else:
                    G.add_edge(source, target, weight=1)

    return G


def visualize_network_graph(G: nx.DiGraph, title="Network Path") -> go.Figure:
    """Create interactive Plotly visualization of network graph.

    Args:
        G: NetworkX DiGraph
        title: Title for the visualization

    Returns:
        Plotly Figure object
    """
    # Use spring layout for positioning
    pos = nx.spring_layout(G, k=2, iterations=50, seed=42)

    # Extract edges
    edge_x = []
    edge_y = []
    edge_weights = []

    for edge in G.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])
        edge_weights.append(G[edge[0]][edge[1]].get("weight", 1))

    # Create edge trace
    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        mode="lines",
        line=dict(width=1, color="rgba(100,100,100,0.5)"),
        hoverinfo="none",
        showlegend=False,
    )

    # Create node trace
    node_x = []
    node_y = []
    node_text = []
    node_color = []

    for node in G.nodes():
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        node_text.append(f"<b>{node}</b><br>Degree: {G.degree(node)}")
        node_color.append(G.degree(node))  # Color by degree

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=[ip.split(".")[-1] for ip in G.nodes()],  # Show last octet
        textposition="top center",
        hovertext=node_text,
        hoverinfo="text",
        marker=dict(
            size=15,
            color=node_color,
            colorscale="Viridis",
            showscale=True,
            colorbar=dict(title="Hop Degree"),
        ),
        showlegend=False,
    )

    # Create figure
    fig = go.Figure(data=[edge_trace, node_trace])

    fig.update_layout(
        title=title,
        showlegend=False,
        hovermode="closest",
        margin=dict(b=20, l=5, r=5, t=40),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        plot_bgcolor="rgba(240,240,240,0.9)",
        height=500,
    )

    return fig


def compare_paths(
    path1: List[List[str]], path2: List[List[str]], label1="Path 1", label2="Path 2"
) -> Dict:
    """Compare two network paths and find differences.

    Returns:
        Dict with comparison metrics
    """

    def get_ips(path):
        """Extract unique IPs from path."""
        ips = set()
        for hop in path:
            try:
                # Handle nested arrays
                if hasattr(hop, '__iter__') and not isinstance(hop, str):
                    for ip in hop:
                        if ip is not None:
                            ip_str = str(ip).strip()
                            if ip_str:
                                ips.add(ip_str)
                else:
                    ip_str = str(hop).strip() if hop is not None else ""
                    if ip_str:
                        ips.add(ip_str)
            except (TypeError, AttributeError):
                pass
        return ips

    ips1 = get_ips(path1)
    ips2 = get_ips(path2)

    return {
        "path1_ips": len(ips1),
        "path2_ips": len(ips2),
        "common_ips": len(ips1 & ips2),
        "only_in_path1": ips1 - ips2,
        "only_in_path2": ips2 - ips1,
        "path_similar": len(ips1 & ips2) / max(len(ips1), len(ips2))
        if max(len(ips1), len(ips2)) > 0
        else 0,
    }


def get_hop_sequence(ip_path: List[List[str]]) -> List[str]:
    """Extract clean hop sequence from IP path data.

    Returns:
        List of unique IPs in order, filtering None values
    """
    hops = []
    for hop_ips in ip_path:
        # Take first response in each hop
        try:
            # Handle both nested arrays and strings
            if hasattr(hop_ips, '__iter__') and not isinstance(hop_ips, str):
                for ip in hop_ips:
                    if ip is not None:
                        ip_str = str(ip).strip()
                        if ip_str and ip_str not in hops:
                            hops.append(ip_str)
                            break
            else:
                ip_str = str(hop_ips).strip() if hop_ips is not None else ""
                if ip_str and ip_str not in hops:
                    hops.append(ip_str)
        except (TypeError, AttributeError):
            pass
    return hops
