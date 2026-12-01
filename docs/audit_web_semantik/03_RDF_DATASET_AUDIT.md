# Audit Dataset RDF — CariSehat

## 1. Inventaris File RDF di Repository

Seluruh file RDF di `semantic/` telah diuji parsing menggunakan `rdflib` di dalam container `carisehat-api` (Python 3.12.16) dan seluruhnya **VALID (0 syntax error)**:

| File | Format | Triple | Subject | Predicate | Object | Blank Nodes | Literals (Typed / Lang) | Status di Fuseki |
|---|---|---|---|---|---|---|---|---|
| `semantic/rdf/ontologi.ttl` | Turtle | 89 | 25 | 7 | 39 | 0 | 21 (0 / 0) | Default Graph |
| `semantic/rdf/enrichment-ontology.ttl` | Turtle | 49 | 24 | 4 | 9 | 0 | 1 (0 / 0) | Default Graph |
| `semantic/rdf/hospitals-sumut.ttl` | Turtle | 5.833 | 289 | 21 | 1.419 | 0 | 2.614 (602 / 0) | Default Graph |
| `semantic/rdf/hospital-websites.ttl` | Turtle | 226 | 206 | 7 | 15 | 0 | 218 (4 / 0) | Default Graph |
| `semantic/sirs/services-reviewed.ttl` | Turtle | 93.595 | 10.434 | 12 | 11.362 | 0 | 52.719 (11.628 / 9) | Named Graph `sirs/2026-11-19` |
| `semantic/named_graphs/carisehat-enrichment-freeze.ttl` | Turtle | 10.077 | 1.322 | 25 | 2.828 | 1.088 | 6.390 (1.088 / 0) | Named Graph `enrichment/2026-11-20` (di Fuseki: **2.837**) |
| `semantic/search/facilities-evidence.ttl` | Turtle | 5.581 | 1.088 | 6 | 1.136 | 0 | 3.611 (882 / 0) | Named Graph `search/facilities/2026-11-25` |
| `semantic/search/search-concepts.ttl` | Turtle | 270 | 35 | 9 | 187 | 0 | 165 (0 / 148) | Named Graph `search/concepts/2026-11-25` |
| `Kelompok7_CariSehat_KomB_Revisi.rdf` | RDF/XML | 557 baris | - | - | - | - | - | Tidak dimuat oleh `rdf_loader.py` |

> [!WARNING]
> **Temuan Sinkronisasi Named Graph:** File `semantic/named_graphs/carisehat-enrichment-freeze.ttl` di disk berisi **10.077 triple**, sedangkan named graph `<http://carisehat.id/graph/enrichment/2026-11-20>` di Fuseki aktual hanya berisi **2.837 triple**. Penyebabnya adalah logika di `backend/app/services/rdf_loader.py` (baris 60–62) yang melewati (`continue`) named graph yang sudah terisi meskipun `--force` dijalankan.

---

## 2. Verifikasi Klaim Dataset (Query Aktual Fuseki)

Klaim **206 rumah sakit** dan **33 kabupaten/kota** **TERBUKTI BENAR** melalui query SPARQL aktual terhadap Fuseki (`http://fuseki:3030/hospital/query`):
- `hf:RumahSakit` di Default Graph: **206 entitas** (Kelas A: **3**, Kelas B: **29**, Kelas C: **120**, Kelas D: **54**).
- `hf:KabupatenKota` di Default Graph: **33 entitas** (0 orphan entity; seluruh 33 kab/kota memiliki minimal 1 RS).
- `hf:Provinsi`: **1 entitas** (`Sumatera Utara`).
- `owl:sameAs` ke DBpedia: **34 triple** (33 Kab/Kota + 1 Provinsi).
- Broken reference (`hf:beradaDiKabupatenKota` tanpa tipe `hf:KabupatenKota`): **0**.
- Duplikasi URI RS: **0** (`rs-001` s.d. `rs-206`).
- Duplikasi nama RS: **2 pasang** (`RS Umum Mitra Medika` = 2, `RS Metta Medika` = 2 — merupakan RS berbeda di lokasi/cabang berbeda).

---

## 3. Statistik Kelengkapan Atribut di Fuseki (206 RS)

| Atribut / Predikat | Cakupan di Fuseki | Persentase | Sumber & Klasifikasi Data |
|---|---|---|---|
| `schema:name` | 206 / 206 | 100,0% | Resmi CSV (`rumah_sakit_sumut.csv`) |
| `hf:jenis` | 206 / 206 | 100,0% | Resmi CSV |
| `hf:kelas` | 206 / 206 | 100,0% | Resmi CSV |
| `hf:alamat` | 206 / 206 | 100,0% | Resmi CSV |
| `hf:beradaDiKabupatenKota` | 206 / 206 | 100,0% | Resmi CSV |
| `hf:pemilik` | 206 / 206 | 100,0% | Resmi CSV |
| `hf:menerimaBPJS` | 206 / 206 | 100,0% | **Rule-derived** (semua diset default, ditandai `not_verified_by_sirs_services` di `sirs.py`) |
| `hf:memilikiFasilitas` | 206 / 206 | 100,0% | **Rule-derived** Permenkes 3/2020 (ditandai `legacy_unverified` di `sirs.py`) |
| `hf:menyediakanLayanan` | 206 / 206 | 100,0% | **Rule-derived** (difilter keluar pada `CONSTRUCT` di `sparql_service.py`) |
| `schema:telephone` | 204 / 206 | 99,0% | Resmi CSV + Enrichment JSON |
| `schema:image` | 201 / 206 | 97,6% | Enrichment Foto (`foto_rs.csv`) |
| `geo:lat` & `geo:long` | 197 / 206 | 95,6% | Campuran: `kabkota` centroid (**65**), `nama` (**52**), `jalan` (**41**), `osm` (**39**), kosong (**9**) |
| SIRS `cs:catatanPelayanan` | 200 / 206 | 97,1% | **Scraping Resmi SIRS Kemenkes** (1.409 observasi `layakPencarian=true`) |
| `schema:url` (di Default Graph) | 3 / 206 | 1,5% | Terverifikasi ketat (`hospital-websites.ttl`); 133 kandidat website ada di `kontak_dan_website_206.json` |

---

## 4. Transparansi Provenance & Penanganan Data Kosong

1. **Pemisahan Fakta vs Inferensi/Aturan:** Modul `sirs.py` secara eksplisit memisahkan layanan terlapor SIRS (`cs:catatanPelayanan` dengan `cs:sumberProfil` & `cs:tanggalPengambilan`) dari fasilitas rule-derived lama (`fasilitas_status = 'legacy_unverified'`, `bpjs_status = 'not_verified_by_sirs_services'`).
2. **Data Kosong:** Halaman detail (`/rs/{id}`) dan API `to_hospital()` menampilkan `"Belum tersedia"` untuk website/email/telepon/jam yang kosong — **tidak ada fabrikasi data**.
3. **Catatan Kualitas Koordinat:** Sebanyak **65 RS (31,6%)** masih menggunakan koordinat pusat `kabkota` (perkiraan kasar) dan **9 RS (4,4%)** tidak memiliki koordinat sama sekali.
