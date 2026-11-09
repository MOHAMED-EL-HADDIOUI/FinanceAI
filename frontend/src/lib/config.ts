export const API = (process.env.NEXT_PUBLIC_API_URL ?? "").replace(/\/+$/, "");
export const IS_DEMO_BUILD = process.env.NEXT_PUBLIC_DEMO === "1";
