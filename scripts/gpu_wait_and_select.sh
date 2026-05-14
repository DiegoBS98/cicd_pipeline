#!/bin/bash

# GPU and CPU Selection Script with Waiting
# This script waits for available GPUs and CPU with specified thresholds
# Usage: ./gpu_wait_and_select.sh <max_gpu_utilization> <max_gpu_memory_percent> [max_cpu_load] [max_cpu_memory_percent]

set -e

MAX_GPU_UTILIZATION=${1:-70}     # Default 70%
MAX_GPU_MEMORY_PERCENT=${2:-80}  # Default 80%
MAX_CPU_LOAD=${3:-8.0}           # Default 8.0 load average
MAX_CPU_MEMORY_PERCENT=${4:-80}  # Default 80% memory usage
MAX_WAIT_TIME=${5:-3600}         # Default 1 hour timeout

echo "Looking for GPUs with utilization < ${MAX_GPU_UTILIZATION}% and GPU memory < ${MAX_GPU_MEMORY_PERCENT}%" >&2
echo "Also checking CPU load < ${MAX_CPU_LOAD} and CPU memory < ${MAX_CPU_MEMORY_PERCENT}%" >&2

all_gpus=$(nvidia-smi --query-gpu=index --format=csv,noheader)
underutilized_gpus=()
start_time=$(date +%s)
cpu_cores=$(nproc)

while [ ${#underutilized_gpus[@]} -eq 0 ]; do
  current_time=$(date +%s)
  elapsed=$((current_time - start_time))
  
  if [ $elapsed -gt $MAX_WAIT_TIME ]; then
    echo "ERROR: Timeout after ${MAX_WAIT_TIME} seconds waiting for GPU+CPU availability" >&2
    echo "Current GPU status:" >&2
    nvidia-smi >&2
    echo "Current CPU status:" >&2
    echo "Load average: $(uptime)" >&2
    echo "Memory usage: $(free -h)" >&2
    exit 1
  fi
  
  # First check CPU availability
  load_avg=$(uptime | awk -F'load average:' '{print $2}' | awk -F',' '{print $1}' | tr -d ' ')
  memory_info=$(free | grep '^Mem:')
  cpu_memory_total=$(echo $memory_info | awk '{print $2}')
  cpu_memory_used=$(echo $memory_info | awk '{print $3}')
  cpu_memory_percent=$((cpu_memory_used * 100 / cpu_memory_total))
  
  # Check if CPU resources are available
  cpu_available=false
  if [ $(echo "$load_avg < $MAX_CPU_LOAD" | awk '{print ($1 < $2)}') -eq 1 ] && [ "$cpu_memory_percent" -lt $MAX_CPU_MEMORY_PERCENT ]; then
    cpu_available=true
  fi
  
  if [ "$cpu_available" = false ]; then
    remaining=$((MAX_WAIT_TIME - elapsed))
    echo "CPU busy (load: ${load_avg}/${MAX_CPU_LOAD}, memory: ${cpu_memory_percent}%/${MAX_CPU_MEMORY_PERCENT}%). Elapsed: ${elapsed}s, remaining: ${remaining}s" >&2
    sleep 30
    continue
  fi
  
  underutilized_gpus=()
  
  for gpu in $all_gpus; do
    utilization=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits -i $gpu)
    memory_used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $gpu)
    memory_total=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits -i $gpu)
    gpu_memory_percent=$((memory_used * 100 / memory_total))
    
    if [ "$utilization" -lt $MAX_GPU_UTILIZATION ] && [ "$gpu_memory_percent" -lt $MAX_GPU_MEMORY_PERCENT ]; then
        underutilized_gpus+=($gpu)
        echo "Found available GPU $gpu (util: ${utilization}%, mem: ${gpu_memory_percent}%) with CPU available (load: ${load_avg}, mem: ${cpu_memory_percent}%)" >&2
    fi
  done
  
  if [ ${#underutilized_gpus[@]} -eq 0 ]; then
    remaining=$((MAX_WAIT_TIME - elapsed))
    echo "No GPUs available with sufficient CPU resources (${elapsed}s elapsed, ${remaining}s remaining). Waiting 30s..." >&2
    sleep 30
  fi
done

# Only output the export command that will be evaluated
echo "export CUDA_VISIBLE_DEVICES=$(IFS=,; echo "${underutilized_gpus[*]}")"