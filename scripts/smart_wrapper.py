import os
import sys
import argparse
import subprocess
import glob

def main():
    parser = argparse.ArgumentParser(description="Wrapper inteligente para saltar ejecuciones si el output existe.")
    
    # Argumentos
    parser.add_argument("--check", required=True, help="Ruta del archivo, carpeta o patrón (ej: *.csv) que debería generar este comando.")
    parser.add_argument("--cmd", required=True, help="El comando real a ejecutar si el archivo no existe (entre comillas).")
    parser.add_argument("--force", action="store_true", help="Si se activa, ejecuta el comando aunque el archivo exista.")
    parser.add_argument("--job", required=True, help="Nombre del job actual")
    args = parser.parse_args()
    
    # --- 1. LÓGICA DE FRANCOTIRADOR (ONLY_RUN) ---
    only_run_env = os.environ.get("ONLY_RUN", "").strip()
    if only_run_env:
        # Convertimos "job1, job2" en una lista limpia
        allowed_jobs = [j.strip() for j in only_run_env.split(",")]
        if args.job not in allowed_jobs:
            print(f"🎯 [MODO FRANCOTIRADOR] El job '{args.job}' no está en la variable ONLY_RUN.")
            print("⏩ Saltando ejecución y forzando éxito (pass-through).")
            sys.exit(0)

    # --- 2. LÓGICA DE REINICIO FORZADO (FORCE_RESTART) ---
    env_force_var = os.environ.get("FORCE_RESTART", "").strip()
    env_force = False
    
    if env_force_var.lower() == "true":
        env_force = True  # Fuerza todo si es 'true' globalmente
    elif env_force_var:
        # Si contiene nombres de jobs, comprobamos si el actual está en la lista
        forced_jobs = [j.strip() for j in env_force_var.split(",")]
        if args.job in forced_jobs:
            env_force = True

    force_execution = args.force or env_force

    is_completed = False
    matched_path = args.check

    # --- 3. Verificación de existencia (Soporte para Wildcards y Carpetas) ---
    if '*' in args.check or '?' in args.check:
        matching_files = glob.glob(args.check)
        if matching_files:
            is_completed = True
            matched_path = matching_files[0]
    else:
        if os.path.exists(args.check):
            if os.path.isdir(args.check):
                if os.listdir(args.check):
                    is_completed = True
                else:
                    print(f"⚠️ [WRAPPER] La carpeta '{args.check}' existe pero está VACÍA.")
            else:
                is_completed = True

    # --- 4. Lógica de Salto (Smart Skip) ---
    if is_completed and not force_execution:
        print(f"✅ [SMART SKIP] ¡Paso ya completado! Detectado: '{matched_path}'. Saltando ejecución.")
        sys.exit(0)

    # --- 5. Preparación para Ejecución ---
    if force_execution:
        print(f"⚠️ [FORCE] Se ha forzado la regeneración. Ignorando si '{args.check}' existía.")
    else:
        print(f"⚙️ [EXEC] El objetivo '{args.check}' no se encontró o está vacío. Iniciando proceso...")

    # --- 6. Ejecución real ---
    try:
        subprocess.run(args.cmd, shell=True, check=True)
        
        success_check = False
        if '*' in args.check or '?' in args.check:
            success_check = len(glob.glob(args.check)) > 0
        else:
            success_check = os.path.exists(args.check) and (not os.path.isdir(args.check) or len(os.listdir(args.check)) > 0)

        if not success_check:
            print(f"⚠️ [WARNING] El comando terminó con éxito pero no parece haber generado el objetivo: '{args.check}'.")

    except subprocess.CalledProcessError as e:
        print(f"❌ [ERROR] El comando falló con código de salida: {e.returncode}")
        sys.exit(e.returncode)

if __name__ == "__main__":
    main()