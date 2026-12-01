# Laporan Sinkronisasi Enrichment Named Graph — CariSehat

## 1. Identifikasi & Perbandingan Sebelum Sinkronisasi

- **File Sumber:** `semantic/named_graphs/carisehat-enrichment-freeze.ttl` (valid Turtle, **10.077 triple**).
- **Named Graph Target:** `<http://carisehat.id/graph/enrichment/2026-11-20>`.
- **Kondisi Live Sebelum Sinkronisasi:** **2.837 triple** (tertinggal karena `rdf_loader.py` melewati named graph yang sudah ada).
- **Perbandingan Semantik (`diff_enrichment_graph.py`):**
  - Triple non-bnode di live: 2.549 | di disk: 3.549 (+1.514 baru, -514 lama).
  - Versi disk memperbaiki status IGD (`hf:statusIgd24Jam "TERLAPOR_SIRS"` menggantikan `"TIDAK_TERLAPOR"` yang keliru di live), menambahkan `hf:direktur`, `hf:fasilitasKritis` + `cs:kapasitasTerlapor`, `hf:memilikiFasilitasDiagnostik`, `schema:citation`, dan menggunakan URI terstruktur `/rs/{id}/hours/{unit}/{idx}` untuk 28 jadwal terverifikasi (menggantikan 48 jadwal lama).
  - Konsistensi URI RS: 206 URI rumah sakit (`rs-001`..`rs-206`) + 28 URI jam operasional = 234 subjek `/rs/`. Tidak ada konflik dengan Default Graph, SIRS Graph, atau Facilities Evidence Graph.

---

## 2. Backup, Rollback, & Eksekusi Sinkronisasi

1. **Backup Sebelum Perubahan:** Seluruh 2.837 triple live diekspor via Graph Store Protocol (`GET /hospital/data?graph=...`) dan disimpan di `scratch/enrichment-live-backup.ttl`.
2. **Rollback Plan:** Jika terjadi regresi, jalankan `PUT /hospital/data?graph=http://carisehat.id/graph/enrichment/2026-11-20` dengan isi `enrichment-live-backup.ttl`.
3. **Eksekusi Sinkronisasi:** `PUT http://fuseki:3030/hospital/data?graph=http://carisehat.id/graph/enrichment/2026-11-20` dengan `carisehat-enrichment-freeze.ttl` -> **HTTP 200 OK**.

---

## 3. Verifikasi Pasca-Sinkronisasi di Fuseki

| Graph | Triple Sebelum | Triple Sesudah | Status |
|---|---|---|---|
| Default Graph | 6.132 | **6.132** | Utuh |
| `<http://carisehat.id/graph/sirs/2026-11-19>` | 93.595 | **93.595** | Utuh |
| `<http://carisehat.id/graph/search/facilities/2026-11-25>` | 5.581 | **5.581** | Utuh |
| `<http://carisehat.id/graph/search/concepts/2026-11-25>` | 270 | **270** | Utuh |
| `<http://carisehat.id/graph/enrichment/2026-11-20>` | 2.837 | **10.077** | **Tersinkronisasi 100%** |
| **Total Triple Live Fuseki** | **108.415** | **115.655** | **+7.240 triple** |
