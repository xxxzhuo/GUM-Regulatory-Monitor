function extract(){
 if(location.origin!=="https://www.ia.org.hk")return {error:"请先打开 IA 官网的 What’s New 公告页。"}
 if(/just a moment|请稍候|請稍候|attention required/i.test(document.title)||document.querySelector("#challenge-form,#challenge-stage"))return {error:"当前是安全验证页。请在浏览器完成验证后重新点击扩展。"}
 const rows=new Map(),clean=s=>s.replace(/\s+/g," ").trim()
 function date(s){
  const m=s.match(/(20\d{2})[年./-](\d{1,2})[月./-](\d{1,2})日?/)||s.match(/\b(\d{1,2})[ .\/-]+(\d{1,2}|[a-zA-Z]{3,9})[ .\/-]+(20\d{2})\b/)
  if(!m)return ""
  let [y,mo,d]=m[1].length===4?m.slice(1):[m[3],m[2],m[1]]
  if(isNaN(mo))mo="jan feb mar apr may jun jul aug sep oct nov dec".split(" ").indexOf(mo.slice(0,3).toLowerCase())+1
  const v=[y,String(mo).padStart(2,"0"),d.padStart(2,"0")].join("-")
  return !isNaN(Date.parse(v))&&new Date(v).toISOString().startsWith(v)?v:""
 }
 for(const a of document.querySelectorAll("a[href]")){
  if(!a.getClientRects().length||a.closest("nav,header,footer")||a.origin!==location.origin||a.pathname===location.pathname&&a.search===location.search)continue
  let t=clean(a.innerText||a.title||""),dt=""
  for(let p=a,i=0;p&&i<6;i++,p=p.parentElement){
   let s=clean(p.innerText||"")
   if(p===document.body||s.length>900||p.querySelectorAll("a[href]").length>5)break
   dt=date(s)
   if(dt)break
  }
  if(!dt||t.length<6||/^[=+@-]/.test(t))continue
  const u=a.href.split("#")[0]
  if(!rows.has(u)||rows.get(u)[1].length<t.length)rows.set(u,[dt,t,u])
 }
 return {rows:[...rows.values()].sort((a,b)=>b[0].localeCompare(a[0]))}
}
function csv(rows){return "\uFEFFdate,title,url\r\n"+rows.map(row=>row.map(x=>'"'+x.replaceAll('"','""')+'"').join(",")).join("\r\n")+"\r\n"}
async function start(){
 const msg=document.querySelector("#message"),save=document.querySelector("#save"),items=document.querySelector("#items")
 try{
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true})
 if(!tab.url?.startsWith("https://www.ia.org.hk/"))throw Error()
 const [{result:r}]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:extract})
 if(r.error||!r.rows.length){msg.textContent=r.error||"当前页没有识别到带日期的公告。请确认已打开公告列表。";return}
 msg.textContent="识别到 "+r.rows.length+" 个带日期的链接。请核对日期和标题，仅导出当前页。"
 const checks=r.rows.map(row=>{const l=document.createElement("label"),c=document.createElement("input");c.type="checkbox";c.checked=true;l.append(c," "+row[0]+" · "+row[1]);items.append(l);return c})
 save.disabled=false
 save.onclick=()=>{const rows=r.rows.filter((_,i)=>checks[i].checked);if(!rows.length)return;const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv(rows)],{type:"text/csv;charset=utf-8"}));a.download="IA-WhatsNew.csv";a.click();msg.textContent="已请求下载 "+rows.length+" 条公告。"}
 }catch{msg.textContent="请打开 https://www.ia.org.hk/en/ 的公告列表，等待加载后再试。"}
}
start()

