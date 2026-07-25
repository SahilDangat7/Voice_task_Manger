import React, { useRef, useEffect, useState } from 'react';

const AGENTS = [
  { id: 'wiki',    label: 'Wiki',    sub: 'knowledge',     action: 'wiki_search', color: '#534AB7', fill: '#EEEDFE', stroke: '#AFA9EC', textColor: '#3C3489', x: 0.22, y: 0.16 },
  { id: 'search',  label: 'Search',  sub: 'real-time web', action: 'web_search',  color: '#534AB7', fill: '#EEEDFE', stroke: '#AFA9EC', textColor: '#3C3489', x: 0.50, y: 0.12 },
  { id: 'weather', label: 'Weather', sub: 'forecast',      action: 'get_weather', color: '#0F6E56', fill: '#E1F5EE', stroke: '#5DCAA5', textColor: '#085041', x: 0.78, y: 0.16 },
  { id: 'finance', label: 'Finance', sub: 'rates · fx',    action: 'get_rate',    color: '#854F0B', fill: '#FAEEDA', stroke: '#EF9F27', textColor: '#633806', x: 0.14, y: 0.62 },
  { id: 'news',    label: 'News',    sub: 'headlines',     action: 'get_news',    color: '#993C1D', fill: '#FAECE7', stroke: '#F0997B', textColor: '#712B13', x: 0.86, y: 0.62 },
  { id: 'gmail',   label: 'Gmail',   sub: 'email · cal',   action: 'gmail_unread',color: '#993C1D', fill: '#FAECE7', stroke: '#F0997B', textColor: '#712B13', x: 0.36, y: 0.80 },
  { id: 'docs',    label: 'Docs',    sub: 'knowledge base',action: 'doc_query',   color: '#0F6E56', fill: '#E1F5EE', stroke: '#5DCAA5', textColor: '#085041', x: 0.64, y: 0.80 },
];

const PILL_W = 90;
const PILL_H = 36;
const RX = 18;

export default function AgentGraph({ status, lastAction, transcript }) {
  const containerRef = useRef(null);
  const [dims, setDims] = useState({ w: 800, h: 500 });

  useEffect(() => {
    const obs = new ResizeObserver(entries => {
      const { width, height } = entries[0].contentRect;
      setDims({ w: Math.max(width, 400), h: Math.max(height, 300) });
    });
    if (containerRef.current) obs.observe(containerRef.current);
    return () => obs.disconnect();
  }, []);

  const { w, h } = dims;
  const cx = w * 0.50;
  const cy = h * 0.44;

  const agents = AGENTS.map(a => ({
    ...a,
    px: w * a.x,
    py: h * a.y,
    active: lastAction && (
      a.action === lastAction ||
      (a.action === 'get_rate' && lastAction === 'convert') ||
      (a.action === 'web_search' && lastAction === 'web_search_news') ||
      (a.action === 'gmail_unread' && [
        'gmail_unread','gmail_search','gmail_draft','gmail_send',
        'calendar_upcoming','calendar_day','calendar_create','calendar_freebusy'
      ].indexOf(lastAction) > -1) ||
      (a.action === 'doc_query' && lastAction === 'doc_list')
    ),
  }));

  const orbR = 44;

  return (
    <div ref={containerRef} style={{ position: 'absolute', inset: 0 }}>
      <svg
        width="100%"
        height="100%"
        viewBox={`0 0 ${w} ${h}`}
        xmlns="http://www.w3.org/2000/svg"
        style={{ position: 'absolute', inset: 0 }}
      >
        {agents.map(a => {
          const dx = a.px - cx;
          const dy = a.py - cy;
          const dist = Math.sqrt(dx * dx + dy * dy);
          const nx = dx / dist;
          const ny = dy / dist;

          const x1 = cx + nx * (orbR + 2);
          const y1 = cy + ny * (orbR + 2);

          const hw = PILL_W / 2;
          const hh = PILL_H / 2;
          const edgeX = a.px - nx * (hw + 2);
          const edgeY = a.py - ny * (hh + 2);

          return (
            <line
              key={`line-${a.id}`}
              x1={x1} y1={y1}
              x2={edgeX} y2={edgeY}
              stroke={a.active ? a.color : '#dedad4'}
              strokeWidth={a.active ? 1.5 : 0.75}
              strokeDasharray={a.active ? 'none' : 'none'}
              opacity={a.active ? 1 : 0.7}
            />
          );
        })}

        <circle cx={cx} cy={cy} r={orbR + 18} fill="none" stroke="#1a1a1a" strokeWidth="0.5" opacity="0.06" />
        <circle cx={cx} cy={cy} r={orbR + 28} fill="none" stroke="#1a1a1a" strokeWidth="0.5" opacity="0.03" />
        <circle cx={cx} cy={cy} r={orbR} fill="#1a1a1a" />

        <text
          x={cx} y={cy - 7}
          textAnchor="middle"
          dominantBaseline="central"
          fill="#fff"
          fontSize="11"
          fontWeight="500"
          fontFamily="'DM Mono', monospace"
          letterSpacing="3"
        >
          JARVIS
        </text>
        <text
          x={cx} y={cy + 10}
          textAnchor="middle"
          fill="#888"
          fontSize="8"
          fontFamily="'DM Mono', monospace"
          letterSpacing="1.5"
        >
          {status === 'listening'   ? 'LISTENING'  :
           status === 'processing'  ? 'THINKING'   :
           status === 'speaking'    ? 'SPEAKING'   :
           status === 'wake_listen' ? 'STANDBY'    : 'CLICK TO START'}
        </text>

        {agents.map(a => (
          <g key={a.id} style={{ cursor: 'pointer' }}>
            <rect
              x={a.px - PILL_W / 2}
              y={a.py - PILL_H / 2}
              width={PILL_W}
              height={PILL_H}
              rx={RX}
              fill={a.fill}
              stroke={a.active ? a.color : a.stroke}
              strokeWidth={a.active ? 1.5 : 0.75}
            />
            {a.active && (
              <rect
                x={a.px - PILL_W / 2 - 4}
                y={a.py - PILL_H / 2 - 4}
                width={PILL_W + 8}
                height={PILL_H + 8}
                rx={RX + 4}
                fill="none"
                stroke={a.color}
                strokeWidth="0.5"
                opacity="0.35"
              />
            )}
            <text
              x={a.px}
              y={a.py - 5}
              textAnchor="middle"
              dominantBaseline="central"
              fill={a.textColor}
              fontSize="11"
              fontWeight="500"
              fontFamily="'DM Sans', -apple-system, sans-serif"
            >
              {a.label}
            </text>
            <text
              x={a.px}
              y={a.py + 9}
              textAnchor="middle"
              fill={a.color}
              fontSize="8"
              fontFamily="'DM Mono', monospace"
              letterSpacing="0.3"
              opacity="0.75"
            >
              {a.sub}
            </text>
          </g>
        ))}

        {transcript && (
          <text
            x={cx}
            y={22}
            textAnchor="middle"
            fill="#b5b2ab"
            fontSize="10"
            fontStyle="italic"
            fontFamily="'DM Sans', sans-serif"
          >
            "{transcript.length > 52 ? transcript.slice(0, 52) + '…' : transcript}"
          </text>
        )}

        <text
          x={cx}
          y={h - 14}
          textAnchor="middle"
          fill="#ccc9c2"
          fontSize="8"
          fontFamily="'DM Mono', monospace"
          letterSpacing="2"
        >
          SAY "HEY JARVIS" TO ACTIVATE
        </text>
      </svg>
    </div>
  );
}