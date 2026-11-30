## Run instructions

```
PYTHONPATH=/usr/lib/python3/dist-packages MAVPROXY_CMD="$PWD/.venv/bin/mavproxy.py" ./.venv/bin/python -m gpsfuzzer configs/sitl-example-noncoherent.json --ardupilot ../ardupilot --results results --until-stopped --map --console --mission waypoints.txt 
```

## Results reporting

Use [`docs/RESULTS_REPORTING.md`](docs/RESULTS_REPORTING.md) to summarize one
saved run folder or compare two folders. Reports are written to a path passed
with `--output`.
