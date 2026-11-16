import type { NextConfig } from "next"

const apiOrigin =
  process.env.API_PROXY_ORIGIN?.replace(/\/$/, "") || "http://127.0.0.1:8000"

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/proxy/:path*",
        destination: `${apiOrigin}/:path*`,
      },
    ]
  },
}

export default nextConfig
