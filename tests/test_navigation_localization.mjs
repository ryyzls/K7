import test from 'node:test';
import assert from 'node:assert/strict';
import {
  formatNavigationStep,
  translateInstruction,
  formatDistanceId,
  formatDurationId,
  formatRoadName,
} from '../frontend/src/utils/navigationLocalization.js';

const ENGLISH_LEAK_RE = /\b(turn|slight|sharp|straight|continue|merge|ramp|fork|keep|roundabout|destination|arrived|head|onto|towards|along|take the|make a|exit|north|south|east|west)\b/i;

test('All supported maneuver types produce natural Indonesian without English leaks', () => {
  const cases = [
    [{ type: 'Head', direction: 'N', road: 'Jalan Dr. Mansyur' }, 'Mulai ke arah utara di Jalan Dr. Mansyur.', 'Mulai perjalanan'],
    [{ type: 'Depart', direction: 'SW', road: 'Jalan Sisingamangaraja' }, 'Mulai ke arah barat daya di Jalan Sisingamangaraja.', 'Mulai perjalanan'],
    [{ type: 'Continue', road: 'Jalan Gatot Subroto' }, 'Lanjutkan lurus di Jalan Gatot Subroto.', 'Lanjutkan lurus'],
    [{ type: 'Straight', road: 'Jalan Bunga Lau' }, 'Lanjutkan lurus di Jalan Bunga Lau.', 'Lanjutkan lurus'],
    [{ type: 'Left', road: 'Jalan Imam Bonjol' }, 'Belok kiri menuju Jalan Imam Bonjol.', 'Belok kiri'],
    [{ type: 'Right', road: 'Jalan Diponegoro' }, 'Belok kanan menuju Jalan Diponegoro.', 'Belok kanan'],
    [{ type: 'SlightLeft', road: '4' }, 'Serong kiri menuju Jalan Rute 4.', 'Serong kiri'],
    [{ type: 'SlightRight', road: 'Jalan Pattimura' }, 'Serong kanan menuju Jalan Pattimura.', 'Serong kanan'],
    [{ type: 'SharpLeft', road: 'Jalan Sudirman' }, 'Belok tajam ke kiri menuju Jalan Sudirman.', 'Belok tajam ke kiri'],
    [{ type: 'SharpRight', road: 'Jalan Thamrin' }, 'Belok tajam ke kanan menuju Jalan Thamrin.', 'Belok tajam ke kanan'],
    [{ type: 'TurnAround', road: 'Jalan Asia' }, 'Putar balik menuju Jalan Asia.', 'Putar balik'],
    [{ type: 'Uturn', road: 'Jalan Krakatau' }, 'Putar balik menuju Jalan Krakatau.', 'Putar balik'],
    [{ type: 'OnRamp', modifier: 'Left', road: 'Jalan Abdul Haris Nasution' }, 'Ambil jalur penghubung di sebelah kiri menuju Jalan Abdul Haris Nasution.', 'Jalur penghubung'],
    [{ type: 'OffRamp', modifier: 'Right', road: 'Jalan Tol Belmera' }, 'Ambil jalur penghubung di sebelah kanan menuju Jalan Tol Belmera.', 'Jalur penghubung'],
    [{ type: 'Merge', modifier: 'Right', road: 'Jalan Jamin Ginting (4)' }, 'Bergabung ke jalur kanan menuju Jalan Jamin Ginting.', 'Bergabung ke kanan'],
    [{ type: 'Fork', modifier: 'Left', road: 'Jalan Letda Sujono' }, 'Di persimpangan, ambil jalur kiri menuju Jalan Letda Sujono.', 'Jalur kiri'],
    [{ type: 'Roundabout', exit: 2, road: 'Jalan Iskandar Muda' }, 'Saat memasuki bundaran, ambil jalan keluar kedua menuju Jalan Iskandar Muda.', 'Bundaran'],
    [{ type: 'RoundaboutExit', road: 'Jalan Juanda' }, 'Keluar dari bundaran menuju Jalan Juanda.', 'Keluar bundaran'],
    [{ type: 'EndOfRoad', modifier: 'Right', road: 'Jalan Perintis Kemerdekaan' }, 'Di ujung jalan, belok kanan menuju Jalan Perintis Kemerdekaan.', 'Belok kanan'],
    [{ type: 'KeepLeft', road: 'Jalan Yos Sudarso' }, 'Tetap di jalur kiri menuju Jalan Yos Sudarso.', 'Tetap di jalur kiri'],
    [{ type: 'KeepRight', road: 'Jalan Cemara' }, 'Tetap di jalur kanan menuju Jalan Cemara.', 'Tetap di jalur kanan'],
    [{ type: 'DestinationReached', modifier: 'Right' }, 'Anda telah tiba di tujuan. Lokasi berada di sebelah kanan.', 'Tiba di tujuan'],
    [{ type: 'DestinationReached', modifier: 'Left' }, 'Anda telah tiba di tujuan. Lokasi berada di sebelah kiri.', 'Tiba di tujuan'],
    [{ type: 'WaypointReached' }, 'Anda telah mencapai titik singgah.', 'Titik singgah'],
  ];

  for (const [step, expectedText, expectedLabel] of cases) {
    const res = formatNavigationStep(step);
    assert.equal(res.text, expectedText);
    assert.equal(res.label, expectedLabel);
    assert.equal(ENGLISH_LEAK_RE.test(res.text), false, `English word leaked in: ${res.text}`);
  }
});

test('Actual reported mixed-language fallback strings are fully localized', () => {
  assert.equal(
    translateInstruction('Take the ramp on the left onto Jalan Abdul Haris Nasution'),
    'Ambil jalur penghubung di sebelah kiri menuju Jalan Abdul Haris Nasution.',
  );
  assert.equal(
    translateInstruction('Make a slight left onto 4'),
    'Serong kiri menuju Jalan Rute 4.',
  );
  assert.equal(
    translateInstruction('Merge right onto Jalan Jamin Ginting (4)'),
    'Bergabung ke jalur kanan menuju Jalan Jamin Ginting.',
  );
  assert.equal(
    translateInstruction('Go straight onto Jalan Bunga Lau'),
    'Lanjutkan lurus di Jalan Bunga Lau.',
  );
  assert.equal(
    translateInstruction('You have arrived at your destination, on the right'),
    'Anda telah tiba di tujuan. Lokasi berada di sebelah kanan.',
  );
});

test('Indonesian distance and duration formatting', () => {
  assert.equal(formatDistanceId(354), '354 m');
  assert.equal(formatDistanceId(1300), '1,3 km');
  assert.equal(formatDistanceId(2400), '2,4 km');
  assert.equal(formatDurationId(900), '15 menit');
  assert.equal(formatDurationId(4800), '1 jam 20 menit');
});

test('Edge cases: empty road, unknown maneuver, missing modifier', () => {
  assert.equal(formatRoadName(''), '');
  assert.equal(formatRoadName('4'), 'Jalan Rute 4');
  const unk = formatNavigationStep({ type: 'WeirdUnknown', road: '' });
  assert.equal(unk.text, 'Lanjutkan perjalanan mengikuti rute.');
  assert.equal(ENGLISH_LEAK_RE.test(unk.text), false);

  const noMod = formatNavigationStep({ type: 'Merge', road: 'Jalan Tol Medan-Binjai' });
  assert.equal(noMod.text, 'Bergabung ke jalur utama menuju Jalan Tol Medan-Binjai.');
});
