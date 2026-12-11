import { useCallback, useEffect, useMemo, useState } from 'react';
import { api, formatDate, formatDateTime, query } from '../api';
import Notice from '../components/Notice';

const EMPTY = { first_name: '', last_name: '', phone: '', email: '', book_id: '' };

export default function BorrowPage() {
  const [form, setForm] = useState(EMPTY);
  const [books, setBooks] = useState([]);
  const [bookSearch, setBookSearch] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);
  const [receipt, setReceipt] = useState(null);

  const loadBooks = useCallback(async () => {
    try {
      setBooks(await api.get(`/books${query({ available_only: true })}`));
    } catch (e) {
      setNotice({ kind: 'error', text: e.message });
    }
  }, []);

  useEffect(() => {
    loadBooks();
  }, [loadBooks]);

  const shown = useMemo(() => {
    const needle = bookSearch.trim().toLowerCase();
    return books.filter((b) => !needle || `${b.title} ${b.author} ${b.category}`.toLowerCase().includes(needle));
  }, [books, bookSearch]);

  const set = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setNotice(null);
    setReceipt(null);
    try {
      const loan = await api.post('/loans', { ...form, book_id: Number(form.book_id) });
      setReceipt(loan);
      setForm(EMPTY);
      setBookSearch('');
      loadBooks();
    } catch (err) {
      setNotice({ kind: 'error', text: err.message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid-2">
      <section className="card">
        <h2>Borrow a book</h2>
        <p className="muted">Fill in the borrower&apos;s details. The date and return date are set by the system.</p>
        <Notice notice={notice} onClose={() => setNotice(null)} />

        <form onSubmit={submit} className="form">
          <div className="row">
            <label>
              First name
              <input value={form.first_name} onChange={set('first_name')} required maxLength={40} />
            </label>
            <label>
              Second name
              <input value={form.last_name} onChange={set('last_name')} required maxLength={40} />
            </label>
          </div>
          <label>
            Phone number
            <input type="tel" inputMode="tel" placeholder="0712345678" value={form.phone} onChange={set('phone')} required />
          </label>
          <label>
            Email address
            <input type="email" placeholder="name@example.com" value={form.email} onChange={set('email')} required />
          </label>

          <label>
            Book
            <input type="search" placeholder="Type to search the book list…" value={bookSearch} onChange={(e) => setBookSearch(e.target.value)} />
          </label>
          <select value={form.book_id} onChange={set('book_id')} required size={Math.min(Math.max(shown.length, 2), 6)} className="book-select">
            {shown.map((b) => (
              <option key={b.id} value={b.id}>
                {b.title}
                {b.author ? ` — ${b.author}` : ''} ({b.available_copies} available)
              </option>
            ))}
          </select>
          {books.length === 0 && <p className="muted small">No books are available. Add books on the Books page first.</p>}

          <button className="btn primary wide" disabled={busy || !form.book_id}>
            {busy ? 'Saving…' : 'Issue book'}
          </button>
        </form>
      </section>

      <aside className="card receipt-card">
        <h2>Receipt</h2>
        {receipt ? (
          <div className="receipt">
            <div className="tick">✔</div>
            <p>
              <strong>{receipt.borrower_name}</strong> has borrowed
            </p>
            <p className="book-name">&ldquo;{receipt.book_title}&rdquo;</p>
            <dl>
              <dt>Date borrowed</dt>
              <dd>{formatDateTime(receipt.borrowed_at)}</dd>
              <dt>Return by</dt>
              <dd className="strong">{formatDate(receipt.due_date)}</dd>
              <dt>Phone</dt>
              <dd>{receipt.phone}</dd>
              <dt>Email</dt>
              <dd className="email">{receipt.email}</dd>
            </dl>
            <p className="muted small">A reminder is sent by email, SMS and WhatsApp 3 days before the return date.</p>
          </div>
        ) : (
          <p className="muted">After a book is issued, the details and return date appear here.</p>
        )}
      </aside>
    </div>
  );
}
