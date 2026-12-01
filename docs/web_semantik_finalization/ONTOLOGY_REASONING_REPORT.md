# Laporan Evaluasi Ontologi & Semantic Reasoning — CariSehat

## 1. Evaluasi Ontologi Aktual

- **Ontologi Inti (`semantic/rdf/ontologi.ttl`):** 5 Class (`hf:RumahSakit`, `hf:KabupatenKota`, `hf:Provinsi`, `hf:Layanan`, `hf:Fasilitas`), 6 ObjectProperty, 13 DatatypeProperty — **100% terpakai** di Fuseki.
- **Ontologi Enrichment (`semantic/rdf/enrichment-ontology.ttl`):** 1 Class (`hf:FasilitasTempatTidurKritis`), 4 ObjectProperty, 18 DatatypeProperty.
- **SKOS (`semantic/search/search-concepts.ttl`):** `skos:ConceptScheme`, `skos:Concept`, `skos:prefLabel`, `skos:altLabel`, `skos:broader`, `skos:narrower`.
- Tidak ada penambahan class/property artifisial yang tidak diperlukan.

---

## 2. Eksperimen Terisolasi Formal RDFS/OWL Reasoning

Dilakukan eksperimen terisolasi menggunakan `rdflib` (`eval_reasoning_isolated.py`) terhadap `ontologi.ttl` + `enrichment-ontology.ttl` + `hospitals-sumut.ttl` untuk menguji materialisasi:
1. `rdfs:subClassOf` (`hf:RumahSakit` -> `schema:Hospital`, `hf:KabupatenKota` -> `schema:AdministrativeArea`, dll.)
2. `rdfs:subPropertyOf` (`hf:menyediakanLayanan` -> `schema:availableService`, `hf:alamat` -> `schema:streetAddress`)
3. `owl:propertyChainAxiom` dari `Kelompok7_CariSehat_KomB_Revisi.rdf` (`hf:beradaDiKabupatenKota o hf:bagianDariProvinsi -> hf:beradaDiProvinsi`)

### Perbandingan Sebelum vs Sesudah Inferensi
- **Triple Eksplisit:** 5.971 triple
- **Triple Hasil Inferensi Baru:** **+2.108 triple** (total 8.079 triple, waktu materialisasi **6,59 ms**)
- **Query `(?s a schema:Hospital)`:** Sebelum = **0** | Sesudah = **206**
- **Query `(?rs hf:beradaDiProvinsi ?p)`:** Sebelum = **0** | Sesudah = **206**

---

## 3. Keputusan Arsitektur Reasoning

**Keputusan:** Mempertahankan konfigurasi Fuseki `--tdb2` tanpa mengaktifkan reasoner OWL/RDFS otomatis pada produksi, dengan alasan terukur:
1. Seluruh query aplikasi (`sparql_service.py`, `hybrid_search.py`) sudah menanyakan kelas/properti spesifik (`hf:RumahSakit`, `hf:beradaDiKabupatenKota/hf:bagianDariProvinsi`) sehingga hasil pencarian tidak berubah.
2. Mengaktifkan reasoner RDFS/OWL global di Fuseki berisiko memengaruhi isolasi 4 Named Graph (misalnya mematerialisasi triple `schema:Hospital` atau `hf:menyediakanLayanan` yang sengaja difilter pada kebijakan kurasi `sirs.py`).
3. Aplikasi membedakan secara jelas: **formal RDFS/OWL inference** (terbukti di eksperimen terisolasi), **SPARQL property path traversal** (aktif di produksi), **ekspansi hierarki SKOS** (aktif di produksi), dan **aturan OWA aplikasi** (`hybrid_search.py`).
