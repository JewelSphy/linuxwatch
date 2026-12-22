# High Swap

## Check first
Run `free -h` and `swapon --show`. Swap in use usually means RAM ran out first.
Run `vmstat 5` and watch the `si` and `so` columns. Steady numbers there mean the server is swapping hard and will feel slow.

## Common causes
Not enough RAM for what is running. A process leaking memory.

## Fix
Treat it like a high RAM problem: find the biggest process with `ps aux --sort=-%mem | head` and restart or limit it.
After RAM is back to normal, `sudo swapoff -a && sudo swapon -a` moves swap back into memory (only do this if there is enough free RAM).
