# Hasil Query SQL Lanjutan

Audit 26 November 2026 (Asia/Jakarta). HEAD `2228ce44dd5565d2719df0b6c371689610fe52dd`. Katalog dan hitungan berasal dari database aktif `carisehat.public`; snapshot inventaris memakai REPEATABLE READ, READ ONLY. Data pribadi dan kredensial tidak diekspor ke laporan.

Hasil berikut dieksekusi pada database utama dalam transaksi read-only. Hasil kosong tetap dilaporkan sebagai 0 baris. Q1–Q4 merupakan query dashboard aktual; kompleksitas berada juga di definisi view/function. Q5 adalah analisis tambahan auditor, bukan fitur yang sudah dipakai aplikasi.

## Q1 — RS mana paling banyak menerima booking?

Agregat COUNT FILTER per status melalui view; urut total untuk prioritas operasional.

Lokasi: `backend/app/routers/admin.py:268`; view/function: `database/migrations/003_admin_core.up.sql`.

```sql
SELECT * FROM v_ringkasan_booking_per_rs ORDER BY total DESC, rs_id LIMIT 5;
```

Jumlah baris hasil: **1**.

| rs_id | total | menunggu | dikonfirmasi | dibatalkan |
| --- | --- | --- | --- | --- |
| rs-042 | 1 | 1 | 0 | 0 |

## Q2 — Jenis kamar apa paling banyak dipesan aktif?

GROUP BY dengan pembatalan dikeluarkan dari permintaan aktif.

Lokasi: `backend/app/routers/admin.py:268`; view/function: `database/migrations/003_admin_core.up.sql`.

```sql
SELECT jenis_kamar, COUNT(*) AS total FROM booking_kamar WHERE status <> 'dibatalkan' GROUP BY jenis_kamar ORDER BY total DESC;
```

Jumlah baris hasil: **1**.

| jenis_kamar | total |
| --- | --- |
| Kelas I | 1 |

## Q3 — Bagaimana ringkasan operasional hari ini?

Scalar subquery COUNT untuk beberapa indikator dalam satu baris view.

Lokasi: `backend/app/routers/admin.py:268`; view/function: `database/migrations/003_admin_core.up.sql`.

```sql
SELECT * FROM v_statistik_dashboard;
```

Jumlah baris hasil: **1**.

| total_booking | booking_menunggu | booking_dikonfirmasi | booking_dibatalkan | booking_hari_ini | jadwal_aktif | reservasi_aktif | kuota_diatur | admin_aktif |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |

## Q4 — RS/jenis kamar mana memiliki sisa kuota terkecil hari ini?

View memanggil fn_terisi_kamar: generate_series, LEFT JOIN, GROUP BY, MAX; kamar tanpa konfigurasi tidak muncul.

Lokasi: `backend/app/routers/admin.py:268`; view/function: `database/migrations/003_admin_core.up.sql`.

```sql
SELECT * FROM v_okupansi_kamar ORDER BY sisa_hari_ini, rs_id LIMIT 6;
```

Jumlah baris hasil: **0**.

Hasil aktual: `[]`.

## Q5 — Bagaimana peringkat permintaan konsultasi menurut RS dan spesialisasi?

CTE + LEFT JOIN + agregat + DENSE_RANK; tetap mempertahankan jadwal tanpa reservasi.

Lokasi: `docs/MSBD_ADVANCED_QUERIES.sql` (tambahan audit); view/function: `database/migrations/003_admin_core.up.sql`.

```sql
WITH rekap AS (SELECT j.rs_id,j.spesialisasi,COUNT(r.id) AS total FROM jadwal_konsultasi j LEFT JOIN reservasi_konsultasi r ON r.jadwal_id=j.id AND r.status <> 'dibatalkan' GROUP BY j.rs_id,j.spesialisasi) SELECT *,DENSE_RANK() OVER (ORDER BY total DESC) AS peringkat FROM rekap ORDER BY peringkat,rs_id,spesialisasi;
```

Jumlah baris hasil: **0**.

Hasil aktual: `[]`.

## Definisi yang menjelaskan SQL lanjutan

### v_ringkasan_booking_per_rs

```sql
 SELECT kode_rs AS rs_id,
    count(*) AS total,
    count(*) FILTER (WHERE ((status)::text = 'menunggu'::text)) AS menunggu,
    count(*) FILTER (WHERE ((status)::text = 'dikonfirmasi'::text)) AS dikonfirmasi,
    count(*) FILTER (WHERE ((status)::text = 'dibatalkan'::text)) AS dibatalkan
   FROM booking_kamar
  GROUP BY kode_rs;
```

### v_okupansi_kamar

```sql
 SELECT rs_id,
    jenis_kamar,
    kapasitas,
    fn_terisi_kamar((rs_id)::text, (jenis_kamar)::text, fn_hari_ini_wib(), NULL::date) AS terisi_hari_ini,
    GREATEST((kapasitas - fn_terisi_kamar((rs_id)::text, (jenis_kamar)::text, fn_hari_ini_wib(), NULL::date)), 0) AS sisa_hari_ini
   FROM kuota_kamar k;
```

### v_statistik_dashboard

```sql
 SELECT ( SELECT count(*) AS count
           FROM booking_kamar) AS total_booking,
    ( SELECT count(*) AS count
           FROM booking_kamar
          WHERE ((booking_kamar.status)::text = 'menunggu'::text)) AS booking_menunggu,
    ( SELECT count(*) AS count
           FROM booking_kamar
          WHERE ((booking_kamar.status)::text = 'dikonfirmasi'::text)) AS booking_dikonfirmasi,
    ( SELECT count(*) AS count
           FROM booking_kamar
          WHERE ((booking_kamar.status)::text = 'dibatalkan'::text)) AS booking_dibatalkan,
    ( SELECT count(*) AS count
           FROM booking_kamar
          WHERE (booking_kamar.created_at >= date_trunc('day'::text, now()))) AS booking_hari_ini,
    ( SELECT count(*) AS count
           FROM jadwal_konsultasi
          WHERE jadwal_konsultasi.aktif) AS jadwal_aktif,
    ( SELECT count(*) AS count
           FROM reservasi_konsultasi
          WHERE ((reservasi_konsultasi.status)::text = ANY ((ARRAY['menunggu'::character varying, 'dikonfirmasi'::character varying])::text[]))) AS reservasi_aktif,
    ( SELECT count(*) AS count
           FROM kuota_kamar) AS kuota_diatur,
    ( SELECT count(*) AS count
           FROM admin_users
          WHERE admin_users.aktif) AS admin_aktif;
```

```sql
CREATE OR REPLACE FUNCTION public.fn_terisi_kamar(p_rs text, p_jenis text, p_masuk date, p_keluar date, p_exclude integer DEFAULT NULL::integer)
 RETURNS integer
 LANGUAGE sql
 STABLE
AS $function$
  SELECT COALESCE(MAX(t.c), 0)::integer FROM (
    SELECT g.d::date AS hari, COUNT(b.id) AS c
    FROM generate_series(p_masuk::timestamp,
                         LEAST(COALESCE(p_keluar, p_masuk), p_masuk + 365)::timestamp,
                         interval '1 day') AS g(d)
    LEFT JOIN booking_kamar b
      ON b.kode_rs = p_rs AND b.jenis_kamar = p_jenis AND b.status <> 'dibatalkan'
     AND (p_exclude IS NULL OR b.id <> p_exclude)
     AND g.d::date BETWEEN b.tanggal_masuk AND COALESCE(b.tanggal_keluar, b.tanggal_masuk)
    GROUP BY g.d
  ) t
$function$

```

Tidak ada tabel ulasan aktif sehingga analisis ulasan tidak dibuat-buat. Statistik hari pada dashboard memakai zona waktu sesi database, sedangkan view okupansi memakai Asia/Jakarta; keseragaman batas hari perlu ditetapkan.

