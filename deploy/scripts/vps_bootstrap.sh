#!/usr/bin/env bash
set -euo pipefail

# Ubuntu 24.04 LTS VPS Provisioning Script for ArthNirikshan AI (No Docker)
DEPLOY_USER="arthnirikshan"
APP_DIR="/opt/arthnirikshan-ai"

echo "Updating system packages and enabling unattended security upgrades..."
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y ufw fail2ban nginx certbot python3-certbot-nginx python3.11 python3.11-venv curl git

echo "Configuring UFW firewall (SSH, HTTP, HTTPS only; ports 5000 & 8000 remain private)..."
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable

echo "Installing Node.js 22 LTS and PM2..."
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt-get install -y nodejs
sudo npm install -g pm2

echo "Creating non-root deployment user and directories..."
id -u "${DEPLOY_USER}" &>/dev/null || sudo adduser --disabled-password --gecos "" "${DEPLOY_USER}"
sudo mkdir -p "${APP_DIR}" /var/log/arthnirikshan /var/backups/arthnirikshan
sudo chown -R "${DEPLOY_USER}:${DEPLOY_USER}" "${APP_DIR}" /var/log/arthnirikshan /var/backups/arthnirikshan

echo "VPS baseline provisioning complete."
