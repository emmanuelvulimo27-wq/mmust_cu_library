import { useEffect, useState } from 'react';
import { api, getToken, setToken } from './api';
import useHashRoute from './useHashRoute';
import Logo from './components/Logo';
import Marquee from './components/Marquee';
import Login from './pages/Login';
import BorrowPage from './pages/BorrowPage';
import BorrowersPage from './pages/BorrowersPage';
import BooksPage from './pages/BooksPage';
import DashboardPage from './pages/DashboardPage';
import LibrariansPage from './pages/LibrariansPage';

const LIBRARIAN_PAGES = [
  ['borrow', 'Borrow a Book'],
  ['borrowers', 'Borrowers List'],
  ['books', 'Books'],
];
const ADMIN_PAGES = [['dashboard', 'Dashboard'], ...LIBRARIAN_PAGES, ['librarians', 'Librarians']];

export default function App() {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  const [route, go] = useHashRoute('');

  useEffect(() => {
    if (!getToken()) {
      setReady(true);
      return;
    }
    api
      .get('/auth/me')
      .then(setUser)
      .catch(() => setToken(null))
      .finally(() => setReady(true));
  }, []);

  useEffect(() => {
    const expired = () => setUser(null);
    window.addEventListener('auth-expired', expired);
    return () => window.removeEventListener('auth-expired', expired);
  }, []);

  const logout = () => {
    setToken(null);
    setUser(null);
    window.location.hash = '';
  };

  if (!ready) {
    return (
      <div className="app">
        <Marquee />
        <p className="center muted" style={{ marginTop: 60 }}>Loading…</p>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="app">
        <Marquee />
        <Login onLogin={setUser} />
      </div>
    );
  }

  const pages = user.role === 'ADMIN' ? ADMIN_PAGES : LIBRARIAN_PAGES;
  const current = (pages.find(([key]) => key === route) || pages[0])[0];

  return (
    <div className="app">
      <Marquee />
      <header className="topbar">
        <div className="brand">
          <Logo size={46} />
          <div>
            <div className="brand-title">MMUST Christian Union</div>
            <div className="brand-sub">Library</div>
          </div>
        </div>
        <nav className="nav">
          {pages.map(([key, label]) => (
            <a key={key} href={`#/${key}`} className={current === key ? 'active' : ''} onClick={() => go(key)}>
              {label}
            </a>
          ))}
        </nav>
        <div className="who">
          <span>
            {user.full_name} <small>({user.role === 'ADMIN' ? 'Admin' : 'Librarian'})</small>
          </span>
          <button type="button" className="btn small ghost light" onClick={logout}>
            Log out
          </button>
        </div>
      </header>

      <main className="content">
        {current === 'dashboard' && <DashboardPage />}
        {current === 'borrow' && <BorrowPage />}
        {current === 'borrowers' && <BorrowersPage />}
        {current === 'books' && <BooksPage user={user} />}
        {current === 'librarians' && <LibrariansPage />}
      </main>

      <footer className="footer">MMUST Christian Union · Bible Study Committee</footer>
    </div>
  );
}
