module.exports = {
  apps: [
    {
      name: "arthnirikshan-backend",
      cwd: "/opt/arthnirikshan-ai/backend/node-api",
      script: "server.js",
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: "512M",
      env_production: {
        NODE_ENV: "production",
        PORT: 5000,
      },
      error_file: "/var/log/arthnirikshan/backend-error.log",
      out_file: "/var/log/arthnirikshan/backend-out.log",
      merge_logs: true,
    },
  ],
};
