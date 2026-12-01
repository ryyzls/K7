# Audit Pemodelan Semantik, Ontologi, dan Reasoning — CariSehat

## 1. Inventaris File Ontologi

Repository memuat 4 file terkait pemodelan semantik:
1. `semantic/rdf/ontologi.ttl` (89 triple) — **Aktif di Fuseki Default Graph**.
2. `semantic/rdf/enrichment-ontology.ttl` (49 triple) — **Aktif di Fuseki Default Graph**.
3. `semantic/search/search-concepts.ttl` (270 triple) — **Aktif di Named Graph `search/concepts/2026-11-25` (SKOS)**.
4. `Kelompok7_CariSehat_KomB_Revisi.rdf` (557 baris RDF/XML) — **Tidak dimuat ke Fuseki** (berada di root repo, bukan `semantic/rdf/`).

---

## 2. Kelas, Properti, dan Penggunaan di Fuseki

### A. `ontologi.ttl` (Seluruh 24 term terpakai 100% di Fuseki!)
- **Classes (5):**
  - `hf:RumahSakit` (`rdfs:subClassOf schema:Hospital`) — 206 instance di Default Graph (412 total termasuk named graph).
  - `hf:KabupatenKota` (`rdfs:subClassOf schema:AdministrativeArea`) — 33 instance.
  - `hf:Provinsi` (`rdfs:subClassOf schema:AdministrativeArea`) — 1 instance.
  - `hf:Layanan` (`rdfs:subClassOf schema:MedicalProcedure`) — 25 instance.
  - `hf:Fasilitas` (`rdfs:subClassOf schema:LocationFeatureSpecification`) — 24 instance.
- **Object Properties (6):** `hf:beradaDiKabupatenKota` (206), `hf:bagianDariProvinsi` (33), `hf:menyediakanLayanan` (1.407, `rdfs:subPropertyOf schema:availableService`), `hf:memilikiFasilitas` (1.250), `hf:websiteEvidence` (4), `hf:websiteCandidate` (1).
- **Datatype Properties (13):** `hf:jenis`, `hf:kelas`, `hf:alamat` (`rdfs:subPropertyOf schema:streetAddress`), `hf:pemilik`, `hf:menerimaBPJS`, `hf:standarRegulasi`, `hf:sumberKoordinat`, `hf:spesialisasi`, `hf:pratama`, `hf:websiteStatus`, `hf:websiteCheckedAt`, `hf:websiteScope`, `hf:websiteNotes`.

### B. `enrichment-ontology.ttl`
- **Class (1):** `hf:FasilitasTempatTidurKritis`.
- **Object Properties (4):** `hf:fasilitasKritis`, `cs:catatanPelayanan`, `cs:untukRumahSakit`, `cs:sumberProfil`.
- **Datatype Properties (18):** `hf:direktur`, `hf:kepemilikanSirs`, `hf:luasTanah`, `hf:luasBangunan`, `hf:memilikiFasilitasDiagnostik`, `hf:statusEmail`, `hf:statusIgd24Jam`, `hf:statusJamOperasional`, `hf:statusVerifikasi`, `hf:statusWebsite`, `cs:kodeRegistrasiKemenkes`, `cs:jenisFasilitas`, `cs:kapasitasTerlapor`, `cs:kategoriKurasi`, `cs:labelPelayanan`, `cs:layakPencarian`, `cs:statusKurasi`, `cs:statusPublikasi`, `cs:tanggalPengambilan`.

### C. `search-concepts.ttl` (SKOS ConceptScheme)
- Mendefinisikan `<http://carisehat.id/search/scheme>` (`skos:ConceptScheme`) dengan 6 *top concepts*, relasi `skos:broader` / `skos:narrower`, `skos:prefLabel` (`@id`), `skos:altLabel` (`@id`), dan jembatan `cs:labelPelayanan` ke data SIRS.

---

## 3. Diagram Pemodelan Semantik Aktual

```mermaid
classDiagram
    class RumahSakit["hf:RumahSakit (subClassOf schema:Hospital)"] {
        schema:name : string
        hf:jenis : string
        hf:kelas : string
        hf:alamat : string
        hf:pemilik : string
        hf:menerimaBPJS : boolean
        geo:lat / geo:long : decimal
    }
    class KabupatenKota["hf:KabupatenKota (subClassOf schema:AdministrativeArea)"] {
        rdfs:label : string
        owl:sameAs : DBpedia_URI
    }
    class Provinsi["hf:Provinsi (subClassOf schema:AdministrativeArea)"] {
        rdfs:label : string
        owl:sameAs : dbr:North_Sumatra
    }
    class Layanan["hf:Layanan"]
    class Fasilitas["hf:Fasilitas"]
    class PelayananTercatat["SIRS Observation (cs:catatanPelayanan)"] {
        cs:labelPelayanan : string
        cs:layakPencarian : boolean
        cs:sumberProfil : URI
    }
    class FasilitasKritis["hf:FasilitasTempatTidurKritis"] {
        cs:jenisFasilitas : string
        cs:kapasitasTerlapor : integer
    }

    RumahSakit --> KabupatenKota : hf:beradaDiKabupatenKota
    KabupatenKota --> Provinsi : hf:bagianDariProvinsi
    RumahSakit --> Layanan : hf:menyediakanLayanan
    RumahSakit --> Fasilitas : hf:memilikiFasilitas
    RumahSakit --> PelayananTercatat : cs:catatanPelayanan
    RumahSakit --> FasilitasKritis : hf:fasilitasKritis
```

---

## 4. Audit Semantic Reasoning (Kejujuran Teknis)

1. **Tidak Ada Formal OWL/RDFS Reasoner di Fuseki:** `fuseki/Dockerfile` menjalankan Fuseki dengan `--tdb2` saja (`fuseki-server.jar --update --tdb2 --loc=/fuseki-data /hospital`), tanpa konfigurasi RDFS/OWL inference engine.
2. **Aksioma OWL Lanjutan Tidak Dimuat:** `Kelompok7_CariSehat_KomB_Revisi.rdf` memuat `owl:inverseOf` dan `owl:propertyChainAxiom` (mis. `beradaDiKabupatenKota o bagianDariProvinsi -> beradaDiProvinsi`), namun file ini **tidak dimuat ke Fuseki**.
3. **Bentuk Reasoning yang Benar-Benar Berjalan:**
   - **Traversal Graf & Property Path SPARQL:** Contoh `hf:beradaDiKabupatenKota/rdfs:label` dan `hf:beradaDiKabupatenKota/hf:bagianDariProvinsi/rdfs:label` (teruji di Q18).
   - **Ekspansi Hierarki SKOS:** `hybrid_search.py` membaca `skos:prefLabel`, `skos:altLabel`, dan `skos:narrower` dari named graph SKOS di Fuseki untuk memperluas konsep payung (mis. `"pencitraan medis"` -> `Radiologi`, `CT Scan`, `USG`).
   - **Rule-Based Application Logic:** Pemetaan sinonim (`specialty_service.py`), negasi (`FILTER NOT EXISTS`), dan deteksi Open World Assumption (tidak adanya triple SIRS diperlakukan sebagai `"Belum tersedia"` / tidak terlapor, bukan klaim negatif absolut).
4. **Kesesuaian Protégé:** Baik `ontologi.ttl` maupun `Kelompok7_CariSehat_KomB_Revisi.rdf` valid secara sintaksis dan dapat dibuka di Protégé.
