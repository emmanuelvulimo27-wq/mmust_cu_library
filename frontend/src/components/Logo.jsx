import { useState } from 'react';

// Put the real MMUST CU logo at frontend/public/logo.png and it is used automatically
export default function Logo({ size = 48 }) {
  const [src, setSrc] = useState('/logo.png');
  return (
    <img
      src={src}
      width={size}
      height={size}
      alt="MMUST CU logo"
      className="logo"
      onError={() => src !== '/logo.svg' && setSrc('/logo.svg')}
    />
  );
}
