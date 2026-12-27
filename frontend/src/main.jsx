import React,{useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
const statuses=['Saved','Applied','Interview','Offer','Closed'];
const blank={company:'',role:'',status:'Saved',applied_on:'',notes:''};
async function api(path,options={}){
  const response=await fetch('/api/'+path,{headers:{'Content-Type':'application/json'},...options});
  if(!response.ok){
    const result=await response.json();
    throw Error(typeof result.detail==='string'?result.detail:'Please check the form fields.');
  }
  return response.status===204?null:response.json();
}
function App(){
 const [entries,setEntries]=useState([]),[counts,setCounts]=useState({}),[form,setForm]=useState(blank),[editing,setEditing]=useState(null),[search,setSearch]=useState(''),[filter,setFilter]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false),[loading,setLoading]=useState(true);
 async function refresh(){const [list,summary]=await Promise.all([api('applications'),api('summary')]);setEntries(list);setCounts(summary);}
 useEffect(()=>{refresh().catch(e=>setError(e.message)).finally(()=>setLoading(false));},[]);
 function change(e){setForm({...form,[e.target.name]:e.target.value});}
 function reset(){setEditing(null);setForm(blank);}
 async function save(e){
 e.preventDefault();setBusy(true);setError('');
 try{
 await api(editing?'applications/'+editing:'applications',{method:editing?'PUT':'POST',body:JSON.stringify({...form,applied_on:form.applied_on||null})});
 reset();await refresh();
 }catch(e){setError(e.message)}finally{setBusy(false)}
 }
 async function remove(entry){if(!confirm('Delete '+entry.company+' / '+entry.role+'?'))return;setBusy(true);setError('');try{await api('applications/'+entry.id,{method:'DELETE'});if(editing===entry.id)reset();await refresh()}catch(e){setError(e.message)}finally{setBusy(false)}}
 const visible=entries.filter(e=>(!filter||e.status===filter)&&[e.company,e.role].some(v=>v.toLowerCase().includes(search.toLowerCase())));
 return <main><header><div><p className="eyebrow">PERSONAL WORKSPACE · LOCAL DEMO</p><h1>CareerTrack</h1><p>Manage your applications, from saved opportunities to offers.</p></div><span className="pill">No account required</span></header>
 <section className="summary" aria-label="Application totals">{statuses.map(s=><button type="button" key={s} onClick={()=>setFilter(filter===s?'':s)} className={filter===s?'active':''}><span>{s}</span><strong>{counts[s]??'—'}</strong></button>)}</section>
 <section className="layout"><form className="panel" onSubmit={save}><h2>{editing?'Edit application':'New application'}</h2><label>Company<input required name="company" maxLength="100" value={form.company} onChange={change}/></label><label>Role<input required name="role" maxLength="120" value={form.role} onChange={change}/></label><label>Status<select aria-label="Status" name="status" value={form.status} onChange={change}>{statuses.map(s=><option key={s}>{s}</option>)}</select></label><label>Applied on<input type="date" name="applied_on" value={form.applied_on||''} onChange={change}/></label><label>Notes<textarea name="notes" maxLength="1500" value={form.notes} onChange={change}/></label><button disabled={busy} className="primary">{busy?'Working…':editing?'Save changes':'Add application'}</button>{editing&&<button type="button" onClick={reset}>Cancel</button>}<p role="alert">{error}</p></form>
 <section className="panel list"><h2>Applications <span className="muted">{visible.length}</span></h2><div className="filters"><label>Search<input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Company or role"/></label><label>Filter<select aria-label="Filter" value={filter} onChange={e=>setFilter(e.target.value)}><option value="">All statuses</option>{statuses.map(s=><option key={s}>{s}</option>)}</select></label></div>
 {loading?<p>Loading applications…</p>:visible.length===0?<p className="empty">No matching applications. Add an opportunity to get started.</p>:<div className="rows">{visible.map(e=><article key={e.id}><div><h3>{e.role}</h3><p>{e.company} {e.applied_on?' · '+e.applied_on:''}</p><p className="notes">{e.notes}</p></div><span className={'badge '+e.status.toLowerCase()}>{e.status}</span><div className="actions"><button disabled={busy} type="button" onClick={()=>{setEditing(e.id);setForm({...e,applied_on:e.applied_on||''});setError('')}}>Edit</button><button type="button" disabled={busy} onClick={()=>remove(e)}>Delete</button></div></article>)}</div>}</section></section><footer>Portfolio MVP · Local SQLite storage · Synthetic data only for demos</footer></main>
}
createRoot(document.getElementById('root')).render(<App/>);
