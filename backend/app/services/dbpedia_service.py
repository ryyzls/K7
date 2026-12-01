"""Layanan integrasi DBpedia SPARQL Endpoint (External Linked Data).

Alur Linked Data:
Entitas RS -> hf:beradaDiKabupatenKota -> Kab/Kota -> owl:sameAs -> DBpedia URI -> External SPARQL -> Cache/Provenance -> Info Wilayah.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from app.config import settings

log = logging.getLogger("carisehat.dbpedia")

DBPEDIA_SPARQL_ENDPOINT = "https://dbpedia.org/sparql"
DBPEDIA_URI_RE = re.compile(r"^http://dbpedia\.org/resource/[A-Za-z0-9_()%.-]+$")

POSITIVE_TTL_SECONDS = 86400  # 24 jam
NEGATIVE_TTL_SECONDS = 300    # 5 menit negative caching
REQUEST_TIMEOUT_SECONDS = 6.0
MAX_ATTEMPTS = 2

# Fallback pemetaan nama informal (mis. "medan" tanpa "Kota ") ke label/resource kanonik
DBPEDIA_CITY_MAPPING = {
    "kota medan": "Medan",
    "medan": "Medan",
    "kota pematang siantar": "Pematangsiantar",
    "kota pematangsiantar": "Pematangsiantar",
    "pematangsiantar": "Pematangsiantar",
    "kota padang sidempuan": "Padang_Sidempuan",
    "kota padangsidimpuan": "Padang_Sidempuan",
    "padangsidimpuan": "Padang_Sidempuan",
    "kota tanjung balai": "Tanjungbalai",
    "kota tanjungbalai": "Tanjungbalai",
    "tanjungbalai": "Tanjungbalai",
    "kota binjai": "Binjai",
    "binjai": "Binjai",
    "kota tebing tinggi": "Tebing_Tinggi",
    "tebing tinggi": "Tebing_Tinggi",
    "kota sibolga": "Sibolga",
    "sibolga": "Sibolga",
    "kota gunungsitoli": "Gunungsitoli",
    "gunungsitoli": "Gunungsitoli",
    "deli serdang": "Deli_Serdang_Regency",
    "kab. deli serdang": "Deli_Serdang_Regency",
    "karo": "Karo_Regency",
    "kab. karo": "Karo_Regency",
    "simalungun": "Simalungun_Regency",
    "kab. simalungun": "Simalungun_Regency",
    "asahan": "Asahan_Regency",
    "kab. asahan": "Asahan_Regency",
    "tapanuli utara": "North_Tapanuli_Regency",
    "kab. tapanuli utara": "North_Tapanuli_Regency",
    "toba": "Toba_Regency",
    "kab. toba samosir": "Toba_Regency",
    "sumatera utara": "North_Sumatra",
}

_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_PERSISTENT_PATH = Path(__file__).resolve().parent.parent / "data" / "dbpedia_cache.json"


def _load_persistent_cache() -> dict[str, dict[str, Any]]:
    try:
        if _PERSISTENT_PATH.exists():
            data = json.loads(_PERSISTENT_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception as e:
        log.warning("Gagal membaca persistent cache DBpedia: %s", e)
    return {}


def _save_persistent_entry(dbpedia_uri: str, payload: dict[str, Any]) -> None:
    try:
        store = _load_persistent_cache()
        store[dbpedia_uri] = payload
        _PERSISTENT_PATH.parent.mkdir(parents=True, exist_ok=True)
        _PERSISTENT_PATH.write_text(json.dumps(store, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        log.warning("Gagal menyimpan persistent cache DBpedia: %s", e)


async def resolve_owl_same_as(nama_wilayah: str) -> tuple[str | None, str | None, str | None]:
    """Resolusi entitas wilayah lokal -> owl:sameAs DBpedia URI melalui Fuseki."""
    clean = nama_wilayah.strip()
    if not clean:
        return None, None, None

    escaped = clean.lower().replace("\\", "\\\\").replace('"', '\\"')
    query = f"""
    PREFIX hf: <http://carisehat.id/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX owl: <http://www.w3.org/2002/07/owl#>
    SELECT ?ent ?label ?dbpedia WHERE {{
      {{ ?ent a hf:KabupatenKota }} UNION {{ ?ent a hf:Provinsi }}
      ?ent rdfs:label ?label ; owl:sameAs ?dbpedia .
      FILTER(LCASE(STR(?label)) = "{escaped}" || CONTAINS(LCASE(STR(?label)), "{escaped}"))
    }} ORDER BY STRLEN(STR(?label)) LIMIT 1
    """
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            r = await client.post(
                f"{settings.fuseki_url}/query",
                data={"query": query},
                headers={"Accept": "application/sparql-results+json"},
            )
            if r.status_code == 200:
                bindings = r.json().get("results", {}).get("bindings", [])
                if bindings:
                    b = bindings[0]
                    dbp = b["dbpedia"]["value"]
                    if DBPEDIA_URI_RE.fullmatch(dbp):
                        return b["ent"]["value"], b["label"]["value"], dbp
    except Exception as e:
        log.debug("Resolusi owl:sameAs Fuseki dilewati untuk '%s': %s", nama_wilayah, e)

    resource_name = DBPEDIA_CITY_MAPPING.get(clean.lower())
    if resource_name:
        dbp = f"http://dbpedia.org/resource/{resource_name}"
        if DBPEDIA_URI_RE.fullmatch(dbp):
            return None, clean, dbp
    return None, None, None


async def _query_dbpedia_live(dbpedia_uri: str) -> dict[str, Any] | None:
    """Jalankan query SPARQL eksternal ke DBpedia dengan timeout terkontrol & bounded retry."""
    query = f"""
    PREFIX dbo: <http://dbpedia.org/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

    SELECT ?label_id ?label_en ?abstract_en ?thumb ?population ?area WHERE {{
      OPTIONAL {{ <{dbpedia_uri}> dbo:wikiPageRedirects ?redir }}
      BIND(COALESCE(?redir, <{dbpedia_uri}>) AS ?target)
      OPTIONAL {{ ?target rdfs:label ?label_id . FILTER(LANG(?label_id) = "id") }}
      OPTIONAL {{ ?target rdfs:label ?label_en . FILTER(LANG(?label_en) = "en") }}
      OPTIONAL {{ ?target dbo:abstract ?abstract_en . FILTER(LANG(?abstract_en) = "en") }}
      OPTIONAL {{ ?target dbo:thumbnail ?thumb }}
      OPTIONAL {{ ?target dbo:populationTotal ?population }}
      OPTIONAL {{ ?target dbo:areaTotal ?area }}
    }} LIMIT 1
    """
    last_err: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
                resp = await client.get(
                    DBPEDIA_SPARQL_ENDPOINT,
                    params={"query": query, "format": "application/sparql-results+json"},
                    headers={"Accept": "application/sparql-results+json"},
                )
                if resp.status_code == 200:
                    bindings = resp.json().get("results", {}).get("bindings", [])
                    if bindings:
                        b = bindings[0]
                        label = b.get("label_id", {}).get("value") or b.get("label_en", {}).get("value")
                        pop_raw = b.get("population", {}).get("value")
                        area_raw = b.get("area", {}).get("value")
                        abstract = b.get("abstract_en", {}).get("value")
                        thumb = b.get("thumb", {}).get("value")
                        if any(v is not None for v in (label, pop_raw, area_raw, abstract, thumb)):
                            area_km2 = None
                            if area_raw:
                                try:
                                    area_km2 = round(float(area_raw) / 1_000_000.0, 2)
                                except ValueError:
                                    area_km2 = None
                            return {
                                "label": label,
                                "abstract": abstract,
                                "thumbnail": thumb,
                                "population": pop_raw,
                                "area_km2": area_km2,
                            }
                    return None
                if resp.status_code < 500:
                    return None
        except Exception as e:
            last_err = e
        if attempt < MAX_ATTEMPTS:
            await asyncio.sleep(0.3)

    if last_err:
        log.warning("Gagal query DBpedia untuk %s: %s", dbpedia_uri, last_err)
    return None


async def get_dbpedia_info(nama_wilayah: str, use_live: bool = True) -> dict[str, Any]:
    """Ambil informasi wilayah tervalidasi dari DBpedia melalui owl:sameAs dengan cache & provenance."""
    t0 = time.perf_counter()
    local_uri, resolved_label, dbpedia_uri = await resolve_owl_same_as(nama_wilayah)
    if not dbpedia_uri:
        return {
            "status": "unavailable",
            "dbpedia_resource": None,
            "local_entity_uri": local_uri,
            "source_mode": "unavailable",
            "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
        }

    now = time.time()
    cached = _CACHE.get(dbpedia_uri)
    if cached and cached[0] > now:
        entry = dict(cached[1])
        if entry.get("status") == "ok":
            entry["source_mode"] = "cache"
        entry["elapsed_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return entry

    if use_live:
        live = await _query_dbpedia_live(dbpedia_uri)
        if live:
            retrieved_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            result = {
                "status": "ok",
                "dbpedia_resource": dbpedia_uri,
                "local_entity_uri": local_uri,
                "wilayah_label": resolved_label or nama_wilayah,
                "label": live.get("label") or resolved_label or nama_wilayah,
                "abstract": live.get("abstract"),
                "thumbnail": live.get("thumbnail"),
                "population": live.get("population"),
                "area_km2": live.get("area_km2"),
                "source": DBPEDIA_SPARQL_ENDPOINT,
                "retrieved_at": retrieved_at,
                "source_mode": "live",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
            }
            _CACHE[dbpedia_uri] = (now + POSITIVE_TTL_SECONDS, result)
            persist_copy = dict(result)
            persist_copy.pop("elapsed_ms", None)
            _save_persistent_entry(dbpedia_uri, persist_copy)
            return result

    persistent = _load_persistent_cache().get(dbpedia_uri)
    if persistent and persistent.get("status") == "ok":
        snap = dict(persistent)
        snap["source_mode"] = "snapshot_cache"
        snap["elapsed_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        _CACHE[dbpedia_uri] = (now + NEGATIVE_TTL_SECONDS, snap)
        return snap

    fail_result = {
        "status": "unavailable",
        "dbpedia_resource": dbpedia_uri,
        "local_entity_uri": local_uri,
        "wilayah_label": resolved_label or nama_wilayah,
        "source": DBPEDIA_SPARQL_ENDPOINT,
        "source_mode": "unavailable",
        "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
    }
    _CACHE[dbpedia_uri] = (now + NEGATIVE_TTL_SECONDS, fail_result)
    return fail_result
