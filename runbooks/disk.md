# High Disk

## Check first
Run `df -h` to see which filesystem is full.
Run `sudo du -xh / --max-depth=1 | sort -h` to find the biggest folders, then go deeper into the biggest one.

## Common causes
Logs growing with no rotation. Old Docker images and stopped containers. A database file that keeps growing. Leftover downloads or backups.

## Fix
Shrink the systemd journal with `sudo journalctl --vacuum-size=200M`.
Clean unused Docker data with `docker system prune` (check what it will remove first).
Delete old backups and temp files in `/tmp`. If the disk is just too small, grow the volume (on AWS, edit the EBS volume then run `growpart` and `resize2fs`).
