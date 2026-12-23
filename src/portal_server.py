#!/usr/bin/env python3
import csv
import json
import socket
import sqlite3
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

BASE = Path(__file__).resolve().parents[1]
INQUIRY_CSV = BASE / "data" / "client_inquiries.csv"
PROJECTS_DIR = Path.home() / "Mjunior" / "Projects"
COA_DB = PROJECTS_DIR / "rkm-chartofaccounts" / "data" / "rkm_coa.db"
VAULT_DB = PROJECTS_DIR / "ledgervault-engine" / "data" / "ledgervault.db"
EAT = timezone(timedelta(hours=3))

CATALOG = [
    # Core Operations & Client Storefront
    {"port": 8092, "group": "Core Operations & Billing", "title": "KRA eTIMS Invoicing & QR Engine", "slug": "rkm-consultance-invoice", "desc": "Issue 16% VAT eTIMS tax invoices with QR verification and live GL sync."},
    {"port": 8095, "group": "Core Operations & Billing", "title": "RKM Client Portal", "slug": "RKM-Client-portal", "desc": "External client dashboard for invoice verification, payment status & downloads."},
    {"port": 8102, "group": "Core Operations & Billing", "title": "Universal Smart Meter Billing", "slug": "rkm-universal-meter-management", "desc": "Water (m3) & Power (kWh) sub-meter telemetry with Kshs tariff billing."},
    {"port": 8093, "group": "Core Operations & Billing", "title": "JSON Resume & CV Studio", "slug": "rkm-cveditor", "desc": "Executive profile & structured JSON Resume builder."},
    {"port": 8097, "group": "Core Operations & Billing", "title": "Kenyan Mock Data & Prose Studio", "slug": "loren-ipsum", "desc": "Localized Kenyan test data, M-PESA mock receipts & copy generator."},

    # IFRS Accounting & Treasury
    {"port": 8100, "group": "IFRS Accounting & Treasury", "title": "IFRS 5-Pillar Chart of Accounts", "slug": "rkm-chartofaccounts", "desc": "Double-entry SQLite Trial Balance across Assets, Liabilities, Equity, Revenue & Expenses."},
    {"port": 8101, "group": "IFRS Accounting & Treasury", "title": "Book of Accounts (GL, P&L & BS)", "slug": "rkm-consultance-book-accounts", "desc": "Live IFRS Income Statement, Balance Sheet & M-PESA/Bank cashbook engine."},

    # Security, Integrity & Audit Vault
    {"port": 8104, "group": "Security, Integrity & Audit", "title": "LedgerVault SHA-256 Audit Engine", "slug": "ledgervault-engine", "desc": "Cryptographic hash-chained immutable ledger sealing ERP & document proofs."},
    {"port": 8105, "group": "Security, Integrity & Audit", "title": "RKM Virtual Drive (.odp Engine)", "slug": "rkm-virtual-drive", "desc": "Marked .odp & AUDIT_SPEC.md repository with SHA-256 vault anchoring."},
    {"port": 8106, "group": "Security, Integrity & Audit", "title": "FHS Real-Time File Monitor", "slug": "rkm-file-monitor", "desc": "Continuous integrity watcher sealing ~/fhs_master_root/ changes into LedgerVault."},
    {"port": 8098, "group": "Security, Integrity & Audit", "title": "RKM Credential & Key Vault", "slug": "RKM-Vaulter", "desc": "CSPRNG key generator and encrypted local credential vault."},

    # Engineering, Control & Infrastructure
    {"port": 8107, "group": "Engineering & Control Plane", "title": "RKM Executive Storefront Portal", "slug": "rkm-consultance-portal", "desc": "Public-facing unified directory, live KPI showcase & client intake desk."},
    {"port": 8103, "group": "Engineering & Control Plane", "title": "Developer & ERP Command Hub", "slug": "RKM-CONSULTANCE-Developer-Dashboard", "desc": "Real-time telemetry across 17 ports, SQLite ERP & 41 owned Git repos."},
    {"port": 8765, "group": "Engineering & Control Plane", "title": "Master Network Control Center", "slug": "rkm-net-control", "desc": "Primary port health monitor and local infrastructure control plane."},
    {"port": 8766, "group": "Engineering & Control Plane", "title": "MV3 Extension Control Bridge", "slug": "rkm-extension-control-center", "desc": "Chrome Manifest V3 extension audit & security compliance center."},
    {"port": 8099, "group": "Engineering & Control Plane", "title": "FHS Mount & Portfolio Scanner", "slug": "rkm-mount-scanner", "desc": "Virtual FHS drive scanner and RKM-origin Kshs budget auditor."},
    {"port": 8094, "group": "Engineering & Control Plane", "title": "Local Bookmark & Chrome Hub", "slug": "RKM-Bookmark-Manager", "desc": "Curated local stack launcher and Chrome bookmark synchronizer."},
]

def check_port(port: int) -> bool:
    if port == 8107:
        return True
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.15)
            return s.connect_ex(("127.0.0.1", port)) == 0
    except Exception:
        return False

def init_inquiries():
    if not INQUIRY_CSV.exists():
        with INQUIRY_CSV.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Inquiry_ID", "Timestamp_EAT", "Client_Name", "Organization", "Service_Interest", "Est_Budget_Kshs", "Status"])
            w.writerow(["INQ-2026-001", datetime.now(EAT).isoformat(timespec="seconds"), "Westlands Property Holdings", "Westlands Arcade", "Smart Meter & eTIMS ERP Suite", "185000", "QUALIFIED"])

def get_portal_state() -> dict:
    init_inquiries()
    services = []
    online = 0
    for item in CATALOG:
        up = check_port(item["port"])
        if up:
            online += 1
        services.append({**item, "online": up, "url": f"http://localhost:{item['port']}/"})

    rev_kshs = 0.0
    try:
        if COA_DB.exists():
            conn = sqlite3.connect(COA_DB, timeout=1.0)
            r = conn.execute("""
                SELECT COALESCE(SUM(jl.credit_kshs - jl.debit_kshs), 0)
                FROM accounts a JOIN journal_lines jl ON a.code = jl.account_code
                WHERE a.category = 'Revenue'
            """).fetchone()
            rev_kshs = round(float(r[0]), 2)
            conn.close()
    except Exception:
        pass

    sealed_blocks = 0
    try:
        if VAULT_DB.exists():
            conn = sqlite3.connect(VAULT_DB, timeout=1.0)
            sealed_blocks = conn.execute("SELECT COUNT(*) FROM blocks").fetchone()[0]
            conn.close()
    except Exception:
        pass

    inquiries = []
    with INQUIRY_CSV.open(encoding="utf-8") as f:
        inquiries = list(csv.DictReader(f))

    return {
        "timestamp_eat": datetime.now(EAT).isoformat(timespec="seconds"),
        "online_count": online,
        "total_count": len(services),
        "revenue_kshs": rev_kshs,
        "sealed_blocks": sealed_blocks,
        "services": services,
        "inquiries": list(reversed(inquiries))
    }

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RKM Consultance // Unified Executive Storefront &amp; ERP Portal</title>
<style>
  :root {
    --bg: #0b1016; --panel: #131b24; --card: #18222e; --border: #263445;
    --text: #eef4fa; --muted: #8fa3b8; --accent: #38bdf8; --ok: #22c55e; --err: #ef4444;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); }
  .hero {
    background: linear-gradient(135deg, #0f172a 0%, #0b2538 100%);
    border-bottom: 1px solid var(--border);
    padding: 32px 24px;
  }
  .container { max-width: 1260px; margin: 0 auto; }
  .badge { display: inline-block; background: rgba(56,189,248,0.15); color: var(--accent); border: 1px solid rgba(56,189,248,0.35); padding: 4px 10px; border-radius: 999px; font-size: 0.75rem; font-weight: 600; letter-spacing: 0.04em; }
  h1 { margin: 12px 0 8px 0; font-size: 1.85rem; letter-spacing: -0.02em; }
  .sub { color: var(--muted); font-size: 0.98rem; max-width: 760px; line-height: 1.5; }
  .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-top: 22px; }
  .kpi { background: rgba(19,27,36,0.85); border: 1px solid var(--border); border-radius: 10px; padding: 14px; }
  .kpi .lbl { font-size: 0.72rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }
  .kpi .val { font-size: 1.3rem; font-weight: 700; color: var(--accent); margin-top: 4px; }
  main { padding: 26px 24px 48px 24px; }
  .sec-title { font-size: 1.05rem; color: var(--accent); text-transform: uppercase; letter-spacing: 0.05em; margin: 26px 0 12px 0; border-bottom: 1px solid var(--border); padding-bottom: 6px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(285px, 1fr)); gap: 14px; }
  .svc { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px; display: flex; flex-direction: column; justify-content: space-between; transition: border-color 0.15s; }
  .svc:hover { border-color: var(--accent); }
  .svc-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
  .port { font-family: ui-monospace, monospace; font-size: 0.8rem; color: var(--muted); }
  .pill { padding: 2px 8px; border-radius: 999px; font-size: 0.7rem; font-weight: 700; }
  .ok { background: rgba(34,197,94,0.16); color: var(--ok); }
  .err { background: rgba(239,68,68,0.16); color: var(--err); }
  .svc h3 { margin: 0 0 6px 0; font-size: 1rem; }
  .svc p { margin: 0 0 14px 0; font-size: 0.85rem; color: var(--muted); line-height: 1.4; }
  .btn { display: inline-block; text-align: center; background: var(--accent); color: #06121e; font-weight: 700; text-decoration: none; padding: 8px 12px; border-radius: 6px; font-size: 0.84rem; border: none; cursor: pointer; }
  .intake { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 20px; margin-top: 32px; display: grid; grid-template-columns: 1fr 1.2fr; gap: 22px; }
  @media (max-width: 900px) { .intake { grid-template-columns: 1fr; } }
  input, select { width: 100%; padding: 9px 11px; margin-bottom: 10px; border-radius: 6px; border: 1px solid var(--border); background: #0b1016; color: var(--text); font-size: 0.88rem; }
  table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
  th, td { text-align: left; padding: 8px 6px; border-bottom: 1px solid var(--border); }
  th { color: var(--muted); }
</style>
</head>
<body>
<section class="hero">
  <div class="container">
    <span class="badge">NAIROBI, KENYA &bull; KRA eTIMS &amp; IFRS ENTERPRISE SUITE</span>
    <h1>RKM Consultance &mdash; Unified Executive Storefront</h1>
    <div class="sub">Enterprise digital infrastructure, KRA eTIMS tax invoicing, double-entry IFRS accounting, smart utility metering, and SHA-256 cryptographic document auditing &mdash; all operating locally in Kshs.</div>
    <div class="kpis" id="kpis"></div>
  </div>
</section>

<main class="container">
  <div id="catalog"></div>

  <div class="intake">
    <div>
      <h2 style="margin:0 0 8px 0;font-size:1.1rem;color:var(--accent);">Request Enterprise Deployment / Consultation</h2>
      <p style="margin:0 0 14px 0;font-size:0.85rem;color:var(--muted);">Submit a project scope or onboarding inquiry directly to RKM Consultance.</p>
      <input id="cName" placeholder="Contact Person Full Name">
      <input id="cOrg" placeholder="Company / Property / Organization">
      <select id="cSvc">
        <option value="Full 17-Port RKM ERP & Audit Suite">Full 17-Port RKM ERP &amp; Audit Suite</option>
        <option value="KRA eTIMS Invoicing & IFRS Accounting">KRA eTIMS Invoicing &amp; IFRS Accounting</option>
        <option value="Universal Smart Meter Billing (Water/Power)">Universal Smart Meter Billing (Water/Power)</option>
        <option value="LedgerVault SHA-256 & Virtual Drive">LedgerVault SHA-256 &amp; Virtual Drive</option>
      </select>
      <input id="cBud" type="number" placeholder="Estimated Project Budget (Kshs)" value="120000">
      <button class="btn" style="width:100%;" onclick="submitInquiry()">Submit Consultation Request</button>
      <div id="msg" style="margin-top:8px;font-size:0.82rem;color:var(--ok);"></div>
    </div>

    <div>
      <h2 style="margin:0 0 10px 0;font-size:1.1rem;color:var(--accent);">Client Onboarding &amp; Storefront Pipeline</h2>
      <table>
        <thead><tr><th>Ref</th><th>Client / Org</th><th>Solution</th><th>Budget (Kshs)</th><th>Status</th></tr></thead>
        <tbody id="inqRows"></tbody>
      </table>
    </div>
  </div>
</main>

<script>
const BOOT_DATA = __BOOT_JSON__;

function render(d) {
  document.getElementById('kpis').innerHTML = `
    <div class="kpi"><div class="lbl">Active Platforms</div><div class="val">${d.online_count} / ${d.total_count} LIVE</div></div>
    <div class="kpi"><div class="lbl">Verified YTD Revenue</div><div class="val">${Number(d.revenue_kshs).toLocaleString()} Kshs</div></div>
    <div class="kpi"><div class="lbl">LedgerVault Sealed Blocks</div><div class="val">${d.sealed_blocks} SHA-256</div></div>
    <div class="kpi"><div class="lbl">Jurisdiction &amp; Currency</div><div class="val">Nairobi &bull; KSHS</div></div>
  `;

  const groups = [...new Set(d.services.map(s => s.group))];
  document.getElementById('catalog').innerHTML = groups.map(g => {
    const cards = d.services.filter(s => s.group === g).map(s => `
      <div class="svc">
        <div>
          <div class="svc-top">
            <span class="port">PORT :${s.port} &bull; ${s.slug}</span>
            <span class="pill ${s.online ? 'ok' : 'err'}">${s.online ? 'ONLINE' : 'OFFLINE'}</span>
          </div>
          <h3>${s.title}</h3>
          <p>${s.desc}</p>
        </div>
        <a class="btn" href="${s.url}" target="_blank">Launch Platform &nearr;</a>
      </div>`).join('');
    return `<div class="sec-title">${g}</div><div class="grid">${cards}</div>`;
  }).join('');

  document.getElementById('inqRows').innerHTML = d.inquiries.map(i => `
    <tr>
      <td><strong>${i.Inquiry_ID}</strong></td>
      <td>${i.Client_Name}<div style="color:var(--muted);font-size:0.75rem;">${i.Organization}</div></td>
      <td>${i.Service_Interest}</td>
      <td>${Number(i.Est_Budget_Kshs || 0).toLocaleString()}</td>
      <td><span class="pill ok">${i.Status}</span></td>
    </tr>`).join('');
}

async function submitInquiry() {
  const payload = {
    client_name: document.getElementById('cName').value.trim() || 'Prospective Client',
    organization: document.getElementById('cOrg').value.trim() || 'Nairobi Enterprise',
    service_interest: document.getElementById('cSvc').value,
    est_budget_kshs: document.getElementById('cBud').value || '100000'
  };
  const res = await fetch('/api/inquiry', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload) }).then(r => r.json());
  document.getElementById('cName').value = '';
  document.getElementById('cOrg').value = '';
  document.getElementById('msg').textContent = `Logged ${res.inquiry_id} into RKM storefront pipeline`;
  render(res.state);
}

render(BOOT_DATA);
</script>
</body>
</html>
"""

class PortalHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send(self, code: int, ctype: str, body: bytes):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        st = get_portal_state()
        if path in ("/", "/index.html"):
            html = HTML_TEMPLATE.replace("__BOOT_JSON__", json.dumps(st))
            self._send(200, "text/html; charset=utf-8", html.encode("utf-8"))
        elif path == "/api/state":
            self._send(200, "application/json", json.dumps(st, indent=2).encode("utf-8"))
        else:
            self._send(404, "application/json", b'{"error":"Not found"}')

    def do_POST(self):
        if urlparse(self.path).path == "/api/inquiry":
            init_inquiries()
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            with INQUIRY_CSV.open(encoding="utf-8") as f:
                cnt = sum(1 for _ in csv.DictReader(f)) + 1
            inq_id = f"INQ-2026-{cnt:03d}"
            with INQUIRY_CSV.open("a", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow([
                    inq_id,
                    datetime.now(EAT).isoformat(timespec="seconds"),
                    data.get("client_name", "Client"),
                    data.get("organization", "Organization"),
                    data.get("service_interest", "Full ERP Suite"),
                    data.get("est_budget_kshs", "100000"),
                    "NEW_LEAD"
                ])
            self._send(200, "application/json", json.dumps({"inquiry_id": inq_id, "state": get_portal_state()}).encode("utf-8"))
        else:
            self._send(404, "application/json", b'{"error":"Not found"}')

if __name__ == "__main__":
    init_inquiries()
    server = ThreadingHTTPServer(("127.0.0.1", 8107), PortalHandler)
    print("RKM Consultance Executive Storefront Portal active at http://localhost:8107/")
    server.serve_forever()
