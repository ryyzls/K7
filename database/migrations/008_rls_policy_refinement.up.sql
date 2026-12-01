-- Migration 008 UP: Penyempurnaan RLS mode public vs patient vs ticket_lookup
-- Tujuan:
--   1. Menghapus akses SELECT dan UPDATE mode 'public' pada booking_kamar & reservasi_konsultasi
--      sehingga data PII pasien tidak bisa dibaca/diubah secara massal dari mode publik.
--   2. Menambahkan mode 'patient' (terikat user_id) untuk dashboard & pembatalan pasien sendiri.
--   3. Menambahkan mode 'ticket_lookup' (terikat kode_booking/kode_reservasi/kode_tiket)
--      untuk pelacakan e-ticket tamu dengan verifikasi nomor telepon di lapisan aplikasi.
--   4. Memisahkan agregat ketersediaan melalui fungsi SECURITY DEFINER (hanya mengembalikan integer),
--      tanpa mengekspos baris transaksi individual.

-- ─── 1. Fungsi agregat & transaksi publik menjadi SECURITY DEFINER ──────────────

ALTER FUNCTION public.fn_terisi_kamar(text, text, date, date, integer)
  SECURITY DEFINER SET search_path = public, pg_temp;

ALTER FUNCTION public.fn_sisa_kamar(text, text, date, date, integer)
  SECURITY DEFINER SET search_path = public, pg_temp;

ALTER FUNCTION public.fn_sisa_kuota_konsultasi(integer, date)
  SECURITY DEFINER SET search_path = public, pg_temp;

ALTER FUNCTION public.sp_buat_booking(text, text, text, text, date, date, text, text)
  SECURITY DEFINER SET search_path = public, pg_temp;

ALTER FUNCTION public.sp_buat_reservasi_konsultasi(text, integer, text, text, date, text, text)
  SECURITY DEFINER SET search_path = public, pg_temp;

ALTER FUNCTION public.sp_buat_reservasi_poliklinik(text, integer, integer, text, text, date, text, text)
  SECURITY DEFINER SET search_path = public, pg_temp;

-- Helper agregat okupansi poliklinik (mengembalikan jumlah integer saja, tanpa PII)
CREATE OR REPLACE FUNCTION public.fn_terisi_poliklinik(p_poli_id integer, p_tanggal date DEFAULT fn_hari_ini_wib())
  RETURNS integer
  LANGUAGE sql
  STABLE
  SECURITY DEFINER
  SET search_path = public, pg_temp
AS $$
  SELECT COUNT(r.id)::integer
  FROM jadwal_konsultasi j
  JOIN reservasi_konsultasi r ON r.jadwal_id = j.id
  WHERE j.poliklinik_id = p_poli_id
    AND r.tanggal = p_tanggal
    AND r.status <> 'dibatalkan';
$$;

REVOKE ALL ON FUNCTION public.fn_terisi_poliklinik(integer, date) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.fn_terisi_poliklinik(integer, date) TO carisehat_app;

-- Helper menautkan user_id pada booking baru (hanya jika user_id masih NULL)
CREATE OR REPLACE FUNCTION public.fn_tautkan_booking_user(p_booking_id integer, p_user_id integer)
  RETURNS void
  LANGUAGE plpgsql
  SECURITY DEFINER
  SET search_path = public, pg_temp
AS $$
BEGIN
  UPDATE booking_kamar
     SET user_id = p_user_id
   WHERE id = p_booking_id
     AND user_id IS NULL;
END;
$$;

REVOKE ALL ON FUNCTION public.fn_tautkan_booking_user(integer, integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.fn_tautkan_booking_user(integer, integer) TO carisehat_app;

-- Helper ambil kode_booking dari id (hanya dipakai saat idempotency replay yang sudah cocok payload_hash)
CREATE OR REPLACE FUNCTION public.fn_kode_booking_by_id(p_booking_id integer)
  RETURNS text
  LANGUAGE sql
  STABLE
  SECURITY DEFINER
  SET search_path = public, pg_temp
AS $$
  SELECT kode_booking FROM booking_kamar WHERE id = p_booking_id;
$$;

REVOKE ALL ON FUNCTION public.fn_kode_booking_by_id(integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.fn_kode_booking_by_id(integer) TO carisehat_app;

-- Perbarui v_okupansi_poliklinik agar tetap security_invoker = true tanpa butuh SELECT pada reservasi_konsultasi
CREATE OR REPLACE VIEW public.v_okupansi_poliklinik
WITH (security_invoker = true) AS
SELECT
  p.id AS poliklinik_id,
  p.rs_id,
  p.kode_poli,
  p.nama_poli,
  p.spesialisasi,
  p.lokasi_ruangan,
  p.kuota_harian,
  p.aktif,
  count(DISTINCT j.id) FILTER (WHERE j.aktif) AS jumlah_dokter_aktif,
  fn_terisi_poliklinik(p.id, fn_hari_ini_wib())::bigint AS terisi_hari_ini,
  GREATEST(p.kuota_harian - fn_terisi_poliklinik(p.id, fn_hari_ini_wib()), 0) AS sisa_hari_ini
FROM poliklinik p
LEFT JOIN jadwal_konsultasi j ON j.poliklinik_id = p.id
GROUP BY p.id;

-- ─── 2. Policy RLS booking_kamar ────────────────────────────────────────────────

DROP POLICY IF EXISTS rls_booking_select ON booking_kamar;
CREATE POLICY rls_booking_select ON booking_kamar
  FOR SELECT TO carisehat_app USING (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (
      current_setting('app.rls_mode', true) = 'operator'
      AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), '')
    )
    OR (
      current_setting('app.rls_mode', true) = 'patient'
      AND user_id IS NOT NULL
      AND user_id = NULLIF(current_setting('app.rls_user_id', true), '')::integer
    )
    OR (
      current_setting('app.rls_mode', true) = 'ticket_lookup'
      AND kode_booking = NULLIF(current_setting('app.rls_ticket_code', true), '')
    )
  );

DROP POLICY IF EXISTS rls_booking_insert ON booking_kamar;
CREATE POLICY rls_booking_insert ON booking_kamar
  FOR INSERT TO carisehat_app WITH CHECK (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (
      current_setting('app.rls_mode', true) = 'operator'
      AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), '')
    )
  );

DROP POLICY IF EXISTS rls_booking_update ON booking_kamar;
CREATE POLICY rls_booking_update ON booking_kamar
  FOR UPDATE TO carisehat_app
  USING (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (
      current_setting('app.rls_mode', true) = 'operator'
      AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), '')
    )
    OR (
      current_setting('app.rls_mode', true) = 'patient'
      AND user_id IS NOT NULL
      AND user_id = NULLIF(current_setting('app.rls_user_id', true), '')::integer
    )
  )
  WITH CHECK (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (
      current_setting('app.rls_mode', true) = 'operator'
      AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), '')
    )
    OR (
      current_setting('app.rls_mode', true) = 'patient'
      AND user_id IS NOT NULL
      AND user_id = NULLIF(current_setting('app.rls_user_id', true), '')::integer
    )
  );

-- ─── 3. Policy RLS reservasi_konsultasi ─────────────────────────────────────────

DROP POLICY IF EXISTS rls_reservasi_select ON reservasi_konsultasi;
CREATE POLICY rls_reservasi_select ON reservasi_konsultasi
  FOR SELECT TO carisehat_app USING (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (
      current_setting('app.rls_mode', true) = 'operator'
      AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
    )
    OR (
      current_setting('app.rls_mode', true) = 'patient'
      AND user_id IS NOT NULL
      AND user_id = NULLIF(current_setting('app.rls_user_id', true), '')::integer
    )
    OR (
      current_setting('app.rls_mode', true) = 'ticket_lookup'
      AND (
        kode_reservasi = NULLIF(current_setting('app.rls_ticket_code', true), '')
        OR kode_tiket = NULLIF(current_setting('app.rls_ticket_code', true), '')
      )
    )
  );

DROP POLICY IF EXISTS rls_reservasi_insert ON reservasi_konsultasi;
CREATE POLICY rls_reservasi_insert ON reservasi_konsultasi
  FOR INSERT TO carisehat_app WITH CHECK (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (
      current_setting('app.rls_mode', true) = 'operator'
      AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
    )
  );

DROP POLICY IF EXISTS rls_reservasi_update ON reservasi_konsultasi;
CREATE POLICY rls_reservasi_update ON reservasi_konsultasi
  FOR UPDATE TO carisehat_app
  USING (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (
      current_setting('app.rls_mode', true) = 'operator'
      AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
    )
    OR (
      current_setting('app.rls_mode', true) = 'patient'
      AND user_id IS NOT NULL
      AND user_id = NULLIF(current_setting('app.rls_user_id', true), '')::integer
    )
  )
  WITH CHECK (
    current_setting('app.rls_mode', true) = 'admin_all'
    OR (
      current_setting('app.rls_mode', true) = 'operator'
      AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), '')
    )
    OR (
      current_setting('app.rls_mode', true) = 'patient'
      AND user_id IS NOT NULL
      AND user_id = NULLIF(current_setting('app.rls_user_id', true), '')::integer
    )
  );
