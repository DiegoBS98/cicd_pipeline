import os
import json
import glob
from datetime import datetime

# Plantilla HTML/JS empotrada
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Reporte de Ejecución - CI/CD Pipeline</title>
    <style>
        :root { --primary: #004d99; --success: #28a745; --danger: #dc3545; --bg: #f8f9fa; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: var(--bg); margin: 0; padding: 20px; }
        
        .header { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; }
        
        /* Tarjetas de Estadísticas */
        .stats-row { display: flex; gap: 20px; margin-bottom: 20px; }
        .card { flex: 1; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); text-align: center; }
        .card h3 { margin: 0; font-size: 2em; color: #333; }
        .card p { margin: 5px 0 0; color: #666; font-size: 0.9em; text-transform: uppercase; letter-spacing: 1px; }
        
        /* Barra de Filtros */
        .controls { background: white; padding: 15px; border-radius: 8px; display: flex; gap: 15px; margin-bottom: 20px; flex-wrap: wrap; align-items: center; }
        .controls label { font-weight: bold; color: #555; font-size: 0.9em; }
        input, select { padding: 10px; border: 1px solid #ddd; border-radius: 4px; flex: 1; min-width: 150px; }
        
        /* Tabla Principal */
        table { width: 100%; border-collapse: collapse; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }
        th, td { padding: 12px 15px; text-align: left; border-bottom: 1px solid #eee; }
        th { background-color: var(--primary); color: white; cursor: pointer; user-select: none; }
        tr:hover { background-color: #f8f9fa; transition: background-color 0.2s; }
        
        /* Estilos de Celdas */
        .badge { padding: 5px 10px; border-radius: 20px; font-size: 0.85em; font-weight: bold; color: white; display: inline-block; min-width: 60px; text-align: center; }
        .bg-success { background-color: var(--success); }
        .bg-failed { background-color: var(--danger); }
        
        .stage-tag { 
            background-color: #e9ecef; 
            color: #495057; 
            padding: 4px 8px; 
            border-radius: 4px; 
            font-size: 0.85em; 
            font-weight: 600;
            border: 1px solid #dee2e6;
        }
        
        .job-name { font-weight: bold; color: #004d99; }
        .capsule-name { font-family: monospace; font-size: 1.1em; color: #333; }
        
        a { text-decoration: none; color: var(--primary); }
        a:hover { text-decoration: underline; }
    </style>
</head>
<body>

    <div class="header">
        <div>
            <h1 style="margin:0;">Dashboard de Ejecución</h1>
            <small id="timestamp">Generado: --</small>
        </div>
    </div>

    <div class="stats-row">
        <div class="card" style="border-bottom: 4px solid #004d99;">
            <h3 id="total-count">0</h3>
            <p>Total Jobs</p>
        </div>
        <div class="card" style="border-bottom: 4px solid #28a745;">
            <h3 id="success-count">0</h3>
            <p>Exitosos</p>
        </div>
        <div class="card" style="border-bottom: 4px solid #dc3545;">
            <h3 id="fail-count">0</h3>
            <p>Fallidos</p>
        </div>
    </div>

    <div class="controls">
        <input type="text" id="search" placeholder="Buscar cápsula..." onkeyup="filterData()">
        
        <select id="status-filter" onchange="filterData()">
            <option value="all">Estado: Todos</option>
            <option value="success">✅ Exitosos</option>
            <option value="failed">❌ Fallidos</option>
        </select>
        
        <select id="stage-filter" onchange="filterData()">
            <option value="all">Etapa: Todas</option>
        </select>

        <select id="job-filter" onchange="filterData()">
            <option value="all">Job: Todos</option>
        </select>
    </div>

    <table id="main-table">
        <thead>
            <tr>
                <th>Cápsula</th>
                <th>Etapa</th>
                <th>Nombre del Job</th> <th>Estado</th>
                <th>Hora</th>
                <th>Log</th>
            </tr>
        </thead>
        <tbody id="table-body">
        </tbody>
    </table>

    <script>
        const rawData = __DATA_PLACEHOLDER__;

        function init() {
            document.getElementById('timestamp').innerText = "Generado: " + new Date().toLocaleString();
            
            // 1. Estadísticas
            document.getElementById('total-count').innerText = rawData.length;
            const success = rawData.filter(d => d.status === 'success').length;
            document.getElementById('success-count').innerText = success;
            document.getElementById('fail-count').innerText = rawData.length - success;

            // 2. Llenar Filtro de Etapas (Stages)
            const stages = [...new Set(rawData.map(d => d.stage))].sort();
            const stageSelect = document.getElementById('stage-filter');
            stages.forEach(s => {
                let opt = document.createElement('option');
                opt.value = s;
                opt.innerText = `Etapa: ${s}`;
                stageSelect.appendChild(opt);
            });

            // 3. Llenar Filtro de Jobs (NUEVO)
            // Usamos job_name si existe, si no stage para compatibilidad
            const jobNames = [...new Set(rawData.map(d => d.job_name || d.stage))].sort();
            const jobSelect = document.getElementById('job-filter');
            jobNames.forEach(j => {
                let opt = document.createElement('option');
                opt.value = j;
                opt.innerText = `Job: ${j}`;
                jobSelect.appendChild(opt);
            });

            renderTable(rawData);
        }

        function filterData() {
            const search = document.getElementById('search').value.toLowerCase();
            const status = document.getElementById('status-filter').value;
            const stage = document.getElementById('stage-filter').value;
            const job = document.getElementById('job-filter').value; // NUEVO

            const filtered = rawData.filter(item => {
                const itemJobName = item.job_name || item.stage;

                const matchSearch = item.capsule.toLowerCase().includes(search);
                const matchStatus = status === 'all' || item.status === status;
                const matchStage = stage === 'all' || item.stage === stage;
                const matchJob = job === 'all' || itemJobName === job; // NUEVO

                return matchSearch && matchStatus && matchStage && matchJob;
            });

            renderTable(filtered);
        }

        function renderTable(data) {
            const tbody = document.getElementById('table-body');
            tbody.innerHTML = '';
            
            const displayData = data.slice(0, 1000); 

            displayData.forEach(row => {
                const tr = document.createElement('tr');
                
                // Estilos según estado
                const badgeClass = row.status === 'success' ? 'bg-success' : 'bg-failed';
                const icon = row.status === 'success' ? 'OK' : 'ERR';
                
                // Link al log
                const jobLink = row.job_url && row.job_url !== '#' 
                    ? `<a href="${row.job_url}" target="_blank">Ver Log ↗</a>` 
                    : `<span style="color:#999">Local</span>`;
                
                // Fallback si es un log antiguo sin job_name
                const displayName = row.job_name ? row.job_name : row.stage;

                tr.innerHTML = `
                    <td class="capsule-name">${row.capsule}</td>
                    <td><span class="stage-tag">${row.stage}</span></td>
                    <td class="job-name">${displayName}</td>
                    <td><span class="badge ${badgeClass}">${icon}</span></td>
                    <td>${new Date(row.timestamp).toLocaleTimeString()}</td>
                    <td>${jobLink}</td>
                `;
                tbody.appendChild(tr);
            });
            
            if(data.length > 1000) {
                const tr = document.createElement('tr');
                tr.innerHTML = `<td colspan="6" style="text-align:center; padding: 20px; color: #666;">
                    ... Hay ${data.length - 1000} resultados más. Usa los filtros para refinar ...
                </td>`;
                tbody.appendChild(tr);
            }
            
            if(data.length === 0) {
                const tr = document.createElement('tr');
                tr.innerHTML = `<td colspan="6" style="text-align:center; padding: 30px; color: #666;">
                    No se encontraron resultados con los filtros actuales.
                </td>`;
                tbody.appendChild(tr);
            }
        }

        init();
    </script>
</body>
</html>
"""

def main():
    shared_path = os.environ.get("SHARED_BUILD_PATH", os.getcwd())
    reports_dir = os.path.join(shared_path, "reports")
    
    print(f"Generando dashboard desde: {reports_dir}")
    
    all_data = []
    # Buscar archivos JSON
    json_files = glob.glob(os.path.join(reports_dir, "*.json"))
    
    for f in json_files:
        try:
            with open(f, 'r') as file:
                data = json.load(file)
                # Retrocompatibilidad: Si el json es viejo y no tiene job_name, usar stage
                if "job_name" not in data:
                    data["job_name"] = data["stage"]
                all_data.append(data)
        except Exception as e:
            print(f"Error leyendo {f}: {e}")

    # Ordenar: Primero por cápsula, luego por orden cronológico
    all_data.sort(key=lambda x: (x['capsule'], x['timestamp']))

    # Crear JSON string
    json_str = json.dumps(all_data)
    
    # Inyectar en HTML
    final_html = HTML_TEMPLATE.replace("__DATA_PLACEHOLDER__", json_str)
    
    output_path = "pipeline_dashboard.html"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(final_html)
    
    print(f"✅ Dashboard generado exitosamente: {output_path}")
    print(f"Procesados {len(all_data)} reportes.")

if __name__ == "__main__":
    main()