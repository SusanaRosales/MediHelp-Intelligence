/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  async rewrites() {
    const api = process.env.API_INTERNA || "http://127.0.0.1:8000";
    return [{ source: "/motor/:path*", destination: `${api}/api/:path*` }];
  },
  webpack: (config) => {
    // Serializar la caché en disco pide un ArrayBuffer enorme y, con poca
    // RAM libre, Node falla con "Array buffer allocation failed".
    config.cache = false;
    return config;
  },
};

module.exports = nextConfig;
