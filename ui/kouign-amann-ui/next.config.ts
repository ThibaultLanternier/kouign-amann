import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactCompiler: true,
  // Static export (out/) served by the Python server, see `make build-ui`
  output: 'export',
  // Emit pages as <route>/index.html so they resolve as directory indexes
  trailingSlash: true,
};

export default nextConfig;
