const {exec}=require('./msbd_docker_audit.cjs');const fs=require('fs');
(async()=>{
const tag='msbd_audit_'+Date.now();const dump='/tmp/'+tag+'.dump';const restore=tag+'_restore',test=tag+'_test';
const result={dump,restore_database:restore,test_database:test,format:'PostgreSQL custom (-Fc)',steps:[]};
async function run(label,cmd){const start=performance.now();const r=await exec('carisehat-db',['sh','-c',cmd]);result.steps.push({label,seconds:Math.round(performance.now()-start)/1000,...r});fs.writeFileSync('docs/MSBD_BACKUP_EVIDENCE.json',JSON.stringify(result,null,2));if(r.exit!==0)throw Error(label+' failed');return r;}
await run('backup',`umask 077; pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f ${dump}`);
await run('dump_size',`wc -c < ${dump}`);
await run('create_restore',`createdb -U "$POSTGRES_USER" -T template0 ${restore}`);
await run('restore',`pg_restore -U "$POSTGRES_USER" -d ${restore} --exit-on-error --single-transaction ${dump}`);
await run('create_test',`createdb -U "$POSTGRES_USER" -T template0 ${test}`);
await run('restore_test_schema',`pg_restore -U "$POSTGRES_USER" -d ${test} --schema-only --exit-on-error --single-transaction ${dump}`);
console.log(JSON.stringify({restore,test,dump,status:'success'}));
})().catch(e=>{console.error(e.message);process.exitCode=1});
