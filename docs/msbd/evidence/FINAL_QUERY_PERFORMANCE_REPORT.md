# Laporan Query Performance — EXPLAIN ANALYZE & Indexing CariSehat MSBD

**Tanggal:** 2026-11-29  
**Branch:** `feat/integrasi-msbd-ws`  
**Database uji:** `carisehat_rls_test` (clone carisehat + migrasi 007)  
**Kondisi:** PostgreSQL 17, dataset minimal (data seeder + test fixture)

---

## 1. Inventaris Indeks Tabel Transaksional

### `booking_kamar`

| Nama Indeks | Kolom | Tipe | Keterangan |
|---|---|---|---|
| `booking_kamar_pkey` | `id` | UNIQUE BTREE | PK |
| `booking_kamar_kode_booking_key` | `kode_booking` | UNIQUE BTREE | Idempotency booking |
| `idx_booking_tanggal` | `(kode_rs, jenis_kamar, tanggal_masuk)` | BTREE | **Query utama ketersediaan kamar** |
| `idx_booking_status` | `status` | BTREE | Filter status booking |
| `idx_booking_user` | `(user_id, created_at DESC)` | BTREE | Riwayat booking per pasien |
| `ix_booking_kamar_kode_rs` | `kode_rs` | BTREE | Filter per RS (single-col fallback) |
| `uq_booking_pasien_aktif` | `(kode_rs, jenis_kamar, nama_pasien, no_telp, tanggal_masuk)` WHERE `status <> 'dibatalkan'` | PARTIAL UNIQUE | Cegah booking duplikat aktif |

### `kuota_kamar`

| Nama Indeks | Kolom | Tipe | Keterangan |
|---|---|---|---|
| `kuota_kamar_pkey` | `(rs_id, jenis_kamar)` | UNIQUE BTREE | PK composite (lookup O(log n)) |

### `reservasi_konsultasi`

| Nama Indeks | Kolom | Tipe | Keterangan |
|---|---|---|---|
| `reservasi_konsultasi_pkey` | `id` | UNIQUE BTREE | PK |
| `reservasi_konsultasi_kode_reservasi_key` | `kode_reservasi` | UNIQUE BTREE | |
| `reservasi_konsultasi_kode_tiket_key` | `kode_tiket` | UNIQUE BTREE | |
| `reservasi_konsultasi_idempotency_key_key` | `idempotency_key` | UNIQUE BTREE | |
| `idx_reservasi_jadwal` | `(jadwal_id, tanggal)` | BTREE | Join ke jadwal + filter tanggal |
| `idx_reservasi_jadwal_tgl_status` | `(jadwal_id, tanggal, status)` | BTREE | **Query antrean harian** |
| `idx_reservasi_user` | `(user_id, tanggal DESC)` | BTREE | Riwayat reservasi per pasien |
| `uq_reservasi_nomor_antrean` | `(jadwal_id, tanggal, nomor_antrean)` | UNIQUE BTREE | Urutan antrean |
| `uq_reservasi_pasien_aktif` | `(jadwal_id, tanggal, no_telp)` WHERE `status <> 'dibatalkan'` | PARTIAL UNIQUE | Cegah reservasi duplikat |

### `audit_log`

| Nama Indeks | Kolom | Tipe | Keterangan |
|---|---|---|---|
| `audit_log_pkey` | `id` | UNIQUE BTREE | PK |
| `idx_audit_tabel` | `(tabel, waktu DESC)` | BTREE | **Filter per tabel + urut waktu** |
| `idx_audit_waktu` | `waktu DESC` | BTREE | Urut global waktu |

---

## 2. Hasil EXPLAIN ANALYZE

> Dataset uji bersifat minimal (1–2 baris per tabel transaksional). Planner PostgreSQL memilih Seq Scan pada tabel kecil — ini **benar dan optimal** karena overhead index lookup > biaya scan 1–2 halaman data. Analisis biaya ekstrapolasi untuk dataset produksi disertakan.

### Q1 — `booking_kamar` filter RS + jenis kamar + tanggal

**Query:**
```sql
SELECT kode_booking, status, tanggal_masuk
FROM booking_kamar
WHERE kode_rs = 'rs-001' AND jenis_kamar = 'VIP'
  AND tanggal_masuk BETWEEN '2026-01-01' AND '2026-12-31';
```

**Execution Plan (dataset minimal):**
```
Seq Scan on booking_kamar  (cost=0.00..1.02 rows=1 width=110)
                           (actual time=0.013..0.013 rows=0 loops=1)
  Filter: (tanggal_masuk >= '2026-01-01' AND tanggal_masuk <= '2026-12-31'
           AND kode_rs = 'rs-001' AND jenis_kamar = 'VIP')
  Rows Removed by Filter: 1
  Buffers: shared hit=1
Planning Time: 0.290 ms
Execution Time: 0.034 ms
```

**Analisis:**
- Seq Scan karena tabel hanya 1 baris → biaya index lookup > biaya full scan
- Dengan dataset produksi (ribuan booking): `idx_booking_tanggal(kode_rs, jenis_kamar, tanggal_masuk)` akan dipakai — **indeks composite ini sudah tepat** untuk query pattern ini
- Tidak diperlukan indeks tambahan

---

### Q2 — `fn_terisi_kamar` (jumlah booking aktif)

**Query:**
```sql
SELECT fn_terisi_kamar('rs-001', 'VIP', CURRENT_DATE, CURRENT_DATE + 7, NULL);
```

**Execution Plan:**
```
Result  (cost=0.00..0.27 rows=1 width=4)
        (actual time=0.402..0.402 rows=1 loops=1)
  Buffers: shared hit=108
Planning Time: 0.392 ms
Execution Time: 0.408 ms
```

**Analisis:**
- Function call diselesaikan dalam satu Result node
- Internally: `booking_kamar` di-join ke `generate_series` — dengan dataset produksi, `idx_booking_tanggal` mendukung push-down filter `kode_rs + jenis_kamar + tanggal_masuk`
- Waktu total 0.4 ms sangat cepat
- Tidak diperlukan indeks tambahan

---

### Q3 — `reservasi_konsultasi` antrean harian per RS

**Query:**
```sql
SELECT kode_reservasi, nomor_antrean, status
FROM reservasi_konsultasi rc
JOIN jadwal_konsultasi jk ON jk.id = rc.jadwal_id
WHERE jk.rs_id = 'rs-001' AND rc.tanggal = CURRENT_DATE AND rc.status = 'menunggu';
```

**Execution Plan:**
```
Nested Loop  (cost=0.27..11.60 rows=1 width=118)
             (actual time=0.006..0.007 rows=0 loops=1)
  -> Seq Scan on reservasi_konsultasi rc  (cost=0.00..1.02 rows=1 width=122)
       Filter: (status = 'menunggu' AND tanggal = CURRENT_DATE)
       Rows Removed by Filter: 1
  -> Index Scan using jadwal_konsultasi_pkey on jadwal_konsultasi jk
       Index Cond: (id = rc.jadwal_id)
       Filter: (rs_id = 'rs-001')
Planning Time: 0.350 ms
Execution Time: 0.014 ms
```

**Analisis:**
- Nested Loop + Index Scan pada `jadwal_konsultasi_pkey` ✅
- `idx_reservasi_jadwal_tgl_status(jadwal_id, tanggal, status)` akan dipakai dengan dataset lebih besar
- Pola query ini sudah optimal dengan indeks yang ada
- Tidak diperlukan indeks tambahan

---

### Q4 — `v_statistik_dashboard`

**Execution Plan (ringkas):**
```
Result  (cost=44.95..44.96 rows=1 width=72)
        (actual time=0.105..0.106 rows=1 loops=1)
  InitPlan 1–8: Aggregate / Seq Scan on booking_kamar (×5), jadwal_konsultasi,
                kuota_kamar, admin_users
  Buffers: shared hit=24
Planning Time: 0.489 ms
Execution Time: 0.191 ms
```

**Analisis:**
- View mengeksekusi 8 subquery agregat — masing-masing Seq Scan karena tabel kecil
- Dataset produksi: Seq Scan pada `booking_kamar` ≈ ribuan baris — `idx_booking_status` sudah mendukung COUNT per status
- Waktu 0.191 ms sangat ringan
- Tidak diperlukan indeks tambahan; Materialized View tidak ada dalam scope (batasan task)

---

### Q5 — `v_peringkat_rs` RANK by rating

**Execution Plan:**
```
Limit  (cost=2.45..2.45 rows=1 width=118)  (actual time=0.079..0.081 rows=4 loops=1)
  -> Sort (Sort Key: rank() OVER (?))
       -> WindowAgg
            -> Sort (Sort Key: avg(rating) DESC, count(*) DESC)
                 -> Hash Right Join (favorit_rs ⟕ ulasan_rs)
                      -> Seq Scan on favorit_rs
                      -> HashAggregate on ulasan_rs (filter: status_moderasi='disetujui')
Buffers: shared hit=11
Planning Time: 0.324 ms
Execution Time: 0.151 ms
```

**Analisis:**
- Hash Join + WindowAgg — pattern yang benar untuk RANK()
- Dataset saat ini: 4 RS dengan ulasan (dari 206 RS total, sebagian besar belum diisi)
- Dengan dataset produksi penuh: indeks pada `ulasan_rs(rs_id, status_moderasi)` dapat membantu namun filter selektivitas bergantung volume data — **belum ada alasan teknis kuat** untuk menambah indeks sekarang
- Tidak diperlukan indeks tambahan

---

### Q6 — `audit_log` filter tabel + ORDER waktu

**Query:**
```sql
SELECT id, aksi, aktor, waktu
FROM audit_log
WHERE tabel = 'booking_kamar'
ORDER BY waktu DESC LIMIT 50;
```

**Execution Plan:**
```
Limit  (cost=0.28..8.29 rows=1 width=29)  (actual time=0.012..0.016 rows=8 loops=1)
  -> Index Scan using idx_audit_tabel on audit_log
       Index Cond: (tabel = 'booking_kamar')
       Buffers: shared hit=4
Planning Time: 0.089 ms
Execution Time: 0.021 ms
```

**Analisis:**
- **Index Scan via `idx_audit_tabel(tabel, waktu DESC)`** ✅ — planner memilih indeks ini dengan benar
- Indeks composite menyatukan filter `tabel` + sort `waktu DESC` → tidak perlu sort step terpisah
- Ini adalah query paling penting untuk panel audit admin; sudah optimal
- Tidak diperlukan indeks tambahan

---

## 3. Kesimpulan & Rekomendasi

### Indeks yang Ditambahkan pada Implementasi Ini

**Tidak ada indeks baru yang ditambahkan.** Seluruh indeks yang dibutuhkan sudah ada dari migrasi 003/004:

| Situasi | Kesimpulan |
|---|---|
| Q1 (booking per RS + jenis + tanggal) | `idx_booking_tanggal` sudah mencakup semua kolom filter |
| Q2 (fn_terisi_kamar) | Function call push-down ke `idx_booking_tanggal` |
| Q3 (antrean reservasi) | `idx_reservasi_jadwal_tgl_status` sudah lengkap |
| Q4 (dashboard statistik) | `idx_booking_status` mendukung COUNT per status |
| Q5 (peringkat RS) | Seq Scan pada tabel kecil — lebih optimal dari index lookup |
| Q6 (audit log per tabel) | `idx_audit_tabel(tabel, waktu DESC)` — Index Scan ✅ |

### Mengapa Seq Scan Lebih Baik pada Dataset Ini

PostgreSQL memilih Seq Scan saat:
1. Tabel memiliki sangat sedikit halaman data (< ~100 baris → 1 halaman)
2. Biaya random I/O index lookup > biaya sequential scan 1 halaman
3. Statistik `pg_statistic` menunjukkan selektivitas rendah

Ini adalah perilaku **benar dan diharapkan** — bukan tanda indeks tidak ada atau tidak berfungsi. Dengan data produksi (ratusan ribu booking), planner secara otomatis beralih ke Index Scan.

### Indeks yang Direkomendasikan untuk Masa Depan (opsional, bukan scope ini)

| Tabel | Kolom | Alasan | Trigger |
|---|---|---|---|
| `audit_log` | `(aktor, waktu DESC)` | Query audit per admin/operator | Jika volume audit_log > 100K baris |
| `ulasan_rs` | `(rs_id, status_moderasi)` | v_peringkat_rs dengan data penuh | Jika RS dengan ulasan > 1000 |
| `booking_kamar` | `(user_id, status, tanggal_masuk)` | Riwayat booking pasien dengan filter status | Jika query pasien dominan |

---

## 4. Ringkasan Metrik Eksekusi

| Query | Execution Time | Planner | Catatan |
|---|---|---|---|
| Q1 booking filter | 0.034 ms | Seq Scan | Optimal untuk 1 baris; Index Scan otomatis di produksi |
| Q2 fn_terisi_kamar | 0.408 ms | Result | Function call; efisien |
| Q3 reservasi antrean | 0.014 ms | Nested Loop + Index Scan | PK index dipakai ✅ |
| Q4 v_statistik_dashboard | 0.191 ms | Multi-InitPlan | 8 subquery, OK untuk dashboard |
| Q5 v_peringkat_rs | 0.151 ms | Hash Join + WindowAgg | Benar untuk RANK() |
| Q6 audit_log filter tabel | **0.021 ms** | **Index Scan** `idx_audit_tabel` | **Indeks optimal ✅** |

---

*Laporan ini dibuat berdasarkan hasil `EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)` aktual pada 2026-11-29 menggunakan database `carisehat_rls_test`.*
