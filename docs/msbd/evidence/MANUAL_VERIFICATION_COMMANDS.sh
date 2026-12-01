#!/usr/bin/env bash
set -euo pipefail

# 1. Restart backend agar migrasi 004 & seed_msbd_data() berjalan
docker compose restart backend
sleep 4

# 2. Cek kesehatan & daftar tabel/view/function/procedure/trigger aktual
curl -s http://localhost:8000/api/health
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT table_name FROM information_schema.tables WHERE table_schema='\''public'\'' ORDER BY table_name;"'
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT table_name FROM information_schema.views WHERE table_schema='\''public'\'' ORDER BY table_name;"'

# 3. Jalankan 3 Query Laporan PDF (Q1, Q2, Q3)
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "WITH days AS (SELECT generate_series(CURRENT_DATE - INTERVAL '\''6 days'\'', CURRENT_DATE, '\''1 day'\'')::date AS tgl) SELECT d.tgl, (SELECT COUNT(*) FROM booking_kamar b WHERE b.created_at::date = d.tgl) AS booking, (SELECT COUNT(*) FROM reservasi_konsultasi r WHERE r.created_at::date = d.tgl) AS poli FROM days d ORDER BY d.tgl;"'
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT rs_id, jenis_kamar, kapasitas, terisi_hari_ini, sisa_hari_ini, ROUND(terisi_hari_ini::numeric / NULLIF(kapasitas, 0) * 100, 1) AS persen_okupansi FROM v_okupansi_kamar WHERE kapasitas > 0 AND terisi_hari_ini::numeric / kapasitas >= 0.85 ORDER BY persen_okupansi DESC, sisa_hari_ini ASC;"'
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT rs_id, COUNT(*) AS total_ulasan, ROUND(AVG(rating)::numeric, 2) AS rata_rating, RANK() OVER (ORDER BY AVG(rating) DESC, COUNT(*) DESC) AS peringkat_rating FROM ulasan_rs WHERE status_moderasi = '\''disetujui'\'' GROUP BY rs_id ORDER BY peringkat_rating LIMIT 5;"'

# 4. Uji Backup & Restore ke database baru terisolasi
TEST_DB="msbd_restore_$(date +%Y%m%d_%H%M%S)"
docker compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f /tmp/carisehat_verify.dump'
docker compose exec -T postgres sh -c 'createdb -U "$POSTGRES_USER" -T template0 "$1"' sh "$TEST_DB"
docker compose exec -T postgres sh -c 'pg_restore -U "$POSTGRES_USER" --no-owner -d "$1" /tmp/carisehat_verify.dump' sh "$TEST_DB"
docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$1" -c "SELECT COUNT(*) AS total_tables FROM information_schema.tables WHERE table_schema='\''public'\'';"' sh "$TEST_DB"
