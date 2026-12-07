import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  images: {
    remotePatterns: [
      {
        protocol: "https",
        hostname: "cdn.formnexa.dev",
      },
    ],
  },
};

export default nextConfig;