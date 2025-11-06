"""Network topology visualization page."""

import streamlit as st
import pandas as pd
from utils.queries import get_traceroute_data
from utils.network_viz import (
    build_network_graph,
    visualize_network_graph,
    get_hop_sequence,
    compare_paths,
)

st.title("🌐 Network Topology")

# Sidebar filters
st.sidebar.subheader("Filters")
days_back = st.sidebar.slider("Days to analyze", 1, 30, 7)
targets = st.sidebar.multiselect(
    "Targets",
    ["US-East-1", "US-East-2"],
    default=["US-East-1", "US-East-2"],
)
probes = st.sidebar.multiselect(
    "Probes",
    [27588, 61581, 62906],
    default=[27588, 61581, 62906],
)

try:
    # Get traceroute data
    tr_data = get_traceroute_data(days_back=days_back, probe_ids=probes)
    tr_data = tr_data[tr_data["target"].isin(targets)]

    if len(tr_data) == 0:
        st.warning("No traceroute data available for selected filters")
        st.stop()

    # Convert datetime
    tr_data["datetime"] = pd.to_datetime(tr_data["datetime"])

    # Analysis mode selector
    analysis_mode = st.radio(
        "Analysis Mode",
        ["AS-Path Analysis", "Enriched Hop Sequence", "Country Traversal", "Network Graph"],
        horizontal=True,
    )

    if analysis_mode == "AS-Path Analysis":
        st.subheader("AS-Path Analysis")
        st.write("**Shows which ISPs (Autonomous Systems) your traffic traverses**")

        selected_target = st.selectbox(
            "Select Target", tr_data["target"].unique(), key="as_target"
        )

        target_data = tr_data[tr_data["target"] == selected_target]

        # Show recent AS paths
        st.write(f"Showing {min(5, len(target_data))} recent AS paths to {selected_target}")

        for idx, row in target_data.head(5).iterrows():
            as_path = row.get("as_path", [])
            enriched_path = row.get("enriched_path", [])

            try:
                if as_path is not None and len(as_path) > 0:
                    with st.expander(
                        f"Path from Probe {row['probe_id']} - {row['datetime'].strftime('%Y-%m-%d %H:%M:%S')}"
                    ):
                        # Show AS sequence
                        as_sequence = " → ".join([f"AS{asn}" for asn in as_path])
                        st.write(f"**AS Sequence:** {as_sequence}")

                        # Show detailed AS information
                        st.write("**Detailed AS Path:**")

                        # Build AS info from enriched path
                        as_details = {}
                        for hop in enriched_path:
                            if hop and isinstance(hop, list) and len(hop) > 0:
                                hop_data = hop[0]
                                asn = hop_data.get('asn')
                                if asn and asn not in as_details:
                                    as_details[asn] = {
                                        'as_name': hop_data.get('as_name', 'Unknown'),
                                        'country': hop_data.get('country', '??'),
                                        'registry': hop_data.get('registry', '?'),
                                    }

                        # Display AS details table
                        for asn in as_path:
                            if asn in as_details:
                                info = as_details[asn]
                                as_name = info['as_name'] or 'Unknown'
                                country = info['country'] or '??'
                                registry = info['registry'] or '?'
                                st.code(f"AS{asn:6d} | {as_name[:40]:40} | {country:3} | {registry.upper()}")
            except (TypeError, ValueError):
                pass

    elif analysis_mode == "Enriched Hop Sequence":
        st.subheader("Enriched Hop Sequence")
        st.write("**Detailed hop-by-hop path with ISP and geolocation information**")

        selected_target = st.selectbox(
            "Select Target", tr_data["target"].unique(), key="hop_target"
        )

        target_data = tr_data[tr_data["target"] == selected_target]

        st.write(f"Showing {min(5, len(target_data))} recent paths to {selected_target}")

        for idx, row in target_data.head(5).iterrows():
            enriched_path = row.get("enriched_path", [])

            try:
                if enriched_path is not None and len(enriched_path) > 0:
                    with st.expander(
                        f"Path from Probe {row['probe_id']} - {row['datetime'].strftime('%Y-%m-%d %H:%M:%S')}"
                    ):
                        st.write(f"**Total Hops:** {len(enriched_path)}")
                        st.write("**Hop-by-Hop Details:**")

                        prev_asn = None
                        for hop_idx, hop in enumerate(enriched_path, 1):
                            if hop and isinstance(hop, list) and len(hop) > 0:
                                hop_data = hop[0]
                                ip = hop_data.get('ip', 'N/A')
                                asn = hop_data.get('asn')
                                as_name = (hop_data.get('as_name') or 'Unknown')[:40]
                                country = hop_data.get('country', '??')

                                # Highlight AS boundary crossings
                                as_boundary = ""
                                if asn and asn != prev_asn and prev_asn is not None:
                                    as_boundary = " 🔀 AS Boundary"

                                asn_str = f"AS{asn}" if asn else "Private/Unknown"

                                hop_line = f"Hop {hop_idx:2d}: {ip:17} | {asn_str:15} | {as_name:40} | {country:3}{as_boundary}"
                                st.code(hop_line)

                                prev_asn = asn
            except (TypeError, ValueError):
                pass

    elif analysis_mode == "Country Traversal":
        st.subheader("Geographic Path Analysis")
        st.write("**Shows which countries your traffic crosses**")

        selected_target = st.selectbox(
            "Select Target", tr_data["target"].unique(), key="country_target"
        )

        target_data = tr_data[tr_data["target"] == selected_target]

        st.write(f"Showing {min(5, len(target_data))} recent paths to {selected_target}")

        for idx, row in target_data.head(5).iterrows():
            country_path = row.get("country_path", [])
            enriched_path = row.get("enriched_path", [])

            try:
                if country_path is not None and len(country_path) > 0:
                    with st.expander(
                        f"Path from Probe {row['probe_id']} - {row['datetime'].strftime('%Y-%m-%d %H:%M:%S')}"
                    ):
                        # Show country sequence
                        country_sequence = " → ".join(country_path)
                        st.write(f"**Country Traversal:** {country_sequence}")
                        st.write(f"**Countries Crossed:** {len(country_path)}")

                        # Show hops by country
                        st.write("**Hops by Country:**")

                        for country in country_path:
                            st.write(f"\n**{country}:**")

                            # Find all hops in this country
                            country_hops = []
                            for hop in enriched_path:
                                if hop and isinstance(hop, list) and len(hop) > 0:
                                    hop_data = hop[0]
                                    if hop_data.get('country') == country:
                                        asn = hop_data.get('asn')
                                        as_name = (hop_data.get('as_name') or 'Unknown')[:35]
                                        asn_str = f"AS{asn}" if asn else "Private"
                                        country_hops.append(f"  {asn_str:12} - {as_name}")

                            # Deduplicate by ASN
                            for hop_line in sorted(set(country_hops)):
                                st.code(hop_line)
            except (TypeError, ValueError):
                pass

    elif analysis_mode == "Network Graph":
        st.subheader("Network Path Visualization")

        # Select measurement for detailed view
        selected_target = st.selectbox(
            "Select Target", tr_data["target"].unique()
        )

        target_data = tr_data[tr_data["target"] == selected_target]

        # Build combined network from all paths
        all_paths = []
        for idx, row in target_data.iterrows():
            ip_path = row["ip_path"]
            # Handle multiple data types (list, tuple, numpy array, etc)
            try:
                if ip_path is not None and len(ip_path) > 0:
                    all_paths.append(ip_path)
            except (TypeError, AttributeError):
                pass

        if all_paths:
            G = build_network_graph(all_paths)

            col1, col2 = st.columns(2)

            with col1:
                st.metric("Unique Hops", len(G.nodes()))
                st.metric("Connections", len(G.edges()))
                st.metric("Paths Analyzed", len(all_paths))

            with col2:
                avg_hops = target_data["hop_count"].mean()
                st.metric("Avg Hop Count", f"{avg_hops:.1f}")
                hop_range = (
                    target_data["hop_count"].max() - target_data["hop_count"].min()
                )
                st.metric("Hop Variability", int(hop_range))

            # Visualize network
            fig = visualize_network_graph(G, title=f"Network Paths to {selected_target}")
            st.plotly_chart(fig, use_container_width=True)

            # Most common hops
            st.subheader("Hop Sequence Analysis")

            hop_sequences = []
            for idx, row in target_data.iterrows():
                ip_path = row["ip_path"]
                try:
                    if ip_path is not None and len(ip_path) > 0:
                        seq = get_hop_sequence(ip_path)
                        hop_sequences.append(seq)
                except (TypeError, AttributeError):
                    pass

            # Find most common first and last hop
            if hop_sequences:
                first_hops = [seq[0] for seq in hop_sequences if len(seq) > 0]
                last_hops = [seq[-1] for seq in hop_sequences if len(seq) > 0]

                col1, col2 = st.columns(2)

                with col1:
                    st.write("**Most Common First Hop:**")
                    if first_hops:
                        most_common_first = max(set(first_hops), key=first_hops.count)
                        st.code(most_common_first)

                with col2:
                    st.write("**Most Common Last Hop:**")
                    if last_hops:
                        most_common_last = max(set(last_hops), key=last_hops.count)
                        st.code(most_common_last)

        else:
            st.error("No valid traceroute paths found")

    elif analysis_mode == "Hop Sequence":
        st.subheader("Hop Sequence Patterns")

        selected_target = st.selectbox(
            "Select Target", tr_data["target"].unique()
        )

        target_data = tr_data[tr_data["target"] == selected_target]

        # Show representative paths
        st.write(f"Showing {min(5, len(target_data))} recent paths to {selected_target}")

        for idx, row in target_data.head(5).iterrows():
            ip_path = row["ip_path"]
            try:
                if ip_path is not None and len(ip_path) > 0:
                    seq = get_hop_sequence(ip_path)
                    with st.expander(
                        f"Path from Probe {row['probe_id']} - {row['datetime'].strftime('%Y-%m-%d %H:%M:%S')}"
                    ):
                        st.write(f"**Total Hops:** {len(seq)}")
                        st.write("**Hop Sequence:**")

                        # Display as a sequence
                        path_str = " → ".join(seq)
                        st.code(path_str, language="text")
            except (TypeError, AttributeError):
                pass

    elif analysis_mode == "Path Comparison":
        st.subheader("Path Comparison Analysis")

        selected_target = st.selectbox(
            "Select Target", tr_data["target"].unique()
        )

        target_data = tr_data[tr_data["target"] == selected_target].sort_values(
            "datetime", ascending=False
        )

        if len(target_data) >= 2:
            # Get two most recent paths
            path1_row = target_data.iloc[0]
            path2_row = target_data.iloc[1]

            col1, col2 = st.columns(2)

            with col1:
                st.write(
                    f"**Path 1:** {path1_row['datetime'].strftime('%Y-%m-%d %H:%M')}"
                )
                st.write(f"Probe: {path1_row['probe_id']}")

            with col2:
                st.write(
                    f"**Path 2:** {path2_row['datetime'].strftime('%Y-%m-%d %H:%M')}"
                )
                st.write(f"Probe: {path2_row['probe_id']}")

            # Compare paths
            try:
                if (path1_row["ip_path"] is not None and len(path1_row["ip_path"]) > 0 and
                    path2_row["ip_path"] is not None and len(path2_row["ip_path"]) > 0):
                    comparison = compare_paths(
                        path1_row["ip_path"],
                        path2_row["ip_path"],
                        label1="Recent",
                        label2="Previous",
                    )

                    col1, col2, col3, col4 = st.columns(4)

                    with col1:
                        st.metric("Hops (Path 1)", comparison["path1_ips"])

                    with col2:
                        st.metric("Hops (Path 2)", comparison["path2_ips"])

                    with col3:
                        st.metric("Common Hops", comparison["common_ips"])

                    with col4:
                        similarity = comparison["path_similar"] * 100
                        st.metric("Path Similarity", f"{similarity:.1f}%")

                    # Show differences
                    if comparison["only_in_path1"]:
                        st.write("**Only in Path 1:**")
                        for ip in sorted(comparison["only_in_path1"]):
                            st.code(ip)

                    if comparison["only_in_path2"]:
                        st.write("**Only in Path 2:**")
                        for ip in sorted(comparison["only_in_path2"]):
                            st.code(ip)
            except (TypeError, AttributeError):
                pass

        else:
            st.info("Need at least 2 measurements to compare paths")

except Exception as e:
    st.error(f"Error loading traceroute data: {e}")
    import traceback

    st.write(traceback.format_exc())
