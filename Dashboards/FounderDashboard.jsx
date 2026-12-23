
import { useState } from "react";

import Header from "../components/Header";
import Footer from "../components/Footer";
import "../styles/headerFooter.css";

/* =========================================================
   01. DESIGN CONTROLLER
   ========================================================= */

const BRAND = {
  colors: {
    espresso: "#3D2619",
    brown: "#5B3825",
    amber: "#E6AF64",
    honey: "#EBBF60",
    oat: "#F2E1C6",
    surface: "#F6F1E8",
    surfaceAlt: "#EFE9DF",
    surfaceSoft: "#FBF8F2",
    white: "#FFFFFF",
    text: "#30251E",
    muted: "#796D60",
    border: "rgba(110,98,88,0.16)",
    green: "#54796C",
    greenDeep: "#35483F",
    danger: "#A34F43",
  },

  typography: {
    body: '"Inter", "Segoe UI", sans-serif',
    heading: '"Merriweather", Georgia, serif',
  },

  layout: {
    maxWidth: 1440,
    sidebarWidth: 252,
    gap: 24,
    radius: 18,
    padding: 24,
    topSpacing: 28,
  },
};

/* =========================================================
   02. DASHBOARD NAVIGATION
   ========================================================= */

const ICONS = {
  file: "M5 3h10l4 4v14H5z M14 3v6h5 M8 13h8 M8 17h8",
  globe: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18 M3 12h18 M12 3c-5 5-5 13 0 18 M12 3c5 5 5 13 0 18",
  plus: "M12 5v14M5 12h14",
  grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  bookmark: "M6 3h12v18l-6-4-6 4z",
  book: "M12 5v16M3 4h5l4 2 4-2h5v15h-5l-4 2-4-2H3z",
  clock: "M12 7v5l3 2M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18",
  user: "M12 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8M4 21v-2a8 8 0 0 1 16 0v2",
  layers: "m3 7 9-4 9 4-9 4-9-4m0 5 9 4 9-4m-18 5 9 4 9-4",
  card: "M3 5h18v14H3zM3 9h18M6 15h4",
  shield: "M12 2 3 6v6c0 5 9 10 9 10s9-5 9-10V6z m-4 10 3 3 5-6",
  sliders: "M4 6h16M4 12h16M4 18h16M8 3v6m8 0v6m-5 0v6",
  chart: "M3 3v18h18M6 15l5-5 4 3 6-8m-5 0h5v5",
  sprout: "M12 21v-9M12 14C4 14 3 8 3 5c6 0 9 3 9 9M12 12c0-6 4-9 9-9 0 6-3 9-9 9",
  spark: "m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5z",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  check: "m5 12 4 4L19 6",
  menu: "M4 6h16M4 12h16M4 18h16",
};

function Icon({ name, size = 19 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      style={{ flexShrink: 0 }}
    >
      <path d={ICONS[name] || ICONS.arrow} />
    </svg>
  );
}

/* =========================================================
   05. MAIN DASHBOARD
   ========================================================= */


// Founder-specific preview. Never use this data to grant production access.
const SECTIONS = [
  ["idea", "The idea", "What are you trying to bring into existence?"],
  ["problem", "Problem statement", "Who experiences the problem, and what evidence supports it?"],
  ["solution", "Proposed solution", "How will your proposition solve the problem?"],
  ["market", "Target market", "Describe the customers, geography and alternatives."],
  ["model", "Business model", "How will the venture create and sustain value?"],
  ["funding", "Funding objectives", "Explain the capital required, its purpose and assumptions."],
  ["evidence", "Supporting evidence", "What research, tests or documents support your claims?"],
];
const NAVIGATION = [
  {title: "Create", items: [["overview", "Studio", "grid"], ["projects", "My projects", "file"], ["submissions", "Submissions", "layers"], ["handbook", "Founder's Handbook", "book"]]},
  {title: "Connect", items: [["founderPage", "Founder page", "globe"], ["matching", "Investor matching", "chart"], ["applications", "Applications", "file"], ["connections", "Connections", "user"]]},
  {title: "Manage", items: [["profile", "Personal profile", "user"], ["membership", "Membership", "layers"], ["billing", "Billing & payments", "card"], ["security", "Security & privacy", "shield"], ["preferences", "Preferences", "sliders"]]},
];
const sampleSections = {idea: "TerraLink seeks to address the information gap between agricultural producers and regional markets.", problem: "", solution: "", market: "", model: "", funding: "", evidence: ""};
const PREVIEW_DATA = {
  profile: {firstName: "Alex", lastName: "Morgan", displayName: "Alex Morgan", email: "alex@example.com"},
  membership: {plan: "member", status: "Active", priceLabel: "—"}, plans: [], billing: {balanceLabel: "$0.00", invoices: []}, preferences: {language: "English", currency: "USD"},
  projects: [{id: "demo-terra", title: "TerraLink", sections: sampleSections, versions: [{id: "v1", number: 1, title: "TerraLink", sections: {idea: "An agricultural information concept."}, date: "2026-11-12"}], materials: [], updatedAt: "2026-12-07"}],
  submissions: [], applications: [], connections: [], founderPage: null,
  matchingEligibility: {allowed: false, reason: "Complete and submit your proposition for the applicable review."}
};
const uid = () => globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(36).slice(2)}`;
const dateNow = () => new Date().toISOString();
const safeArray = value => Array.isArray(value) ? value : [];
const labelDate = value => value && !Number.isNaN(Date.parse(value)) ? new Date(value).toLocaleDateString() : "—";
const snapshot = p => ({title: p.title, sections: {...p.sections}, materials: safeArray(p.materials).map(m => ({id:m.id, name:m.name, size:m.size, type:m.type}))});
const UI = {
  section: {display:"flex", flexDirection:"column", gap:18, minWidth:0},
  h2: {fontFamily:BRAND.typography.heading, fontSize:22, fontWeight:600, color:"#3D2619", margin:0},
  row: {display:"flex", alignItems:"center", justifyContent:"space-between", gap:14, flexWrap:"wrap"},
  card: {background:"#FBF8F2", border:"1px solid #E0D6C8", borderRadius:18, padding:24, minWidth:0},
  quiet: {fontSize:13, color:"#796D60", lineHeight:1.65},
  field: {display:"block", width:"100%", padding:12, border:"1px solid #D8CBB8", borderRadius:9, background:"#FFFDF8", color:"#30251E", font:"inherit"},
  tag: {fontSize:11, letterSpacing:".12em", textTransform:"uppercase", color:"#89735C", fontWeight:650},
};

export default function FounderDashboard({account=null, actions={}, preview=false, onSignIn}) {
  const [demo,setDemo] = useState(PREVIEW_DATA);
  const [page,setPage] = useState("overview");
  const [selected,setSelected] = useState(null);
  const [collapsed,setCollapsed] = useState(false);
  const [mobileMenu,setMobileMenu] = useState(false);
  const [notice,setNotice] = useState("");
  const [busy,setBusy] = useState(false);
  const data = preview ? demo : account;
  const S = makeStyles(BRAND);
  const projects = safeArray(data?.projects);
  const project = projects.find(p=>p.id===selected);
  function navigate(next){setPage(next);setMobileMenu(false);setNotice("");}
  function openProject(id){setSelected(id);navigate("drafting");}
  function available(action){return preview || typeof actions[action]==="function";}
  async function execute(action,payload={}){
    if(busy) return false;
    setBusy(true);setNotice("");
    try{
      if(!preview){
        if(typeof actions[action]!=="function") throw new Error("Service not connected.");
        // The authenticated parent must refresh account after a successful action.
        const result=await actions[action](payload);
        setNotice("Request completed.");return result ?? true;
      }
      if(action==="createFounderProject"){
        const id=uid();
        setDemo(d=>({...d,projects:[{id,title:payload.title,sections:{},versions:[],materials:[],updatedAt:dateNow()},...d.projects]}));
        return {id};
      }
      if(action==="saveFounderDraft" || action==="saveFounderVersion"){
        setDemo(d=>({...d,projects:d.projects.map(p=>p.id===payload.projectId?{...p,title:payload.title,sections:{...payload.sections},updatedAt:dateNow(),versions:action==="saveFounderVersion"?[...safeArray(p.versions),{id:uid(),number:Math.max(0,...safeArray(p.versions).map(v=>Number(v.number)||0))+1,title:payload.title,sections:{...payload.sections},materials:snapshot(p).materials,date:dateNow()}]:p.versions}:p)}));
      } else if(action==="uploadFounderMaterials"){
        setDemo(d=>({...d,projects:d.projects.map(p=>p.id===payload.projectId?{...p,materials:[...safeArray(p.materials),...payload.files.map(file=>({id:uid(),name:file.name,size:file.size,type:file.type,file}))]}:p)}));
      } else if(action==="removeFounderMaterial"){
        setDemo(d=>({...d,projects:d.projects.map(p=>p.id===payload.projectId?{...p,materials:safeArray(p.materials).filter(m=>m.id!==payload.id)}:p)}));
      } else if(action==="submitFounderProject"){
        const p=projects.find(x=>x.id===payload.projectId);
        if(!p) throw new Error("Project unavailable.");
        const id=uid();
        setDemo(d=>({...d,submissions:[{id,projectId:p.id,...snapshot(p),title:payload.title,sections:{...payload.sections},materials:safeArray(p.materials).filter(m=>payload.materialIds.includes(m.id)).map(({id,name,size,type})=>({id,name,size,type})),status:"Submitted",date:dateNow()},...d.submissions]}));
      } else if(action==="updateProfile") setDemo(d=>({...d,profile:{...d.profile,...payload}}));
      else if(action==="updatePreferences") setDemo(d=>({...d,preferences:payload}));
      else {setNotice("Preview only. This action requires a connected service.");return true;}
      setNotice("Saved in this preview session.");return true;
    }catch(e){setNotice(preview?e.message:"Unable to complete the request. Please try again.");return false;}
    finally{setBusy(false);}
  }
  const controls={S,data,isMember:data?.membership?.plan==="member",navigate,execute,busy,preview,actions,available,openProject,projects};
  const title=NAVIGATION.flatMap(g=>g.items).find(i=>i[0]===page)?.[1] || "The Drafting Room";
  return <div style={S.page}><Header/><main className="raymoch-dashboard founder-studio" style={{...S.main,padding:"28px 28px 100px"}}><StudioRules/>
    {!data?<Panel S={S} title="Founder's Studio"><p style={S.muted}>Sign in to access your founder workspace.</p>{onSignIn&&<Button S={S} primary onClick={onSignIn}>Sign in</Button>}</Panel>:<>
      <button className="fs-mobile" style={S.button} onClick={()=>setMobileMenu(v=>!v)} aria-expanded={mobileMenu}> <Icon name="menu"/> Studio navigation</button>
      <div className={`fs-layout ${collapsed?"fs-collapsed":""}`}>
        <aside className={`fs-sidebar ${mobileMenu?"fs-open":""}`} style={{...S.sidebar,padding:collapsed?10:17}}>
          <div style={UI.row}><strong style={{display:collapsed?"none":"block",color:"#3D2619"}}>Workspace</strong><button style={{...S.button,padding:8}} onClick={()=>setCollapsed(v=>!v)} aria-label={collapsed?"Expand sidebar":"Collapse sidebar"} aria-expanded={!collapsed}><Icon name="menu"/></button></div>
          {!collapsed&&<div style={{...S.identity,marginTop:16}}><div style={S.avatar}><Icon name="user"/></div><div><strong>{data.profile?.displayName||data.profile?.firstName||"Founder"}</strong><div style={S.smallMuted}>Founder account</div></div></div>}
          <nav aria-label="Founder navigation">{NAVIGATION.map(g=><div key={g.title} style={S.navGroup}>{!collapsed&&<div style={S.navLabel}>{g.title}</div>}{g.items.map(([id,label,icon])=><button key={id} title={label} aria-label={label} aria-current={page===id?"page":undefined} style={{...S.navButton,...(page===id?S.navActive:{}),justifyContent:collapsed?"center":"flex-start",padding:collapsed?10:undefined}} onClick={()=>navigate(id)}><Icon name={icon}/>{!collapsed&&label}</button>)}</div>)}</nav>
          <button style={S.navButton} title="Switch account" aria-label="Switch account" disabled={!available("switchAccount")||busy} onClick={()=>execute("switchAccount")}><Icon name="arrow"/>{!collapsed&&"Switch account"}</button>
        </aside>
        <section style={{minWidth:0}}>
          <div style={{...UI.row,marginBottom:30}}><div><div style={S.eyebrow}>Raymoch / {title}</div><h1 style={S.h1}>{page==="overview"?"Founder's Studio.":title}</h1></div>{page==="overview"&&<Button S={S} primary onClick={()=>navigate("projects")}>+ Create project</Button>}{preview&&<span style={S.pill}>Design preview</span>}</div>
          {notice&&<div role="status" style={{...S.notice,marginBottom:18}}>{notice}</div>}
          {page==="overview"&&<StudioOverview {...controls}/>}
          {page==="projects"&&<ProjectLibrary {...controls}/>}
          {page==="drafting"&&(project?<DraftingRoom key={project.id} {...controls} project={project}/>:<p style={UI.quiet}>Project unavailable. <button style={S.button} onClick={()=>navigate("projects")}>All projects</button></p>)}
          {page==="handbook"&&<Handbook/>}
          {page==="submissions"&&<SubmissionCentre {...controls}/>}
          {page==="founderPage"&&<FounderPresence {...controls}/>}
          {page==="matching"&&<MatchingAccess {...controls}/>}
          {page==="applications"&&<Records {...controls} kind="applications" title="Applications"/>}
          {page==="connections"&&<Records {...controls} kind="connections" title="Connections"/>}
          {page==="profile"&&<PersonalProfile {...controls}/>}
          {page==="membership"&&<Membership {...controls}/>}
          {page==="billing"&&<Billing {...controls}/>}
          {page==="security"&&<SecurityPrivacy {...controls}/>}
          {page==="preferences"&&<Preferences {...controls}/>}
        </section>
      </div>
      <button title="Raymoch AI" aria-label="Open Raymoch AI" disabled={!available("openAssistant")||busy} onClick={()=>execute("openAssistant")} style={{position:"fixed",bottom:28,right:28,width:56,height:56,borderRadius:"50%",background:"#3D2619",color:"#EBBF60",border:"1px solid #B99264",zIndex:1000,cursor:"pointer",display:"grid",placeItems:"center"}}><Icon name="spark" size={26}/></button>
    </>}
  </main><Footer/></div>;
}

function StudioOverview({S,data,projects,openProject,navigate}){
  const latest=[...projects].sort((a,b)=>String(b.updatedAt||"").localeCompare(String(a.updatedAt||"")))[0];
  return <div style={{...UI.section,gap:36}}>
    <div className="fs-hero" style={{...S.hero,minHeight:235,background:"radial-gradient(ellipse at 88% 50%,#96704455,transparent 60%),linear-gradient(125deg,#241811,#725638)"}}>
      <svg aria-hidden="true" viewBox="0 0 370 250" style={{position:"absolute",right:0,top:0,height:"100%",width:"48%",opacity:.65}}>{Array.from({length:32},(_,i)=><ellipse key={i} cx="210" cy="125" rx={24+i*3.4} ry={58+i*1.3} transform={`rotate(${i*6.5} 210 125)`} stroke="#E9BE80" strokeOpacity=".35" strokeWidth=".8" fill="none"/>)}</svg>
      <div style={S.heroContent}><div style={S.heroLabel}>A SPACE FOR WHAT DOESN'T EXIST YET.</div><h2 style={{...S.heroTitle,fontFamily:BRAND.typography.heading}}>From imagination<br/>to possibility.</h2><p style={S.heroText}>Your ideas. Your ambition. Your next chapter.</p></div>
    </div>
    <section style={UI.section}><div style={UI.row}><h2 style={UI.h2}>The Workbench</h2><Button S={S} onClick={()=>navigate("projects")}>All projects →</Button></div><div className="fs-workbench">
      <div style={{...UI.card,background:"linear-gradient(120deg,#EEE7DB,#E8D9C3)"}}><div style={UI.row}><Icon name="file" size={27}/><span style={UI.tag}>Last worked on</span></div><h3 style={{...UI.h2,marginTop:28}}>{latest?.title||"Your first idea"}</h3><p style={UI.quiet}>{latest?`Private working draft · ${labelDate(latest.updatedAt)}`:"Start with a blank page or bring your existing materials."}</p><Button S={S} primary onClick={()=>latest?openProject(latest.id):navigate("projects")}>{latest?"Resume project":"Create project"} →</Button></div>
      <div style={{...UI.card,background:"linear-gradient(125deg,#E1E7DC,#F0F1E8)"}}><Icon name="globe" size={28}/><h3 style={{...UI.h2,marginTop:28,color:"#35483F"}}>Your Founder page.</h3><p style={UI.quiet}>{data.founderPage?"Review your authorized proposition.":"Your submitted proposition can become an authorized Founder page."}</p><Button S={S} onClick={()=>navigate("founderPage")}>View Founder page →</Button></div>
    </div></section>
    <section style={UI.section}><div style={UI.tag}>The Founder's Handbook</div><div className="fs-handbook"><div><h2 style={{...UI.h2,fontSize:30}}>Good ideas deserve a good story.</h2><p style={UI.quiet}>Articulate your proposition, communicate its value and prepare it for an investor audience.</p><Button S={S} onClick={()=>navigate("handbook")}>Explore the writing guide →</Button></div><div style={{background:"#E4D7C2",borderRadius:18,padding:12}}><svg viewBox="0 0 180 150" width="100%" aria-hidden="true"><g transform="rotate(-12 80 75)"><rect x="36" y="20" width="90" height="116" rx="5" fill="#A88B68"/><rect x="30" y="15" width="90" height="116" rx="5" fill="#F9F3E8"/><text x="45" y="39" fontSize="10" fill="#5B3825">THE IDEA.</text>{[53,63,73,83,93,103].map(y=><path key={y} d={`M45 ${y}H102`} stroke="#B5A18A" strokeWidth="1.4"/>)}</g><path d="M116 117L146 26 154 29 124 120 113 130Z" fill="#5B3825"/></svg></div></div></section>
    <section style={{...UI.card,background:"#E4E9DF"}}><div style={UI.row}><div><h2 style={{...UI.h2,color:"#35483F"}}>From proposition to opportunity.</h2><p style={UI.quiet}>Explore investor alignment when your venture meets the applicable requirements.</p></div><Button S={S} onClick={()=>navigate("matching")}>Investor matching →</Button></div></section>
  </div>;
}
function ProjectLibrary({S,projects,execute,available,busy,openProject}){
  const [name,setName]=useState("");const [mode,setMode]=useState("write");
  async function create(e){e.preventDefault();if(!name.trim())return;const result=await execute("createFounderProject",{title:name.trim(),mode});if(result?.id){setName("");openProject(result.id);}}
  return <div style={UI.section}><form style={UI.card} onSubmit={create}><h2 style={UI.h2}>Begin a project</h2><p style={UI.quiet}>Write from scratch or bring an existing pitch. Both paths lead to the same private project workspace.</p><div className="fs-two">{[["write","Start from an idea"],["import","Bring existing materials"]].map(([id,label])=><button key={id} type="button" aria-pressed={mode===id} style={{...S.button,background:mode===id?"#E5D2B3":"#FBF8F2"}} onClick={()=>setMode(id)}>{label}</button>)}</div><label style={{display:"block",margin:"20px 0 12px"}}>Project name<input style={{...UI.field,marginTop:8}} value={name} onChange={e=>setName(e.target.value)} required maxLength={120}/></label><Button S={S} primary type="submit" disabled={!available("createFounderProject")||busy||!name.trim()}>Create project</Button></form><h2 style={UI.h2}>Your projects</h2>{projects.length?projects.map(p=><div key={p.id} style={UI.card}><div style={UI.row}><div><strong>{p.title}</strong><p style={UI.quiet}>Private workspace · {labelDate(p.updatedAt)}</p></div><Button S={S} onClick={()=>openProject(p.id)}>Open project →</Button></div></div>):<p style={UI.quiet}>No projects available.</p>}</div>;
}
function DraftingRoom({S,project,execute,available,busy,preview,navigate}){
  const [title,setTitle]=useState(project.title||"");const [sections,setSections]=useState({...project.sections});const [active,setActive]=useState(0);const [left,setLeft]=useState(true);const [right,setRight]=useState(true);const [tab,setTab]=useState("materials");const [historic,setHistoric]=useState(null);const [review,setReview]=useState(false);const [chosen,setChosen]=useState([]);const [confirm,setConfirm]=useState(false);
  const [key,label,prompt]=SECTIONS[active];const materials=safeArray(project.materials);const versions=safeArray(project.versions);const payload={projectId:project.id,title:title.trim(),sections};const canSave=Boolean(title.trim())&&!busy;
  const dirty=title!==project.title||SECTIONS.some(([k])=>(sections[k]||"")!==(project.sections?.[k]||""));
  async function upload(e){const files=Array.from(e.target.files||[]);e.target.value="";if(files.length)await execute("uploadFounderMaterials",{projectId:project.id,files});}
  async function submit(){if(!confirm||!canSave)return;const result=await execute("submitFounderProject",{...payload,materialIds:chosen.filter(id=>materials.some(m=>m.id===id))});if(result){setReview(false);setConfirm(false);navigate("submissions");}}
  function download(m){if(preview&&m.file){const url=URL.createObjectURL(m.file);const a=document.createElement("a");a.href=url;a.download=m.name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}else execute("downloadFounderMaterial",{projectId:project.id,id:m.id});}
  return <div style={UI.section}><div style={UI.row}><Button S={S} onClick={()=>{if(!dirty||window.confirm("Leave unsaved changes?"))navigate("projects");}}>← Projects</Button><span style={UI.tag}>{dirty?"Unsaved changes":"Private working draft"}</span><div style={UI.row}><Button S={S} onClick={()=>setLeft(v=>!v)}>{left?"Hide":"Show"} outline</Button><Button S={S} onClick={()=>setRight(v=>!v)}>{right?"Hide":"Show"} tools</Button></div></div>
    <div className="fs-editor" style={{gridTemplateColumns:`${left?"185px ":""}minmax(0,1fr)${right?" 225px":""}`}}>
      {left&&<aside style={{...UI.card,padding:14,background:"#EAE3D7"}}><div style={UI.tag}>Manuscript</div>{SECTIONS.map(([k,l],i)=><button key={k} style={{...S.navButton,...(active===i?S.navActive:{}),marginTop:8}} onClick={()=>setActive(i)}><span>{String(i+1).padStart(2,"0")}</span>{l}</button>)}</aside>}
      <article style={{...UI.card,background:"#FFFCF7"}}><label style={UI.tag}>Project title<input style={{...UI.field,marginTop:8}} value={title} onChange={e=>setTitle(e.target.value)} maxLength={120}/></label><h2 style={{...UI.h2,marginTop:26}}>{String(active+1).padStart(2,"0")}. {label}</h2><p style={{...UI.quiet,fontStyle:"italic"}}>{prompt}</p><textarea aria-label={label} style={{...UI.field,minHeight:300,resize:"vertical",lineHeight:1.85}} value={sections[key]||""} onChange={e=>setSections(v=>({...v,[key]:e.target.value}))} placeholder="Start developing your proposition…"/><div style={{...UI.row,marginTop:14}}><span style={UI.quiet}>{(sections[key]||"").trim().split(/\s+/).filter(Boolean).length} words</span><Button S={S} disabled={active===SECTIONS.length-1} onClick={()=>setActive(i=>i+1)}>Next section →</Button></div><div style={{...UI.row,marginTop:24}}><Button S={S} disabled={!canSave||!available("saveFounderDraft")} onClick={()=>execute("saveFounderDraft",payload)}>Save draft</Button><Button S={S} primary disabled={!canSave||!available("saveFounderVersion")} onClick={()=>execute("saveFounderVersion",payload)}>Save revision</Button></div></article>
      {right&&<aside style={{...UI.card,padding:14,background:"#EBE5DB"}}><select aria-label="Project tools" style={UI.field} value={tab} onChange={e=>setTab(e.target.value)}><option value="materials">Materials</option><option value="versions">Versions</option><option value="guide">Writing guide</option></select>
        {tab==="materials"&&<div style={{...UI.section,marginTop:16}}><span style={UI.tag}>Project materials</span>{materials.map(m=><div key={m.id} style={{background:"#FBF8F2",padding:10,borderRadius:8,overflowWrap:"anywhere"}}><Icon name="file"/><div style={{fontSize:13}}>{m.name}</div><div style={UI.quiet}>{Math.ceil((m.size||0)/1024)} KB</div><div style={UI.row}><Button S={S} disabled={busy||!available("downloadFounderMaterial")} onClick={()=>download(m)}>Open</Button><Button S={S} disabled={busy||!available("removeFounderMaterial")} onClick={()=>execute("removeFounderMaterial",{projectId:project.id,id:m.id})}>Remove</Button></div></div>)}<label style={{...UI.quiet,border:"1px dashed #BAA789",padding:12,borderRadius:9}}>Add materials<input style={{width:"100%",marginTop:8}} type="file" multiple accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.png,.jpg,.jpeg,.txt,.csv" disabled={busy||!available("uploadFounderMaterials")} onChange={upload}/></label><small style={UI.quiet}>Private by default. {preview?"Preview files stay in memory only.":"Server validation and storage rules apply."}</small></div>}
        {tab==="versions"&&<div style={{...UI.section,marginTop:16}}><span style={UI.tag}>Version history</span>{[...versions].reverse().map(v=><button key={v.id} style={{...S.button,textAlign:"left"}} onClick={()=>setHistoric(v)}>v{v.number} · {labelDate(v.date)}</button>)}{!versions.length&&<p style={UI.quiet}>Save a revision to start your history.</p>}</div>}
        {tab==="guide"&&<div style={{...UI.section,marginTop:16}}><strong>{label}</strong><p style={UI.quiet}>{prompt}</p><p style={UI.quiet}>Be specific. Distinguish evidence, assumptions and estimates. Use supporting materials to substantiate your claims.</p></div>}
      </aside>}
    </div>
    {historic&&<section style={UI.card}><div style={UI.row}><h2 style={UI.h2}>Revision {historic.number} — {historic.title}</h2><Button S={S} onClick={()=>setHistoric(null)}>Close</Button></div><p style={UI.quiet}>Read-only historical snapshot · {labelDate(historic.date)}</p>{SECTIONS.map(([k,l])=><div key={k}><h3>{l}</h3><p style={{whiteSpace:"pre-wrap",...UI.quiet}}>{historic.sections?.[k]||"Not provided"}</p></div>)}<Button S={S} onClick={()=>{if(!dirty||window.confirm("Replace unsaved working text with this revision?")){setTitle(historic.title);setSections({...historic.sections});setHistoric(null);}}}>Use as working draft</Button></section>}
    <div style={{...UI.card,background:"#E7DDCD"}}><div style={UI.row}><div><h2 style={UI.h2}>Ready to present your proposition?</h2><p style={UI.quiet}>Review the text and explicitly select materials for submission.</p></div><Button S={S} primary disabled={!canSave||!available("submitFounderProject")} onClick={()=>{setReview(v=>!v);setConfirm(false);setChosen([]);}}>Review submission</Button></div></div>
    {review&&<section style={UI.card}><h2 style={UI.h2}>Submission review — {title}</h2>{SECTIONS.map(([k,l])=><div key={k}><h3>{l}</h3><p style={{...UI.quiet,whiteSpace:"pre-wrap"}}>{sections[k]||"Not provided"}</p></div>)}<h3>Include supporting materials</h3>{materials.map(m=><label key={m.id} style={{display:"block",margin:8}}><input type="checkbox" checked={chosen.includes(m.id)} onChange={e=>setChosen(old=>e.target.checked?[...old,m.id]:old.filter(id=>id!==m.id))}/> {m.name}</label>)}<p style={UI.quiet}>Submission creates a separate snapshot. It does not authorize publication or investor access.</p><label style={{display:"block",marginBottom:16}}><input type="checkbox" checked={confirm} onChange={e=>setConfirm(e.target.checked)}/> I have reviewed this proposition and selected the materials to submit.</label><Button S={S} primary disabled={!confirm||!canSave||!available("submitFounderProject")} onClick={submit}>Submit proposition</Button></section>}
  </div>;
}
function Handbook(){return <div style={UI.section}><div style={{...UI.card,background:"#E9DCC7"}}><h2 style={UI.h2}>Good ideas deserve a good story.</h2><p style={UI.quiet}>A practical writing companion, not a scoring or eligibility checklist.</p></div>{SECTIONS.map(([k,l,p],i)=><section key={k} style={UI.card}><div style={UI.tag}>Chapter {i+1}</div><h2 style={UI.h2}>{l}</h2><p>{p}</p><p style={UI.quiet}>State your assumptions clearly, avoid unsupported claims and include relevant evidence. Keep confidential details in private materials unless they are appropriate for submission.</p></section>)}</div>}
function SubmissionCentre({S,data}){const [selected,setSelected]=useState(null);return <div style={UI.section}><p style={UI.quiet}>Submitted snapshots are separate from editable drafts. Review and publication status comes from the authorized service.</p>{safeArray(data.submissions).map(s=><div key={s.id} style={UI.card}><div style={UI.row}><div><strong>{s.title}</strong><p style={UI.quiet}>{s.status||"Status unavailable"} · {labelDate(s.date)}</p></div><Button S={S} onClick={()=>setSelected(selected===s.id?null:s.id)}> {selected===s.id?"Close":"Review snapshot"}</Button></div>{selected===s.id&&<div>{SECTIONS.map(([k,l])=><div key={k}><h3>{l}</h3><p style={{...UI.quiet,whiteSpace:"pre-wrap"}}>{s.sections?.[k]||"Not provided"}</p></div>)}<h3>Included materials</h3>{safeArray(s.materials).map(m=><p key={m.id}>{m.name}</p>)}</div>}</div>)}{!safeArray(data.submissions).length&&<p style={UI.quiet}>No submissions available.</p>}</div>}
function FounderPresence({S,data,execute,available,busy,navigate}){return <div style={UI.section}><div style={UI.card}><h2 style={UI.h2}>Your authorized Founder page</h2><p style={UI.quiet}>{data.founderPage?data.founderPage.title||"Founder page available":"No authorized Founder page is available. A submission does not automatically publish a venture."}</p>{data.founderPage?<Button S={S} disabled={!available("openFounderPage")||busy} onClick={()=>execute("openFounderPage",{id:data.founderPage.id})}>Open Founder page →</Button>:<Button S={S} onClick={()=>navigate("submissions")}>Review submissions →</Button>}</div></div>}
function MatchingAccess({S,data,available,execute,busy}){return <div style={UI.card}><h2 style={UI.h2}>Investor alignment</h2><p style={UI.quiet}>{data.matchingEligibility?.allowed===true?"Matching access is authorized.":data.matchingEligibility?.reason||"Matching eligibility is unavailable."}</p><Button S={S} primary disabled={data.matchingEligibility?.allowed!==true||!available("openInvestorMatching")||busy} onClick={()=>execute("openInvestorMatching")}>Open matching →</Button></div>}
function Records({S,data,kind,title,execute,available,busy}){return <Panel S={S} title={title}>{safeArray(data[kind]).map(r=><div key={r.id} style={S.listItem}><div style={{flex:1}}><strong>{r.title||r.label||"Record"}</strong><p style={UI.quiet}>{r.status||r.subtitle||""}</p></div><Button S={S} disabled={busy||!available(kind==="applications"?"openFounderApplication":"openFounderConnection")} onClick={()=>execute(kind==="applications"?"openFounderApplication":"openFounderConnection",{id:r.id})}>Open</Button></div>)}{!safeArray(data[kind]).length&&<p style={UI.quiet}>No {kind} available.</p>}</Panel>}
function StudioRules(){return <style>{`
.founder-studio *, .founder-studio *::before,.founder-studio *::after{box-sizing:border-box}
.founder-studio button,.founder-studio input,.founder-studio textarea,.founder-studio select{font-family:inherit}
.founder-studio button:focus-visible,.founder-studio input:focus-visible,.founder-studio textarea:focus-visible,.founder-studio select:focus-visible{outline:2px solid #A87032;outline-offset:3px}
.founder-studio button:disabled{opacity:.5;cursor:not-allowed!important}
.founder-studio button:not(:disabled):hover{filter:brightness(.97)}
.fs-layout{display:grid;grid-template-columns:245px minmax(0,1fr);gap:32px;align-items:start}
.fs-layout.fs-collapsed{grid-template-columns:64px minmax(0,1fr)}
.fs-workbench{display:grid;grid-template-columns:1.4fr 1fr;gap:20px}
.fs-handbook{display:grid;grid-template-columns:1.6fr 1fr;gap:28px;align-items:center}
.fs-two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.fs-editor{display:grid;gap:12px;align-items:start;min-width:0}
.fs-mobile{display:none!important}
@media(max-width:1100px){.fs-editor{grid-template-columns:minmax(0,1fr)!important}.fs-editor aside{position:static}.founder-studio .rd-two{grid-template-columns:minmax(0,1fr)!important}}
@media(max-width:760px){.fs-layout,.fs-layout.fs-collapsed{grid-template-columns:minmax(0,1fr);gap:18px}.fs-sidebar{display:none;position:static!important}.fs-sidebar.fs-open{display:block}.fs-mobile{display:inline-flex!important;margin-bottom:16px}.fs-workbench,.fs-handbook,.fs-two{grid-template-columns:minmax(0,1fr)}.founder-studio{padding-left:16px!important;padding-right:16px!important}.fs-hero svg{opacity:.2!important}}
@media(prefers-reduced-motion:reduce){.founder-studio *{transition:none!important}}
`}</style>}

const PROFILE_FIELDS = [
  ["firstName", "First name"],
  ["lastName", "Last name"],
  ["displayName", "Display name"],
  ["country", "Country of residence"],
  ["city", "City"],
  ["occupation", "Occupation"],
  ["organization", "Organization"],
  ["biography", "About me", "textarea"],
];

function PersonalProfile(props) {
  const { S, data, execute, actions, preview, busy } =
    props;

  return (
    <div style={S.stack}>
      <Panel S={S} title="Profile photograph">
        <div style={S.identity}>
          <div style={S.largeAvatar}>
            <Icon name="user" size={38} />
          </div>

          <div style={S.actions}>
            <ServiceButton
              {...props}
              action="updatePhoto"
            >
              Update photo
            </ServiceButton>

            <ServiceButton
              {...props}
              action="removePhoto"
            >
              Remove
            </ServiceButton>
          </div>
        </div>
      </Panel>

      <Panel S={S} title="Personal information">
        <p style={S.muted}>
          Manage your personal profile and professional
          information.
        </p>

        <EditableForm
          key={JSON.stringify(data.profile)}
          S={S}
          values={data.profile || {}}
          fields={PROFILE_FIELDS}
          disabled={!preview && !actions.updateProfile}
          busy={busy}
          onSave={(draft) =>
            execute(
              "updateProfile",
              Object.fromEntries(
                PROFILE_FIELDS.map(([key]) => [
                  key,
                  draft[key] ?? "",
                ])
              )
            )
          }
        />
      </Panel>

      <Panel S={S} title="Contact information">
        <ServiceRow
          {...props}
          label="Email address"
          description={
            data.profile?.email || "Not provided"
          }
          action="changeEmail"
          buttonLabel="Change email"
        />

        <ServiceRow
          {...props}
          label="Phone number"
          description={
            data.profile?.phone || "Not provided"
          }
          action="changePhone"
          buttonLabel="Change phone"
        />

        <p style={S.smallMuted}>
          Changes to verified contact information
          require the applicable confirmation process.
        </p>
      </Panel>

      <Panel S={S} title="Identity information">
        <p style={S.muted}>
          Manage changes to verified personal information
          through the authorized account process.
        </p>

        <ServiceButton
          {...props}
          action="updateIdentity"
        >
          Review identity information
        </ServiceButton>
      </Panel>
    </div>
  );
}

/* =========================================================
   09. MEMBERSHIP MANAGEMENT

   Individual Free and Individual Membership.
   ========================================================= */

function Membership(props) {
  const { S, data, isMember } = props;
  const membership = data.membership || {};

  return (
    <div style={S.stack}>
      <div style={S.hero}>
        <Wave S={S} />

        <div style={S.heroContent}>
          <div style={S.heroLabel}>CURRENT PLAN</div>

          <h2 style={S.heroTitle}>
            {isMember
              ? "Individual Membership"
              : membership.plan === "free"
              ? "Individual Free"
              : "Membership"}
          </h2>

          <div style={S.heroText}>
            {membership.priceLabel || "Price unavailable"}
          </div>

          <p style={S.heroText}>
            Status: {membership.status || "Unavailable"}
          </p>

          {membership.renewalLabel && (
            <p style={S.heroText}>
              Renewal: {membership.renewalLabel}
            </p>
          )}
        </div>
      </div>

      <div className="rd-two" style={S.twoColumns}>
        {(data.plans || []).map((plan) => (
          <div
            key={plan.id}
            style={{
              ...S.planCard,
              background:
                plan.id === "member"
                  ? BRAND.colors.oat
                  : BRAND.colors.white,
            }}
          >
            <div style={S.eyebrow}>
              INDIVIDUAL ACCOUNT
            </div>

            <h2 style={S.sectionTitle}>
              {plan.name}
            </h2>

            <div style={S.planPrice}>
              {plan.priceLabel}
            </div>

            <div style={S.smallMuted}>
              {plan.billingPeriodLabel || (
                props.preview ? "Per month" : ""
              )}
            </div>

            <div style={S.divider} />

            {(plan.benefits || []).map((benefit) => (
              <div key={benefit} style={S.benefit}>
                <Icon name="check" size={17} />
                <span>{benefit}</span>
              </div>
            ))}

            {membership.plan === plan.id ? (
              <div style={S.currentPlan}>
                Current plan
              </div>
            ) : (
              <ServiceButton
                {...props}
                primary
                action="changePlan"
                payload={{ planId: plan.id }}
              >
                {plan.id === "free"
                  ? "Review downgrade"
                  : "Upgrade membership"}
              </ServiceButton>
            )}
          </div>
        ))}
      </div>

      {!data.plans?.length && (
        <Panel S={S} title="Available membership plans">
          <p style={S.muted}>
            Membership options are not available.
          </p>
        </Panel>
      )}

      <Panel S={S} title="Manage membership">
        <ServiceRow
          {...props}
          label="Subscription details"
          description="Review your membership and renewal."
          action="manageSubscription"
        />

        {isMember && (
          <ServiceRow
            {...props}
            label="Cancel membership"
            description="Review cancellation terms and access."
            action="cancelSubscription"
            buttonLabel="Review cancellation"
          />
        )}
      </Panel>
    </div>
  );
}

/* =========================================================
   10. BILLING AND PAYMENTS
   ========================================================= */

function Billing(props) {
  const { S, data } = props;
  const billing = data.billing || {};

  const billingOptions = [
    [
      "Payment methods",
      "Add, update or remove payment methods.",
      "managePaymentMethods",
    ],
    [
      "Billing address",
      "Manage your billing information.",
      "updateBillingAddress",
    ],
    [
      "Promotional codes",
      "Apply eligible membership offers.",
      "applyPromoCode",
    ],
    [
      "Payment history",
      "Review completed and pending payments.",
      "viewPaymentHistory",
    ],
  ];

  return (
    <div style={S.stack}>
      <div style={S.billingSummary}>
        <div>
          <div style={S.eyebrow}>
            BILLING OVERVIEW
          </div>

          <div style={S.planPrice}>
            {billing.balanceLabel || "Unavailable"}
          </div>

          <p style={S.muted}>Current balance due</p>
        </div>

        <Icon name="card" size={42} />
      </div>

      <Panel S={S} title="Payment management">
        {billingOptions.map(
          ([label, description, action]) => (
            <ServiceRow
              key={action}
              {...props}
              label={label}
              description={description}
              action={action}
            />
          )
        )}
      </Panel>

      <Panel S={S} title="Invoices & receipts">
        {!billing.invoices?.length && (
          <p style={S.muted}>
            No invoices available.
          </p>
        )}

        {(billing.invoices || []).map((invoice) => (
          <ServiceRow
            key={invoice.id}
            {...props}
            label={invoice.label}
            description={invoice.dateLabel}
            action="downloadInvoice"
            payload={{ id: invoice.id }}
            buttonLabel="Download"
          />
        ))}
      </Panel>
    </div>
  );
}

/* =========================================================
   11. SECURITY AND PRIVACY
   ========================================================= */

function SecurityPrivacy(props) {
  const { S } = props;

  const securityOptions = [
    [
      "Password",
      "Update your account password.",
      "changePassword",
    ],
    [
      "Two-factor authentication",
      "Manage additional account protection.",
      "manageMfa",
    ],
    [
      "Active sessions",
      "Review signed-in devices and sessions.",
      "manageSessions",
    ],
  ];

  const privacyOptions = [
    [
      "Privacy and visibility",
      "Manage visibility of your personal information.",
      "managePrivacy",
    ],
    [
      "Your personal data",
      "Request an export of your information.",
      "exportData",
    ],
  ];

  return (
    <div style={S.stack}>
      <Panel S={S} title="Account security">
        {securityOptions.map(
          ([label, description, action]) => (
            <ServiceRow
              key={action}
              {...props}
              label={label}
              description={description}
              action={action}
            />
          )
        )}
      </Panel>

      <Panel S={S} title="Privacy controls">
        {privacyOptions.map(
          ([label, description, action]) => (
            <ServiceRow
              key={action}
              {...props}
              label={label}
              description={description}
              action={action}
            />
          )
        )}
      </Panel>

      <div style={S.dangerPanel}>
        <h2 style={S.sectionTitle}>
          Account closure
        </h2>

        <p style={S.muted}>
          Review the implications of permanently
          closing your Raymoch account.
        </p>

        <ServiceButton
          {...props}
          action="closeAccount"
        >
          Review account closure
        </ServiceButton>
      </div>
    </div>
  );
}

/* =========================================================
   12. PREFERENCES
   ========================================================= */

function Preferences(props) {
  const { S, data, execute, actions, preview, busy } =
    props;

  const fields = [
    ["language", "Preferred language"],
    ["currency", "Preferred currency"],
    ["countries", "Countries of interest"],
    ["sectors", "Sectors of interest"],
    [
      "marketUpdates",
      "Market intelligence updates",
      "checkbox",
    ],
    [
      "businessUpdates",
      "Business updates",
      "checkbox",
    ],
    [
      "marketing",
      "Marketing communications",
      "checkbox",
    ],
    [
      "personalization",
      "Personalized recommendations",
      "checkbox",
    ],
  ];

  return (
    <Panel S={S} title="Personal preferences">
      <p style={S.muted}>
        Customize your Raymoch experience.
      </p>

      <EditableForm
        key={JSON.stringify(data.preferences)}
        S={S}
        values={data.preferences || {}}
        fields={fields}
        disabled={
          !preview && !actions.updatePreferences
        }
        busy={busy}
        onSave={(draft) =>
          execute("updatePreferences", draft)
        }
      />
    </Panel>
  );
}

/* =========================================================
   13. SAVED INFORMATION AND ACTIVITY
   ========================================================= */


function Panel({ S, title, children, extra }) {
  return (
    <section style={S.panel}>
      <div style={S.panelHeading}>
        <h2 style={S.sectionTitle}>{title}</h2>
        {extra}
      </div>

      {children}
    </section>
  );
}

function Button({
  S,
  children,
  onClick,
  primary = false,
  disabled = false,
  type = "button",
}) {
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      style={{
        ...S.button,
        ...(primary ? S.primaryButton : {}),
        ...(disabled ? S.disabledButton : {}),
      }}
    >
      {children}
    </button>
  );
}

function ServiceButton({
  S,
  actions,
  preview,
  execute,
  busy,
  action,
  payload,
  children,
  primary,
}) {
  return (
    <Button
      S={S}
      primary={primary}
      disabled={
        busy ||
        (!preview &&
          typeof actions[action] !== "function")
      }
      onClick={() => execute(action, payload)}
    >
      {children}
    </Button>
  );
}

function ManagementRow({
  S,
  icon,
  label,
  value,
  onClick,
}) {
  return (
    <button
      type="button"
      style={S.managementRow}
      onClick={onClick}
    >
      <Icon name={icon} />

      <span style={{ flex: 1 }}>
        {label}
      </span>

      <small style={S.smallMuted}>
        {value}
      </small>

      <Icon name="arrow" size={15} />
    </button>
  );
}

function ServiceRow({
  S,
  label,
  description,
  buttonLabel = "Manage",
  ...props
}) {
  return (
    <div style={S.listItem}>
      <div style={{ flex: 1 }}>
        <strong>{label}</strong>

        {description && (
          <div style={S.smallMuted}>
            {description}
          </div>
        )}
      </div>

      <ServiceButton S={S} {...props}>
        {buttonLabel}
      </ServiceButton>
    </div>
  );
}

function EditableForm({
  S,
  values,
  fields,
  onSave,
  disabled,
  busy,
}) {
  const [draft, setDraft] = useState({
    ...values,
  });

  function update(key, value) {
    setDraft((current) => ({
      ...current,
      [key]: value,
    }));
  }

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();

        if (!disabled && !busy) {
          onSave(draft);
        }
      }}
    >
      <div className="rd-two" style={S.formGrid}>
        {fields.map(([key, label, type]) => (
          <label
            key={key}
            style={
              type === "checkbox"
                ? S.checkboxField
                : {
                    ...S.field,
                    ...(type === "textarea"
                      ? { gridColumn: "1 / -1" }
                      : {}),
                  }
            }
          >
            {type === "checkbox" ? (
              <>
                <input
                  type="checkbox"
                  disabled={disabled || busy}
                  checked={Boolean(draft[key])}
                  onChange={(event) =>
                    update(key, event.target.checked)
                  }
                />

                <span>{label}</span>
              </>
            ) : (
              <>
                <span>{label}</span>

                {type === "textarea" ? (
                  <textarea
                    style={S.input}
                    rows={4}
                    disabled={disabled || busy}
                    value={draft[key] ?? ""}
                    onChange={(event) =>
                      update(key, event.target.value)
                    }
                  />
                ) : (
                  <input
                    style={S.input}
                    type={type || "text"}
                    disabled={disabled || busy}
                    value={draft[key] ?? ""}
                    onChange={(event) =>
                      update(key, event.target.value)
                    }
                  />
                )}
              </>
            )}
          </label>
        ))}
      </div>

      <div style={S.formActions}>
        <Button
          S={S}
          onClick={() => setDraft({ ...values })}
          disabled={disabled || busy}
        >
          Reset
        </Button>

        <Button
          S={S}
          primary
          type="submit"
          disabled={disabled || busy}
        >
          {busy ? "Saving..." : "Save changes"}
        </Button>
      </div>
    </form>
  );
}

function Wave({ S }) {
  return (
    <svg
      viewBox="0 0 500 220"
      preserveAspectRatio="xMidYMid slice"
      style={S.wave}
      aria-hidden="true"
    >
      {Array.from({ length: 15 }, (_, index) => (
        <path
          key={index}
          d={`M${index * 17} 230
              Q${120 + index * 16}
              ${-100 + index * 14}
              520 ${12 + index * 14}`}
          fill="none"
          stroke="currentColor"
          strokeWidth="0.8"
          opacity="0.38"
        />
      ))}
    </svg>
  );
}

/* =========================================================
   16. RESPONSIVE LAYOUT RULES

   Scoped to this dashboard only.
   Can be moved into the existing global CSS later.
   ========================================================= */


function makeStyles(brand) {
  const c = brand.colors;
  const l = brand.layout;

  return {
    accessClock: {
      display: "flex", alignItems: "center", gap: 10, padding: "2px 0",
      background: "transparent", border: 0, color: c.brown, cursor: "pointer",
    },
    overviewSection: { display: "flex", flexDirection: "column", gap: 18 },
    businessBanner: {
      display: "flex", alignItems: "center", flexWrap: "wrap", gap: 28,
      padding: "clamp(22px, 4vw, 36px)", borderRadius: l.radius,
      background: "linear-gradient(115deg,#EAE2D5,#F4ECE0)",
      border: `1px solid ${c.border}`, color: c.espresso,
    },
    businessBannerTitle: {
      fontFamily: brand.typography.heading, fontSize: "clamp(22px, 3vw, 30px)",
      fontWeight: 600, letterSpacing: "-.025em", margin: "12px 0", color: c.espresso,
    },
    servicePromotion: {
      display: "flex", alignItems: "center", flexWrap: "wrap", gap: 22,
      padding: 24, borderRadius: l.radius, color: c.brown,
      border: `1px solid ${c.border}`,
    },
    promotionNav: {
      width: 32, height: 32, borderRadius: "50%", border: `1px solid ${c.border}`,
      background: c.surfaceSoft, color: c.brown, fontSize: 22, lineHeight: 1,
      display: "grid", placeItems: "center", cursor: "pointer",
    },
    overviewFact: { padding: "10px 0 15px", borderBottom: `1px solid ${c.border}` },
    overviewPromo: {
      display: "flex", flexDirection: "column", alignItems: "flex-start",
      textAlign: "left", padding: "28px", minHeight: 220, gap: 14,
      borderRadius: l.radius, border: 0, cursor: "pointer", lineHeight: 1.65,
    },
    promoTitle: { fontSize: 21, fontWeight: 650, margin: "8px 0 0", color: "inherit" },
    promoText: { fontSize: 14, margin: 0, color: "inherit", lineHeight: 1.65 },
    promoLink: { marginTop: "auto", paddingTop: 10, fontSize: 13, fontWeight: 650 },
    sponsorPlacement: {
      display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 24,
      padding: "26px 30px", background: "#EBE4D8", borderRadius: l.radius,
      border: `1px solid ${c.border}`,
    },

    page: {
      background: c.surface,
      color: c.text,
      fontFamily: brand.typography.body,
      minHeight: "100vh",
    },

    main: {
      maxWidth: l.maxWidth,
      margin: "0 auto",
      padding: `${l.topSpacing}px 24px 80px`,
      minHeight: "80vh",
    },

    layout: {
      display: "grid",
      gridTemplateColumns:
        `${l.sidebarWidth}px minmax(0, 1fr)`,
      gap: l.gap,
      alignItems: "start",
    },

    sidebar: {
      position: "sticky",
      top: 100,
      background: c.surfaceSoft,
      border: `1px solid ${c.border}`,
      borderRadius: l.radius,
      padding: 17,
    },

    content: {
      minWidth: 0,
    },

    stack: {
      display: "flex",
      flexDirection: "column",
      gap: 20,
    },

    pageHeading: {
      display: "flex",
      justifyContent: "space-between",
      alignItems: "center",
      gap: 15,
      flexWrap: "wrap",
      marginBottom: 25,
    },

    h1: {
      fontSize: "clamp(28px, 3vw, 40px)",
      fontFamily: brand.typography.heading,
      fontWeight: 650,
      letterSpacing: "-0.04em",
      margin: "9px 0 0",
      color: c.espresso,
    },

    eyebrow: {
      color: c.muted,
      fontSize: 11,
      fontWeight: 700,
      letterSpacing: "0.1em",
      textTransform: "uppercase",
    },

    muted: {
      color: c.muted,
      fontSize: 14,
      lineHeight: 1.65,
    },

    smallMuted: {
      color: c.muted,
      fontSize: 12,
      lineHeight: 1.6,
      marginTop: 3,
    },

    identity: {
      display: "flex",
      alignItems: "center",
      gap: 12,
      padding: "7px 0 18px",
      borderBottom: `1px solid ${c.border}`,
    },

    avatar: {
      width: 43,
      height: 43,
      borderRadius: "50%",
      display: "grid",
      placeItems: "center",
      color: c.brown,
      background: c.oat,
      flexShrink: 0,
    },

    largeAvatar: {
      width: 76,
      height: 76,
      borderRadius: "50%",
      display: "grid",
      placeItems: "center",
      background: c.oat,
      color: c.brown,
    },

    navGroup: {
      marginTop: 24,
    },

    navLabel: {
      fontSize: 10,
      textTransform: "uppercase",
      letterSpacing: ".09em",
      color: c.muted,
      fontWeight: 700,
      margin: "0 0 8px 10px",
    },

    navButton: {
      display: "flex",
      alignItems: "center",
      textAlign: "left",
      gap: 10,
      width: "100%",
      minHeight: 42,
      padding: "10px 11px",
      border: 0,
      borderRadius: 9,
      background: "transparent",
      color: c.muted,
      cursor: "pointer",
      fontSize: 13,
      marginBottom: 2,
    },

    navActive: {
      color: c.espresso,
      background: c.oat,
      fontWeight: 650,
    },

    activeIndicator: {
      width: 3,
      height: 17,
      borderRadius: 4,
      background: c.brown,
    },

    sidebarMembership: {
      marginTop: 28,
      padding: 17,
      borderRadius: 14,
      color: c.oat,
      background:
        "radial-gradient(ellipse at bottom right, #875332, transparent 75%), #3D2619",
    },

    sidebarMembershipTitle: {
      fontSize: 17,
      margin: "12px 0 6px",
      color: c.white,
    },

    sidebarMembershipText: {
      fontSize: 12,
      lineHeight: 1.6,
      color: c.oat,
    },

    goldButton: {
      display: "block",
      width: "100%",
      background: c.amber,
      color: c.espresso,
      border: 0,
      borderRadius: 8,
      padding: "11px 8px",
      fontWeight: 700,
      fontSize: 11,
      cursor: "pointer",
      marginTop: 15,
    },

    hero: {
      position: "relative",
      overflow: "hidden",
      borderRadius: l.radius,
      minHeight: 200,
      padding: "30px 34px",
      background:
        "radial-gradient(ellipse at 95% 80%, rgba(220,147,65,.32), transparent 65%), linear-gradient(130deg, #1B110D, #5B3825)",
      color: c.oat,
      display: "flex",
      alignItems: "center",
      isolation: "isolate",
    },

    heroContent: {
      position: "relative",
      zIndex: 1,
      maxWidth: 520,
    },

    heroLabel: {
      color: "#E9C18D",
      fontSize: 11,
      fontWeight: 650,
      letterSpacing: ".13em",
    },

    heroTitle: {
      margin: "15px 0 10px",
      color: c.surfaceSoft,
      fontSize: "clamp(27px, 3vw, 42px)",
      fontWeight: 600,
      letterSpacing: "-.04em",
    },

    heroText: {
      fontSize: 14,
      color: "#D8C3AD",
      lineHeight: 1.7,
    },

    wave: {
      position: "absolute",
      right: 0,
      bottom: 0,
      width: "65%",
      height: "100%",
      color: c.amber,
      pointerEvents: "none",
      zIndex: 0,
    },

    threeColumns: {
      display: "grid",
      gridTemplateColumns:
        "repeat(3, minmax(0, 1fr))",
      gap: 16,
    },

    twoColumns: {
      display: "grid",
      gridTemplateColumns:
        "repeat(2, minmax(0, 1fr))",
      gap: 18,
    },

    statCard: {
      textAlign: "left",
      background: c.surfaceAlt,
      border: `1px solid ${c.border}`,
      borderRadius: l.radius,
      padding: 22,
      display: "flex",
      flexDirection: "column",
      gap: 10,
      cursor: "pointer",
      color: c.brown,
    },

    statTop: {
      display: "flex",
      justifyContent: "space-between",
      color: c.brown,
    },

    statNumber: {
      fontSize: 36,
      fontWeight: 550,
      color: c.espresso,
      letterSpacing: "-.04em",
    },

    panel: {
      background: c.white,
      padding: l.padding,
      border: `1px solid ${c.border}`,
      borderRadius: l.radius,
      minWidth: 0,
    },

    panelHeading: {
      display: "flex",
      justifyContent: "space-between",
      alignItems: "center",
      flexWrap: "wrap",
      gap: 12,
      marginBottom: 18,
    },

    sectionTitle: {
      margin: 0,
      color: c.espresso,
      fontSize: 18,
      fontWeight: 650,
      letterSpacing: "-.02em",
    },

    managementRow: {
      display: "flex",
      alignItems: "center",
      textAlign: "left",
      gap: 11,
      width: "100%",
      background: "transparent",
      border: 0,
      borderBottom: `1px solid ${c.border}`,
      padding: "15px 0",
      color: c.brown,
      fontSize: 13,
      cursor: "pointer",
    },

    listItem: {
      display: "flex",
      alignItems: "center",
      flexWrap: "wrap",
      gap: 12,
      padding: "16px 0",
      borderBottom: `1px solid ${c.border}`,
      fontSize: 13,
      lineHeight: 1.5,
    },

    symbol: {
      display: "grid",
      placeItems: "center",
      width: 37,
      height: 37,
      borderRadius: 9,
      color: c.brown,
      background: c.surfaceAlt,
      flexShrink: 0,
    },

    expansionCard: {
      padding: 25,
      borderRadius: l.radius,
      border: 0,
      textAlign: "left",
      lineHeight: 1.7,
      fontSize: 14,
      cursor: "pointer",
    },

    investorCard: {
      background:
        "linear-gradient(135deg, #35483F, #54796C)",
      color: "#F2F5EC",
    },

    founderCard: {
      background:
        "linear-gradient(135deg, #E8CA99, #F2E1C6)",
      color: c.espresso,
    },

    aiPanel: {
      display: "flex",
      alignItems: "center",
      flexWrap: "wrap",
      gap: 15,
      background: c.surfaceSoft,
      padding: 20,
      border: `1px solid ${c.border}`,
      borderRadius: l.radius,
    },

    aiSymbol: {
      width: 48,
      height: 48,
      borderRadius: "50%",
      background: c.espresso,
      color: c.amber,
      display: "grid",
      placeItems: "center",
    },

    button: {
      border: `1px solid ${c.border}`,
      background: c.surfaceSoft,
      color: c.brown,
      borderRadius: 9,
      padding: "10px 15px",
      fontSize: 12,
      lineHeight: 1.4,
      fontWeight: 600,
      cursor: "pointer",
    },

    primaryButton: {
      background: c.espresso,
      color: c.white,
      borderColor: c.espresso,
    },

    disabledButton: {
      opacity: 0.5,
      cursor: "not-allowed",
    },

    actions: {
      display: "flex",
      flexWrap: "wrap",
      gap: 8,
    },

    input: {
      display: "block",
      width: "100%",
      minHeight: 43,
      border: `1px solid ${c.border}`,
      borderRadius: 8,
      background: c.surfaceSoft,
      color: c.text,
      padding: "12px 13px",
      fontSize: 14,
    },

    formGrid: {
      display: "grid",
      gridTemplateColumns:
        "repeat(2, minmax(0, 1fr))",
      gap: 18,
      marginTop: 20,
    },

    field: {
      display: "flex",
      flexDirection: "column",
      gap: 8,
      fontSize: 13,
      fontWeight: 550,
    },

    checkboxField: {
      display: "flex",
      alignItems: "center",
      gap: 10,
      fontSize: 13,
      padding: 10,
      accentColor: c.brown,
    },

    formActions: {
      display: "flex",
      justifyContent: "flex-end",
      flexWrap: "wrap",
      gap: 10,
      borderTop: `1px solid ${c.border}`,
      marginTop: 24,
      paddingTop: 20,
    },

    planCard: {
      display: "flex",
      flexDirection: "column",
      gap: 14,
      padding: 28,
      borderRadius: l.radius,
      border: `1px solid ${c.border}`,
    },

    planPrice: {
      color: c.espresso,
      fontSize: 42,
      fontWeight: 600,
      letterSpacing: "-.05em",
    },

    benefit: {
      display: "flex",
      alignItems: "center",
      gap: 10,
      color: c.brown,
      fontSize: 13,
      lineHeight: 1.5,
    },

    currentPlan: {
      textAlign: "center",
      padding: 12,
      borderRadius: 9,
      background: c.surfaceAlt,
      color: c.muted,
      fontSize: 13,
    },

    billingSummary: {
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      background: c.oat,
      color: c.brown,
      borderRadius: l.radius,
      padding: 30,
    },

    dangerPanel: {
      border: "1px solid rgba(163,79,67,.25)",
      background: c.white,
      borderRadius: l.radius,
      padding: 24,
    },

    divider: {
      height: 1,
      background: c.border,
    },

    pill: {
      borderRadius: 999,
      background: c.surfaceAlt,
      color: c.muted,
      padding: "6px 12px",
      fontSize: 11,
    },

    notice: {
      background: c.oat,
      borderRadius: 10,
      padding: 13,
      fontSize: 13,
      color: c.brown,
      marginBottom: 20,
    },

    emptyState: {
      padding: "45px 15px",
      textAlign: "center",
      color: c.muted,
    },

    mobileMenu: {
      display: "none",
      alignItems: "center",
      gap: 10,
      border: `1px solid ${c.border}`,
      borderRadius: 10,
      background: c.surfaceSoft,
      padding: 12,
      width: "100%",
      color: c.brown,
      marginBottom: 16,
      cursor: "pointer",
    },
  };
}
