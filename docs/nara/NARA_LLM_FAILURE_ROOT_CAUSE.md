# Akar masalah dan perbaikan NARA — migrasi Gemini

Evaluasi 1 Desember 2026. Oracle, IDs dan dataset tidak diubah. Hasil initial tetap disimpan; angka setelah tuning adalah hasil regression, bukan estimasi held-out baru yang independen.

## Enam kegagalan held-out

| ID | Akar masalah yang terlihat pada plan/response awal | Perbaikan umum | Hasil lokal/failure |
|---|---|---|---|
| H01 | `mohon daftar wilayah` menjadi `Condition(text)` wajib selain kelas/wilayah yang sudah benar | Pisahkan framing permintaan dari kriteria | PASS/PASS |
| H08 | Regex menghapus `dong` lebih dulu dan menyisakan `ya` sebagai nama RS | Bersihkan partikel penutup sebagai frasa lengkap | PASS/PASS |
| H23 | `butuh tempat periksa berupa` tersisa sebagai filter nama; service/region sebenarnya dikenali | Normalisasi framing kebutuhan/pemeriksaan tanpa mengubah service RDF | PASS/PASS |
| H24 | `tp jgn` tidak dikenali sebagai pengecualian; tercampur dengan nama/filter teks | Normalisasi operator informal, jalur NOT/entity matching existing tetap dipakai | PASS/PASS |
| H33 | `nomor dua` memicu atribut telepon; ordinal parser hanya memahami `kedua` | Resolusi posisi 1-based, bedakan nomor hasil dari nomor telepon; cek fasilitas memakai retrieval aktual | PASS/PASS |
| H34 | `jangan ... nomor satu` menjadi inquiry telepon, tidak memperbarui excluded_ids | Negative position reference memperbarui excluded_ids sambil mempertahankan plan aktif | PASS/PASS |

Tidak ada bukti enam kasus ini gagal akibat kurangnya dataset. Lapisan yang bermasalah adalah normalisasi/entity extraction, query planning dan conversation context. Retrieval menjalankan plan salah yang diterimanya; formatter bukan penyebab utama. Tidak ada hardcoded respons/ID untuk H01–H34: aturan berlaku pada bentuk permintaan, kata ordinal/angka dan operator, lalu fakta tetap diambil melalui semantic engine.

## Existing suite: analisis seluruh 14 kegagalan awal

| Kasus | Diagnosis | Hasil sesudah |
|---|---|---|
| V3-03, V3-05 | Singkatan `klas` dan `d` pada pola lokasi menjadi residual nama | Diperbaiki dengan normalisasi kontekstual; PASS |
| V3-04, V3-07, V3-09 | Pencarian poli/fasilitas tanpa RS terpilih salah diperlakukan sebagai inquiry atribut | Recognized vocabulary menjadi pencarian; PASS |
| V3-11, V3-13, V3-14 | Framing personal/permintaan informasi menjadi filter teks wajib | Framing yang dikenal diproses lokal; data personal tidak dikirim provider; PASS |
| V3-28 | Kata perintah `tunjukkan` menjadi constraint nama | Bersihkan perintah sebelum klausa kriteria; PASS |
| V3-29 | Pemisah koma pada perbandingan tiga nama tidak dipecah | Split koma/konjungsi kemudian entity linker existing; PASS |
| V3-44 | Kata kondisi `kalau` ikut sebagai nama rumah sakit | Framing existential `kalau ada RS ...` dibaca sebagai permintaan pencarian; PASS |
| V3-16 | `bersalin` belum memiliki mapping vocabulary yang dipakai jalur ini | Masih FAIL; tidak menyatakan semua catatan obstetri otomatis membuktikan layanan persalinan |
| V3-19 | Oracle memakai label exact `Telinga Hidung Tenggorok - Bedah Kepala Leher`, yang memiliki 0 catatan. Engine memakai label aktual `Telinga Hidung Tenggorok Kepala Leher` (132 RS lintas wilayah) | Masih FAIL menurut oracle; expected result tidak diganti untuk menaikkan skor |
| V3-30 | `Murni Teguh` disambiguate terhadap empat RS nyata; oracle mengharapkan dua target pasti | Masih FAIL; engine tetap meminta klarifikasi dan tidak memilih identitas secara paksa |

Bukti label RDF dan empat kandidat resolver: `NARA_LLM_REMAINING_FAILURE_EVIDENCE.json`. Tiga failure tersisa bukan alasan untuk melonggarkan mandatory filters atau mengarang entity resolution.

## Routing

Audit awal hanya menunjukkan 2/60 pesan routed. Dua penyebab ditemukan: syarat panjang minimal sembilan kata dan pencocokan domain yang case-sensitive. Router sekarang melakukan casefold dan mempertimbangkan residual/klarifikasi mulai empat kata. Privacy, safety, domain dan hasil kosong yang sudah dipahami tetap tidak dirutekan. Nama RS yang berhasil di-link serta disambiguasi nama nyata tetap lokal.

Jumlah call bukan target kualitas. Setelah normalisasi lokal membaik, sebagian pertanyaan yang dulu gagal justru tidak memerlukan LLM. Metrik final tersimpan dalam `NARA_LLM_BENCHMARK_COMPARISON.json`; failure cases khusus tetap memverifikasi provider benar-benar dicoba dan fallback berhasil.

## Provider

Catatan awal: dua request generation menghasilkan HTTP 403, sedangkan satu GET metadata models menghasilkan 200. Pada saat itu hak akses generation belum terkonfirmasi. Pengguna kemudian melaporkan bahwa container masih memakai key project lama tanpa Free Tier; key baru terbaca setelah diperbarui. Hasil awal ini telah disupersesi oleh validasi final: 14/14 panggilan benchmark nyata berhasil pada provider, dua proposal diterima setelah validasi lokal, dan kuota/billing berbayar tidak diaktifkan. Rincian per suite dan token tercatat di `NARA_GEMINI_REAL_PROVIDER_RESULTS.json`.

Pada fase awal, structured schema/parameter/auth hanya diverifikasi lewat unit transport. Dalam validasi final Gemini menerima `Interpretation.model_json_schema()` melalui OpenAI-compatible `json_schema`; output divalidasi lalu diterjemahkan ke `QueryPlan` lokal. Dua plan diterima dan dieksekusi oleh semantic engine. Response generation diuji terpisah pada satu kasus dengan evidence/kartu tidak berubah, tetapi tetap nonaktif secara default karena satu sampel tidak membuktikan peningkatan kualitas.
