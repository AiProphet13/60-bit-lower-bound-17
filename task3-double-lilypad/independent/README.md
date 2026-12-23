# independent/

`verify_slices_independent.py` was written on 2026-12-23 by a separate AI worker that was not allowed to use the code of `run_slices.py` or `make_result_report.py`. It reads the raw files of a sliced run folder and decides by itself whether a merged EXCLUDED is justified. `teeth.py` is that worker's own test: 34 deliberately damaged copies of a finished run, every one rejected; the untouched copy accepted.

The only change made when filing it here: the default path of the solver program is now relative to the file.

Usage: `py -3.12 -B verify_slices_independent.py RUN_FOLDER --expect-nh 9 --expect-targets 1000000007,1000000012,2000000014,1000000000039,1000000000044,288230376151711743,288230376151711746 --exe-sha256 <sha256 of the solver program>`

It refuses run folders whose solver arguments contain `--file` (planted sets), so it is used for the real runs and for the small built-in runs, not for the planted rehearsal.
