"""Audit-only runner, executed inside backend. Writes only to uniquely named test DB."""
import json, time, threading, datetime, hashlib
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import create_engine, text
from app.database.connection import engine
out={}
assert TEST_DB.startswith('msbd_audit_') and TEST_DB.endswith('_test')
assert RESTORE_DB.startswith('msbd_audit_') and RESTORE_DB.endswith('_restore')
test=create_engine(engine.url.set(database=TEST_DB))
restored=create_engine(engine.url.set(database=RESTORE_DB))
with test.begin() as c:
 assert c.execute(text('SELECT current_database()')).scalar()==TEST_DB
 c.execute(text('TRUNCATE booking_idempotency,booking_kamar,reservasi_konsultasi,jadwal_konsultasi,kuota_kamar,audit_log RESTART IDENTITY CASCADE'))
def fingerprint(e):
 with e.connect() as c:
  c.execute(text('BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY'))
  tables=c.execute(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")).scalars().all()
  counts={}; hashes={}
  for t in tables:
   rows=c.execute(text('SELECT row_to_json(t)::text FROM "'+t+'" t')).scalars().all()
   counts[t]=len(rows);hashes[t]=hashlib.sha256(json.dumps(sorted(rows)).encode()).hexdigest()
  catalogs={
   'constraints':"SELECT conrelid::regclass::text, conname, pg_get_constraintdef(oid), convalidated FROM pg_constraint WHERE connamespace='public'::regnamespace ORDER BY 1,2",
   'views':"SELECT viewname,definition FROM pg_views WHERE schemaname='public' ORDER BY 1",
   'triggers':"SELECT tgrelid::regclass::text,tgname,pg_get_triggerdef(oid) FROM pg_trigger WHERE NOT tgisinternal AND tgrelid IN (SELECT oid FROM pg_class WHERE relnamespace='public'::regnamespace) ORDER BY 1,2",
   'functions':"SELECT proname,pg_get_functiondef(oid) FROM pg_proc WHERE pronamespace='public'::regnamespace ORDER BY 1",
   'indexes':"SELECT indexname,indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY 1",
   'sequences':"SELECT sequencename,last_value FROM pg_sequences WHERE schemaname='public' ORDER BY 1"}
  defs={k:[tuple(r) for r in c.execute(text(q))] for k,q in catalogs.items()}
  c.rollback()
  return counts,hashes,defs
before=fingerprint(engine); restore=fingerprint(restored)
out['restore_verification']={'source_counts':before[0],'restore_counts':restore[0], 'all_table_contents_equal':before[1]==restore[1], 'object_comparison':{k:before[2][k]==restore[2][k] for k in before[2]},'object_counts':{k:len(v) for k,v in before[2].items()}}
out['restore_definition_differences']={k:{'source':[x for x in before[2][k] if x not in restore[2][k]],'restored':[x for x in restore[2][k] if x not in before[2][k]]} for k in before[2] if before[2][k]!=restore[2][k]}
with test.begin() as c:
 c.execute(text("INSERT INTO kuota_kamar(rs_id,jenis_kamar,kapasitas) VALUES ('AUDIT-RS','VIP',1)"))
date=datetime.date(2030,1,7)
sql=text("SELECT sp_buat_booking(:code,'AUDIT-RS',:patient,:phone,:day,NULL,'VIP',NULL)")
def race():
 event=threading.Event()
 def worker(n):
  started=time.perf_counter()
  with test.connect() as c:
   try:
    if n==1:
     c.execute(text("SELECT pg_advisory_xact_lock(hashtextextended('booking:AUDIT-RS:VIP',0))"));event.set()
    else:event.wait(5)
    c.execute(sql,dict(code='AUD-'+str(n),patient='SYNTHETIC-'+str(n),phone='0000'+str(n),day=date)).scalar_one()
    if n==1:time.sleep(0.7)
    c.commit();return {'worker':n,'result':'commit','seconds':round(time.perf_counter()-started,3)}
   except Exception as e:
    c.rollback();return {'worker':n,'result':'rollback','pgcode':getattr(getattr(e,'orig',None),'pgcode',None),'seconds':round(time.perf_counter()-started,3)}
 with ThreadPoolExecutor(max_workers=2) as pool:return list(pool.map(worker,[1,2]))
out['booking_race']=race()
with test.connect() as c:
 out['booking_final']={'rows':c.execute(text('SELECT count(*) FROM booking_kamar')).scalar(),'remaining':c.execute(text("SELECT fn_sisa_kamar('AUDIT-RS','VIP',:d,NULL,NULL)"),{'d':date}).scalar()}
 # Force a database failure after a successful booking in a fresh date, then rollback.
 c.rollback(); audit_before=c.execute(text('SELECT count(*) FROM audit_log')).scalar();c.rollback()
 try:
  c.execute(sql,dict(code='AUD-ROLLBACK',patient='SYNTHETIC-R',phone='00003',day=date+datetime.timedelta(days=1)))
  c.execute(text('SELECT 1/0'))
 except Exception:c.rollback()
 out['rollback']={'booking_absent':c.execute(text("SELECT count(*) FROM booking_kamar WHERE kode_booking='AUD-ROLLBACK'")).scalar()==0,'audit_unchanged':c.execute(text('SELECT count(*) FROM audit_log')).scalar()==audit_before}
 # Current admin upsert can reduce capacity below existing occupancy.
 c.execute(text("UPDATE kuota_kamar SET kapasitas=0 WHERE rs_id='AUDIT-RS' AND jenis_kamar='VIP'"));c.commit()
 out['quota_reduction']={'capacity':0,'occupied':c.execute(text("SELECT fn_terisi_kamar('AUDIT-RS','VIP',:d,NULL,NULL)"),{'d':date}).scalar()}
 c.rollback()
 # Reservation reactivation bypasses sp_buat_reservasi_konsultasi.
 j=c.execute(text("INSERT INTO jadwal_konsultasi(rs_id,nama_dokter,spesialisasi,hari,jam_mulai,jam_selesai,kuota_per_sesi) VALUES ('AUDIT-RS','SYNTHETIC DOCTOR','Audit',1,'08:00','10:00',1) RETURNING id")).scalar()
 rsql=text("SELECT sp_buat_reservasi_konsultasi(:code,:j,:p,:tel,:d,NULL,NULL)")
 a=c.execute(rsql,dict(code='AUD-R1',j=j,p='SYNTHETIC-1',tel='00001',d=date)).scalar()
 c.execute(text("UPDATE reservasi_konsultasi SET status='dibatalkan' WHERE id=:id"),{'id':a});c.commit()
 c.execute(rsql,dict(code='AUD-R2',j=j,p='SYNTHETIC-2',tel='00002',d=date));c.commit()
 c.execute(text("UPDATE reservasi_konsultasi SET status='menunggu' WHERE id=:id"),{'id':a});c.commit()
 out['reservation_reactivation']={'capacity':1,'active':c.execute(text("SELECT count(*) FROM reservasi_konsultasi WHERE status<>'dibatalkan'")).scalar()}
out['production_unchanged']=before==fingerprint(engine)
# Reproduce old fixture and test failure at current SQL execution point, no real DB writes.
from unittest.mock import Mock,patch
from sqlalchemy.exc import OperationalError
from fastapi import HTTPException
from app.routers.booking import BookingCreate,buat_booking
p=BookingCreate(kode_rs='AUDIT-RS',nama_rs='SYNTHETIC',nama_pasien='SYNTHETIC',no_telp='00000',tanggal_masuk=datetime.date.today(),jenis_kamar='VIP')
db=Mock();db.flush.side_effect=OperationalError('synthetic',{},Exception('offline'))
try:
 with patch('app.routers.booking.hospital_name',return_value='SYNTHETIC'):buat_booking(p,db)
except Exception as e:out['legacy_mock']={'exception_type':type(e).__name__,'flush_calls':db.flush.call_count,'rollback_calls':db.rollback.call_count}
db=Mock();db.execute.side_effect=OperationalError('synthetic',{},Exception('offline'))
try:buat_booking(p,db)
except HTTPException as e:out['corrected_failure_injection']={'http_status':e.status_code,'rollback_calls':db.rollback.call_count,'commit_calls':db.commit.call_count}
print(json.dumps(out,default=str,indent=2))
