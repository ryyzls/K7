-- Audit 26 November 2026: Q1-Q4 dipakai dashboard; Q5 analisis tambahan auditor.
BEGIN TRANSACTION READ ONLY;

-- Q1: RS mana paling banyak menerima booking?
SELECT * FROM v_ringkasan_booking_per_rs ORDER BY total DESC, rs_id LIMIT 5;

-- Q2: Jenis kamar apa paling banyak dipesan aktif?
SELECT jenis_kamar, COUNT(*) AS total FROM booking_kamar WHERE status <> 'dibatalkan' GROUP BY jenis_kamar ORDER BY total DESC;

-- Q3: Bagaimana ringkasan operasional hari ini?
SELECT * FROM v_statistik_dashboard;

-- Q4: RS/jenis kamar mana memiliki sisa kuota terkecil hari ini?
SELECT * FROM v_okupansi_kamar ORDER BY sisa_hari_ini, rs_id LIMIT 6;

-- Q5: Bagaimana peringkat permintaan konsultasi menurut RS dan spesialisasi?
WITH rekap AS (SELECT j.rs_id,j.spesialisasi,COUNT(r.id) AS total FROM jadwal_konsultasi j LEFT JOIN reservasi_konsultasi r ON r.jadwal_id=j.id AND r.status <> 'dibatalkan' GROUP BY j.rs_id,j.spesialisasi) SELECT *,DENSE_RANK() OVER (ORDER BY total DESC) AS peringkat FROM rekap ORDER BY peringkat,rs_id,spesialisasi;

ROLLBACK;

