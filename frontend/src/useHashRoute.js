import { useEffect, useState } from 'react';

// Tiny router: the page is whatever comes after # in the address bar, e.g. #/borrowers
export default function useHashRoute(defaultRoute) {
  const read = () => window.location.hash.replace(/^#\/?/, '') || defaultRoute;
  const [route, setRoute] = useState(read);

  useEffect(() => {
    const onChange = () => setRoute(read());
    window.addEventListener('hashchange', onChange);
    return () => window.removeEventListener('hashchange', onChange);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const go = (to) => {
    window.location.hash = `/${to}`;
  };
  return [route, go];
}
