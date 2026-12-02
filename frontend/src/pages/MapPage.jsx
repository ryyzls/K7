import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { getAllHospitals, getFilterOptions } from '../api';
import { colorOf } from '../components/HospitalCard';
import LeafletMap from '../components/LeafletMap';
import { formatDistanceId, formatDurationId, formatNavigationStep, translateInstruction } from '../utils/navigationLocalization';

const MODES = [
  { id: 'driving', label: 'Mobil', icon: 'fa-car' },
  { id: 'motorcycle', label: 'Motor', icon: 'fa-motorcycle' },
  { id: 'foot', label: 'Jalan Kaki', icon: 'fa-person-walking' },
];

const formatDistance = formatDistanceId;
const formatDuration = formatDurationId;

function getDirectionIcon(step) {
  const meta = step?.iconKey ? step : formatNavigationStep(step);
  const iconKey = meta.iconKey || 'straight';
  const ariaLabel = meta.label || 'Lanjutkan';

  // 1. Tiba di tujuan (selalu dicek paling pertama agar tidak tertimpa modifier kanan/kiri)
  if (iconKey === 'arrive') {
    return (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="#dc2626" stroke="#991b1b" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-label={ariaLabel} title={ariaLabel}>
        <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z" />
        <circle cx="12" cy="9" r="2.5" fill="#fff" />
      </svg>
    );
  }

  // 2. Putar balik / U-Turn
  if (iconKey === 'uturn') {
    return (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" aria-label={ariaLabel} title={ariaLabel}>
        <path d="M19 20V9a5 5 0 0 0-10 0v11" />
        <polyline points="5 16 9 20 13 16" />
      </svg>
    );
  }

  // 3. Belok tajam ke kanan
  if (iconKey === 'sharp_right') {
    return (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" aria-label={ariaLabel} title={ariaLabel}>
        <path d="M5 19V11a3 3 0 0 1 3-3h12" />
        <polyline points="15 4 19 8 15 12" />
      </svg>
    );
  }

  // 4. Belok tajam ke kiri
  if (iconKey === 'sharp_left') {
    return (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" aria-label={ariaLabel} title={ariaLabel}>
        <path d="M19 19V11a3 3 0 0 0-3-3H4" />
        <polyline points="9 4 5 8 9 12" />
      </svg>
    );
  }

  // 5. Serong kanan
  if (iconKey === 'slight_right') {
    return (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" aria-label={ariaLabel} title={ariaLabel}>
        <line x1="7" y1="17" x2="17" y2="7" />
        <polyline points="7 7 17 7 17 17" />
      </svg>
    );
  }

  // 6. Serong kiri
  if (iconKey === 'slight_left') {
    return (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" aria-label={ariaLabel} title={ariaLabel}>
        <line x1="17" y1="17" x2="7" y2="7" />
        <polyline points="17 7 7 7 7 17" />
      </svg>
    );
  }

  // 7. Belok kanan
  if (iconKey === 'right') {
    return (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" aria-label={ariaLabel} title={ariaLabel}>
        <path d="M6 19V11a3 3 0 0 1 3-3h9" />
        <polyline points="14 4 18 8 14 12" />
      </svg>
    );
  }

  // 8. Belok kiri
  if (iconKey === 'left') {
    return (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" aria-label={ariaLabel} title={ariaLabel}>
        <path d="M18 19V11a3 3 0 0 0-3-3H9" />
        <polyline points="10 4 6 8 10 12" />
      </svg>
    );
  }

  // 9. Bundaran
  if (iconKey === 'roundabout') {
    return (
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-label={ariaLabel} title={ariaLabel}>
        <circle cx="12" cy="12" r="5" />
        <path d="M12 2a10 10 0 0 1 9 6" />
        <polyline points="21 4 21 8 17 8" />
      </svg>
    );
  }

  // 10. Lurus / Mulai
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" aria-label={ariaLabel} title={ariaLabel}>
      <line x1="12" y1="19" x2="12" y2="5" />
      <polyline points="7 10 12 5 17 10" />
    </svg>
  );
}

export default function MapPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const [hospitals, setHospitals] = useState([]);
  const [options, setOptions] = useState({ kabkota: [] });
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState(searchParams.get('q') || '');
  const [kelasFilter, setKelasFilter] = useState(searchParams.get('kelas') || '');
  const [kabFilter, setKabFilter] = useState(searchParams.get('kabkota') || '');

  const [selectedId, setSelectedId] = useState(searchParams.get('rs') || searchParams.get('destId') || '');
  const [routeActive, setRouteActive] = useState(searchParams.get('route') === '1' || Boolean(searchParams.get('destId')));
  const [routeMode, setRouteMode] = useState(searchParams.get('mode') || 'driving');

  const [routeInfo, setRouteInfo] = useState(null);
  const [routeError, setRouteError] = useState('');
  const [originAddress, setOriginAddress] = useState('');
  const [activeStepIndex, setActiveStepIndex] = useState(null);

  // Reverse-geocode origin coordinates to human-readable street/place name
  useEffect(() => {
    if (!routeInfo?.origin) return undefined;
    const [lat, lon] = routeInfo.origin;
    const controller = new AbortController();
    fetch(`https://photon.komoot.io/reverse?lat=${lat}&lon=${lon}`, {
      signal: controller.signal,
      credentials: 'omit',
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        const place = data?.features?.[0]?.properties;
        if (place) {
          const street = place.street ? [place.street, place.housenumber].filter(Boolean).join(' ') : place.name;
          const addr = [...new Set([street, place.district, place.city || place.county].filter(Boolean))].join(', ');
          if (addr) setOriginAddress(addr);
        }
      })
      .catch(() => {});

    return () => controller.abort();
  }, [routeInfo?.origin]);

  // Fetch hospitals and filter options
  useEffect(() => {
    setLoading(true);
    getAllHospitals()
      .then((items) => {
        setHospitals(items);
        setLoading(false);
      })
      .catch(() => setLoading(false));

    getFilterOptions()
      .then((data) => {
        setOptions({ kabkota: data.kabkota || [] });
      })
      .catch(() => {});
  }, []);

  // Escape key handler
  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === 'Escape') {
        if (routeActive) {
          setRouteActive(false);
          setRouteInfo(null);
          setActiveStepIndex(null);
        } else if (selectedId) {
          setSelectedId('');
        } else {
          navigate(-1);
        }
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [routeActive, selectedId, navigate]);

  // Filter hospitals for list
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return hospitals.filter((h) => {
      if (kelasFilter && h.kelas !== kelasFilter) return false;
      if (kabFilter && h.kabkota !== kabFilter) return false;
      if (q) {
        const target = `${h.nama} ${h.kabkota || ''} ${h.alamat || ''}`.toLowerCase();
        if (!target.includes(q)) return false;
      }
      return true;
    });
  }, [hospitals, query, kelasFilter, kabFilter]);

  const selectedHospital = useMemo(() => {
    return hospitals.find((h) => h.id === selectedId) || null;
  }, [hospitals, selectedId]);

  const startRoute = (h) => {
    setSelectedId(h.id);
    setRouteActive(true);
    setRouteInfo(null);
    setActiveStepIndex(null);
    setRouteError('');
  };

  const handleFocusHospital = (h) => {
    setSelectedId(h.id);
  };

  // If in route mode, render Dennis's .route-page
  if (routeActive && selectedHospital) {
    return (
      <section className="route-page" aria-label="Panduan rute rumah sakit">
        <aside className="route-sidebar">
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              setRouteActive(false);
              setRouteInfo(null);
              setActiveStepIndex(null);
            }}
          >
            <i className="fa-solid fa-arrow-left" aria-hidden="true" /> Kembali ke Peta
          </button>

          <h1>Petunjuk Rute</h1>

          <div className="route-place">
            <small>Lokasi Keberangkatan</small>
            <strong>{originAddress || 'Lokasi Anda (GPS / Otomatis)'}</strong>
            {originAddress && (
              <span style={{ fontSize: '0.78rem', color: 'var(--mute)', display: 'block', marginTop: 2 }}>
                Terdeteksi otomatis via GPS
              </span>
            )}
          </div>

          <div className="route-place">
            <small>Tujuan Rumah Sakit</small>
            <strong>{selectedHospital.nama}</strong>
            <span style={{ fontSize: '0.82rem', color: 'var(--mute)', display: 'block', marginTop: 2 }}>
              {selectedHospital.kabkota}, Sumatera Utara
            </span>
          </div>

          {/* Travel modes */}
          <div className="route-modes">
            {MODES.map((m) => (
              <button
                key={m.id}
                type="button"
                aria-pressed={routeMode === m.id}
                onClick={() => {
                  setRouteMode(m.id);
                  setActiveStepIndex(null);
                }}
              >
                <i className={`fa-solid ${m.icon}`} aria-hidden="true" style={{ fontSize: '1.2rem', marginBottom: 4 }} />
                <span>{m.label}</span>
              </button>
            ))}
          </div>

          {/* Route Summary */}
          {routeInfo ? (
            <div className="route-summary">
              <span>{formatDistance(routeInfo.distance)}</span>
              <span>{formatDuration(routeInfo.duration)}</span>
            </div>
          ) : routeError ? (
            <div style={{ padding: '0.8rem', background: '#fee2e2', borderRadius: 8, color: '#991b1b', margin: '1rem 0', fontSize: '0.85rem' }}>
              <i className="fa-solid fa-triangle-exclamation" /> {routeError}
            </div>
          ) : (
            <div style={{ padding: '1rem 0', textAlign: 'center', color: 'var(--mute)', fontSize: '0.85rem' }}>
              <span className="spin" style={{ display: 'inline-block', marginRight: 6 }} /> Menghitung rute tercepat...
            </div>
          )}

          {/* Turn-by-Turn Instructions */}
          {routeInfo?.instructions?.length > 0 && (
            <div style={{ marginTop: '1.25rem' }}>
              <h3 style={{ fontSize: '0.92rem', fontWeight: 800, margin: '0 0 0.8rem', color: 'var(--ink)' }}>
                Petunjuk Arah Belokan
              </h3>
              <ol style={{ listStyle: 'none', padding: 0, margin: 0, display: 'grid', gap: '0.6rem' }}>
                {routeInfo.instructions.map((step, idx) => {
                  const isActive = idx === activeStepIndex;
                  const hasCoord = step.lat != null && step.lon != null;
                  return (
                    <li key={idx}>
                      <button
                        type="button"
                        onClick={() => hasCoord && setActiveStepIndex(idx)}
                        aria-pressed={isActive}
                        className={`route-step-btn${isActive ? ' is-active' : ''}`}
                        style={{
                          width: '100%',
                          textAlign: 'left',
                          display: 'flex',
                          alignItems: 'flex-start',
                          gap: '0.65rem',
                          fontSize: '0.82rem',
                          padding: '0.55rem 0.65rem',
                          borderRadius: 8,
                          background: isActive ? '#f0fdfa' : idx % 2 === 0 ? '#f8fafc' : '#fff',
                          border: isActive ? '1.5px solid #0f766e' : '1px solid #f1f5f9',
                          cursor: hasCoord ? 'pointer' : 'default',
                          transition: 'background 0.15s ease, border-color 0.15s ease',
                        }}
                      >
                        <span
                          style={{
                            minWidth: 26,
                            height: 26,
                            borderRadius: 6,
                            background: isActive ? '#0f766e' : 'var(--toba-mist)',
                            color: isActive ? '#fff' : 'var(--toba-d)',
                            display: 'grid',
                            placeItems: 'center',
                            flexShrink: 0,
                            marginTop: 2,
                          }}
                        >
                          {getDirectionIcon(step)}
                        </span>
                        <div style={{ flex: 1 }}>
                          <div style={{ fontWeight: 600, color: 'var(--ink)' }}>{translateInstruction(step.text)}</div>
                          {step.distance > 0 && (
                            <div style={{ fontSize: '0.74rem', color: 'var(--mute)', marginTop: 2 }}>
                              {formatDistance(step.distance)}
                            </div>
                          )}
                        </div>
                      </button>
                    </li>
                  );
                })}
              </ol>
            </div>
          )}

          <div style={{ marginTop: '1.5rem', display: 'flex', gap: '0.6rem' }}>
            <Link
              className="btn btn-primary"
              style={{ flex: 1 }}
              to={`/rumah-sakit/${encodeURIComponent(selectedHospital.id)}`}
            >
              Lihat Detail RS
            </Link>
          </div>
        </aside>

        {/* Route Map Host */}
        <div className="route-map-host">
          <LeafletMap
            hospitals={[]}
            selectedId={null}
            showPopup={false}
            routeTarget={selectedHospital}
            routeMode={routeMode}
            focusedStep={activeStepIndex != null ? routeInfo?.instructions?.[activeStepIndex] || null : null}
            onRouteInfo={(info) => {
              setRouteInfo(info);
              setActiveStepIndex(null);
              setRouteError('');
            }}
            onRouteError={(err) => setRouteError(err.message || 'Gagal menghitung rute')}
            className="w-full h-full"
          />
        </div>
      </section>
    );
  }

  // Fullscreen hospital map page (openHospitalMap layout)
  return (
    <section className="hospital-map-page" id="hospital-map-page" aria-label="Jelajahi rumah sakit melalui peta">
      {/* Sidebar */}
      <aside className="hospital-map-sidebar">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '0.5rem' }}>
          <button type="button" className="btn btn-ghost" id="hospital-map-back" onClick={() => navigate(-1)}>
            <i className="fa-solid fa-arrow-left" aria-hidden="true" /> Kembali
          </button>
          <Link to="/pencarian" className="btn btn-ghost" style={{ fontSize: '0.76rem' }}>
            Katalog
          </Link>
        </div>

        <h2>Peta Rumah Sakit</h2>
        <p id="hospital-map-count" role="status" style={{ fontSize: '0.82rem', color: 'var(--mute)', margin: '0 0 10px' }}>
          {loading ? 'Memuat data peta...' : `${filtered.length} rumah sakit dalam hasil pencarian`}
        </p>

        <input
          id="hospital-map-search"
          type="search"
          placeholder="Cari nama atau wilayah..."
          aria-label="Cari rumah sakit di peta"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />

        {/* Filter pills */}
        <div style={{ display: 'flex', gap: '0.35rem', overflowX: 'auto', paddingBottom: '0.5rem', marginBottom: '0.8rem' }}>
          <button
            type="button"
            className={`btn ${!kelasFilter ? 'btn-primary' : 'btn-ghost'}`}
            style={{ padding: '0.25rem 0.6rem', fontSize: '0.74rem' }}
            onClick={() => setKelasFilter('')}
          >
            Semua
          </button>
          {['A', 'B', 'C', 'D'].map((k) => (
            <button
              key={k}
              type="button"
              className={`btn ${kelasFilter === k ? 'btn-primary' : 'btn-ghost'}`}
              style={{ padding: '0.25rem 0.6rem', fontSize: '0.74rem' }}
              onClick={() => setKelasFilter(kelasFilter === k ? '' : k)}
            >
              Kelas {k}
            </button>
          ))}
        </div>

        {/* Hospital Card List in Sidebar */}
        <div id="hospital-map-list" style={{ overflowY: 'auto', flex: 1, paddingRight: 4 }}>
          {filtered.length === 0 ? (
            <p style={{ color: 'var(--mute)', fontSize: '0.85rem' }}>Tidak ada rumah sakit yang sesuai.</p>
          ) : (
            filtered.map((h) => (
              <article key={h.id} className="map-hospital-card">
                {h.foto && (
                  <img
                    src={h.foto}
                    alt={h.nama}
                    loading="lazy"
                    onError={(e) => {
                      e.currentTarget.style.display = 'none';
                    }}
                  />
                )}
                <h3>{h.nama}</h3>
                <p>{h.kabkota || 'Wilayah belum tersedia'}</p>
                <p>Kelas {h.kelas || 'belum tersedia'}</p>
                <div className="map-hospital-actions">
                  {h.lat != null && h.lon != null && (
                    <button
                      className="btn btn-ghost"
                      type="button"
                      onClick={() => handleFocusHospital(h)}
                    >
                      Lihat di peta
                    </button>
                  )}
                  <Link className="btn btn-primary" to={`/rumah-sakit/${encodeURIComponent(h.id)}`}>
                    Lihat Detail
                  </Link>
                  {h.lat != null && h.lon != null && (
                    <button
                      className="btn btn-ghost"
                      type="button"
                      onClick={() => startRoute(h)}
                      title="Petunjuk Rute"
                    >
                      <i className="fa-solid fa-diamond-turn-right" aria-hidden="true" /> Rute
                    </button>
                  )}
                </div>
              </article>
            ))
          )}
        </div>
      </aside>

      {/* Map Canvas */}
      <div id="hospital-map-canvas" aria-label="Peta persebaran rumah sakit">
        <LeafletMap
          hospitals={filtered}
          selectedId={selectedId}
          onSelect={(h) => setSelectedId(h ? h.id : '')}
          fit
          className="w-full h-full rounded-[22px] overflow-hidden"
        />
      </div>
    </section>
  );
}
