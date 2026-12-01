-- Migration 008 DOWN: kembalikan fungsi & policy ke kondisi migrasi 007

ALTER FUNCTION public.fn_terisi_kamar(text, text, date, date, integer) SECURITY INVOKER;
ALTER FUNCTION public.fn_sisa_kamar(text, text, date, date, integer) SECURITY INVOKER;
ALTER FUNCTION public.fn_sisa_kuota_konsultasi(integer, date) SECURITY INVOKER;
ALTER FUNCTION public.sp_buat_booking(text, text, text, text, date, date, text, text) SECURITY INVOKER;
ALTER FUNCTION public.sp_buat_reservasi_konsultasi(text, integer, text, text, date, text, text) SECURITY INVOKER;
ALTER FUNCTION public.sp_buat_reservasi_poliklinik(text, integer, integer, text, text, date, text, text) SECURITY INVOKER;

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
  count(r.id) FILTER (WHERE ((r.tanggal = fn_hari_ini_wib()) AND ((r.status)::text <> 'dibatalkan'::text))) AS terisi_hari_ini,
  (GREATEST((p.kuota_harian - count(r.id) FILTER (WHERE ((r.tanggal = fn_hari_ini_wib()) AND ((r.status)::text <> 'dibatalkan'::text)))), (0)::bigint))::integer AS sisa_hari_ini
FROM poliklinik p
LEFT JOIN jadwal_konsultasi j ON j.poliklinik_id = p.id
LEFT JOIN reservasi_konsultasi r ON r.jadwal_id = j.id
GROUP BY p.id;

DROP FUNCTION IF EXISTS public.fn_terisi_poliklinik(integer, date);
DROP FUNCTION IF EXISTS public.fn_tautkan_booking_user(integer, integer);
DROP FUNCTION IF EXISTS public.fn_kode_booking_by_id(integer);

DROP POLICY IF EXISTS rls_booking_select ON booking_kamar;
CREATE POLICY rls_booking_select ON booking_kamar
  FOR SELECT TO carisehat_app USING (
    current_setting('app.rls_mode', true) = ANY(ARRAY['admin_all', 'public'])
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), ''))
  );

DROP POLICY IF EXISTS rls_booking_insert ON booking_kamar;
CREATE POLICY rls_booking_insert ON booking_kamar
  FOR INSERT TO carisehat_app WITH CHECK (
    current_setting('app.rls_mode', true) = ANY(ARRAY['admin_all', 'public'])
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), ''))
  );

DROP POLICY IF EXISTS rls_booking_update ON booking_kamar;
CREATE POLICY rls_booking_update ON booking_kamar
  FOR UPDATE TO carisehat_app
  USING (
    current_setting('app.rls_mode', true) = ANY(ARRAY['admin_all', 'public'])
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), ''))
  )
  WITH CHECK (
    current_setting('app.rls_mode', true) = ANY(ARRAY['admin_all', 'public'])
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND kode_rs = NULLIF(current_setting('app.rls_rs_id', true), ''))
  );

DROP POLICY IF EXISTS rls_reservasi_select ON reservasi_konsultasi;
CREATE POLICY rls_reservasi_select ON reservasi_konsultasi
  FOR SELECT TO carisehat_app USING (
    current_setting('app.rls_mode', true) = ANY(ARRAY['admin_all', 'public'])
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), ''))
  );

DROP POLICY IF EXISTS rls_reservasi_insert ON reservasi_konsultasi;
CREATE POLICY rls_reservasi_insert ON reservasi_konsultasi
  FOR INSERT TO carisehat_app WITH CHECK (
    current_setting('app.rls_mode', true) = ANY(ARRAY['admin_all', 'public'])
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), ''))
  );

DROP POLICY IF EXISTS rls_reservasi_update ON reservasi_konsultasi;
CREATE POLICY rls_reservasi_update ON reservasi_konsultasi
  FOR UPDATE TO carisehat_app
  USING (
    current_setting('app.rls_mode', true) = ANY(ARRAY['admin_all', 'public'])
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), ''))
  )
  WITH CHECK (
    current_setting('app.rls_mode', true) = ANY(ARRAY['admin_all', 'public'])
    OR (current_setting('app.rls_mode', true) = 'operator'
        AND rs_id = NULLIF(current_setting('app.rls_rs_id', true), ''))
  );
