#!/usr/bin/env bash
set -euo pipefail
squeue -u "$(id -un)" -o '%.18i %.20j %.10T %.12M %.12l %R'
echo 'For finished jobs: sacct -u "$USER" --starttime today --format=JobID,JobName,State,ExitCode,Elapsed,MaxRSS'
echo 'Logs are in logs/. Scientific reports and pilot graphs are in results/.'
