# High RAM

## Check first
Run `free -h` and `ps aux --sort=-%mem | head` to see which process holds the memory.
Check if the kernel killed anything with `dmesg | grep -i "out of memory"`.

## Common causes
A memory leak in a long running service. Too many worker processes. A database or Docker container with no memory limit.

## Fix
Restart the service using the most memory with `sudo systemctl restart <service>`.
For Docker, run `docker stats` and set a limit with `--memory` on the container using too much.
If the server is always near full, lower the number of workers or move to a bigger instance.
