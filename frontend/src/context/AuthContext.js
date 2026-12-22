import { createContext, useCallback, useContext, useEffect, useState } from "react";
import api, { clearSession } from "../api/axios";

const AuthContext = createContext(null);

function storedUser() {
  try {
    return JSON.parse(localStorage.getItem("user"));
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(storedUser); // restored on page refresh

  const updateUser = useCallback((data) => {
    localStorage.setItem("user", JSON.stringify(data));
    setUser(data);
  }, []);

  useEffect(() => {
    const expired = () => setUser(null);
    window.addEventListener("session-expired", expired);
    // Read the profile again, so an approval by the admin shows without logging in again
    if (localStorage.getItem("access_token")) {
      api.get("/users/profile/").then((r) => updateUser(r.data)).catch(() => {});
    }
    return () => window.removeEventListener("session-expired", expired);
  }, [updateUser]);

  const login = async (username, password) => {
    const { data } = await api.post("/users/login/", { username, password });
    localStorage.setItem("access_token", data.access);
    localStorage.setItem("refresh_token", data.refresh);
    const profile = await api.get("/users/profile/");
    updateUser(profile.data);
    return profile.data;
  };

  const logout = () => {
    clearSession();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, login, logout, updateUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
