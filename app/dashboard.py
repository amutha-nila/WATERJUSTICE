from pathlib import Path
import sys
import streamlit as st
import pandas as pd
import plotly.express as px

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from waterjustice.data import (data_status, load_stations, station_daily,
                               daily_calendar_series, quality_report, load_community_registry)
from waterjustice.forecasting import train_evaluate, recursive_forecast
from waterjustice.requirements import estimate_domestic_requirement
from waterjustice.allocation import max_min_allocation
from waterjustice.network import load_verified_connections, build_graph
from waterjustice.retrieval import search_documents
from waterjustice.nwdp_telemetry import freshness as nwdp_freshness, observations as nwdp_observations
from waterjustice.imd import status as imd_status, observations as imd_observations

st.set_page_config(page_title="WATERJUSTICE", page_icon="💧", layout="wide")
st.title("💧 WATERJUSTICE")
st.caption("Tamil Nadu water availability intelligence and equitable allocation decision support | Research prototype")
status = data_status()

with st.sidebar:
    st.header("Navigation")
    page = st.radio("Choose module", [
        "Overview", "Tamil Nadu scheme & community registry", "CWC station explorer",
        "Discharge forecasting", "Community requirement & allocation",
        "Verified resource network", "NWDP telemetry rainfall", "IMD official API",
        "Official evidence retrieval"
    ])
    st.divider()
    st.caption("Outputs are analytical decision support, not official water-release or allocation orders.")

if page == "Overview":
    st.subheader("Project status and data provenance")
    a,b,c = st.columns(3)
    a.metric("CWC station metadata", "Downloaded" if status["stations_exists"] else "Not downloaded")
    b.metric("CWC daily observations", "Downloaded" if status["daily_exists"] else "Not downloaded")
    c.metric("Documented Erode scheme groups", len(load_community_registry()))
    st.markdown("### What the system actually does")
    st.markdown("- Analyses observed CWC hydrological time series and evaluates a calendar-aware forecasting model.\n- Calculates norm-based estimated domestic requirements from population inputs.\n- Optimises fair allocation scenarios for named, government-documented Erode scheme coverage groups.\n- Retrieves passages from official documents with page-level source references.")
    st.info("The Erode registry contains real names and scheme coverage groups transcribed from the Erode District Disaster Management Plan 2025–2026. It does not contain complete individual habitation lists or current population values.")
    st.markdown("### Data limitations displayed honestly")
    st.write("- Scheme design supply is not current allocatable supply.\n- The named coverage groups are not proof of each household's delivery volume.\n- Population must be joined using an exact documented coverage ID; no guessed matching.\n- The CWC dataset is downloaded from a third-party compilation of CWC observations, not a live API.")
    st.markdown("### First run")
    st.code("python scripts/download_data.py\nstreamlit run app/dashboard.py", language="bash")

elif page == "Tamil Nadu scheme & community registry":
    st.subheader("Government-documented Erode CWSS coverage")
    st.caption("These are actual named scheme coverage groups extracted from Erode District Disaster Management Plan 2025–2026, printed pages 176–179. They are not fabricated A/B/C placeholders.")
    registry = load_community_registry()
    show_cols = ["community_label", "scheme_name", "union", "habitation_count", "water_source", "design_supply_mld", "evidence_location", "verification_status"]
    st.dataframe(registry[show_cols], use_container_width=True, hide_index=True)
    st.warning("Reported design supply is shown for context only. It must NOT be used as present allocatable supply. Population and per-community delivered volumes are not included in this source.")
    for row in registry.itertuples(index=False):
        with st.expander(row.community_label):
            st.write(f"**Scheme:** {row.scheme_name}")
            st.write(f"**Water source:** {row.water_source}")
            st.write(f"**Reported design supply:** {row.design_supply_mld:.2f} MLD (not current allocatable supply)")
            st.write(f"**Evidence:** {row.source_document}, {row.evidence_location}")
            st.write(row.evidence_text)
            st.markdown(f"[Open official Erode District report]({row.source_url})")
    st.download_button("Download named scheme registry CSV", registry.to_csv(index=False).encode("utf-8"), file_name="tamil_nadu_scheme_coverage.csv", mime="text/csv")

elif page == "CWC station explorer":
    st.subheader("CWC station explorer")
    if not status["stations_exists"]:
        st.warning("Station metadata missing. Run `python scripts/download_data.py`.")
    else:
        stations = load_stations()
        query = st.text_input("Search station name, code, river or metadata", "")
        filtered = stations[stations.astype(str).apply(lambda col: col.str.contains(query, case=False, na=False)).any(axis=1)] if query else stations
        st.write(f"{len(filtered):,} matching stations")
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        st.warning("A text match for Cauvery is not proof of basin membership. Confirm station coordinates and official basin metadata before selecting it for a Cauvery-specific analysis.")

elif page == "Discharge forecasting":
    st.subheader("Calendar-aware river discharge forecasting")
    if not (status["stations_exists"] and status["daily_exists"]):
        st.warning("Download the CWC-derived dataset first using `python scripts/download_data.py`.")
    else:
        stations = load_stations()
        labels = {}
        for _, row in stations.iterrows():
            code = str(row["station_code"])
            labels[code] = f"{row.get('name', 'Unknown')} | {code} | {row.get('type', 'unknown')}"
        codes = list(labels)
        selected = st.selectbox("Select station", codes, format_func=lambda code: labels[code])
        horizon = st.slider("Forecast horizon (days)", 1, 14, 7)
        try:
            obs, raw_quality = station_daily(selected, "discharge")
            if obs.empty:
                st.warning("No usable discharge observations for this station.")
            else:
                series = daily_calendar_series(obs)
                q = quality_report(series)
                unit = raw_quality.get("units", ["Check source metadata"])
                st.caption(f"Unit: {', '.join(unit)} | Period: {q.get('start_date')} to {q.get('end_date')}")
                m1,m2,m3,m4 = st.columns(4)
                m1.metric("Observed days", f"{q['observed_days']:,}")
                m2.metric("Missing calendar days", f"{q['missing_days']:,}")
                m3.metric("Calendar coverage", f"{q['coverage_pct']:.1f}%")
                m4.metric("Duplicate days aggregated", raw_quality.get("duplicate_days", 0))
                with st.expander("Data-quality diagnostics"):
                    st.json({**raw_quality, **q})
                    st.write("Missing days remain missing. Lag-1 means the previous calendar day, not the previous available record. No interpolation is applied.")
                    st.write(f"Potential IQR outlier days (review only; not auto-deleted): {q['iqr_outlier_days']}")
                chart = pd.DataFrame({"date": series.index, "discharge": series.values})
                st.plotly_chart(px.line(chart, x="date", y="discharge", title="Observed daily discharge (gaps preserved)"), use_container_width=True)
                if st.button("Train, evaluate and forecast", type="primary"):
                    with st.spinner("Training chronological model and comparing baselines..."):
                        try:
                            model, metrics, evaluation = train_evaluate(series)
                            st.markdown("#### Chronological holdout evaluation")
                            x1,x2,x3,x4 = st.columns(4)
                            x1.metric("Random Forest MAE", f"{metrics['model_mae']:.3f}")
                            x2.metric("Persistence MAE", f"{metrics['persistence_mae']:.3f}")
                            x3.metric("7-day seasonal MAE", f"{metrics['seasonal_7day_mae']:.3f}")
                            x4.metric("Holdout rows", metrics["n_test"])
                            st.json(metrics)
                            st.plotly_chart(px.line(evaluation, x="date", y=["actual", "random_forest", "persistence_lag_1", "seasonal_naive_lag_7"], title="Holdout: model vs two baselines"), use_container_width=True)
                            if metrics["beats_persistence_mae"] and metrics["beats_weekly_seasonal_mae"]:
                                st.success("The model beat both baselines on this station's holdout. This is station-specific evidence only.")
                            elif metrics["beats_persistence_mae"]:
                                st.warning("The model beat persistence but not the 7-day seasonal baseline. Do not claim it is the best model.")
                            else:
                                st.warning("The model did not beat persistence. Report this honestly; do not present it as an improvement.")
                            try:
                                forecast = recursive_forecast(series, model, horizon)
                                st.markdown("#### Recursive forecast")
                                st.dataframe(forecast, use_container_width=True, hide_index=True)
                                st.plotly_chart(px.line(forecast, x="date", y="forecast", title="Forecast output (not official CWC forecast)"), use_container_width=True)
                            except ValueError as exc:
                                st.warning(f"Forecast withheld: {exc}")
                            st.caption("Holdout is one-step-ahead rolling evaluation using observed historical lags. Recursive future forecasts are a separate task and can accumulate error.")
                        except Exception as exc:
                            st.error(str(exc))
        except Exception as exc:
            st.error(f"Could not load station: {exc}")

elif page == "Community requirement & allocation":
    st.subheader("Named-community requirement and fair allocation scenario")
    st.warning("This page uses actual named government-documented scheme coverage groups. Their population is not supplied in the source document, so you must enter independently sourced population values. The allocation remains a scenario until actual allocatable supply and physical constraints are verified.")
    registry = load_community_registry()
    options = {r.coverage_id: r.community_label for r in registry.itertuples(index=False)}
    selected_ids = st.multiselect("Choose documented scheme coverage groups", list(options), format_func=lambda x: options[x])
    lpcd = st.number_input("Applicable planning norm (L/person/day)", min_value=1.0, max_value=500.0, value=55.0, step=1.0)
    ref_year = st.number_input("Population reference year", min_value=1900, max_value=2100, value=2011, step=1)
    st.caption("55 LPCD is a rural service-level benchmark where applicable; verify the correct standard for each selected community. This produces estimated requirement, not observed demand.")
    populations = []
    names = []
    if selected_ids:
        st.markdown("#### Population inputs — enter only values with a traceable source")
        for cid in selected_ids:
            row = registry.loc[registry.coverage_id == cid].iloc[0]
            with st.container(border=True):
                st.write(f"**{row.community_label}**")
                st.caption(f"{row.scheme_name} | {row.habitation_count} rural habitations in the documented coverage description")
                pop = st.number_input(f"Population for this coverage group — {row.community_label}", min_value=0, value=0, step=100, key=f"pop_{cid}")
                populations.append(float(pop)); names.append(row.community_label)
    st.divider()
    supply = st.number_input("Verified allocatable supply (litres/day) — enter 0 until independently established", min_value=0.0, value=0.0, step=1000.0)
    st.caption("Do not convert reported MLD design capacity or river discharge directly into allocatable supply. Supply must account for source availability, existing commitments, environmental requirements, treatment and transmission limits.")
    if st.button("Calculate requirements and run allocation scenario", type="primary", disabled=not selected_ids):
        if any(p <= 0 for p in populations):
            st.error("Enter a positive, independently sourced population for every selected coverage group. No default population is fabricated.")
        elif supply <= 0:
            st.error("Enter a verified allocatable supply greater than zero. If it is unknown, do not run an allocation result.")
        else:
            reqs = [estimate_domestic_requirement(p, lpcd) for p in populations]
            st.markdown("#### Estimated requirements")
            req_df = pd.DataFrame({"community": names, "population": populations, "population_reference_year": int(ref_year), "planning_lpcd": lpcd, "estimated_requirement_lpd": reqs})
            st.dataframe(req_df, use_container_width=True, hide_index=True)
            result = max_min_allocation(names, reqs, supply)
            st.markdown("#### Proposed scenario allocation")
            a,b,c = st.columns(3)
            a.metric("Minimum satisfaction", f"{result['minimum_satisfaction']:.1%}")
            b.metric("Jain fairness index", f"{result['jain_fairness']:.4f}")
            c.metric("Gini inequality", f"{result['gini_inequality']:.4f}")
            st.dataframe(pd.DataFrame(result["rows"]), use_container_width=True, hide_index=True)
            st.warning(result["warning"])

elif page == "Verified resource network":
    st.subheader("Evidence-backed resource network")
    template = ROOT / "data" / "inputs" / "verified_connections_template.csv"
    st.caption("The bundled registry contains documented scheme coverage, not a complete engineering graph. Only imported connections with an HTTPS source and verification status 'verified' are accepted.")
    upload = st.file_uploader("Upload verified connection CSV", type=["csv"])
    if upload:
        temp = ROOT / "data" / "inputs" / "uploaded_connections.csv"; temp.write_bytes(upload.getvalue()); path = temp
    else: path = template
    try:
        connections = load_verified_connections(path)
        st.metric("Evidence-verified edges loaded", len(connections))
        if len(connections):
            st.dataframe(connections, use_container_width=True, hide_index=True)
            graph = build_graph(connections)
            st.write(f"Graph nodes: {graph.number_of_nodes()} | Directed edges: {graph.number_of_edges()}")
        else:
            st.info("No complete source-to-community engineering links have been imported. The graph remains empty rather than guessing connections.")
    except Exception as exc: st.error(str(exc))
    st.download_button("Download connection template", template.read_bytes(), file_name=template.name, mime="text/csv")

elif page == "NWDP telemetry rainfall":
    st.subheader("NWDP/NWIC Erode telemetry rainfall")
    st.caption("Official public NWDP Tamil Nadu telemetry rainfall; hourly observations are kept separate from manual/daily rainfall.")
    try:
        status = nwdp_freshness()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Freshness", status["status"])
        c2.metric("Newest observation (UTC)", status["newest_observation"] or "Unavailable")
        c3.metric("Lag (hours)", status["lag_hours"] if status["lag_hours"] is not None else "Unavailable")
        c4.metric("Stored records", status["record_count"])
        if status["status"] == "STALE":
            st.warning("Observations are stale; do not represent as live.")
        elif status["status"] == "UNAVAILABLE":
            st.warning("No NWDP telemetry observations are stored.")
        rows = nwdp_observations(limit=500)
        if rows:
            df = pd.DataFrame(rows)
            show = df[["station_name", "observation_time_utc", "source_timezone", "source_observation_time", "value", "unit", "retrieval_time_utc"]]
            st.dataframe(show, use_container_width=True, hide_index=True)
            chart = df.rename(columns={"value": "Rainfall (mm)", "observation_time_utc": "Observation (UTC)"})
            st.plotly_chart(px.line(chart, x="Observation (UTC)", y="Rainfall (mm)", color="station_name", title="NWDP telemetry rainfall observations"), use_container_width=True)
        else:
            st.info("No observations stored. Run the NWDP ingestion endpoint or script.")
    except Exception as exc:
        st.error(f"NWDP telemetry data unavailable: {exc}")

elif page == "IMD official API":
    st.subheader("IMD official API")
    st.caption("Official IMD API access is separate from NWDP telemetry rainfall.")
    try:
        status = imd_status()
        c1,c2,c3 = st.columns(3)
        c1.metric("Access", status["access_status"])
        c2.metric("Data status", status["status"])
        c3.metric("Stored observations", status["record_count"])
        if status["access_status"] == "BLOCKED":
            st.warning("IMD API credentials/access are unavailable. Official API probes returned HTTP 401; no live or mock observations are displayed.")
        rows = imd_observations(limit=500)
        if rows:
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("No verified IMD observations are stored.")
    except Exception as exc:
        st.error(f"IMD status unavailable: {exc}")

elif page == "Official evidence retrieval":
    st.subheader("Hybrid retrieval over official water documents")
    folder = ROOT / "data" / "documents"
    st.write("Add official PDF or TXT files to `data/documents`.")
    query = st.text_input("Ask a question or enter search terms")
    if st.button("Retrieve evidence"):
        if not query.strip(): st.warning("Enter a query.")
        else:
            results = search_documents(folder, query)
            if not results: st.info("No relevant passages found. Add source documents first.")
            for item in results:
                with st.expander(f"{item['source']} | page {item['page']} | hybrid score {item['score']:.3f}"):
                    st.write(item["text"])
                    st.caption(f"Page {item['page']}; chunk {item['chunk']}; {item['retrieval_method']}. Retrieval score is not factual confidence.")
    st.caption("This is hybrid evidence retrieval (TF-IDF + BM25). It does not yet generate LLM answers. Always inspect the cited source passage.")
