import os
import sys
import argparse
import hashlib
import time
import json
from datetime import datetime

# --- PLANTILLA MAESTRA DEL HTML ---
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Pipeline [[PIPELINE_ID]]</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        :root { --primary: #2563eb; --bg: #f8fafc; --text: #1e293b; --border: #e2e8f0; }
        body { font-family: 'Inter', sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 20px; }
        .header { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
        h1 { margin: 0; font-size: 1.5rem; color: #0f172a; }
        .meta { color: #64748b; font-size: 0.9rem; margin-top: 5px; }
        .badge { background: #eff6ff; color: var(--primary); padding: 4px 8px; border-radius: 6px; font-weight: 600; font-size: 0.8rem; margin-right: 5px; }
        .actions { display: flex; gap: 10px; }
        .btn { text-decoration: none; padding: 8px 16px; border-radius: 8px; font-weight: 600; transition: 0.2s; border: none; cursor: pointer; font-size: 0.9rem; }
        .btn-back { background: #cbd5e1; color: #334155; }
        .btn-refresh { background: #10b981; color: white; display: flex; align-items: center; gap: 5px; }
        .btn-export { background: #8b5cf6; color: white; display: flex; align-items: center; justify-content: center; height: 100%; border-radius: 6px; padding: 0 15px;}
        .filters { background: white; padding: 15px; border-radius: 12px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); display: flex; gap: 15px; flex-wrap: wrap; margin-bottom: 20px; border: 1px solid var(--border); }
        .filter-group { flex: 1; min-width: 150px; }
        .filter-group label { display: block; font-size: 0.75rem; font-weight: 700; color: #64748b; margin-bottom: 4px; text-transform: uppercase; }
        .filter-input { width: 100%; padding: 8px 12px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.9rem; outline: none; box-sizing: border-box; }
        .table-container { background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); }
        table { width: 100%; border-collapse: collapse; }
        th { background: #f1f5f9; text-align: left; padding: 12px 16px; font-size: 0.8rem; text-transform: uppercase; color: #475569; font-weight: 700; border-bottom: 2px solid var(--border); }
        td { padding: 12px 16px; border-bottom: 1px solid var(--border); font-size: 0.9rem; }
        .capsule-row { cursor: pointer; transition: background 0.2s; }
        .capsule-row:hover { background: #f1f5f9; }
        .arrow { display: inline-block; transition: transform 0.3s; margin-right: 8px; font-size: 0.8rem; color: #64748b; }
        .expanded .arrow { transform: rotate(90deg); }
        .detail-row { display: none; background: #f8fafc; }
        .detail-row.show { display: table-row; }
        .detail-container { padding: 10px 20px 20px 40px; }
        .status-badge { display: inline-flex; align-items: center; padding: 4px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 700; text-transform: uppercase; }
        .st-success { background: #dcfce7; color: #166534; }
        .st-failed { background: #fee2e2; color: #991b1b; }
        .st-canceled { background: #e2e8f0; color: #475569; }
        .st-running { background: #fef9c3; color: #854d0e; }
        .root-cause { color: #b91c1c; font-size: 0.8rem; font-weight: 700; background: #fee2e2; padding: 3px 8px; border-radius: 6px; }
    </style>
</head>
<body>
    <div class="header">
        <div class="title">
            <h1>🚀 Monitor #[[PIPELINE_ID]]</h1>
            <div class="meta">
                <span class="badge">[[ARCHITECTURE]]</span>
                <span class="badge">[[SCOPE]]</span>
                <span class="badge">📅 [[START_TIME]]</span>
            </div>
        </div>
        <div class="actions">
            <button onclick="window.location.reload()" class="btn btn-refresh">🔄 Actualizar</button>
            <a href="index.html" class="btn btn-back">⬅️ Historial</a>
        </div>
    </div>
    
    <div class="filters">
        <div class="filter-group"><label>Buscar Cápsula</label><input type="text" id="fCapsule" class="filter-input" placeholder="Cápsula..." onkeyup="applyFilters()"></div>
        <div class="filter-group"><label>Estado Global</label>
            <select id="fStatus" class="filter-input" onchange="applyFilters()">
                <option value="">Todos</option>
                <option value="SUCCESS">✅ Success</option>
                <option value="FAILED">❌ Failed</option>
                <option value="CANCELED">🛑 Canceled</option>
                <option value="RUNNING">⏳ Running</option>
            </select>
        </div>
        <div class="filter-group" style="display: flex; align-items: flex-end; max-width: 220px;">
            <button onclick="exportFilteredCapsules()" class="btn btn-export" style="width: 100%; padding: 8px;">📥 Exportar TXT para Relanzar</button>
        </div>
    </div>

    <div class="table-container">
        <table id="mainTable">
            <thead>
                <tr>
                    <th style="width: 35%">Cápsula</th>
                    <th style="width: 15%">Última Acción</th>
                    <th style="width: 20%">Primer Fallo (Origen)</th>
                    <th style="width: 15%">Estado Global</th>
                    <th style="width: 15%">Última Act.</th>
                </tr>
            </thead>
            <tbody id="tableBody">
[[TABLE_ROWS]]
            </tbody>
        </table>
    </div>

    <script>
        function toggleDetails(capsuleId) {
            const row = document.getElementById('cap_' + capsuleId);
            const detail = document.getElementById('det_' + capsuleId);
            const arrow = document.getElementById('arr_' + capsuleId);
            if (!detail) return;
            if (detail.classList.contains('show')) {
                detail.classList.remove('show');
                row.classList.remove('expanded');
                arrow.style.transform = 'rotate(0deg)';
                detail.style.display = 'none';
            } else {
                detail.classList.add('show');
                row.classList.add('expanded');
                arrow.style.transform = 'rotate(90deg)';
                detail.style.display = 'table-row';
            }
        }

        window.onload = function() { applyFilters(); };

        function applyFilters() {
            const vCap = document.getElementById('fCapsule').value.toUpperCase();
            const vStatus = document.getElementById('fStatus').value.toUpperCase();
            const tableBody = document.getElementById("tableBody");
            const parentRows = tableBody.getElementsByClassName("capsule-row");
            for (let i = 0; i < parentRows.length; i++) {
                const row = parentRows[i];
                const detailRow = row.nextElementSibling;
                const tCap = row.cells[0].textContent || "";
                const tStatus = row.cells[3].textContent || "";
                if (tCap.toUpperCase().includes(vCap) && (vStatus === "" || tStatus.toUpperCase().includes(vStatus))) {
                    row.style.display = "";
                } else { 
                    row.style.display = "none"; 
                    if(detailRow) detailRow.style.display = "none";
                }
            }
        }

        function exportFilteredCapsules() {
            const rows = document.querySelectorAll('.capsule-row');
            let paths = [];
            rows.forEach(row => {
                if (row.style.display !== 'none') {
                    const fullPath = row.getAttribute('data-fullpath');
                    if (fullPath) paths.push(fullPath);
                }
            });
            if (paths.length === 0) return alert("No hay cápsulas visibles.");
            const blobContent = paths.join(String.fromCharCode(10));
            const blob = new Blob([blobContent], { type: 'text/plain' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `relaunch_${(document.getElementById('fStatus').value || "all").toLowerCase()}_capsules.txt`;
            a.click();
            window.URL.revokeObjectURL(url);
        }
    </script>
</body>
</html>"""

def get_status_html(status):
    s = status.lower()
    if s == "success": return "✅ SUCCESS", "st-success"
    if s == "failed": return "❌ FAILED", "st-failed"
    if s in ["canceled", "cancelled"]: return "🛑 CANCELED", "st-canceled"
    return "⏳ RUNNING", "st-running"

def get_normalized_path(raw_path):
    clean_path = raw_path.rstrip('/')
    base_name = os.path.basename(clean_path)
    
    if base_name.startswith("extracted_"):
        original_base = base_name.replace("extracted_", "", 1)
        parent_dir = os.path.dirname(clean_path)
        if os.path.basename(parent_dir) == original_base:
            return parent_dir  
        else:
            return os.path.join(parent_dir, original_base)  
    return clean_path

def update_live_dashboard(data):
    html_path = os.environ.get("LIVE_DASHBOARD_PATH")
    if not html_path: return
    
    json_path = html_path.replace(".html", ".json")
    if not os.path.exists(json_path): return

    lock_path = json_path + ".lock"
    lock_acquired = False
    for _ in range(300):
        try:
            os.mkdir(lock_path)
            lock_acquired = True
            break
        except: time.sleep(0.05)
    
    if not lock_acquired: return

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            db = json.load(f)

        full_path = data['full_path']
        path_id = hashlib.md5(full_path.encode()).hexdigest()
        
        display_name = data['capsule']
        job_name = str(data['job_name'])
        status = data['status'].lower()
        
        if path_id not in db["capsules"]:
            db["capsules"][path_id] = {
                "display_name": display_name,
                "last_job": "", 
                "first_failed_job": "", 
                "status": "RUNNING", 
                "time": "", 
                "full_path": full_path, 
                "jobs": {}
            }

        # Actualizar info del Job
        db["capsules"][path_id]["jobs"][job_name] = {
            "stage": data["stage"],
            "status": status,
            "time": datetime.now().strftime('%H:%M:%S'),
            "url": data["job_url"]
        }
        
        db["capsules"][path_id]["last_job"] = job_name
        db["capsules"][path_id]["time"] = datetime.now().strftime('%H:%M:%S')

        all_jobs = db["capsules"][path_id]["jobs"]
        
        # --- 1. LÓGICA DEL CULPABLE (INDEPENDIENTE DEL ESTADO GLOBAL) ---
        failed_jobs = []
        for n, j in all_jobs.items():
            if j["status"] == "failed":
                failed_jobs.append((n, j["time"]))
                
        # Reset de culpable si relanzamos exactamente el job que falló y ahora está corriendo
        if status == "running" and db["capsules"][path_id]["first_failed_job"] == job_name:
            db["capsules"][path_id]["first_failed_job"] = ""

        # Si hay fallos y no tenemos un culpable guardado, ordenamos por hora y cogemos el más antiguo
        if failed_jobs and not db["capsules"][path_id]["first_failed_job"]:
            failed_jobs.sort(key=lambda x: x[1]) # Ordena por hora (ej. '13:07:45' antes que '13:07:48')
            db["capsules"][path_id]["first_failed_job"] = failed_jobs[0][0]
        elif not failed_jobs:
            # Si ya no queda ningún fallo registrado en la base de datos, limpiamos el campo
            db["capsules"][path_id]["first_failed_job"] = ""


        # --- 2. LÓGICA DEL ESTADO GLOBAL ---
        has_running = any(j["status"] == "running" for j in all_jobs.values())
        canceled_jobs = [n for n, j in all_jobs.items() if j["status"] in ["canceled", "cancelled"]]

        if has_running:
            db["capsules"][path_id]["status"] = "RUNNING"
        elif failed_jobs:
            db["capsules"][path_id]["status"] = "FAILED"
        elif canceled_jobs:
            db["capsules"][path_id]["status"] = "CANCELED"
        else:
            has_deploy = any(j["stage"].lower() == "deploy" and j["status"] == "success" for j in all_jobs.values())
            db["capsules"][path_id]["status"] = "SUCCESS" if has_deploy else "RUNNING"

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(db, f, indent=4)

        # Generar HTML
        table_rows = ""
        for pid, cv in db["capsules"].items():
            short_id = pid[:8]
            st_txt, st_css = get_status_html(cv["status"])
            f_fail = cv.get("first_failed_job", "")
            fail_html = f'<span class="root-cause">{f_fail}</span>' if f_fail else '<span style="color:#cbd5e1">-</span>'

            table_rows += f'<tr id="cap_{short_id}" class="capsule-row" data-fullpath="{cv["full_path"]}" onclick="toggleDetails(\'{short_id}\')">'
            table_rows += f'<td><span id="arr_{short_id}" class="arrow">▶</span> <b>{cv["display_name"]}</b></td>'
            table_rows += f'<td>{cv["last_job"]}</td>'
            table_rows += f'<td>{fail_html}</td>'
            table_rows += f'<td><span class="status-badge {st_css}">{st_txt}</span></td>'
            table_rows += f'<td>{cv["time"]}</td></tr>'
            
            table_rows += f'<tr id="det_{short_id}" class="detail-row" style="display:none"><td colspan="5"><div class="detail-container"><table>'
            table_rows += '<thead><tr><th>Job</th><th>Estado</th><th>Hora</th><th>Link</th></tr></thead><tbody>'
            for jn, jd in cv["jobs"].items():
                j_txt, j_css = get_status_html(jd["status"])
                table_rows += f'<tr><td>{jn}</td><td><span class="status-badge {j_css}">{j_txt}</span></td><td>{jd["time"]}</td><td><a href="{jd["url"]}" target="_blank">Logs</a></td></tr>'
            table_rows += '</tbody></table></div></td></tr>'

        final_html = HTML_TEMPLATE.replace("[[TABLE_ROWS]]", table_rows)\
                                  .replace("[[PIPELINE_ID]]", str(db["pipeline_id"]))\
                                  .replace("[[ARCHITECTURE]]", str(db["architecture"]))\
                                  .replace("[[SCOPE]]", str(db["scope"]))\
                                  .replace("[[START_TIME]]", str(db["start_time"]))

        with open(html_path, "w", encoding="utf-8") as f:
            f.write(final_html)

    finally:
        try: os.rmdir(lock_path)
        except: pass

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capsule", required=True)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--status", required=True)
    args = parser.parse_args()

    normalized_path = get_normalized_path(args.capsule)
    display_name = os.path.basename(normalized_path)

    update_live_dashboard({
        "capsule": display_name,
        "full_path": normalized_path,
        "stage": args.stage,
        "job_name": os.environ.get("CI_JOB_NAME", "unknown"),
        "status": args.status,
        "job_url": os.environ.get("CI_JOB_URL", "#")
    })

if __name__ == "__main__":
    main()