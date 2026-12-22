import axios from "axios";

// Set REACT_APP_API_URL to use another server (e.g. once the site is deployed)
const baseURL = process.env.REACT_APP_API_URL || "http://127.0.0.1:8001/api";
const api = axios.create({ baseURL });

// These pages work without an account: an old token must never be sent to them
const PUBLIC = ["/users/login/", "/users/register/", "/users/token/refresh/"];
const isPublic = (config) => PUBLIC.some((url) => config?.url?.startsWith(url));

export function clearSession() {
  ["access_token", "refresh_token", "user"].forEach((key) => localStorage.removeItem(key));
}

// Attach the access token to every request automatically
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token && !isPublic(config)) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// The access token lasts 1 hour: get a new one with the refresh token, then retry once.
let refreshing = null; // shared, so several requests failing together refresh only once
api.interceptors.response.use(null, async (error) => {
  const { config, response } = error;
  if (response?.status !== 401 || !config || config.retried || isPublic(config)) throw error;
  const refresh = localStorage.getItem("refresh_token");
  try {
    if (!refresh) throw error;
    refreshing = refreshing || axios.post(`${baseURL}/users/token/refresh/`, { refresh })
      .finally(() => { refreshing = null; });
    const { data } = await refreshing;
    localStorage.setItem("access_token", data.access);
  } catch (refreshError) {
    // Only end the session if the server refused the token, not if the network is down
    if (!refresh || refreshError.response?.status === 401) {
      clearSession();
      window.dispatchEvent(new Event("session-expired"));
    }
    throw error;
  }
  return api({ ...config, retried: true });
});

export default api;
