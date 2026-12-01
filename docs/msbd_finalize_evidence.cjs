const fs=require('fs'),crypto=require('crypto'),{api,exec}=require('./msbd_docker_audit.cjs');
(async()=>{
const b=JSON.parse(fs.readFileSync('docs/MSBD_BACKUP_EVIDENCE.json'));
const tar=await api('GET','/containers/carisehat-db/archive?path='+encodeURIComponent(b.dump));
let bytes;
for(let i=0;i+512<=tar.length;){const name=tar.subarray(i,i+100).toString().replace(/\0.*$/s,'');if(!name)break;const size=parseInt(tar.subarray(i+124,i+136).toString().replace(/\0.*$/s,'').trim(),8)||0;if(name.endsWith('.dump'))bytes=tar.subarray(i+512,i+512+size);i+=512+Math.ceil(size/512)*512;}
if(!bytes||bytes.subarray(0,5).toString()!=='PGDMP')throw Error('Invalid archive');
fs.mkdirSync('backups',{recursive:true});b.local_dump='backups/'+b.dump.split('/').pop();fs.writeFileSync(b.local_dump,bytes);b.sha256=crypto.createHash('sha256').update(bytes).digest('hex');b.local_bytes=bytes.length;
fs.writeFileSync('docs/MSBD_BACKUP_EVIDENCE.json',JSON.stringify(b,null,2));
let containers=[];for(const name of ['carisehat-db','carisehat-api','carisehat-fuseki']){const c=JSON.parse(await api('GET','/containers/'+name+'/json'));containers.push({name,image:c.Config.Image,status:c.State.Status,health:c.State.Health?.Status||'not configured',mounts:c.Mounts.map(m=>({type:m.Type,destination:m.Destination,readwrite:m.RW})),started:c.State.StartedAt});}
fs.writeFileSync('docs/MSBD_DOCKER_EVIDENCE.json',JSON.stringify(containers,null,2));
const code=`import json
from sqlalchemy import create_engine,text
from app.database.connection import engine
r=create_engine(engine.url.set(database=${JSON.stringify(b.restore_database)}))
out={}
with engine.connect() as a,r.connect() as c:
 out['views_equal']={v:[tuple(x) for x in a.execute(text('SELECT * FROM '+v))]==[tuple(x) for x in c.execute(text('SELECT * FROM '+v))] for v in ['v_statistik_dashboard','v_ringkasan_booking_per_rs','v_okupansi_kamar']}
 out['restored_constraint_count']=c.execute(text("SELECT count(*) FROM pg_constraint WHERE connamespace='public'::regnamespace")).scalar()
 out['restored_validated_constraints']=c.execute(text("SELECT count(*) FROM pg_constraint WHERE connamespace='public'::regnamespace AND convalidated")).scalar()
 c.rollback()
 try:
  c.execute(text("UPDATE booking_kamar SET status='INVALID_AUDIT'"))
 except Exception as e:
  out['invalid_status_pgcode']=getattr(e.orig,'pgcode',None)
 finally:c.rollback()
print(json.dumps(out,indent=2))`;
const check=await exec('carisehat-api',['python','-c',code]);if(check.exit!==0)throw Error('Verification failed');fs.writeFileSync('docs/MSBD_RESTORE_CHECK.json',check.output);
console.log(JSON.stringify({backup_bytes:bytes.length,file:b.local_dump,verified:true}));
})().catch(e=>{console.error(e.message);process.exitCode=1});
