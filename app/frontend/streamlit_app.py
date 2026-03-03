"""InboxPilot — Email Deliverability Diagnostic Frontend (MVP)"""

import json
import time
from typing import Any

import httpx
import streamlit as st
import websocket  # websocket-client

API_BASE = "http://localhost:8000"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def score_color(score: int) -> str:
    if score >= 80:
        return "green"
    if score >= 50:
        return "orange"
    return "red"


def badge(label: str, ok: bool) -> str:
    color = "green" if ok else "red"
    symbol = "✓" if ok else "✗"
    return f":{color}[{symbol} {label}]"


def get_health(domain: str) -> dict[str, Any] | None:
    try:
        r = httpx.get(f"{API_BASE}/api/domains/{domain}/health", timeout=15)
        r.raise_for_status()
        body = r.json()
        if body.get("error"):
            st.error(body["error"])
            return None
        return body["data"]
    except httpx.HTTPStatusError as e:
        st.error(f"API error {e.response.status_code}: {e.response.text}")
        return None
    except httpx.RequestError as e:
        st.error(f"Could not reach backend: {e}")
        return None


def get_latest_diagnostic(domain: str) -> dict[str, Any] | None:
    try:
        r = httpx.get(f"{API_BASE}/api/diagnostics/{domain}/latest", timeout=10)
        r.raise_for_status()
        body = r.json()
        return body.get("data")
    except Exception:
        return None


def trigger_diagnostic(domain: str) -> tuple[str | None, str | None]:
    """Returns (task_id, websocket_url) or (None, None) on error."""
    try:
        r = httpx.post(
            f"{API_BASE}/api/diagnostics/{domain}",
            json={},
            timeout=10,
        )
        r.raise_for_status()
        body = r.json()
        if body.get("error"):
            st.error(body["error"])
            return None, None
        task_id = body["data"]["task_id"]
        ws_url = (body.get("meta") or {}).get("websocket_url", f"/ws/diagnostic/{task_id}")
        return task_id, ws_url
    except httpx.RequestError as e:
        st.error(f"Could not reach backend: {e}")
        return None, None


# ---------------------------------------------------------------------------
# Section renderers
# ---------------------------------------------------------------------------

def render_auth_badges(data: dict[str, Any]) -> None:
    spf_ok = (data.get("spf") or {}).get("valid", False)
    dkim_ok = (data.get("dkim") or {}).get("valid", False)
    dmarc_ok = (data.get("dmarc") or {}).get("valid", False)

    col1, col2, col3 = st.columns(3)
    col1.markdown(f"### {badge('SPF', spf_ok)}")
    col2.markdown(f"### {badge('DKIM', dkim_ok)}")
    col3.markdown(f"### {badge('DMARC', dmarc_ok)}")

    # DMARC policy detail
    dmarc_policy = (data.get("dmarc") or {}).get("policy")
    if dmarc_policy:
        policy_color = {"reject": "green", "quarantine": "orange", "none": "red"}.get(
            dmarc_policy, "gray"
        )
        st.caption(f"DMARC policy: :{policy_color}[{dmarc_policy}]")


def render_health_score(score: int) -> None:
    color = score_color(score)
    st.markdown(
        f"<h1 style='color:{color}; font-size:5rem; text-align:center'>{score}</h1>"
        f"<p style='text-align:center; color:gray'>Overall Health Score (0–100)</p>",
        unsafe_allow_html=True,
    )


def render_dns_details(data: dict[str, Any]) -> None:
    with st.expander("SPF Details"):
        spf = data.get("spf") or {}
        st.write(f"**Record:** `{spf.get('record') or 'Not found'}`")
        st.write(f"**DNS lookups:** {spf.get('dns_lookups', 0)} / 10")
        if spf.get("warnings"):
            for w in spf["warnings"]:
                st.warning(w)

    with st.expander("DKIM Details"):
        dkim = data.get("dkim") or {}
        found = dkim.get("selectors_found") or []
        st.write(f"**Selectors found:** {', '.join(found) if found else 'None'}")
        records = dkim.get("records") or {}
        for sel, rec in records.items():
            st.code(f"{sel}: {rec}", language="text")

    with st.expander("DMARC Details"):
        dmarc = data.get("dmarc") or {}
        st.write(f"**Record:** `{dmarc.get('record') or 'Not found'}`")
        st.write(f"**Policy:** {dmarc.get('policy') or '—'}")
        st.write(f"**Subdomain policy:** {dmarc.get('subdomain_policy') or '—'}")
        st.write(f"**PCT:** {dmarc.get('pct', 100)}%")
        if dmarc.get("rua"):
            st.write(f"**Aggregate reports to:** {dmarc['rua']}")

    with st.expander("MX / Transport"):
        mx = data.get("mx_hosts") or []
        if mx:
            rows = [
                {
                    "Preference": h["preference"],
                    "Hostname": h["hostname"],
                    "TLS": "✓" if h.get("tls") else "✗",
                }
                for h in mx
            ]
            st.table(rows)
        else:
            st.write("No MX records found.")
        st.write(f"**STARTTLS:** {'✓' if data.get('has_starttls') else '✗'}")
        st.write(f"**Reverse DNS valid:** {'✓' if data.get('reverse_dns_valid') else '✗'}")
        st.write(f"**DNSSEC:** {'✓' if data.get('dnssec_enabled') else '✗'}")


def render_diagnostic_summary(diag: dict[str, Any]) -> None:
    health = diag.get("health_score") or {}
    if not health:
        st.info("No diagnostic results yet. Run a Full Diagnostic below.")
        return

    st.subheader("Diagnostic Score Breakdown")
    metrics = [
        ("Overall", "overall"),
        ("SPF", "spf"),
        ("DKIM", "dkim"),
        ("DMARC", "dmarc"),
        ("Blacklist", "blacklist"),
        ("Inbox Placement", "inbox_placement"),
        ("Spam", "spam"),
    ]
    cols = st.columns(len(metrics))
    for col, (label, key) in zip(cols, metrics):
        val = health.get(key)
        if val is not None:
            color = score_color(int(val))
            col.markdown(
                f"<div style='text-align:center'>"
                f"<span style='font-size:1.8rem;color:{color}'><b>{val}</b></span><br>"
                f"<small>{label}</small></div>",
                unsafe_allow_html=True,
            )

    factors = health.get("factors") or {}
    if factors:
        st.subheader("Findings")
        for finding, detail in factors.items():
            # Infer severity from keywords in the detail string
            detail_lower = str(detail).lower()
            bad = ("fail", "missing", "invalid", "none", "error", "no ")
            if any(w in detail_lower for w in bad):
                icon = ":red[●]"
            elif any(w in detail_lower for w in ("warn", "partial", "weak", "low")):
                icon = ":orange[●]"
            else:
                icon = ":green[●]"
            with st.expander(f"{icon} {finding}"):
                st.write(detail)

    if diag.get("completed_at"):
        st.caption(f"Last diagnostic: {diag['completed_at']}")


def render_inbox_placement(health: dict[str, Any]) -> None:
    """Show inbox placement table from health_score if present."""
    placement_data = (health.get("health_score") or {}).get("inbox_placement_detail")
    if not placement_data:
        return

    st.subheader("Inbox Placement")

    def cell_color(placement: str) -> str:
        p = placement.lower()
        if p == "inbox":
            return "🟢"
        if p in ("spam", "junk"):
            return "🔴"
        return "⚪"

    rows = []
    for entry in placement_data:
        rows.append(
            {
                "Provider": entry.get("provider", ""),
                "Placement": (
                    f"{cell_color(entry.get('placement', ''))}"
                    f" {entry.get('placement', '—')}"
                ),
                "Latency (s)": entry.get("latency_seconds", "—"),
            }
        )
    st.table(rows)


# ---------------------------------------------------------------------------
# WebSocket progress stream
# ---------------------------------------------------------------------------

STEPS_ORDER = [
    "started",
    "dns_check",
    "blacklist_check",
    "inbox_placement",
    "spam_scoring",
    "llm_analysis",
    "health_score",
    "completed",
]

STEP_LABELS = {
    "started": "Starting diagnostic…",
    "dns_check": "Checking DNS records (SPF/DKIM/DMARC)…",
    "blacklist_check": "Checking blacklists…",
    "inbox_placement": "Testing inbox placement…",
    "spam_scoring": "Scoring spam likelihood…",
    "llm_analysis": "Running LLM analysis…",
    "health_score": "Calculating health score…",
    "completed": "Diagnostic complete!",
    "failed": "Diagnostic failed.",
}


def run_diagnostic_with_progress(domain: str) -> None:
    task_id, ws_path = trigger_diagnostic(domain)
    if not task_id:
        return

    ws_url = f"ws://localhost:8000{ws_path}"

    with st.status("Running full diagnostic…", expanded=True) as status_box:
        progress_bar = st.progress(0)
        log_placeholder = st.empty()

        try:
            ws = websocket.create_connection(ws_url, timeout=60)
            last_step = ""
            while True:
                raw = ws.recv()
                if not raw:
                    break
                try:
                    msg = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                step = msg.get("step", "")
                pct = int(msg.get("progress", 0))
                detail = msg.get("detail") or STEP_LABELS.get(step, step)
                error = msg.get("error")

                progress_bar.progress(pct)
                log_placeholder.markdown(f"**{detail}**")
                last_step = step

                if step == "completed":
                    status_box.update(label="Diagnostic complete!", state="complete")
                    ws.close()
                    break
                if step == "failed":
                    status_box.update(label=f"Diagnostic failed: {error}", state="error")
                    ws.close()
                    break

        except Exception as e:
            status_box.update(label=f"WebSocket error: {e}", state="error")
            return

    # Reload results after completion
    if last_step == "completed":
        time.sleep(0.5)  # brief pause for DB write
        st.rerun()


# ---------------------------------------------------------------------------
# Main app
# ---------------------------------------------------------------------------

def main() -> None:
    st.set_page_config(
        page_title="InboxPilot — Email Deliverability",
        page_icon="✉️",
        layout="centered",
    )

    st.title("✉️ InboxPilot")
    st.caption("Email deliverability diagnostics — check SPF, DKIM, DMARC, blacklists, and more.")

    # --- Landing: domain input ---
    with st.form("domain_form"):
        domain_input = st.text_input(
            "Enter your domain",
            placeholder="example.com",
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button(
            "Check Domain Health",
            type="primary",
            use_container_width=True,
        )

    domain = domain_input.strip().lower() if domain_input else ""

    if not (submitted or st.session_state.get("domain")):
        st.stop()

    if submitted and domain:
        st.session_state["domain"] = domain

    domain = st.session_state.get("domain", "")
    if not domain:
        st.warning("Please enter a domain name.")
        st.stop()

    st.divider()

    # --- DNS health check (free results) ---
    with st.spinner(f"Checking DNS health for **{domain}**…"):
        dns_data = get_health(domain)

    if dns_data is None:
        st.stop()

    overall = dns_data.get("overall_score", 0)

    st.subheader(f"Health Report: `{domain}`")
    render_health_score(overall)

    st.subheader("Email Authentication")
    render_auth_badges(dns_data)

    render_dns_details(dns_data)

    st.divider()

    # --- Latest diagnostic results (if any) ---
    diag = get_latest_diagnostic(domain)
    if diag:
        render_diagnostic_summary(diag)
        render_inbox_placement(diag)
        st.divider()

    # --- Full Diagnostic trigger ---
    st.subheader("Full Diagnostic")
    st.caption(
        "Runs blacklist checks, inbox placement tests, spam scoring, "
        "and an LLM-powered analysis with fix recommendations."
    )
    if st.button("Run Full Diagnostic", type="primary"):
        run_diagnostic_with_progress(domain)


if __name__ == "__main__":
    main()
