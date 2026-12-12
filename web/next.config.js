/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  async rewrites() {
    const api = process.env.API_INTERNA || "http://127.0.0.1:8000";
    return [{ source: "/motor/:path*", destination: `${api}/api/:path*` }];
  },
};

module.exports = nextConfig;
