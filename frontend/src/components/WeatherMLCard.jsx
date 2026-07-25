import React from 'react';

function ScoreBar({ score }) {
  const color = score >= 85 ? '#1D9E75' : score >= 70 ? '#BA7517' : '#D85A30';
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
      <div style={{ flex: 1, height: 3, background: '#f0ede8', borderRadius: 2, overflow: 'hidden' }}>
        <div style={{ width: `${score}%`, height: '100%', background: color, borderRadius: 2, transition: 'width 0.6s ease' }} />
      </div>
      <span style={{ fontSize: 10, color, fontWeight: 600, minWidth: 28 }}>{score}</span>
    </div>
  );
}

function BestDayCard({ data }) {
  const days = data.all_days || [];
  const best = data.best_day;
  const bestDate = best?.date;

  return (
    <div>
      <div className="card-header">
        <span className="card-label">Best day this week</span>
        <span className="card-tag">{data.city}</span>
      </div>
      <div style={{ padding: '10px 10px 6px' }}>
        {best && (
          <div style={{
            background: '#f0faf5',
            border: '0.5px solid #9FE1CB',
            borderRadius: 8,
            padding: '8px 12px',
            marginBottom: 8,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}>
            <div>
              <div style={{ fontSize: 11, fontWeight: 600, color: '#085041', marginBottom: 2 }}>
                {new Date(best.date + 'T12:00:00').toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric' })}
              </div>
              <div style={{ fontSize: 10, color: '#1D9E75' }}>
                {best.temp_max}°C high · {best.precip_prob}% rain · {best.wind} km/h wind
              </div>
            </div>
            <div style={{ fontSize: 22, fontWeight: 300, color: '#1D9E75' }}>{best.temp_max}°</div>
          </div>
        )}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
          {days.map((d, i) => {
            const isB = d.date === bestDate;
            const weekday = new Date(d.date + 'T12:00:00').toLocaleDateString('en-US', { weekday: 'short' });
            const dateStr = new Date(d.date + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
            return (
              <div key={i} style={{
                display: 'grid',
                gridTemplateColumns: '60px 32px 1fr 36px',
                alignItems: 'center',
                gap: 8,
                padding: '3px 4px',
                borderRadius: 5,
                background: isB ? '#f0faf5' : 'transparent',
              }}>
                <span style={{ fontSize: 10, color: isB ? '#085041' : '#888', fontWeight: isB ? 600 : 400 }}>
                  {weekday} {dateStr.split(' ')[1]}
                </span>
                <span style={{ fontSize: 10, color: '#1a1a1a', fontWeight: 500 }}>{d.temp_max}°</span>
                <ScoreBar score={d.score} />
                <span style={{ fontSize: 9, color: '#bbb', textAlign: 'right' }}>{d.precip_prob}%🌧</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function WeekendRainCard({ data }) {
  const weekend = data.weekend || [];
  const colorMap = {
    'no rain expected': '#1D9E75',
    'possibly': '#BA7517',
    'yes, expect rain': '#D85A30',
  };
  const color = colorMap[data.outlook] || '#888';

  return (
    <div>
      <div className="card-header">
        <span className="card-label">Weekend forecast</span>
        <span className="card-tag">{data.city}</span>
      </div>
      <div style={{ padding: 10 }}>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          marginBottom: 10,
          padding: '6px 10px',
          background: `${color}11`,
          border: `0.5px solid ${color}44`,
          borderRadius: 7,
        }}>
          <span style={{ fontSize: 16 }}>
            {data.outlook === 'no rain expected' ? '☀️' : data.outlook === 'possibly' ? '⛅' : '🌧️'}
          </span>
          <div>
            <div style={{ fontSize: 11, fontWeight: 600, color, textTransform: 'capitalize' }}>{data.outlook}</div>
            <div style={{ fontSize: 10, color: '#aaa' }}>{data.avg_rain_probability}% avg rain chance</div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          {weekend.map((d, i) => (
            <div key={i} style={{
              flex: 1,
              background: '#fafaf8',
              border: '0.5px solid #f0ede8',
              borderRadius: 7,
              padding: '8px 10px',
              textAlign: 'center'
            }}>
              <div style={{ fontSize: 10, fontWeight: 600, color: '#1a1a1a', marginBottom: 3 }}>{d.day}</div>
              <div style={{ fontSize: 18, fontWeight: 300, color: '#1a1a1a', marginBottom: 3 }}>{d.temp_max}°</div>
              <div style={{ fontSize: 10, color: d.precip_prob >= 50 ? '#D85A30' : '#aaa' }}>{d.precip_prob}% rain</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function TrendCard({ data }) {
  const days = data.daily_highs || [];
  const trendColor = data.trend === 'warming' ? '#D85A30' : data.trend === 'cooling' ? '#1D9E75' : '#888';
  const trendIcon = data.trend === 'warming' ? '↗' : data.trend === 'cooling' ? '↘' : '→';
  const temps = days.map(d => d.temp);
  const minT = Math.min(...temps) - 2;
  const maxT = Math.max(...temps) + 2;
  const range = maxT - minT;
  const W = 220, H = 48;

  return (
    <div>
      <div className="card-header">
        <span className="card-label">Temperature trend</span>
        <span className="card-tag">{data.city}</span>
      </div>
      <div style={{ padding: 10 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
          <span style={{ fontSize: 18, color: trendColor }}>{trendIcon}</span>
          <div>
            <div style={{ fontSize: 11, fontWeight: 600, color: trendColor, textTransform: 'capitalize' }}>{data.trend}</div>
            <div style={{ fontSize: 10, color: '#aaa' }}>avg {data.avg_temp}°C · {data.delta > 0 ? '+' : ''}{data.delta}°C this week</div>
          </div>
        </div>
        {days.length > 0 && (
          <svg width="100%" viewBox={`0 0 ${W} ${H}`} style={{ overflow: 'visible' }}>
            <polyline
              points={days.map((d, i) => {
                const x = (i / (days.length - 1)) * (W - 20) + 10;
                const y = H - ((d.temp - minT) / range) * (H - 10) - 5;
                return `${x},${y}`;
              }).join(' ')}
              fill="none"
              stroke={trendColor}
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {days.map((d, i) => {
              const x = (i / (days.length - 1)) * (W - 20) + 10;
              const y = H - ((d.temp - minT) / range) * (H - 10) - 5;
              return (
                <g key={i}>
                  <circle cx={x} cy={y} r={3} fill={trendColor} />
                  <text x={x} y={H + 8} textAnchor="middle" fontSize="8" fill="#bbb">
                    {new Date(d.date + 'T12:00:00').toLocaleDateString('en-US', { weekday: 'narrow' })}
                  </text>
                  <text x={x} y={y - 6} textAnchor="middle" fontSize="8" fill={trendColor}>{d.temp}°</text>
                </g>
              );
            })}
          </svg>
        )}
      </div>
    </div>
  );
}

function HistoryCard({ data }) {
  const pct = data.percentile || 50;
  const diffColor = data.difference > 0 ? '#D85A30' : '#1D9E75';

  return (
    <div>
      <div className="card-header">
        <span className="card-label">vs 30-year average</span>
        <span className="card-tag">{data.city}</span>
      </div>
      <div style={{ padding: 10 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 10 }}>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 9, color: '#bbb', marginBottom: 3, textTransform: 'uppercase', letterSpacing: 1 }}>Today</div>
            <div style={{ fontSize: 24, fontWeight: 300, color: '#1a1a1a' }}>{data.current_max}°</div>
          </div>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 9, color: '#bbb', marginBottom: 3, textTransform: 'uppercase', letterSpacing: 1 }}>30yr avg</div>
            <div style={{ fontSize: 24, fontWeight: 300, color: '#aaa' }}>{data.historical_mean}°</div>
          </div>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 9, color: '#bbb', marginBottom: 3, textTransform: 'uppercase', letterSpacing: 1 }}>Diff</div>
            <div style={{ fontSize: 24, fontWeight: 300, color: diffColor }}>
              {data.difference > 0 ? '+' : ''}{data.difference}°
            </div>
          </div>
        </div>
        <div style={{ marginBottom: 6 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 3 }}>
            <span style={{ fontSize: 9, color: '#bbb', textTransform: 'uppercase', letterSpacing: 1 }}>Percentile rank</span>
            <span style={{ fontSize: 9, color: diffColor, fontWeight: 600 }}>{pct}th</span>
          </div>
          <div style={{ height: 4, background: '#f0ede8', borderRadius: 2, overflow: 'hidden' }}>
            <div style={{ width: `${pct}%`, height: '100%', background: diffColor, borderRadius: 2 }} />
          </div>
        </div>
        <div style={{ fontSize: 10, color: '#888', textTransform: 'capitalize' }}>{data.assessment}</div>
      </div>
    </div>
  );
}

function TypicalCard({ data }) {
  return (
    <div>
      <div className="card-header">
        <span className="card-label">Typical weather</span>
        <span className="card-tag">{data.city} · {data.month}</span>
      </div>
      <div style={{ padding: 10 }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 6, marginBottom: 8 }}>
          <div style={{ background: '#fafaf8', border: '0.5px solid #f0ede8', borderRadius: 7, padding: '7px 10px' }}>
            <div style={{ fontSize: 8, color: '#bbb', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 3 }}>Avg high</div>
            <div style={{ fontSize: 20, fontWeight: 300, color: '#D85A30' }}>{data.avg_max}°C</div>
          </div>
          <div style={{ background: '#fafaf8', border: '0.5px solid #f0ede8', borderRadius: 7, padding: '7px 10px' }}>
            <div style={{ fontSize: 8, color: '#bbb', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 3 }}>Avg low</div>
            <div style={{ fontSize: 20, fontWeight: 300, color: '#1D9E75' }}>{data.avg_min}°C</div>
          </div>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 6 }}>
          <div style={{ background: '#fafaf8', border: '0.5px solid #f0ede8', borderRadius: 7, padding: '7px 10px' }}>
            <div style={{ fontSize: 8, color: '#bbb', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 3 }}>Rainy days</div>
            <div style={{ fontSize: 20, fontWeight: 300, color: '#7F77DD' }}>{data.typical_rainy_days}</div>
          </div>
          <div style={{ background: '#fafaf8', border: '0.5px solid #f0ede8', borderRadius: 7, padding: '7px 10px' }}>
            <div style={{ fontSize: 8, color: '#bbb', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 3 }}>Daily rain</div>
            <div style={{ fontSize: 20, fontWeight: 300, color: '#7F77DD' }}>{data.avg_daily_precip}mm</div>
          </div>
        </div>
        <div style={{ marginTop: 6, fontSize: 9, color: '#bbb' }}>Based on {data.sample_size_days} days of historical data</div>
      </div>
    </div>
  );
}

export default function WeatherMLCard({ data, action }) {
  if (!data) return null;

  const inner = (() => {
    switch (action) {
      case 'weather_best_day':     return <BestDayCard data={data} />;
      case 'weather_weekend_rain': return <WeekendRainCard data={data} />;
      case 'weather_trend':        return <TrendCard data={data} />;
      case 'weather_vs_history':   return <HistoryCard data={data} />;
      case 'weather_typical':      return <TypicalCard data={data} />;
      default: return null;
    }
  })();

  if (!inner) return null;

  return (
    <div className="weather-card" style={{ maxWidth: '90%' }}>
      {inner}
    </div>
  );
}