# High CPU

## Check first
Run `top` or `ps aux --sort=-%cpu | head` to see which process is using the CPU.
Run `uptime` and compare the load average to the number of cores (`nproc`).

## Common causes
A runaway process stuck in a loop. A backup, build or cron job running at the same time as everything else.
Too many web requests hitting nginx at once. A script or bot hammering the server.

## Fix
If one process is stuck, restart its service with `sudo systemctl restart <service>`.
If a process will not stop, use `kill <pid>` first and `kill -9 <pid>` only if it ignores that.
If cron jobs overlap, move them to different times. If traffic is the cause, check `/var/log/nginx/access.log` for one IP making most of the requests.
