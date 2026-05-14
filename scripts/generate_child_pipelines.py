import os
import sys
import yaml

# --- CONFIGURACIÓN ---
OUTPUT_YAML = ".gitlab-ci-dynamic.yml"
BATCH_SIZE = int(os.environ.get("BATCH_SIZE", 50)) 

def main():
    capsules_file_path = os.environ.get("CAPSULES_FILE_PATH")
    
    if not capsules_file_path or not os.path.exists(capsules_file_path):
        print(f"❌ Error: No se encuentra CAPSULES_FILE_PATH: {capsules_file_path}")
        sys.exit(1)

    # 1. Leer las rutas base del archivo de texto
    raw_lines = []
    with open(capsules_file_path, "r") as f:
        for line in f:
            cleaned_line = line.strip() # Quita espacios y saltos de línea
            if cleaned_line and not cleaned_line.startswith("#"):
                raw_lines.append(cleaned_line)

    valid_capsules = []

    # 2. Lógica de Expansión según la barra final (/)
    print("🔎 Analizando rutas del archivo...")
    for line in raw_lines:
        if line.endswith('/'):
            # ES UN DIRECTORIO PADRE -> Escanear interior
            print(f"📂 Detectado directorio padre (termina en /): {line}")
            if not os.path.isdir(line):
                print(f"  ⚠️ Aviso: El directorio no existe: {line}")
                continue
            
            subitems = os.listdir(line)
            for item in subitems:
                full_path = os.path.join(line, item)
                # --- NUEVO FILTRO CRÍTICO ---
                # Solo aceptamos carpetas que empiecen estrictamente por "dev_"
                if os.path.isdir(full_path) and item.startswith("dev_"):
                    valid_capsules.append(full_path)
                elif os.path.isdir(full_path):
                    # Opcional: Mostrar por consola lo que estamos ignorando para tener trazabilidad
                    print(f"  ⏭️ Ignorando carpeta (no empieza por dev_): {item}")
        else:
            # ES UNA CÁPSULA INDIVIDUAL -> Añadir directa
            print(f"📦 Detectada cápsula individual (sin / al final): {line}")
            if not os.path.isdir(line):
                print(f"  ⚠️ Aviso: La cápsula no existe: {line}")
                continue
            valid_capsules.append(line)

    # Limpiamos duplicados y ordenamos alfabéticamente
    valid_capsules = sorted(list(set(valid_capsules)))

    if not valid_capsules:
        print("❌ No se detectaron cápsulas válidas para procesar.")
        sys.exit(1)

    # 3. Preparar la estructura del YAML Dinámico
    config = {
        "variables": {
            "GIT_STRATEGY": "none",
            "PARENT_PIPELINE_ID": os.environ.get("CI_PIPELINE_ID", "local"),
            "ARCHITECTURE": os.environ.get("ARCHITECTURE", "MH"),
            "SCOPE": os.environ.get("SCOPE", "UNKNOWN"),
            "CAMERA": os.environ.get("CAMERA", "UNKNOWN"),
            "SHARED_BUILD_PATH": os.environ.get("SHARED_BUILD_PATH", "")
        },
        "stages": [] 
    }

    print(f"🚀 Total a procesar: {len(valid_capsules)} cápsulas en lotes de {BATCH_SIZE}...")
    
    # 4. Agrupar en lotes (Batches)
    for i in range(0, len(valid_capsules), BATCH_SIZE):
        batch_number = (i // BATCH_SIZE) + 1
        batch_stage_name = f"Batch_{batch_number:02d}"
        
        config["stages"].append(batch_stage_name)
        batch_capsules = valid_capsules[i : i + BATCH_SIZE]
        
        for capsule_path in batch_capsules:
            cap_name = os.path.basename(capsule_path.rstrip('/'))
            safe_name = cap_name.replace(".", "_").replace(" ", "_").replace("-", "_")
            job_name = f"🚀_{safe_name}"
            
            config[job_name] = {
                "stage": batch_stage_name, 
                "variables": {
                    "SEQUENCE_PATH": capsule_path 
                },
                "trigger": {
                    "include": ".gitlab-ci-child.yml", 
                    "strategy": "depend" 
                },
                "allow_failure": True # ✅ Vital para que un error no cancele los siguientes lotes
            }

    # 5. Guardar archivo final
    with open(OUTPUT_YAML, "w") as f:
        yaml.dump(config, f, sort_keys=False)

    print(f"✨ Pipeline generado con {len(config['stages'])} lotes (stages).")
    print(f"📄 Archivo maestro listo: {OUTPUT_YAML}")

if __name__ == "__main__":
    main()