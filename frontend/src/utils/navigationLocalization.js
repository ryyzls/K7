/**
 * Global Indonesian Navigation Localization Formatter for CariSehat Maps.
 * Formats OSRM / Leaflet Routing Machine maneuvers into natural Indonesian instructions.
 */

const DIRECTIONS_ID = {
  n: 'utara',
  north: 'utara',
  ne: 'timur laut',
  northeast: 'timur laut',
  e: 'timur',
  east: 'timur',
  se: 'tenggara',
  southeast: 'tenggara',
  s: 'selatan',
  south: 'selatan',
  sw: 'barat daya',
  southwest: 'barat daya',
  w: 'barat',
  west: 'barat',
  nw: 'barat laut',
  northwest: 'barat laut',
};

const ORDINAL_WORDS = {
  1: 'pertama',
  2: 'kedua',
  3: 'ketiga',
  4: 'keempat',
  5: 'kelima',
  6: 'keenam',
  7: 'ketujuh',
  8: 'kedelapan',
  9: 'kesembilan',
  10: 'kesepuluh',
};

export function formatDistanceId(meters) {
  if (meters == null || !Number.isFinite(Number(meters))) return '—';
  const m = Number(meters);
  if (m < 1000) return `${Math.round(m)} m`;
  return `${(m / 1000).toLocaleString('id-ID', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} km`;
}

export function formatDurationId(seconds) {
  if (seconds == null || !Number.isFinite(Number(seconds))) return '—';
  const totalMinutes = Math.max(1, Math.round(Number(seconds) / 60));
  if (totalMinutes < 60) return `${totalMinutes} menit`;
  const hours = Math.floor(totalMinutes / 60);
  const mins = totalMinutes % 60;
  return mins > 0 ? `${hours} jam ${mins} menit` : `${hours} jam`;
}

export function formatExitOrder(exit) {
  const num = Number(exit);
  if (!Number.isFinite(num) || num < 1) return '';
  return ORDINAL_WORDS[num] || `ke-${num}`;
}

export function translateDirectionId(dir) {
  if (!dir) return '';
  const key = String(dir).trim().toLowerCase();
  return DIRECTIONS_ID[key] || '';
}

/**
 * Format road name or route number without translating official Indonesian road/place names.
 */
export function formatRoadName(rawRoad, ref = '') {
  const cleaned = String(rawRoad || '').trim();
  const refClean = String(ref || '').trim();

  if (!cleaned) {
    if (refClean && /^\d+[A-Za-z]?$/.test(refClean)) {
      return `Jalan Rute ${refClean}`;
    }
    return refClean || '';
  }

  // Pure numeric or short alphanumeric route number (e.g. "4", "4A")
  if (/^\d{1,3}[A-Za-z]?$/.test(cleaned)) {
    return `Jalan Rute ${cleaned}`;
  }

  // Strip redundant trailing parenthetical route number like "Jalan Jamin Ginting (4)"
  const withoutTrailingCode = cleaned.replace(/\s*\(\d{1,3}[A-Za-z]?\)\s*$/, '').trim();
  return withoutTrailingCode || cleaned;
}

function normalizeModifier(mod) {
  const m = String(mod || '').trim().toLowerCase();
  if (!m) return '';
  if (m.includes('uturn') || m.includes('u-turn')) return 'uturn';
  if (m.includes('sharp') && m.includes('left')) return 'sharp_left';
  if (m.includes('sharp') && m.includes('right')) return 'sharp_right';
  if (m.includes('slight') && m.includes('left')) return 'slight_left';
  if (m.includes('slight') && m.includes('right')) return 'slight_right';
  if (m.includes('straight')) return 'straight';
  if (m.includes('left')) return 'left';
  if (m.includes('right')) return 'right';
  return '';
}

function normalizeType(rawType) {
  return String(rawType || '').trim().toLowerCase().replace(/[\s_-]+/g, '');
}

function sidePhrase(modKey) {
  if (modKey === 'left' || modKey === 'slight_left' || modKey === 'sharp_left') return 'kiri';
  if (modKey === 'right' || modKey === 'slight_right' || modKey === 'sharp_right') return 'kanan';
  return '';
}

/**
 * Parse raw English/mixed instruction string when structured type is missing or Generic.
 */
export function translateInstruction(rawText) {
  const text = String(rawText || '').trim();
  if (!text) return 'Lanjutkan perjalanan mengikuti rute.';

  // Extract road after "onto/into/on/towards/menuju/ke/di"
  const roadMatch = text.match(/\b(?:onto|into|towards|along|menuju|ke|di)\s+(.+?)[.]*$/i);
  const tailRoad = roadMatch ? formatRoadName(roadMatch[1]) : '';

  // Arrival
  if (/you have arrived|destination reached|tiba di tujuan|sampai di tujuan/i.test(text)) {
    if (/\b(?:on|at|to)?\s*(?:the\s+)?(?:right|kanan)\b/i.test(text)) {
      return 'Anda telah tiba di tujuan. Lokasi berada di sebelah kanan.';
    }
    if (/\b(?:on|at|to)?\s*(?:the\s+)?(?:left|kiri)\b/i.test(text)) {
      return 'Anda telah tiba di tujuan. Lokasi berada di sebelah kiri.';
    }
    return 'Anda telah tiba di tujuan.';
  }

  // Roundabout
  if (/roundabout|rotary|bundaran/i.test(text)) {
    const exitM = text.match(/(?:take the\s+(\d+)(?:st|nd|rd|th)?\s+exit|keluar(?:an)?\s*ke-?(\d+))/i);
    const exitNum = exitM ? Number(exitM[1] || exitM[2]) : null;
    const exitPhrase = exitNum ? `ambil jalan keluar ${formatExitOrder(exitNum)}` : 'ambil jalan keluar yang sesuai';
    return tailRoad
      ? `Saat memasuki bundaran, ${exitPhrase} menuju ${tailRoad}.`
      : `Saat memasuki bundaran, ${exitPhrase}.`;
  }

  // Ramp
  if (/\bramp\b|jalur penghubung/i.test(text)) {
    const side = /\b(?:left|kiri)\b/i.test(text) ? 'di sebelah kiri' : /\b(?:right|kanan)\b/i.test(text) ? 'di sebelah kanan' : '';
    const base = side ? `Ambil jalur penghubung ${side}` : 'Ambil jalur penghubung';
    return tailRoad ? `${base} menuju ${tailRoad}.` : `${base}.`;
  }

  // Merge
  if (/\bmerge\b|bergabung/i.test(text)) {
    const side = /\b(?:left|kiri)\b/i.test(text) ? 'ke jalur kiri' : /\b(?:right|kanan)\b/i.test(text) ? 'ke jalur kanan' : 'ke jalur utama';
    return tailRoad ? `Bergabung ${side} menuju ${tailRoad}.` : `Bergabung ${side}.`;
  }

  // Fork
  if (/\bfork\b|pertigaan|persimpangan/i.test(text)) {
    const side = /\b(?:left|kiri)\b/i.test(text) ? 'ambil jalur kiri' : /\b(?:right|kanan)\b/i.test(text) ? 'ambil jalur kanan' : 'lanjutkan di jalur utama';
    return tailRoad ? `Di persimpangan, ${side} menuju ${tailRoad}.` : `Di persimpangan, ${side}.`;
  }

  // Keep
  if (/\bkeep\s+(left|right|kiri|kanan)\b/i.test(text)) {
    const side = /\b(?:left|kiri)\b/i.test(text) ? 'kiri' : 'kanan';
    return tailRoad ? `Tetap di jalur ${side} menuju ${tailRoad}.` : `Tetap di jalur ${side}.`;
  }

  // U-turn
  if (/u-turn|uturn|putar balik/i.test(text)) {
    return tailRoad ? `Putar balik menuju ${tailRoad}.` : 'Putar balik.';
  }

  // Head <direction>
  const headM = text.match(/^(?:head|mulai(?:\s+ke\s+arah)?)\s+(northwest|northeast|southwest|southeast|north|south|east|west|barat laut|timur laut|barat daya|tenggara|utara|selatan|timur|barat)\b/i);
  if (headM) {
    const dir = translateDirectionId(headM[1]) || headM[1].toLowerCase();
    return tailRoad ? `Mulai ke arah ${dir} di ${tailRoad}.` : `Mulai ke arah ${dir}.`;
  }

  // Sharp / Slight / Regular turns
  if (/sharp\s+left|tajam\s+(?:ke\s+)?kiri|kiri\s+tajam/i.test(text)) {
    return tailRoad ? `Belok tajam ke kiri menuju ${tailRoad}.` : 'Belok tajam ke kiri.';
  }
  if (/sharp\s+right|tajam\s+(?:ke\s+)?kanan|kanan\s+tajam/i.test(text)) {
    return tailRoad ? `Belok tajam ke kanan menuju ${tailRoad}.` : 'Belok tajam ke kanan.';
  }
  if (/slight\s+left|serong\s+kiri/i.test(text)) {
    return tailRoad ? `Serong kiri menuju ${tailRoad}.` : 'Serong kiri.';
  }
  if (/slight\s+right|serong\s+kanan/i.test(text)) {
    return tailRoad ? `Serong kanan menuju ${tailRoad}.` : 'Serong kanan.';
  }
  if (/\b(?:turn\s+)?left\b|belok\s+kiri/i.test(text)) {
    return tailRoad ? `Belok kiri menuju ${tailRoad}.` : 'Belok kiri.';
  }
  if (/\b(?:turn\s+)?right\b|belok\s+kanan/i.test(text)) {
    return tailRoad ? `Belok kanan menuju ${tailRoad}.` : 'Belok kanan.';
  }
  if (/\b(?:go\s+straight|continue|straight|lurus)\b/i.test(text)) {
    return tailRoad ? `Lanjutkan lurus di ${tailRoad}.` : 'Lanjutkan lurus.';
  }

  return tailRoad ? `Lanjutkan perjalanan di ${tailRoad}.` : 'Lanjutkan perjalanan mengikuti rute.';
}

/**
 * Primary structured maneuver formatter.
 * Returns { text, label, iconKey, type, modifier, distance, time }.
 */
export function formatNavigationStep(step = {}) {
  const t = normalizeType(step.type);
  const modKey = normalizeModifier(step.modifier);
  const side = sidePhrase(modKey);
  const road = formatRoadName(step.road || step.name || '', step.ref || '');
  const dir = translateDirectionId(step.direction || '');
  const exitNum = step.exit != null ? Number(step.exit) : null;

  let label = 'Lanjutkan';
  let iconKey = 'straight';
  let text = '';

  // 1. Arrival / Destination / Waypoint (Checked FIRST before modifier left/right!)
  if (t === 'destinationreached' || t === 'arrive') {
    label = 'Tiba di tujuan';
    iconKey = 'arrive';
    if (side === 'kanan') {
      text = 'Anda telah tiba di tujuan. Lokasi berada di sebelah kanan.';
    } else if (side === 'kiri') {
      text = 'Anda telah tiba di tujuan. Lokasi berada di sebelah kiri.';
    } else {
      text = 'Anda telah tiba di tujuan.';
    }
  } else if (t === 'waypointreached') {
    label = 'Titik singgah';
    iconKey = 'arrive';
    text = 'Anda telah mencapai titik singgah.';
  } else if (t === 'head' || t === 'depart') {
    label = 'Mulai perjalanan';
    iconKey = 'straight';
    const dirPart = dir ? `Mulai ke arah ${dir}` : 'Mulai perjalanan';
    text = road ? `${dirPart} di ${road}.` : `${dirPart}.`;
  } else if (t === 'straight' || t === 'continue' || t === 'newname') {
    label = 'Lanjutkan lurus';
    iconKey = 'straight';
    text = road ? `Lanjutkan lurus di ${road}.` : 'Lanjutkan lurus.';
  } else if (t === 'turnaround' || t === 'uturn' || modKey === 'uturn') {
    label = 'Putar balik';
    iconKey = 'uturn';
    text = road ? `Putar balik menuju ${road}.` : 'Putar balik.';
  } else if (t === 'sharpleft' || modKey === 'sharp_left') {
    label = 'Belok tajam ke kiri';
    iconKey = 'sharp_left';
    text = road ? `Belok tajam ke kiri menuju ${road}.` : 'Belok tajam ke kiri.';
  } else if (t === 'sharpright' || modKey === 'sharp_right') {
    label = 'Belok tajam ke kanan';
    iconKey = 'sharp_right';
    text = road ? `Belok tajam ke kanan menuju ${road}.` : 'Belok tajam ke kanan.';
  } else if (t === 'slightleft' || modKey === 'slight_left') {
    label = 'Serong kiri';
    iconKey = 'slight_left';
    text = road ? `Serong kiri menuju ${road}.` : 'Serong kiri.';
  } else if (t === 'slightright' || modKey === 'slight_right') {
    label = 'Serong kanan';
    iconKey = 'slight_right';
    text = road ? `Serong kanan menuju ${road}.` : 'Serong kanan.';
  } else if (t === 'roundabout' || t === 'rotary') {
    label = 'Bundaran';
    iconKey = 'roundabout';
    const exitWord = exitNum ? formatExitOrder(exitNum) : '';
    const exitClause = exitWord ? `ambil jalan keluar ${exitWord}` : 'ambil jalan keluar yang sesuai';
    text = road
      ? `Saat memasuki bundaran, ${exitClause} menuju ${road}.`
      : `Saat memasuki bundaran, ${exitClause}.`;
  } else if (t === 'roundaboutexit' || t === 'exitroundabout' || t === 'exitrotary') {
    label = 'Keluar bundaran';
    iconKey = 'roundabout';
    text = road ? `Keluar dari bundaran menuju ${road}.` : 'Keluar dari bundaran.';
  } else if (t === 'onramp' || t === 'offramp' || t === 'ramp') {
    label = 'Jalur penghubung';
    iconKey = side === 'kiri' ? 'slight_left' : side === 'kanan' ? 'slight_right' : 'straight';
    const sideStr = side ? ` di sebelah ${side}` : '';
    text = road ? `Ambil jalur penghubung${sideStr} menuju ${road}.` : `Ambil jalur penghubung${sideStr}.`;
  } else if (t === 'merge') {
    label = side ? `Bergabung ke ${side}` : 'Bergabung ke jalur utama';
    iconKey = side === 'kiri' ? 'slight_left' : side === 'kanan' ? 'slight_right' : 'straight';
    const sideStr = side ? `ke jalur ${side}` : 'ke jalur utama';
    text = road ? `Bergabung ${sideStr} menuju ${road}.` : `Bergabung ${sideStr}.`;
  } else if (t === 'fork') {
    label = side ? `Jalur ${side}` : 'Persimpangan';
    iconKey = side === 'kiri' ? 'slight_left' : side === 'kanan' ? 'slight_right' : 'straight';
    const forkAction = side ? `ambil jalur ${side}` : 'lanjutkan di jalur utama';
    text = road ? `Di persimpangan, ${forkAction} menuju ${road}.` : `Di persimpangan, ${forkAction}.`;
  } else if (t === 'keepleft' || t === 'keepright' || t === 'keep') {
    const keepSide = t === 'keepleft' ? 'kiri' : t === 'keepright' ? 'kanan' : side || 'utama';
    label = keepSide === 'utama' ? 'Tetap di jalur utama' : `Tetap di jalur ${keepSide}`;
    iconKey = keepSide === 'kiri' ? 'slight_left' : keepSide === 'kanan' ? 'slight_right' : 'straight';
    const base = keepSide === 'utama' ? 'Tetap di jalur utama' : `Tetap di jalur ${keepSide}`;
    text = road ? `${base} menuju ${road}.` : `${base}.`;
  } else if (t === 'endofroad') {
    label = side ? `Belok ${side}` : 'Ujung jalan';
    iconKey = side === 'kiri' ? 'left' : side === 'kanan' ? 'right' : 'straight';
    const action = side ? `belok ${side}` : 'lanjutkan perjalanan';
    text = road ? `Di ujung jalan, ${action} menuju ${road}.` : `Di ujung jalan, ${action}.`;
  } else if (t === 'left' || t === 'turnleft' || (t === 'turn' && modKey === 'left')) {
    label = 'Belok kiri';
    iconKey = 'left';
    text = road ? `Belok kiri menuju ${road}.` : 'Belok kiri.';
  } else if (t === 'right' || t === 'turnright' || (t === 'turn' && modKey === 'right')) {
    label = 'Belok kanan';
    iconKey = 'right';
    text = road ? `Belok kanan menuju ${road}.` : 'Belok kanan.';
  } else if (t === 'turn' && side) {
    label = `Belok ${side}`;
    iconKey = side === 'kiri' ? 'left' : 'right';
    text = road ? `Belok ${side} menuju ${road}.` : `Belok ${side}.`;
  } else if (step.text) {
    text = translateInstruction(step.text);
    if (/tiba di tujuan/i.test(text)) {
      label = 'Tiba di tujuan';
      iconKey = 'arrive';
    } else if (/putar balik/i.test(text)) {
      label = 'Putar balik';
      iconKey = 'uturn';
    } else if (/bundaran/i.test(text)) {
      label = 'Bundaran';
      iconKey = 'roundabout';
    } else if (/belok tajam ke kiri/i.test(text)) {
      label = 'Belok tajam ke kiri';
      iconKey = 'sharp_left';
    } else if (/belok tajam ke kanan/i.test(text)) {
      label = 'Belok tajam ke kanan';
      iconKey = 'sharp_right';
    } else if (/serong kiri/i.test(text)) {
      label = 'Serong kiri';
      iconKey = 'slight_left';
    } else if (/serong kanan/i.test(text)) {
      label = 'Serong kanan';
      iconKey = 'slight_right';
    } else if (/belok kiri/i.test(text)) {
      label = 'Belok kiri';
      iconKey = 'left';
    } else if (/belok kanan/i.test(text)) {
      label = 'Belok kanan';
      iconKey = 'right';
    }
  } else {
    text = road ? `Lanjutkan perjalanan di ${road}.` : 'Lanjutkan perjalanan mengikuti rute.';
  }

  return {
    text,
    label,
    iconKey,
    type: step.type || '',
    modifier: step.modifier || '',
    distance: step.distance,
    time: step.time,
  };
}
