import type { NextConfig } from "next"

const nextConfig: NextConfig = {
  // Smaller production image via `node server.js` (see Dockerfile).
  output: "standalone",
}

export default nextConfig
