import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { getGoogleAuthConfig } from '../api';
import { useApp } from '../context/AppContext';

const DEMO_ACCOUNTS = [
  { username: 'pasien_demo', label: 'Budi Santoso (pasien_demo)' },
  { username: 'rizal_medan', label: 'Fahri Arizal (rizal_medan)' },
  { username: 'siti_aminah', label: 'Siti Aminah (siti_aminah)' },
];

function GoogleIcon() {
  return (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
      <path
        fill="#4285F4"
        d="M23.49 12.27c0-.79-.07-1.54-.2-2.27H12v4.3h6.45a5.52 5.52 0 0 1-2.39 3.62v3h3.87c2.26-2.08 3.56-5.15 3.56-8.65z"
      />
      <path
        fill="#34A853"
        d="M12 24c3.24 0 5.95-1.07 7.93-2.91l-3.87-3c-1.07.72-2.44 1.14-4.06 1.14-3.12 0-5.77-2.11-6.72-4.95H1.28v3.1A12 12 0 0 0 12 24z"
      />
      <path
        fill="#FBBC05"
        d="M5.28 14.28a7.2 7.2 0 0 1 0-4.56v-3.1H1.28a12 12 0 0 0 0 10.76l4-3.1z"
      />
      <path
        fill="#EA4335"
        d="M12 4.77c1.76 0 3.34.61 4.58 1.8l3.44-3.44C17.94 1.19 15.23 0 12 0A12 12 0 0 0 1.28 6.62l4 3.1C6.23 6.88 8.88 4.77 12 4.77z"
      />
    </svg>
  );
}

export default function LoginModal() {
  const { loginOpen, closeLogin, login, loginGoogle, registerAndLogin } = useApp();
  const [mode, setMode] = useState('login');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const [googleConfig, setGoogleConfig] = useState({ loaded: false, enabled: false, client_id: '' });
  const [gisReady, setGisReady] = useState(false);
  const googleBtnRef = useRef(null);

  const [ident, setIdent] = useState('');
  const [password, setPassword] = useState('');

  const [regForm, setRegForm] = useState({
    username: '',
    email: '',
    nama_lengkap: '',
    no_telp: '',
    password: '',
  });

  useEffect(() => {
    if (!loginOpen) return undefined;
    setError('');
    const onKeyDown = (event) => {
      if (event.key === 'Escape') closeLogin();
    };
    document.addEventListener('keydown', onKeyDown);
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.removeEventListener('keydown', onKeyDown);
      document.body.style.overflow = previousOverflow;
    };
  }, [loginOpen, closeLogin]);

  // Ambil konfigurasi Google Client ID dinamis dari backend saat modal dibuka
  useEffect(() => {
    if (!loginOpen) return undefined;
    let cancelled = false;
    getGoogleAuthConfig()
      .then((cfg) => {
        if (!cancelled) {
          setGoogleConfig({
            loaded: true,
            enabled: Boolean(cfg?.enabled && cfg?.client_id),
            client_id: cfg?.client_id || '',
          });
        }
      })
      .catch(() => {
        if (!cancelled) {
          setGoogleConfig({ loaded: true, enabled: false, client_id: '' });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [loginOpen]);

  // Inisialisasi & render tombol Google Identity Services ketika aktif
  useEffect(() => {
    if (!loginOpen || !googleConfig.enabled || !googleConfig.client_id) {
      setGisReady(false);
      return undefined;
    }

    let cancelled = false;
    let attempts = 0;

    const tryInit = () => {
      if (cancelled) return;
      const gsi = window.google?.accounts?.id;
      const container = googleBtnRef.current;
      if (!gsi || !container) {
        if (attempts < 20) {
          attempts += 1;
          window.setTimeout(tryInit, 250);
        }
        return;
      }

      try {
        gsi.initialize({
          client_id: googleConfig.client_id,
          callback: async (response) => {
            if (!response?.credential) {
              setError('Kredensial Google tidak diterima. Silakan coba lagi.');
              return;
            }
            setSubmitting(true);
            setError('');
            try {
              await loginGoogle(response.credential);
            } catch (err) {
              setError(err.message || 'Gagal masuk dengan Google.');
            } finally {
              setSubmitting(false);
            }
          },
        });
        container.innerHTML = '';
        gsi.renderButton(container, {
          theme: 'outline',
          size: 'large',
          shape: 'pill',
          width: Math.min(380, container.offsetWidth || 360),
          text: mode === 'login' ? 'continue_with' : 'signup_with',
          locale: 'id',
        });
        setGisReady(true);
      } catch {
        setGisReady(false);
      }
    };

    tryInit();
    return () => {
      cancelled = true;
    };
  }, [loginOpen, googleConfig.enabled, googleConfig.client_id, mode, loginGoogle]);

  if (!loginOpen) return null;

  const handleLogin = async (event) => {
    event.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    setError('');
    try {
      await login(ident.trim(), password);
      setIdent('');
      setPassword('');
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegister = async (event) => {
    event.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    setError('');
    try {
      await registerAndLogin({
        username: regForm.username.trim(),
        email: regForm.email.trim(),
        nama_lengkap: regForm.nama_lengkap.trim(),
        no_telp: regForm.no_telp.trim() || null,
        password: regForm.password,
      });
      setRegForm({ username: '', email: '', nama_lengkap: '', no_telp: '', password: '' });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const googleActionLabel =
    mode === 'login' ? 'Lanjutkan dengan Google' : 'Daftar dengan Google';

  return createPortal(
    <div
      className="fixed inset-0 z-[100] flex animate-fade-in items-center justify-center bg-slate-950/60 p-4 backdrop-blur-overlay sm:p-6"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) closeLogin();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-title"
        className="modal-shadow relative max-h-[92vh] w-full max-w-[480px] animate-zoom-in overflow-y-auto rounded-[28px] bg-white p-6 transition-all sm:p-8"
      >
        <button
          type="button"
          onClick={closeLogin}
          aria-label="Tutup jendela"
          className="absolute right-5 top-5 flex h-9 w-9 items-center justify-center rounded-full bg-slate-100 text-slate-500 transition-colors hover:bg-slate-200 hover:text-slate-800"
        >
          <span className="material-symbols-outlined text-[20px]">close</span>
        </button>

        <div className="mb-4 flex items-center gap-3">
          <img
            src="/images/cari-sehat-icon.png"
            alt=""
            className="h-11 w-11 rounded-xl object-cover shadow-soft"
          />
          <div>
            <h2 id="modal-title" className="font-heading text-xl font-extrabold text-slate-900">
              Akun Pasien CariSehat
            </h2>
            <p className="text-xs text-slate-500">
              Akses Reservasi Poliklinik, RS Favorit &amp; Ulasan Pasien
            </p>
          </div>
        </div>

        <div className="mb-5 grid grid-cols-2 rounded-xl bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => {
              setMode('login');
              setError('');
            }}
            className={`rounded-lg py-2 text-xs font-bold transition ${
              mode === 'login'
                ? 'bg-white text-brand-navy shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Masuk
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('register');
              setError('');
            }}
            className={`rounded-lg py-2 text-xs font-bold transition ${
              mode === 'register'
                ? 'bg-white text-brand-navy shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Daftar Baru
          </button>
        </div>

        {error ? (
          <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
            {error}
          </div>
        ) : null}

        {mode === 'login' ? (
          <form onSubmit={handleLogin} className="space-y-3.5">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Username atau Email
              </label>
              <input
                type="text"
                required
                value={ident}
                onChange={(e) => setIdent(e.target.value)}
                placeholder="Contoh: pasien_demo"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-toba focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Kata Sandi</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Masukkan kata sandi"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-toba focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-full bg-brand-navy py-3 text-sm font-semibold text-white transition hover:bg-toba-dark disabled:opacity-50"
            >
              {submitting ? 'Memproses...' : 'Masuk ke Akun'}
            </button>
          </form>
        ) : (
          <form onSubmit={handleRegister} className="space-y-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Nama Lengkap</label>
              <input
                type="text"
                required
                minLength={2}
                value={regForm.nama_lengkap}
                onChange={(e) => setRegForm({ ...regForm, nama_lengkap: e.target.value })}
                placeholder="Nama sesuai KTP"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-toba focus:outline-none"
              />
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Username</label>
                <input
                  type="text"
                  required
                  minLength={3}
                  pattern="^[A-Za-z0-9_.-]+$"
                  value={regForm.username}
                  onChange={(e) => setRegForm({ ...regForm, username: e.target.value })}
                  placeholder="huruf/angka/_"
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-toba focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">No. Telepon</label>
                <input
                  type="tel"
                  value={regForm.no_telp}
                  onChange={(e) => setRegForm({ ...regForm, no_telp: e.target.value })}
                  placeholder="0812xxxxxxxx"
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-toba focus:outline-none"
                />
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Email</label>
              <input
                type="email"
                required
                value={regForm.email}
                onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                placeholder="nama@email.com"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-toba focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Kata Sandi (min. 6 karakter)
              </label>
              <input
                type="password"
                required
                minLength={6}
                value={regForm.password}
                onChange={(e) => setRegForm({ ...regForm, password: e.target.value })}
                placeholder="Minimal 6 karakter"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-toba focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-full bg-brand-navy py-3 text-sm font-semibold text-white transition hover:bg-toba-dark disabled:opacity-50"
            >
              {submitting ? 'Mendaftarkan...' : 'Daftar & Masuk'}
            </button>
          </form>
        )}

        {/* Pemisah & Google Auth (tersedia di kedua tab: Masuk dan Daftar Baru) */}
        <div className="my-4 flex items-center gap-3">
          <div className="h-px flex-1 bg-slate-200" />
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            atau
          </span>
          <div className="h-px flex-1 bg-slate-200" />
        </div>

        {googleConfig.enabled ? (
          <div className="flex flex-col items-center">
            <div ref={googleBtnRef} className="flex w-full justify-center" />
            {!gisReady ? (
              <button
                type="button"
                disabled
                className="flex w-full items-center justify-center gap-2.5 rounded-full border border-slate-200 bg-slate-50 px-4 py-2.5 text-xs font-semibold text-slate-500"
              >
                <GoogleIcon />
                <span>Memuat layanan Google...</span>
              </button>
            ) : null}
          </div>
        ) : (
          <div>
            <button
              type="button"
              disabled
              className="flex w-full cursor-not-allowed items-center justify-center gap-2.5 rounded-full border border-slate-200 bg-slate-50 px-4 py-2.5 text-xs font-semibold text-slate-400"
            >
              <GoogleIcon />
              <span>{googleActionLabel}</span>
            </button>
            <p className="mt-1.5 text-center text-[11px] text-slate-400">
              Layanan masuk dengan Google sedang tidak tersedia saat ini.
            </p>
          </div>
        )}

        {mode === 'login' ? (
          <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-3">
            <p className="mb-2 text-[11px] font-semibold text-slate-600">
              Akses cepat akun percobaan pasien (sandi: <code>Demo1234!</code>):
            </p>
            <div className="flex flex-wrap gap-1.5">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.username}
                  type="button"
                  onClick={() => {
                    setIdent(acc.username);
                    setPassword('Demo1234!');
                  }}
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-brand-navy transition hover:border-toba hover:bg-toba-mist"
                >
                  {acc.label}
                </button>
              ))}
            </div>
          </div>
        ) : null}
      </div>
    </div>,
    document.body,
  );
}
