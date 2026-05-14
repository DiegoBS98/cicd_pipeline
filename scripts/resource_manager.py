import os
import sys
import time
import fcntl
import argparse
import subprocess
import random

# CONFIGURACIÓN DEL SERVIDOR SOPHIA
# Ajusta estos límites según la capacidad real de Sophia
MAX_RESOURCES = {
    "gpu": 4,   # Número de GPUs físicas
    "cpu": 15   # Límite artificial de procesos pesados de CPU simultáneos
}
LOCK_BASE_DIR = "/tmp/ci_locks"

def acquire_lock(resource_type):
    """
    Intenta conseguir un 'candado' (lock) para un recurso.
    Retorna (id_del_recurso, objeto_archivo) si tiene éxito, o (None, None).
    """
    limit = MAX_RESOURCES.get(resource_type, 1)
    
    # Probamos slots aleatorios para reducir la contención entre 6000 jobs
    slots = list(range(limit))
    random.shuffle(slots)
    
    for i in slots:
        lock_path = os.path.join(LOCK_BASE_DIR, f"{resource_type}_{i}.lock")
        try:
            # Abrimos (o creamos) el archivo lock
            f = open(lock_path, "w")
            # LOCK_EX: Exclusivo (solo yo puedo tenerlo)
            # LOCK_NB: Non-Blocking (si está ocupado, falla ya, no te quedes colgado)
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            
            # Si llegamos aquí, el recurso es nuestro
            return i, f
        except IOError:
            # Está ocupado, cerramos y probamos el siguiente slot
            f.close()
            
    return None, None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--type", choices=["gpu", "cpu"], required=True, help="Tipo de recurso a solicitar")
    parser.add_argument("--cmd", required=True, help="Comando real a ejecutar (entre comillas)")
    args = parser.parse_args()

    # Asegurar que el directorio de locks existe (en /tmp es volátil, se limpia al reiniciar)
    os.makedirs(LOCK_BASE_DIR, exist_ok=True)
    
    print(f"[Resource Manager] Solicitando {args.type.upper()} para: {args.cmd}")
    
    slot_id = None
    lock_file = None
    
    # Bucle de espera (Polling Inteligente)
    while slot_id is None:
        slot_id, lock_file = acquire_lock(args.type)
        if slot_id is None:
            # Espera aleatoria (Backoff) para evitar que 50 jobs despierten a la vez
            wait_time = random.uniform(5, 15)
            print(f"[Wait] Todos los slots de {args.type} ocupados. Reintentando en {wait_time:.1f}s...")
            time.sleep(wait_time)

    try:
        print(f"[Start] Recurso {args.type} SLOT_{slot_id} adquirido.")
        
        # Preparamos el entorno para el comando hijo
        env = os.environ.copy()
        
        if args.type == "gpu":
            # ESTO ES CRÍTICO: Le decimos a CUDA que solo vea ESTA GPU
            env["CUDA_VISIBLE_DEVICES"] = str(slot_id)
            print(f" -> Asignada GPU física: {slot_id}")
        
        # Ejecutamos el comando real y esperamos a que termine
        # shell=True permite pasar comandos complejos como "python script.py --arg 1"
        subprocess.run(args.cmd, shell=True, env=env, check=True)
        
    except subprocess.CalledProcessError as e:
        print(f"[Error] El comando falló con código de salida: {e.returncode}")
        # Propagamos el error para que GitLab marque el job como Failed
        sys.exit(e.returncode)
        
    finally:
        # Pase lo que pase (éxito o error), LIBERAMOS el recurso
        if lock_file:
            print(f"[End] Liberando slot {slot_id} de {args.type}")
            fcntl.flock(lock_file, fcntl.LOCK_UN)
            lock_file.close()

if __name__ == "__main__":
    main()