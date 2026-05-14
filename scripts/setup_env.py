import os
import sys
import yaml
import subprocess

def run_cmd(cmd, cwd=None):
    """Ejecuta un comando de shell y falla si hay error."""
    print(f"Exec: {cmd}")
    subprocess.check_call(cmd, shell=True, cwd=cwd)

def main():
    architecture = os.environ.get("ARCHITECTURE", "").lower()
    use_stable = os.environ.get("USE_STABLE", "true") == "true"
    base_path = os.getcwd()

    if not architecture:
        print("ERROR: La variable ARCHITECTURE no está definida.")
        sys.exit(1)

    print(f"--> [SETUP] Configurando entorno para arquitectura: {architecture.upper()}")

    profile_path = os.path.join(base_path, "profiles", f"{architecture}.yaml")

    if not os.path.exists(profile_path):
        print(f"ERROR: No existe perfil para la arquitectura '{architecture}': {profile_path}")
        sys.exit(1)

    with open(profile_path, 'r') as f:
        config = yaml.safe_load(f)

    print(f"--> Perfil cargado: {config.get('description', 'Sin descripción')}")

    mode_label = "DEVEL" if not use_stable else "STABLE"
    print(f"--> [MODE: {mode_label}] Aplicando ramas del perfil a los submódulos...")

    submodules_config = config.get("submodules", {})

    # 1. Configuración normal de submódulos
    for module_name, module_data in submodules_config.items():
        branch = module_data.get("branch", "master")
        module_dir = os.path.join(base_path, "submodules", module_name)

        if os.path.exists(module_dir):
            try:
                if use_stable:
                    print(f"    * {module_name} -> rama '{branch}' (pinned commit)")
                    run_cmd("git fetch origin", cwd=module_dir)
                    run_cmd(f"git checkout {branch}", cwd=module_dir)
                else:
                    print(f"    * {module_name} -> rama '{branch}' (latest)")
                    run_cmd("git fetch origin", cwd=module_dir)
                    run_cmd(f"git checkout {branch}", cwd=module_dir)
                    run_cmd(f"git pull origin {branch}", cwd=module_dir)
            except subprocess.CalledProcessError:
                print(f"    ! ERROR actualizando {module_name}. Continuando...")
        else:
            print(f"    ! ERROR: El directorio {module_dir} no existe.")

    # 2. LÓGICA DE CONTINUOUS TESTING (TRIGGER)
    test_mode = os.environ.get("TEST_MODE_ACTIVE", "false").lower() == "true"
    target_submodule = os.environ.get("TARGET_SUBMODULE", "")
    target_branch = os.environ.get("TARGET_BRANCH", "")

    if test_mode and target_submodule and target_branch:
        print("\n" + "="*50)
        print(f"🚀 [TEST MODE] Sobrescribiendo estado para el submódulo: {target_submodule}")
        print(f"🚀 Forzando actualización al último commit de la rama: {target_branch}")
        print("="*50)
        
        mod_dir = os.path.join(base_path, "submodules", target_submodule)
        if os.path.exists(mod_dir):
            try:
                run_cmd("git fetch origin", cwd=mod_dir)
                run_cmd(f"git checkout {target_branch}", cwd=mod_dir)
                run_cmd(f"git pull origin {target_branch}", cwd=mod_dir)
                print(f"✅ {target_submodule} listo para la prueba de integración.")
            except subprocess.CalledProcessError:
                print(f"❌ ERROR crítico actualizando {target_submodule} para el test.")
                sys.exit(1)
        else:
            print(f"❌ ERROR: El submódulo {target_submodule} no existe en la ruta.")
            sys.exit(1)

if __name__ == "__main__":
    main()