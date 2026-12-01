# Validasi Akhir Query SPARQL — CariSehat

Seluruh 22 query SPARQL demonstrasi dijalankan ulang terhadap Fuseki pasca-sinkronisasi Enrichment Named Graph (`115.655` triple) dan seluruhnya **PASS (22/22)**.

| ID | Tujuan Query | Tipe | Jumlah Hasil | Waktu (ms) | Status |
|---|---|---|---|---|---|
| Q01 | Total Rumah Sakit (`COUNT`) | SELECT | 1 (`206`) | 27,62 | PASS |
| Q02 | Distribusi RS per Kelas (`GROUP BY`) | SELECT | 4 (`A:3, B:29, C:120, D:54`) | 13,53 | PASS |
| Q03 | Kab/Kota dengan >= 10 RS (`HAVING`) | SELECT | 4 | 14,80 | PASS |
| Q04 | RS Kelas A/B di Kota Medan (`FILTER IN`) | SELECT | 17 | 9,21 | PASS |
| Q05 | Pencarian `REGEX` (Adam Malik / Putri Hijau) | SELECT | 2 | 9,37 | PASS |
| Q06 | Layanan Spesialis Jantung (SIRS Named Graph) | SELECT | 15 | 26,80 | PASS |
| Q07 | Multi-Graph IGD 24 Jam + ICU > 0 | SELECT | 15 | 29,79 | PASS |
| Q08 | Diagnostik CT Scan / MRI (`VALUES`) | SELECT | 20 | 11,94 | PASS |
| Q09 | Ekspansi SKOS `skos:narrower` Pencitraan Medis | SELECT | 15 | 10,20 | PASS |
| Q10 | Negasi `FILTER NOT EXISTS` Layanan Anak | SELECT | 16 | 19,80 | PASS |
| Q11 | Kelengkapan Foto & Telepon (`OPTIONAL + BOUND`) | SELECT | 1 | 10,10 | PASS |
| Q12 | Klasifikasi Akurasi Koordinat (`BIND + IF`) | SELECT | 3 | 13,78 | PASS |
| Q13 | Cek RS Kelas A di Medan (`ASK`) | ASK | 1 (`true`) | 8,38 | PASS |
| Q14 | Ekstraksi Subgraf `rs-001` (`CONSTRUCT`) | CONSTRUCT | 19 | 13,41 | PASS |
| Q15 | Deskripsi Wilayah Kota Medan (`DESCRIBE`) | DESCRIBE | 5 | 9,01 | PASS |
| Q16 | Integrasi `owl:sameAs` ke DBpedia | SELECT | 33 | 8,92 | PASS |
| Q17 | Agregasi Kapasitas ICU (`SUM, AVG, MAX`) | SELECT | 4 | 15,47 | PASS |
| Q18 | Property Path 2-hop RS -> Kab/Kota -> Provinsi | SELECT | 10 | 15,29 | PASS |
| Q19 | Subquery Top 3 Kab/Kota + Jumlah RS A/B | SELECT | 3 | 14,21 | PASS |
| Q20 | Jam Operasional di Graph Enrichment | SELECT | 15 | 14,58 | PASS |
| Q21 | Deteksi RS Tanpa Koordinat (`FILTER NOT EXISTS`) | SELECT | 9 | 12,65 | PASS |
| Q22 | Inventaris Named Graph di Fuseki (`GRAPH ?g`) | SELECT | 4 (`109.523` named + `6.132` default) | 46,73 | PASS |
