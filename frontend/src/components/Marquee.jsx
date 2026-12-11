const TEXT = 'Hello, welcome to MMUST CU Library';

export default function Marquee() {
  const items = Array.from({ length: 8 }, (_, i) => i);
  return (
    <div className="marquee" role="marquee" aria-label={TEXT}>
      <div className="marquee-track">
        {items.concat(items).map((i, n) => (
          <span key={n} className="marquee-item">
            {TEXT} <span className="marquee-cross">✝</span>
          </span>
        ))}
      </div>
    </div>
  );
}
