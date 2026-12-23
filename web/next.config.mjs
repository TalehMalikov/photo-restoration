// The pages are static. On Vercel, /api/restore is the Python function in api/;
// locally, `next dev` forwards it to `python api/restore.py`.
const config = {
  devIndicators: false,
  rewrites: async () => process.env.VERCEL ? [] : [{ source: "/api/restore", destination: "http://127.0.0.1:8010/api/restore" }],
};

export default config;
