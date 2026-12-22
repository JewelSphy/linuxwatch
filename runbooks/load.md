# High Load

## Check first
Run `uptime` and compare the 1 minute load to the core count from `nproc`. Load above the core count means work is waiting.
Run `top` and check if the time is going to CPU (`us`, `sy`) or waiting on disk (`wa`).

## Common causes
Too many busy processes (see the High CPU steps). High `wa` means slow disk, often a full or busy volume.

## Fix
If it is CPU, follow the High CPU steps. If it is disk wait, run `iostat -x 5` (from the `sysstat` package) to see which disk is busy and find what is writing with `sudo iotop`.
