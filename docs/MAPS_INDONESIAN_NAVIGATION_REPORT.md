# CariSehat Maps — Global Indonesian Navigation Localization Report

**Tanggal:** 2026-12-02  
**Branch:** `feat/integrasi-msbd-ws`  
**Cakupan:** Seluruh rute navigasi menuju 206 rumah sakit di Sumatera Utara  

---

## 1. Akar Masalah (Audit Implementasi Existing)

1. **Routing Provider & Locale:** Rute menggunakan `L.Routing.osrmv1` (OSRM public router untuk `driving` dan `foot`) melalui `leaflet-routing-machine`. `L.Routing.Localization.id` tidak memiliki daftar lengkap modifier (`left`, `right`, `slight`, `sharp`) dan `osrm-text-instructions` tetap menghasilkan teks Bahasa Inggris.
2. **Translasi Parsial Kata-per-Kata:** `translateInstruction()` di `LeafletMap.jsx` sebelumnya hanya mengganti sebagian kata bahasa Inggris secara parsial via regex berurutan, sehingga muncul kalimat campuran seperti `"Take the ramp di sebelah kiri..."`, `"Make a serong kiri menuju 4"`, `"Merge kanan..."`, dan `"Go lurus..."`.
3. **Bug Label Maneuver Tiba di Tujuan:** `getDirectionIcon()` di `MapPage.jsx` mengecek `modifier.includes('right')` sebelum mengecek `DestinationReached`, sehingga langkah `"Anda telah tiba di tujuan, di sebelah kanan"` keliru diberi label `"Belok kanan"`.
4. **Format Durasi:** Sebelumnya menampilkan singkatan `"15 mnt"` dan `"1 j 20 mnt"` (diubah menjadi `"15 menit"` dan `"1 jam 20 menit"`).

---

## 2. File yang Diubah

| File | Perubahan |
|---|---|
| [navigationLocalization.js](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/frontend/src/utils/navigationLocalization.js) | **Modul terpusat baru:** `formatNavigationStep()`, `translateInstruction()`, `formatRoadName()`, `formatDistanceId()`, `formatDurationId()`, `formatExitOrder()`, `translateDirectionId()`. |
| [LeafletMap.jsx](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/frontend/src/components/LeafletMap.jsx) | Menggunakan `formatNavigationStep()` pada event `routesfound` dan mengekspor kembali `translateInstruction` dari modul terpusat. |
| [MapPage.jsx](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/frontend/src/pages/MapPage.jsx) | Menggunakan `formatDistanceId`, `formatDurationId`, dan `iconKey`/`label` dari `formatNavigationStep` dengan prioritas `arrive` paling pertama pada `getDirectionIcon()`. |
| [RouteSidebar.jsx](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/frontend/src/components/RouteSidebar.jsx) | Menggunakan `formatDistanceId`, `formatDurationId`, dan `iconKey` dari modul terpusat. |
| [test_navigation_localization.mjs](file:///D:/TI%2026/Tubes%20WS%20MSBD/K7/tests/test_navigation_localization.mjs) | Unit test menyeluruh untuk seluruh 24 skenario maneuver, 5 kasus campuran aktual, format angka Indonesia, dan edge cases. |

---

## 3. Mekanisme Lokalisasi & Maneuver yang Didukung

Formatter bekerja secara deterministik (tanpa API eksternal/LLM) berdasarkan `step.type`, `step.modifier`, `step.road`, `step.ref`, `step.direction`, `step.exit`, serta fallback parser kalimat penuh `translateInstruction(step.text)`:

- **Start / Depart / Head** → *"Mulai ke arah `<arah>` di `<jalan>`."* (8 arah mata angin)
- **Straight / Continue / NewName** → *"Lanjutkan lurus di `<jalan>`."*
- **Left / Right / SlightLeft / SlightRight / SharpLeft / SharpRight** → *"Belok kiri/kanan"*, *"Serong kiri/kanan"*, *"Belok tajam ke kiri/kanan"*
- **TurnAround / Uturn** → *"Putar balik menuju `<jalan>`."*
- **KeepLeft / KeepRight** → *"Tetap di jalur kiri/kanan menuju `<jalan>`."*
- **OnRamp / OffRamp / Ramp** → *"Ambil jalur penghubung di sebelah kiri/kanan menuju `<jalan>`."*
- **Merge** → *"Bergabung ke jalur kiri/kanan/utama menuju `<jalan>`."*
- **Fork** → *"Di persimpangan, ambil jalur kiri/kanan menuju `<jalan>`."*
- **Roundabout / RoundaboutExit** → *"Saat memasuki bundaran, ambil jalan keluar `<pertama/kedua/...>` menuju `<jalan>`."* / *"Keluar dari bundaran menuju `<jalan>`."*
- **EndOfRoad** → *"Di ujung jalan, belok kiri/kanan menuju `<jalan>`."*
- **DestinationReached / Arrive / WaypointReached** → Label: *"Tiba di tujuan"*, Instruksi: *"Anda telah tiba di tujuan. Lokasi berada di sebelah kiri/kanan."*

---

## 4. Contoh Sebelum dan Sesudah

| Sebelum | Sesudah |
|---|---|
| `Take the ramp di sebelah kiri ke Jalan Abdul Haris Nasution` | **Ambil jalur penghubung di sebelah kiri menuju Jalan Abdul Haris Nasution.** |
| `Make a serong kiri menuju 4` | **Serong kiri menuju Jalan Rute 4.** |
| `Merge kanan ke Jalan Jamin Ginting (4)` | **Bergabung ke jalur kanan menuju Jalan Jamin Ginting.** |
| `Go lurus ke Jalan Bunga Lau` | **Lanjutkan lurus di Jalan Bunga Lau.** |
| `Anda telah tiba di tujuan, di sebelah kanan` (Label: `Belok kanan`) | Label: **Tiba di tujuan** · Instruksi: **Anda telah tiba di tujuan. Lokasi berada di sebelah kanan.** |

---

## 5. Hasil Pengujian

### A. Unit Test (`node --test tests/test_navigation_localization.mjs`)
- **4/4 PASS (0 fail, 0 skip)** dalam 201 ms:
  - Semua 24 tipe maneuver & label konsisten tanpa kata instruksi Inggris.
  - Seluruh 5 string campuran aktual terlokalisasi penuh.
  - Format angka Indonesia (`354 m`, `1,3 km`, `2,4 km`, `15 menit`, `1 jam 20 menit`).
  - Edge cases (nama jalan kosong, nomor rute murni, maneuver tidak dikenal, modifier kosong).

### B. Sampel Live Routing OSRM (5 Kota/Kabupaten di Sumatera Utara)
- **Medan (RSUP H. Adam Malik):** 13 langkah, `13,7 km`, `14 menit`, **0 English leaks** ✅
- **Binjai (RSUD Dr. Djoelham):** 12 langkah, `13,2 km`, `13 menit`, **0 English leaks** ✅
- **Pematangsiantar (RSUD Djasamen Saragih):** 11 langkah, `2,4 km`, `5 menit`, **0 English leaks** ✅
- **Deli Serdang (RSUD Amri Tambunan):** 10 langkah, `18,6 km`, `18 menit`, **0 English leaks** ✅
- **Kisaran/Asahan (RSUD H. Abdul Manan):** 8 langkah, `4,2 km`, `7 menit`, **0 English leaks** ✅

---

## 6. Keterbatasan yang Tersisa

- Beberapa segmen jalan kecil di OpenStreetMap tidak memiliki tag nama jalan (`name: ""`), sehingga instruksi tampil natural tanpa nama jalan (mis. `"Belok kiri."`) sesuai data peta aktual tanpa mengarang nama jalan.
- Mode rute `motorcycle` pada `RouteSidebar` tetap mengarahkan ke Google Maps sesuai desain existing.
