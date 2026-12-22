# Host Offline

## Check first
On AWS, open the EC2 console and check if the instance is stopped. A stopped instance is the most common reason for an offline host. Start it and the agent reconnects by itself.
If the instance is running, try to SSH in. Check that the public IP did not change after a restart.

## Common causes
Instance stopped to save cost. The agent service crashed or was never enabled at boot. The server URL or API key in the agent config is wrong. A security group or firewall is blocking port 8000.

## Fix
On the host run `sudo systemctl status linuxwatch` and `sudo journalctl -u linuxwatch -n 50` to see why the agent stopped, then `sudo systemctl restart linuxwatch`.
Run `curl http://<server>:8000/health` from the host to confirm it can reach the server.
Enable the service at boot with `sudo systemctl enable linuxwatch`.
