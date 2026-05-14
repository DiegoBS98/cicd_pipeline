import os
import datetime
import fcntl
import sys
import json

DASHBOARD_DIR = "/data7/ci_cd/dashboard"
MARKER = "$$$$$$"

INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="refresh" content="60"> 
    <title>Historial de Ejecuciones</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; background: #f8fafc; padding: 40px; color: #334155; }
        .container { max-width: 1000px; margin: 0 auto; background: white; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); padding: 30px; }
        h1 { margin-top: 0; color: #0f172a; border-bottom: 2px solid #e2e8f0; padding-bottom: 20px; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th { text-align: left; padding: 15px; background: #f1f5f9; color: #475569; font-size: 0.85rem; text-transform: uppercase; font-weight: 700; border-bottom: 2px solid #e2e8f0; }
        td { padding: 15px; border-bottom: 1px solid #e2e8f0; vertical-align: middle; }
        tr:hover { background: #f8fafc; }
        .btn-view { background: #2563eb; color: white; text-decoration: none; padding: 8px 16px; border-radius: 6px; font-weight: 600; font-size: 0.9rem; transition: 0.2s; display: inline-block; }
        .btn-view:hover { background: #1d4ed8; }
        .tag { display: inline-block; padding: 4px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 700; }
        .tag-mh { background: #e0e7ff; color: #3730a3; }
        .tag-sdv { background: #dcfce7; color: #166534; }
        .pipeline-id { font-family: monospace; font-size: 1.1rem; color: #0f172a; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🗂️ Historial de Pipelines</h1>
        <table>
            <thead>
                <tr>
                    <th>ID Pipeline</th>
                    <th>Arquitectura</th>
                    <th>Scope</th>
                    <th>Fecha Inicio</th>
                    <th>Acción</th>
                </tr>
            </thead>
            <tbody>
                $$$$$$
            </tbody>
        </table>
    </div>
</body>
</html>"""

def main():
    os.makedirs(DASHBOARD_DIR, exist_ok=True)

    pipeline_id = os.environ.get("CI_PIPELINE_ID", "local")
    shared_path = os.environ.get("SHARED_BUILD_PATH", os.getcwd())
    
    architecture = os.environ.get("ARCHITECTURE", "UNKNOWN")
    scope = os.environ.get("SCOPE", "UNKNOWN")
    start_time = datetime.datetime.now().strftime('%d/%m/%Y %H:%M')
    
    dash_filename = f"dashboard_{pipeline_id}.html"
    json_filename = f"dashboard_{pipeline_id}.json"
    
    dash_path = os.path.join(DASHBOARD_DIR, dash_filename)
    json_path = os.path.join(DASHBOARD_DIR, json_filename)
    index_path = os.path.join(DASHBOARD_DIR, "index.html")

    print(f"📊 Inicializando base de datos JSON: {json_path}")
    
    # CREAMOS EL JSON LIMPIO
    db_data = {
        "pipeline_id": pipeline_id,
        "architecture": architecture,
        "scope": scope,
        "start_time": start_time,
        "capsules": {}
    }
    with open(json_path, "w", encoding='utf-8') as f:
        json.dump(db_data, f, ensure_ascii=False, indent=4)
        f.flush()
        os.fsync(f.fileno())

    # ACTUALIZAMOS INDEX.HTML (Aquí sí usamos replace seguro de 1 sola vez)
    tag_class = "tag-mh" if "MH" in str(architecture) else "tag-sdv"
    new_row = f"""
    <tr id="pipe-{pipeline_id}">
        <td><b class="pipeline-id">#{pipeline_id}</b></td>
        <td><span class="tag {tag_class}">{architecture}</span></td>
        <td><b>{scope}</b></td>
        <td>{start_time}</td>
        <td><a href="{dash_filename}" class="btn-view">Ver Dashboard</a></td>
    </tr>"""

    mode = "r+" if os.path.exists(index_path) else "w+"
    try:
        with open(index_path, mode, encoding='utf-8') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            content = f.read()
            if not content or MARKER not in content or "<html" not in content:
                content = INDEX_TEMPLATE
            
            if f'id="pipe-{pipeline_id}"' not in content:
                content = content.replace(MARKER, f"{new_row}\n{MARKER}", 1)
                f.seek(0)
                f.write(content)
                f.truncate()
            
            fcntl.flock(f, fcntl.LOCK_UN)
    except Exception as e:
        print(f"❌ Error índice: {e}")

    # EXPORTAMOS VARIABLE (Apuntando al HTML que generará el monitor)
    config_env_path = os.path.join(shared_path, "configs", "config.env")
    if os.path.exists(config_env_path):
        try:
            with open(config_env_path, "a", encoding='utf-8') as f:
                f.write(f"\nexport LIVE_DASHBOARD_PATH='{dash_path}'\n")
        except: pass

if __name__ == "__main__":
    main()