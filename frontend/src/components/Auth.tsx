import { useState } from "react";
import { api, setToken } from "../api";
import type { User } from "../types";

type Mode = "login" | "register";

// Добавляем onClose в пропсы
export default function Auth({ onAuth, onClose }: { onAuth: (u: User) => void; onClose: () => void }) {
  const [mode, setMode] = useState<Mode>("login");
  const [username, setUsername] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const [err, setErr] = useState<string>("");

  const submit = async (e: React.FormEvent<HTMLFormElement>): Promise<void> => {
    e.preventDefault();
    setErr("");
    
    if (!username || !password) {
      setErr("Введите логин и пароль");
      return;
    }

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
    // Клик по фону (overlay) закрывает окно
    <div className="auth-overlay" onClick={onClose}>
      {/* stopPropagation нужен, чтобы клик внутри карточки не закрывал её */}
      <form className="auth-card" onClick={(e) => e.stopPropagation()} onSubmit={submit}>
        
        {/* Кнопка закрытия (крестик) */}
        <button type="button" className="auth-close" onClick={onClose}>
          ×
        </button>

        <h2>{mode === "login" ? "Вход" : "Регистрация"}</h2>
        <input placeholder="Логин" value={username} onChange={(e) => setUsername(e.target.value)} />
        <input placeholder="Пароль" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        
        {err && (
          <div style={{ color: "#DA291C", fontSize: "14px", fontWeight: "bold", textAlign: "center", background: "#ffebeb", padding: "10px", borderRadius: "8px" }}>
            ⚠️ {err}
          </div>
        )}
        
        <button className="btn-primary" type="submit">
          {mode === "login" ? "Войти" : "Зарегистрироваться"}
        </button>
        
        <div className="switch" onClick={() => { setMode(mode === "login" ? "register" : "login"); setErr(""); }}>
          {mode === "login" ? "Нет аккаунта? Регистрация" : "Уже есть аккаунт? Войти"}
        </div>
      </form>
    </div>
  );
}