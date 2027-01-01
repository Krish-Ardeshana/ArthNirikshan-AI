# ArthNirikshan AI — Ubuntu 24.04 VPS Setup Guide

1. **Create non-root user & SSH key auth:** Run `deploy/scripts/vps_bootstrap.sh`.
2. **Harden SSH (`/etc/ssh/sshd_config`):** Set `PasswordAuthentication no` and `PermitRootLogin no`, then `sudo systemctl reload ssh`.
3. **Firewall (`ufw`):** Allow only `22/tcp` (OpenSSH), `80/tcp`, and `443/tcp`. Ports `5000` and `8000` remain private.
4. **Automatic Security Updates:** Enable `unattended-upgrades` (`sudo dpkg-reconfigure -plow unattended-upgrades`).
5. **Time Sync & Monitoring:** Verify `timedatectl status`, `df -h` (disk), and `free -m` (memory).
