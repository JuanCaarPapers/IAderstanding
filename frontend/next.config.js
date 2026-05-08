/** @type {import('next').NextConfig} */
const nextConfig = {
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
  },
  transpilePackages: [
    'react-markdown',
    'remark-gfm',
    'remark-parse',
    'unified',
    'vfile',
    'vfile-message',
    'unist-util-stringify-position',
    'micromark',
    'mdast-util-from-markdown',
    'mdast-util-to-hast',
    'hast-util-to-jsx-runtime',
  ],
};

module.exports = nextConfig;
