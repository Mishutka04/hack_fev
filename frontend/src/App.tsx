import React, { useEffect, useState } from "react";

type Ticket = {
  id: number;
  email_from: string;
  subject: string;
  body: string;
  status: string;
  ai_suggested_reply?: string | null;
  operator_reply?: string | null;
};

const API_BASE = "/api";

export const App: React.FC = () => {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [emailFrom, setEmailFrom] = useState("");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");

  const loadTickets = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/tickets`);
      if (!res.ok) {
        throw new Error("Не удалось загрузить обращения");
      }
      const data = await res.json();
      setTickets(data);
    } catch (e: any) {
      setError(e.message || "Ошибка загрузки");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadTickets();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/tickets`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email_from: emailFrom,
          subject,
          body
        })
      });
      if (!res.ok) {
        throw new Error("Не удалось создать обращение");
      }
      setEmailFrom("");
      setSubject("");
      setBody("");
      await loadTickets();
    } catch (e: any) {
      setError(e.message || "Ошибка сохранения");
    }
  };

  const handleSuggest = async (id: number) => {
    try {
      const res = await fetch(`${API_BASE}/tickets/${id}/suggest-reply`, {
        method: "POST"
      });
      if (!res.ok) {
        throw new Error("Не удалось получить рекомендацию ответа");
      }
      await loadTickets();
    } catch (e: any) {
      setError(e.message || "Ошибка при запросе рекомендации");
    }
  };

  return (
    <div className="app">
      <header className="header">
        <h1>Enigma Support Console</h1>
        <p>Консоль оператора технической поддержки с AI-подсказками.</p>
      </header>

      <main className="main">
        <section className="card">
          <h2>Новое обращение</h2>
          <form className="form" onSubmit={handleCreate}>
            <div className="field">
              <label>От кого (email)</label>
              <input
                type="email"
                value={emailFrom}
                onChange={(e) => setEmailFrom(e.target.value)}
                required
                placeholder="user@example.com"
              />
            </div>
            <div className="field">
              <label>Тема</label>
              <input
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                required
                placeholder="Проблема с аккаунтом"
              />
            </div>
            <div className="field">
              <label>Текст обращения</label>
              <textarea
                value={body}
                onChange={(e) => setBody(e.target.value)}
                required
                rows={4}
                placeholder="Опишите проблему..."
              />
            </div>
            <button type="submit" className="primary-btn">
              Сохранить обращение
            </button>
          </form>
        </section>

        <section className="card">
          <div className="card-header">
            <h2>Таблица обращений</h2>
            <button onClick={loadTickets} className="secondary-btn">
              Обновить
            </button>
          </div>

          {loading && <p>Загрузка...</p>}
          {error && <p className="error">{error}</p>}

          {!loading && tickets.length === 0 && (
            <p>Пока нет обращений. Добавьте первое через форму слева.</p>
          )}

          {tickets.length > 0 && (
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>От</th>
                    <th>Тема</th>
                    <th>Статус</th>
                    <th>AI-рекомендация</th>
                    <th>Действия</th>
                  </tr>
                </thead>
                <tbody>
                  {tickets.map((t) => (
                    <tr key={t.id}>
                      <td>{t.id}</td>
                      <td>{t.email_from}</td>
                      <td>{t.subject}</td>
                      <td>{t.status}</td>
                      <td className="ai-cell">
                        {t.ai_suggested_reply ? (
                          <span>{t.ai_suggested_reply}</span>
                        ) : (
                          <span className="muted">нет рекомендации</span>
                        )}
                      </td>
                      <td>
                        <button
                          className="secondary-btn small"
                          onClick={() => handleSuggest(t.id)}
                        >
                          AI ответ
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  );
};

