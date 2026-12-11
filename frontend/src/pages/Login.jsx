import { useState } from 'react';
import { api, setToken } from '../api';
import Logo from '../components/Logo';
import Notice from '../components/Notice';

export default function Login({ onLogin }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setNotice(null);
    try {
      const data = await api.post('/auth/login', { username, password });
      setToken(data.access_token);
      onLogin(data.user);
    } catch (err) {
      setNotice({ kind: 'error', text: err.message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="login-wrap">
      <form className="card login-card" onSubmit={submit}>
        <div className="login-brand">
          <Logo size={84} />
          <h1>MMUST Christian Union</h1>
          <p className="gold">Library Management System</p>
        </div>
        <Notice notice={notice} onClose={() => setNotice(null)} />
        <label>
          Username
          <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required autoFocus />
        </label>
        <label>
          Password
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
        </label>
        <button className="btn primary wide" disabled={busy}>
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
        <p className="muted small center">For librarians and the admin only.</p>
      </form>
    </main>
  );
}
