import React from 'react';

export default function WeatherCard({ data }) {
  if (!data) return null;
  const forecast = (data.forecast || []).slice(0, 3);
  return (
    <div className="weather-card">
      <div className="card-header">
        <span className="card-label">Weather — {data.city}</span>
        <span className="card-tag">{data.country}</span>
      </div>
      <div className="weather-body">
        <div className="weather-main">
          <div>
            <div className="weather-temp">{data.temperature}°C</div>
            <div className="weather-desc">{data.description}</div>
          </div>
          <div className="weather-icon">{data.icon}</div>
        </div>
        <div className="weather-stats">
          <div className="weather-stat">
            <div className="weather-stat-label">Feels like</div>
            <div className="weather-stat-value">{data.feels_like}°C</div>
          </div>
          <div className="weather-stat">
            <div className="weather-stat-label">Humidity</div>
            <div className="weather-stat-value">{data.humidity}%</div>
          </div>
          <div className="weather-stat">
            <div className="weather-stat-label">Wind</div>
            <div className="weather-stat-value">{data.wind_speed} km/h</div>
          </div>
        </div>
        {forecast.length > 0 && (
          <div className="weather-forecast">
            {forecast.map((day, i) => (
              <div key={i} className="weather-forecast-day">
                <div className="forecast-date">{day.date}</div>
                <div className="forecast-icon">{day.icon}</div>
                <div className="forecast-temps">
                  <span className="forecast-high">{day.temp_max}°</span>
                  {' / '}
                  <span className="forecast-low">{day.temp_min}°</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}