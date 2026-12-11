import { useCallback, useEffect, useState } from 'react';
import { api } from '../api';
import BorrowersPanel from '../components/BorrowersPanel';
import Notice from '../components/Notice';

function Stat({ label, value, tone = '' }) {
  return (
    <div className={`stat ${tone}`}>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}

function Channel({ name, ready }) {
  return <span className={`badge ${ready ? 'ok' : 'bad'}`}>{name}: {ready ? 'ready' : 'not set up'}</span>;
}

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [channels, setChannels] = useState(null);
  const [notice, setNotice] = useState(null);
  const [sending, setSending] = useState(false);

  const load = useCallback(async () => {
    try {
      const [s, c] = await Promise.all([api.get('/admin/stats'), api.get('/admin/channels')]);
      setStats(s);
      setChannels(c);
    } catch (e) {
      setNotice({ kind: 'error', text: e.message });
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const runReminders = async () => {
    setSending(true);
    try {
      const r = await api.post('/admin/reminders/run');
      setNotice({ kind: 'ok', text: r.reminded ? `Reminders sent to ${r.reminded} borrower(s).` : 'No borrower needs a reminder right now.' });
      load();
    } catch (e) {
      setNotice({ kind: 'error', text: e.message });
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="stack">
      <Notice notice={notice} onClose={() => setNotice(null)} />

      {stats && (
        <div className="stats">
          <Stat label="Books borrowed (all time)" value={stats.total_borrowed_ever} />
          <Stat label="Not yet returned" value={stats.currently_borrowed} tone="warn" />
          <Stat label="Books remaining in library" value={stats.remaining_in_library} tone="ok" />
          <Stat label="Books returned" value={stats.returned} tone="ok" />
          <Stat label="Overdue" value={stats.overdue} tone="bad" />
          <Stat label="Due in the next 3 days" value={stats.due_soon} tone="warn" />
          <Stat label="Book titles" value={stats.titles} />
          <Stat label="Total copies owned" value={stats.total_copies} />
        </div>
      )}

      {channels && (
        <section className="card">
          <div className="card-head">
            <h2>Return reminders</h2>
            <button type="button" className="btn" onClick={runReminders} disabled={sending}>
              {sending ? 'Sending…' : 'Send due reminders now'}
            </button>
          </div>
          <p className="muted">
            Borrowers are reminded {channels.days_before} days before their return date, automatically every morning.
            {!channels.reminders_enabled && ' Automatic reminders are switched OFF on the server.'}
          </p>
          <div className="chips">
            <Channel name="Email" ready={channels.email} />
            <Channel name="SMS" ready={channels.sms} />
            <Channel name="WhatsApp" ready={channels.whatsapp} />
          </div>
        </section>
      )}

      <BorrowersPanel title="Everyone who borrowed books" onChanged={load} />
    </div>
  );
}
