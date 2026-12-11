import { useCallback, useEffect, useRef, useState } from 'react';
import { api, formatDate, formatDateTime, query } from '../api';
import Notice from './Notice';

const FILTERS = [
  ['all', 'Everyone'],
  ['active', 'Not returned'],
  ['overdue', 'Overdue'],
  ['returned', 'Returned'],
];

function daysLabel(loan) {
  if (loan.status === 'RETURNED') return '—';
  const d = loan.days_remaining;
  if (d < 0) return `${-d} day${d === -1 ? '' : 's'} overdue`;
  if (d === 0) return 'Due today';
  return `${d} day${d === 1 ? '' : 's'}`;
}

function StatusBadge({ status }) {
  if (status === 'RETURNED') return <span className="badge ok">Returned</span>;
  if (status === 'OVERDUE') return <span className="badge bad">Not returned · overdue</span>;
  return <span className="badge warn">Not returned</span>;
}

function csvCell(value) {
  return `"${String(value ?? '').replace(/"/g, '""')}"`;
}

function downloadCsv(items) {
  const header = ['Name', 'Phone', 'Email', 'Book', 'Date borrowed', 'Return by', 'Days remaining', 'Returned?'];
  const rows = items.map((l) => [
    l.borrower_name, l.phone, l.email, l.book_title, formatDateTime(l.borrowed_at), formatDate(l.due_date),
    daysLabel(l), l.status === 'RETURNED' ? `Yes (${formatDateTime(l.returned_at)})` : 'No',
  ]);
  const text = [header, ...rows].map((r) => r.map(csvCell).join(',')).join('\n');
  const url = URL.createObjectURL(new Blob(['\ufeff' + text], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = 'mmust-cu-library-borrowers.csv';
  a.click();
  URL.revokeObjectURL(url);
}

// The borrowers table, used on the librarian's page and on the admin dashboard
export default function BorrowersPanel({ title = 'People who borrowed books', onChanged }) {
  const [status, setStatus] = useState('all');
  const [search, setSearch] = useState('');
  const [debounced, setDebounced] = useState('');
  const [data, setData] = useState({ total: 0, items: [] });
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState(null);
  const [busyId, setBusyId] = useState(null);
  const latest = useRef(0);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(search.trim()), 300);
    return () => clearTimeout(timer);
  }, [search]);

  const load = useCallback(
    async (silent = false) => {
      const mine = ++latest.current;
      if (!silent) setLoading(true);
      try {
        const result = await api.get(`/loans${query({ status, q: debounced })}`);
        if (mine === latest.current) setData(result); // ignore answers that arrive late
      } catch (e) {
        if (mine === latest.current) setNotice({ kind: 'error', text: e.message });
      } finally {
        if (mine === latest.current) setLoading(false);
      }
    },
    [status, debounced]
  );

  useEffect(() => {
    load();
  }, [load]);

  // keeps "days remaining" fresh without anyone pressing refresh
  useEffect(() => {
    const id = setInterval(() => load(true), 60000);
    return () => clearInterval(id);
  }, [load]);

  const act = async (loan, action) => {
    const question =
      action === 'return'
        ? `Mark "${loan.book_title}" as returned by ${loan.borrower_name}?`
        : `Renew "${loan.book_title}" for ${loan.borrower_name}?`;
    if (!window.confirm(question)) return;
    setBusyId(loan.id);
    try {
      const updated = await api.post(`/loans/${loan.id}/${action}`);
      setNotice({
        kind: 'ok',
        text:
          action === 'return'
            ? `${loan.borrower_name} has returned "${loan.book_title}".`
            : `Renewed. New return date: ${formatDate(updated.due_date)}.`,
      });
      await load(true);
      if (onChanged) onChanged();
    } catch (e) {
      setNotice({ kind: 'error', text: e.message });
    } finally {
      setBusyId(null);
    }
  };

  return (
    <section className="card">
      <div className="card-head">
        <h2>{title}</h2>
        <button type="button" className="btn ghost" disabled={!data.items.length} onClick={() => downloadCsv(data.items)}>
          Download list (CSV)
        </button>
      </div>

      <Notice notice={notice} onClose={() => setNotice(null)} />

      <div className="toolbar">
        <div className="tabs">
          {FILTERS.map(([key, label]) => (
            <button key={key} type="button" className={`tab ${status === key ? 'active' : ''}`} onClick={() => setStatus(key)}>
              {label}
            </button>
          ))}
        </div>
        <input
          type="search"
          className="search"
          placeholder="Search name, phone, email or book…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Borrower</th>
              <th>Phone</th>
              <th>Email</th>
              <th>Book</th>
              <th>Date borrowed</th>
              <th>Return by</th>
              <th>Days remaining</th>
              <th>Returned?</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {data.items.map((loan, index) => (
              <tr key={loan.id} className={loan.status === 'OVERDUE' ? 'row-overdue' : ''}>
                <td>{index + 1}</td>
                <td className="strong">{loan.borrower_name}</td>
                <td>{loan.phone}</td>
                <td className="email">{loan.email}</td>
                <td>{loan.book_title}</td>
                <td>{formatDateTime(loan.borrowed_at)}</td>
                <td>{formatDate(loan.due_date)}</td>
                <td className={loan.status === 'OVERDUE' ? 'late' : loan.days_remaining !== null && loan.days_remaining <= 3 ? 'soon' : ''}>
                  {daysLabel(loan)}
                </td>
                <td>
                  <StatusBadge status={loan.status} />
                  {loan.status === 'RETURNED' && <div className="muted small">{formatDateTime(loan.returned_at)}</div>}
                </td>
                <td className="actions">
                  {loan.status !== 'RETURNED' && (
                    <>
                      <button type="button" className="btn small" disabled={busyId === loan.id} onClick={() => act(loan, 'return')}>
                        Returned
                      </button>
                      <button
                        type="button"
                        className="btn small ghost"
                        disabled={busyId === loan.id || !loan.can_renew}
                        title={loan.can_renew ? 'Give more days' : 'Renewal limit reached'}
                        onClick={() => act(loan, 'renew')}
                      >
                        Renew
                      </button>
                    </>
                  )}
                </td>
              </tr>
            ))}
            {!loading && data.items.length === 0 && (
              <tr>
                <td colSpan="10" className="empty">
                  No records found.
                </td>
              </tr>
            )}
            {loading && (
              <tr>
                <td colSpan="10" className="empty">
                  Loading…
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <p className="muted small">
        Showing {data.items.length} of {data.total}.
      </p>
    </section>
  );
}
