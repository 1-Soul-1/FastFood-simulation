import { useState } from "react";
import { api, setToken } from "../api";
import type { User } from "../types";

type Mode = "login" | "register";

export default function Auth({ onAuth }: { onAuth: (u: User) => void }) {
  const [mode, setMode] = useState<Mode>("login");
  const [username, setUsername] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const [err, setErr] = useState<string>("");

  const submit = async (e: React.FormEvent<HTMLFormElement>): Promise<void> => {
    e.preventDefault();
    setErr("");
    try {
      if (mode === "register") await api.register(username, password);
      const res = await api.login(username, password);
      setToken(res.token);
      onAuth({ token: res.token, username: res.username, role: res.role });
    } catch (e) {
      setErr((e as Error).message);
    }
  };

  return (
    <div className="auth-overlay">
      <form className="auth-card" onSubmit={submit}>
        <h2>{mode === "login" ? "Вход" : "Регистрация"}</h2>
        <input placeholder="Логин" value={username} onChange={(e) => setUsername(e.target.value)} />
        <input placeholder="Пароль" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        
        {err && <div className="err">{err}</div>}
        <button className="btn-primary" type="submit">
          {mode === "login" ? "Войти" : "Зарегистрироваться"}
        </button>
        <div className="switch" onClick={() => setMode(mode === "login" ? "register" : "login")}>
          {mode === "login" ? "Нет аккаунта? Регистрация" : "Уже есть аккаунт? Войти"}
        </div>
      </form>
    </div>
  );
}