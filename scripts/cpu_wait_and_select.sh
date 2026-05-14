#!/bin/bash

# CPU Resource Management Script
# This script waits for CPU availability based on load average and memory usage
# Usage: ./cpu_wait_and_select.sh <max_load_avg> <max_memory_percent>

set -e

MAX_LOAD_AVG=${1:-8.0}        # Default max load average (adjust based on CPU cores)
MAX_MEMORY_PERCENT=${2:-85}   # Default 85% memory usage
MAX_WAIT_TIME=${3:-1800}      # Default 30 minutes timeout
CHECK_INTERVAL=${4:-30}       # Check every 30 seconds

echo "Waiting for CPU availability: load < ${MAX_LOAD_AVG}, memory < ${MAX_MEMORY_PERCENT}%" >&2

start_time=$(date +%s)
cpu_cores=$(nproc)
echo "System has ${cpu_cores} CPU cores" >&2

while true; do
  current_time=$(date +%s)
  elapsed=$((current_time - start_time))
  
  if [ $elapsed -gt $MAX_WAIT_TIME ]; then
    echo "ERROR: Timeout after ${MAX_WAIT_TIME} seconds waiting for CPU availability" >&2
    echo "Current system status:" >&2
    echo "Load average: $(uptime)" >&2
    echo "Memory usage: $(free -h)" >&2
    exit 1
  fi
  
  # Get 1-minute load average
  load_avg=$(uptime | awk -F'load average:' '{print $2}' | awk -F',' '{print $1}' | tr -d ' ')
  
  # Get memory usage percentage
  memory_info=$(free | grep '^Mem:')
  memory_total=$(echo $memory_info | awk '{print $2}')
  memory_used=$(echo $memory_info | awk '{print $3}')
  memory_percent=$((memory_used * 100 / memory_total))
  
  # Check if resources are available
  if [ $(echo "$load_avg < $MAX_LOAD_AVG" | awk '{print ($1 < $2)}') -eq 1 ] && [ "$memory_percent" -lt $MAX_MEMORY_PERCENT ]; then
    echo "CPU resources available (load: ${load_avg}, memory: ${memory_percent}%)" >&2
    echo "export CPU_AVAILABLE=true"
    exit 0
  fi
  
  remaining=$((MAX_WAIT_TIME - elapsed))
  echo "CPU busy (load: ${load_avg}/${MAX_LOAD_AVG}, memory: ${memory_percent}%/${MAX_MEMORY_PERCENT}%). Elapsed: ${elapsed}s, remaining: ${remaining}s" >&2
  sleep $CHECK_INTERVAL
done