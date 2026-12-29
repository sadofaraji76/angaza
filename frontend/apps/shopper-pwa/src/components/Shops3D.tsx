import React, { useEffect, useRef } from 'react';
import './shops3d.css';

const shops = [
  ['Simu', '📱🎧', '🔌⌚'], ['Viatu', '👟👠', '🥾👞'], ['Jikoni', '🍳🫖', '🔪🥣'],
  ['Nguo', '👗👔', '🧢👜'], ['Urembo', '💄🧴', '🪞💅'], ['Nyumbani', '🛋️💡', '🪑🕰️'],
];

export default function Shops3D() {
  const ring = useRef<HTMLDivElement>(null);
  const angle = useRef(0);
  const lastX = useRef<number | null>(null);

  useEffect(() => {
    const spin = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let frame = 0;
    const draw = () => {
      if (spin && lastX.current === null) angle.current += 0.25;
      if (ring.current) ring.current.style.transform = `translateZ(-190px) rotateY(${angle.current}deg)`;
      frame = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, []);

  const stop = () => { lastX.current = null; };

  return (
    <section
      className="s3d"
      onPointerDown={(e) => { lastX.current = e.clientX; e.currentTarget.setPointerCapture(e.pointerId); }}
      onPointerMove={(e) => {
        if (lastX.current === null) return;
        angle.current += (e.clientX - lastX.current) * 0.4;
        lastX.current = e.clientX;
      }}
      onPointerUp={stop}
      onPointerCancel={stop}
    >
      <div className="s3d-ring" ref={ring}>
        {shops.map(([name, top, bottom], i) => (
          <div className="s3d-shop" key={name} style={{ transform: `rotateY(${i * 60}deg) translateZ(190px)` }}>
            <div className="s3d-row">{top}</div>
            <div className="s3d-row">{bottom}</div>
            <b>Duka la {name}</b>
          </div>
        ))}
      </div>
    </section>
  );
}
