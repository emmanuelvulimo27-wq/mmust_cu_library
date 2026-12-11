import { useCallback, useEffect, useRef, useState } from 'react';
import { api, query } from '../api';
import Notice from '../components/Notice';

const EMPTY = { title: '', author: '', category: '', copies: 1 };

export default function BooksPage({ user }) {
  const [books, setBooks] = useState([]);
  const [search, setSearch] = useState('');
  const [debounced, setDebounced] = useState('');
  const [form, setForm] = useState(EMPTY);
  const [editId, setEditId] = useState(null);
  const [edit, setEdit] = useState(EMPTY);
  const [notice, setNotice] = useState(null);
  const [importing, setImporting] = useState(false);
  const fileRef = useRef(null);

  useEffect(() => {
    const t = setTimeout(() => setDebounced(search.trim()), 300);
    return () => clearTimeout(t);
  }, [search]);

  const load = useCallback(async () => {
    try {
      setBooks(await api.get(`/books${query({ q: debounced })}`));
    } catch (e) {
      setNotice({ kind: 'error', text: e.message });
    }
  }, [debounced]);

  useEffect(() => {
    load();
  }, [load]);

  const addBook = async (e) => {
    e.preventDefault();
    try {
      await api.post('/books', { ...form, copies: Number(form.copies) });
      setForm(EMPTY);
      setNotice({ kind: 'ok', text: 'Book added to the library.' });
      load();
    } catch (err) {
      setNotice({ kind: 'error', text: err.message });
    }
  };

  const startEdit = (b) => {
    setEditId(b.id);
    setEdit({ title: b.title, author: b.author, category: b.category, copies: b.total_copies });
  };

  const saveEdit = async () => {
    try {
      await api.put(`/books/${editId}`, { ...edit, copies: Number(edit.copies) });
      setEditId(null);
      setNotice({ kind: 'ok', text: 'Book updated.' });
      load();
    } catch (err) {
      setNotice({ kind: 'error', text: err.message });
    }
  };

  const remove = async (b) => {
    if (!window.confirm(`Delete "${b.title}" from the library?`)) return;
    try {
      await api.del(`/books/${b.id}`);
      setNotice({ kind: 'ok', text: 'Book deleted.' });
      load();
    } catch (err) {
      setNotice({ kind: 'error', text: err.message });
    }
  };

  const importCsv = async (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    setImporting(true);
    try {
      const body = new FormData();
      body.append('file', file);
      const r = await api.upload('/books/import', body);
      const problems = r.error_count ? ` ${r.error_count} row(s) skipped: ${r.errors.slice(0, 3).join(' ')}` : '';
      setNotice({ kind: r.error_count ? 'error' : 'ok', text: `Imported: ${r.created} new book(s), ${r.updated} existing book(s) got more copies.${problems}` });
      load();
    } catch (err) {
      setNotice({ kind: 'error', text: err.message });
    } finally {
      setImporting(false);
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  const total = books.reduce((sum, b) => sum + b.total_copies, 0);

  return (
    <div className="stack">
      <Notice notice={notice} onClose={() => setNotice(null)} />

      <div className="grid-2">
        <section className="card">
          <h2>Add a book</h2>
          <form onSubmit={addBook} className="form">
            <label>
              Book title
              <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required maxLength={200} />
            </label>
            <div className="row">
              <label>
                Author
                <input value={form.author} onChange={(e) => setForm({ ...form, author: e.target.value })} maxLength={150} />
              </label>
              <label>
                Category
                <input value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} maxLength={80} placeholder="e.g. Devotional" />
              </label>
              <label className="narrow">
                Copies
                <input type="number" min="1" max="10000" value={form.copies} onChange={(e) => setForm({ ...form, copies: e.target.value })} required />
              </label>
            </div>
            <button className="btn primary">Add book</button>
          </form>
        </section>

        <section className="card">
          <h2>Upload many books at once</h2>
          <p className="muted">
            Use a CSV file (in Excel choose <em>Save as → CSV</em>). First row must be the headings:
            <code> title, author, category, copies</code>. Only <strong>title</strong> is required. Books already in the library get extra copies added.
          </p>
          <input ref={fileRef} type="file" accept=".csv,text/csv" onChange={importCsv} disabled={importing} />
          {importing && <p className="muted">Uploading…</p>}
        </section>
      </div>

      <section className="card">
        <div className="card-head">
          <h2>
            All books <span className="muted small">({books.length} titles, {total} copies)</span>
          </h2>
          <input type="search" className="search" placeholder="Search title, author or category…" value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Title</th>
                <th>Author</th>
                <th>Category</th>
                <th>Copies</th>
                <th>Borrowed</th>
                <th>Available</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {books.map((b) =>
                editId === b.id ? (
                  <tr key={b.id}>
                    <td><input value={edit.title} onChange={(e) => setEdit({ ...edit, title: e.target.value })} /></td>
                    <td><input value={edit.author} onChange={(e) => setEdit({ ...edit, author: e.target.value })} /></td>
                    <td><input value={edit.category} onChange={(e) => setEdit({ ...edit, category: e.target.value })} /></td>
                    <td><input type="number" min="1" className="num" value={edit.copies} onChange={(e) => setEdit({ ...edit, copies: e.target.value })} /></td>
                    <td>{b.borrowed_copies}</td>
                    <td>—</td>
                    <td className="actions">
                      <button type="button" className="btn small" onClick={saveEdit}>Save</button>
                      <button type="button" className="btn small ghost" onClick={() => setEditId(null)}>Cancel</button>
                    </td>
                  </tr>
                ) : (
                  <tr key={b.id}>
                    <td className="strong">{b.title}</td>
                    <td>{b.author}</td>
                    <td>{b.category}</td>
                    <td>{b.total_copies}</td>
                    <td>{b.borrowed_copies}</td>
                    <td>
                      <span className={`badge ${b.available_copies > 0 ? 'ok' : 'bad'}`}>{b.available_copies}</span>
                    </td>
                    <td className="actions">
                      <button type="button" className="btn small ghost" onClick={() => startEdit(b)}>Edit</button>
                      {user.role === 'ADMIN' && (
                        <button type="button" className="btn small danger" onClick={() => remove(b)}>Delete</button>
                      )}
                    </td>
                  </tr>
                )
              )}
              {books.length === 0 && (
                <tr>
                  <td colSpan="7" className="empty">No books yet. Add one above or upload a CSV file.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
