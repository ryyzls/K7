import { useState } from 'react';
import { Link } from 'react-router-dom';
import LeafletMap from './LeafletMap';

export default function NaraRichResponse({message,send,toggleComparison,loading,toast}) {
  const [map,setMap]=useState(false);
  if(message.role==='user')return null;
  const hospitals=message.hospitals||[];
  const mapped=hospitals.filter(h=>h.lat!=null&&h.lon!=null&&['osm','jalan','nama'].includes(h.sumber_koordinat));
  const columns=message.comparison?.hospitals||[];
  const copy=async()=>{try{await navigator.clipboard.writeText(message.text);toast('Jawaban disalin.','success');}catch{toast('Pilih teks untuk menyalin manual.','info');}};
  return <div className="nara-rich">
    <div className="nara-replies">
      <button onClick={copy} aria-label="Salin jawaban">Salin</button>
      {message.retry&&<button disabled={loading} onClick={()=>send(message.retry)}>Coba lagi</button>}
      {mapped.length>0&&<button className="nara-chip" onClick={()=>setMap(v=>!v)}>{map?'Tutup peta':'Lihat peta'}</button>}
      {hospitals.length===1&&<button disabled={loading} onClick={()=>toggleComparison(hospitals[0])} title={hospitals[0].nama}>Bandingkan</button>}
      {hospitals.length===1&&mapped.length===1&&<Link to={`/peta?lat=${encodeURIComponent(mapped[0].lat)}&lon=${encodeURIComponent(mapped[0].lon)}&destId=${encodeURIComponent(mapped[0].id)}`}>Navigasi</Link>}
    </div>
    {columns.length>0&&<div className="nara-table"><table><thead><tr><th>Atribut</th>{columns.map(h=><th key={h.id}>{h.nama}</th>)}</tr></thead><tbody>{[['kelas','Kelas'],['kabkota','Wilayah'],['alamat','Alamat'],['telepon','Telepon'],['semua_layanan_sirs','Layanan tercatat'],['fasilitas','Fasilitas tercatat']].map(([k,label])=><tr key={k}><th>{label}</th>{columns.map(h=><td key={h.id}>{Array.isArray(h[k])?h[k].join(', ')||'Belum tersedia':h[k]||'Belum tersedia'}</td>)}</tr>)}</tbody></table></div>}
    {message.kind==='hours'&&<Schedule value={message.hours}/>}
    {map&&mapped.length>0&&<LeafletMap hospitals={mapped} showLocate={false} className="nara-map"/>}
    {message.regional_info?.abstract&&<p>{message.regional_info.abstract}</p>}
  </div>;
}
function Schedule({value}) {
  const units=Array.isArray(value?.unit_operasional)?value.unit_operasional:[];
  const daily=Array.isArray(value?.jadwal_harian)?value.jadwal_harian:[];
  if(!units.length&&!daily.length)return <p>Jam operasional: Belum tersedia.</p>;
  return <>
    {units.length>0&&<div className="nara-table"><table style={{minWidth:'100%'}}><thead><tr><th>Unit</th><th>Jadwal</th><th>Status</th></tr></thead><tbody>{units.map((u,i)=><tr key={i}><th>{u.unit||'Unit'}</th><td>{u.jadwal_deskripsi||'Belum tersedia'}</td><td>{u.status_sekarang?.label||'Belum tersedia'}</td></tr>)}</tbody></table></div>}
    {daily.length>0&&<div className="nara-table"><table style={{minWidth:'100%'}}><thead><tr><th>Hari</th><th>Jam Poliklinik (WIB)</th></tr></thead><tbody>{daily.map((d,i)=><tr key={i}><th>{d.hari}</th><td>{d.jam||'Belum tersedia'}</td></tr>)}</tbody></table></div>}
  </>;
}
