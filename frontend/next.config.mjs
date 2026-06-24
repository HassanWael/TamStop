/** @type {import('next').NextConfig} */
const nextConfig = {
  // Emit a self-contained server build so the Docker runtime image stays small.
  output: "standalone",
};

export default nextConfig;
