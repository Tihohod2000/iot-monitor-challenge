import { useState, useEffect } from 'react';
import './App.css';

const API_BASE = 'http://localhost:8000';

function App() {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filterSeverity, setFilterSeverity] = useState('');
  const [filterSensorId, setFilterSensorId] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({
    sensor_id: 'sensor-01',
    location: 'Склад А',
    temperature: 25,
    humidity: 50,
  });

  const fetchEvents = async () => {
    try {
      const params = new URLSearchParams();
      if (filterSeverity) params.append('severity', filterSeverity);
      if (filterSensorId) params.append('sensor_id', filterSensorId);
      params.append('limit', 100);

      const res = await fetch(`${API_BASE}/api/events?${params}`);
      if (res.ok) {
        const data = await res.json();
        setEvents(data);
      }
    } catch (err) {
      console.error('Failed to fetch events:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEvents();
    const interval = setInterval(fetchEvents, 3000);
    return () => clearInterval(interval);
  }, [filterSeverity, filterSensorId]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch(`${API_BASE}/webhooks/sensor`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...formData,
          timestamp: new Date().toISOString(),
        }),
      });
      if (res.ok) {
        alert('Событие отправлено на обработку');
        setShowForm(false);
        fetchEvents();
      }
    } catch (err) {
      console.error('Failed to send event:', err);
      alert('Ошибка отправки');
    }
  };

  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'critical': return '#ffebee';
      case 'warning': return '#fff8e1';
      default: return '#e8f5e9';
    }
  };

  const getSeverityBadgeColor = (severity) => {
    switch (severity) {
      case 'critical': return '#d32f2f';
      case 'warning': return '#f57c00';
      default: return '#388e3c';
    }
  };

  const criticalToday = events.filter(e => {
    const today = new Date().toDateString();
    return e.severity === 'critical' && new Date(e.created_at).toDateString() === today;
  }).length;

  const filteredEvents = events.filter(e => {
    if (filterSeverity && e.severity !== filterSeverity) return false;
    if (filterSensorId && e.sensor_id !== filterSensorId) return false;
    return true;
  });

  return (
    <div className="app">
      <header className="header">
        <h1>🌡️ IoT Monitor</h1>
        <button onClick={() => setShowForm(!showForm)} className="btn-primary">
          {showForm ? 'Закрыть' : 'Симулировать датчик'}
        </button>
      </header>

      {showForm && (
        <form onSubmit={handleSubmit} className="simulate-form">
          <h3>Симуляция датчика</h3>
          <div className="form-row">
            <input
              type="text"
              placeholder="Sensor ID"
              value={formData.sensor_id}
              onChange={e => setFormData({...formData, sensor_id: e.target.value})}
              required
            />
            <input
              type="text"
              placeholder="Location"
              value={formData.location}
              onChange={e => setFormData({...formData, location: e.target.value})}
              required
            />
          </div>
          <div className="form-row">
            <input
              type="number"
              step="0.1"
              placeholder="Temperature (°C)"
              value={formData.temperature}
              onChange={e => setFormData({...formData, temperature: parseFloat(e.target.value)})}
              required
            />
            <input
              type="number"
              step="0.1"
              placeholder="Humidity (%)"
              value={formData.humidity}
              onChange={e => setFormData({...formData, humidity: parseFloat(e.target.value)})}
              required
            />
          </div>
          <button type="submit" className="btn-success">Отправить</button>
        </form>
      )}

      <div className="cards">
        <div className="card">
          <h3>Всего событий</h3>
          <p className="card-value">{events.length}</p>
        </div>
        <div className="card">
          <h3>Critical за сегодня</h3>
          <p className="card-value critical">{criticalToday}</p>
        </div>
        <div className="card">
          <h3>Последнее событие</h3>
          <p className="card-value">
            {events[0] ? new Date(events[0].created_at).toLocaleString() : '—'}
          </p>
        </div>
      </div>

      <div className="filters">
        <select value={filterSeverity} onChange={e => setFilterSeverity(e.target.value)}>
          <option value="">Все severity</option>
          <option value="normal">normal</option>
          <option value="warning">warning</option>
          <option value="critical">critical</option>
        </select>
        <input
          type="text"
          placeholder="Filter by sensor_id"
          value={filterSensorId}
          onChange={e => setFilterSensorId(e.target.value)}
        />
        <button onClick={fetchEvents} className="btn-secondary">Обновить</button>
      </div>

      {loading ? (
        <p>Загрузка...</p>
      ) : (
        <table className="events-table">
          <thead>
            <tr>
              <th>Время</th>
              <th>Sensor ID</th>
              <th>Location</th>
              <th>Temp (°C)</th>
              <th>Humidity (%)</th>
              <th>Severity</th>
              <th>Notification</th>
            </tr>
          </thead>
          <tbody>
            {filteredEvents.map(event => (
              <tr key={event.id} style={{ backgroundColor: getSeverityColor(event.severity) }}>
                <td>{new Date(event.created_at).toLocaleString()}</td>
                <td>{event.sensor_id}</td>
                <td>{event.location}</td>
                <td>{event.temperature}</td>
                <td>{event.humidity}</td>
                <td>
                  <span
                    className="severity-badge"
                    style={{ backgroundColor: getSeverityBadgeColor(event.severity) }}
                  >
                    {event.severity}
                  </span>
                </td>
                <td>{event.notification_sent ? '✅' : '❌'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default App;
