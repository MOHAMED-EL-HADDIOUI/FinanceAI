/** @type {import('next').NextConfig} */
// Security headers are enforced authoritatively at the Caddy edge proxy (infrastructure/proxy/Caddyfile)
// to prevent duplicate/conflicting headers across proxy, frontend, and backend layers.
const nextConfig = {
  images: {
    unoptimized: true,
  },
};

module.exports = nextConfig;
