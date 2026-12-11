import { useCallback, useEffect, useState } from 'react';
import { api } from '../api';
import Notice from '../components/Notice';

const EMPTY = { full_name: '', username: '', password: '' };

export default function LibrariansPage() {
  const [list, setList] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [notice, setNotice] = useState(null);

  const load = useCallback(async () => {
    try {
      setList(await api.get('/admin/librarians'));
    } catch (e) {
      setNotice({ kind: 'error', text: e.message });
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const create = async (e) => {
    e.preventDefault();
    try {
      await api.post('/admin/librarians', form);
      setForm(EMPTY);
      setNotice({ kind: 'ok', text: 'Librarian account created. Give them the username and password.' });
      load();
    } catch (err) {
      setNotice({ kind: 'error', text: err.message });
    }
  };

  const toggle = async (u) => {
    if (u.is_active && !window.confirm(`Stop ${u.full_name} from logging in?`)) return;
    try {
      await api.post(`/admin/librarians/${u.id}/toggle`);
      load();
    } catch (err) {
      setNotice({ kind: 'error', text: err.message });
    }
  };

  const resetPassword = async (u) => {
    const password = window.prompt(`New password for ${u.full_name} (8 to 72 characters):`);
    if (!password) return;
    try {
      await api.post(`/admin/librarians/${u.id}/password`, { password });
      setNotice({ kind: 'ok', text: `Password changed for ${u.full_name}.` });
    } catch (err) {
      setNotice({ kind: 'error', text: err.message });
    }
  };

  return (
    <div className="grid-2">
      <section className="card">
        <h2>Add a librarian</h2>
        <Notice notice={notice} onClose={() => setNotice(null)} />
        <form onSubmit={create} className="form">
          <label>
            Full name
            <input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
          </label>
          <label>
            Username
            <input value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} required autoComplete="off" />
          </label>
          <label>
            Password (at least 8 characters)
            <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required minLength={8} maxLength={72} autoComplete="new-password" />
          </label>
          <button className="btn primary">Create account</button>
        </form>
      </section>

      <section className="card">
        <h2>Librarians ({list.length})</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Name</th><th>Username</th><th>Status</th><th /></tr>
            </thead>
            <tbody>
              {list.map((u) => (
                <tr key={u.id}>
                  <td className="strong">{u.full_name}</td>
                  <td>{u.username}</td>
                  <td><span className={`badge ${u.is_active ? 'ok' : 'bad'}`}>{u.is_active ? 'Active' : 'Disabled'}</span></td>
                  <td className="actions">
                    <button type="button" className="btn small ghost" onClick={() => resetPassword(u)}>New password</button>
                    <button type="button" className={`btn small ${u.is_active ? 'danger' : ''}`} onClick={() => toggle(u)}>
                      {u.is_active ? 'Disable' : 'Enable'}
                    </button>
                  </td>
                </tr>
              ))}
              {list.length === 0 && (
                <tr><td colSpan="4" className="empty">No librarians yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
