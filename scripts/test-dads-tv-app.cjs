/* App logic regression with a deterministic fake DOM, not a UI/device test. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const dir = path.resolve(process.argv[2] || ".");
const code = fs.readFileSync(path.join(dir, "app.js"), "utf8");
const one = "aqz-KE-bpKQ", two = "dQw4w9WgXcQ";
const storage = new Map();
const storageKey = "modtube.dads.saved.v1";
function fixture(options = {}) {
  const byId = {};
  const element = (tag, pos = [0,0]) => {
    const handlers = {};
    let content = "";
    const node = {tagName:tag.toUpperCase(), hidden:false, disabled:false, children:[], attr:{},
      value:"", rect:pos, parent:null,
      get textContent(){return content;},
      set textContent(v){content=v; this.children=[];},
      appendChild(x){x.parent=this; this.children.push(x); return x;},
      remove(){ if(this.parent) this.parent.children.splice(this.parent.children.indexOf(this),1); },
      getClientRects(){ for(let e=this;e;e=e.parent) if(e.hidden)return []; return [1]; },
      getBoundingClientRect(){const [x,y]=this.rect;return {left:x,top:y,right:x+124,bottom:y+44};},
      contains(n){return this===n || this.children.some(c=>c.contains(n));},
      focus(){document.activeElement=this;},
      blur(){document.activeElement=body;},
      setAttribute(k,v){this.attr[k]=v;},
      removeAttribute(k){delete this.attr[k]; delete this[k];},
      addEventListener(k,f){(handlers[k] ||= []).push(f);},
      dispatch(k,v={}){const event={defaultPrevented:false,preventDefault(){this.defaultPrevented=true;},...v}; for(const h of handlers[k]||[])h(event); return event;},
      querySelector(s){if(s==="p")return this.children.find(e=>e.tagName==="P"); if(s==="button")return this.children.find(e=>e.tagName==="BUTTON");const hit=s.match(/^\[data-video="(.+)"\]$/);return hit&&this.children.flatMap(li=>li.children).find(x=>x.attr["data-video"]===hit[1]);},
      querySelectorAll(){return this.children.flatMap(child=>[child,...child.querySelectorAll()]).filter(x=>["INPUT","BUTTON"].includes(x.tagName));}
    };
    return node;
  };
  const body=element("body");
  const define=(id,tag,p,x,y)=>byId[id]=p.appendChild(element(tag,[x||0,y||0]));
  const form=define("video-form","form",body);
  const input=define("video-input","input",form,40,40);
  define("submit","button",form,200,40);
  const list=define("saved-list","ul",body);
  define("empty-state","p",body); define("status","p",body);
  const panel=define("player-panel","section",body);
  const holder=define("player-placeholder","section",panel); holder.appendChild(element("p"));
  define("player-frame","iframe",panel).hidden=true;
  define("open-youtube","button",panel,600,352).disabled=true;
  define("play-here","button",panel,690,352).disabled=true;
  define("close-player","button",panel,800,352).disabled=true;
  const dialog=define("fallback-dialog","div",body); dialog.hidden=true;
  define("fallback-message","p",dialog);
  define("close-fallback","button",dialog,440,360);
  define("add-sample","button",body,40,120);
  const storageNotice=define("storage-notice","section",body);
  define("storage-warning","p",storageNotice);
  define("repair-storage","button",storageNotice);
  define("confirm-reset","button",storageNotice);
  define("cancel-reset","button",storageNotice);
  list.appendChild=function(li) { li.parent=this; li.children.forEach((c,i)=>c.rect=[40+i*160,180+70*this.children.length]); this.children.push(li); return li; };
  let keydown;
  const document={body,activeElement:body,getElementById:id=>byId[id],createElement:element,
    querySelectorAll:()=>body.querySelectorAll(),addEventListener:(name,cb)=>{if(name==="keydown")keydown=cb;}};
  const ctx={document,location:{protocol:"file:",origin:"null"},URL, localStorage:{
    getItem:k=>{if(options.readDenied) throw new Error("read denied"); return storage.has(k)?storage.get(k):null;},
    setItem:(k,v)=>{if(options.writeDenied) throw new Error("write denied"); storage.set(k,String(v));},
    removeItem:k=>{if(options.removeDenied) throw new Error("remove denied"); storage.delete(k);}},
    tizen:{ ApplicationControl:function(operation,uri){ctx.lastHandoff=[operation,uri];},application:{
      launchAppControl:(_a,_b,_c,fail)=>{if(ctx.deferFailure) ctx.failLater=fail; else fail();},
      getCurrentApplication:()=>({exit:()=>{ctx.exited=true;}})}}
  };
  ctx.window=ctx;
  const linkFile=path.join(dir,"modtube-video.js");
  if(fs.existsSync(linkFile)) ctx.ModTubeVideo=require(linkFile);
  else ctx.ModTubeVideo={parse:s=>/^[\w-]{11}$/.test(s||"")?{id:s,watchUrl:"https://www.youtube.com/watch?v="+s}:null};
  vm.runInNewContext(code,ctx,{filename:"app.js"});
  return { document, byId, list, input, ctx, add:s=>{input.value=s; form.dispatch("submit");},
    key:key=>{const e={ key, defaultPrevented:false, keyCode:key==="SamsungBack"?10009:0,
      preventDefault(){this.defaultPrevented=true;} }; keydown(e); return e; } };
}
const f=fixture();
assert.ok(f.byId["saved-list"].children.length===0);
f.add("https://youtu.be.invalid/"+one);
assert.match(f.byId.status.textContent,/valid/i);
f.add(one); f.add(one);
assert.equal(f.list.children.length,1);
assert.equal(f.document.activeElement,f.list.children[0].children[0]);
f.key("ArrowRight"); assert.equal(f.document.activeElement,f.list.children[0].children[1]);
f.key("ArrowLeft"); assert.equal(f.document.activeElement,f.list.children[0].children[0]);
f.document.activeElement.dispatch("click");
assert.equal(f.document.activeElement,f.byId["open-youtube"]);
assert.equal(f.byId["player-frame"].hidden,true);
f.byId["open-youtube"].dispatch("click");
assert.equal(f.byId["fallback-dialog"].hidden,false);
assert.deepEqual(f.ctx.lastHandoff,["http://tizen.org/appcontrol/operation/view","https://www.youtube.com/watch?v="+one]);
assert.equal(f.key("SamsungBack").defaultPrevented,true);
assert.equal(f.byId["fallback-dialog"].hidden,true);
assert.equal(f.key("SamsungBack").defaultPrevented,true);
assert.equal(f.document.activeElement,f.list.children[0].children[0]);
f.input.focus();
assert.equal(f.key("SamsungBack").defaultPrevented,true);
assert.equal(f.document.activeElement,f.byId.submit);
assert.equal(f.key("SamsungBack").defaultPrevented,true);
assert.equal(f.ctx.exited,true, "Back at app root requests normal Tizen exit");
f.list.children[0].children[0].dispatch("click");
f.ctx.deferFailure=true;
f.byId["open-youtube"].dispatch("click");
assert.equal(f.key("SamsungBack").defaultPrevented,true);
f.ctx.failLater();
assert.equal(f.byId["fallback-dialog"].hidden,true, "a stale launch callback may not open the fallback dialog");
f.add(two);
const r=fixture(); assert.equal(r.list.children.length,2);
r.list.children[0].children[1].dispatch("click");
assert.equal(r.list.children.length,1);
assert.equal(fixture().list.children.length,1);
storage.set(storageKey,JSON.stringify([one]));
const cannotRead=fixture({readDenied:true});
assert.equal(cannotRead.byId["storage-notice"].hidden,false);
assert.match(cannotRead.byId["storage-warning"].textContent,/cannot be read/);
assert.equal(cannotRead.byId["repair-storage"].hidden,true);
cannotRead.add(two);
assert.equal(cannotRead.list.children.length,1);
assert.equal(storage.get(storageKey),JSON.stringify([one]));
const cannotWrite=fixture({writeDenied:true});
cannotWrite.add(two);
assert.equal(cannotWrite.list.children.length,2);
assert.equal(cannotWrite.byId["storage-notice"].hidden,false);
assert.match(cannotWrite.byId["storage-warning"].textContent,/cannot be updated/);
assert.equal(storage.get(storageKey),JSON.stringify([one]));
storage.set(storageKey,"[corrupt");
storage.set("unrelated-qa","keep");
const cannotReset=fixture({removeDenied:true});
cannotReset.add(two);
cannotReset.byId["repair-storage"].dispatch("click");
assert.equal(cannotReset.document.activeElement,cannotReset.byId["cancel-reset"]);
cannotReset.byId["confirm-reset"].dispatch("click");
assert.equal(cannotReset.list.children.length,1);
assert.equal(storage.get(storageKey),"[corrupt");
assert.equal(storage.get("unrelated-qa"),"keep");
const repair=fixture();
repair.byId["repair-storage"].dispatch("click");
repair.byId["confirm-reset"].dispatch("click");
assert.equal(storage.has(storageKey),false);
assert.equal(storage.get("unrelated-qa"),"keep");
assert.equal(repair.document.activeElement, repair.byId["add-sample"], "resetting an empty list restores neutral remote focus");
repair.add(one);
assert.equal(storage.get(storageKey),JSON.stringify([one]));
repair.list.children[0].children[1].dispatch("click");
assert.equal(repair.list.children.length,0);
assert.equal(repair.document.activeElement, repair.byId["add-sample"], "removing the final item must not focus the keyboard");
assert.equal(repair.key("SamsungBack").defaultPrevented,true);
assert.equal(repair.ctx.exited,true, "Back after removing the final item exits directly");
// A stale app instance may edit its session but must not overwrite a newer list.
const three = "QATEST00003";
storage.set(storageKey, JSON.stringify([one]));
const stale = fixture();
const newer = fixture();
newer.add(two);
assert.equal(storage.get(storageKey), JSON.stringify([two, one]));
stale.add(three);
assert.equal(storage.get(storageKey), JSON.stringify([two, one]), "stale Save must preserve the other instance's bytes");
assert.equal(stale.list.children.length, 2, "stale Save remains available for this session");
assert.match(stale.byId["storage-warning"].textContent, /changed elsewhere/);
assert.match(stale.byId.status.textContent, /Saved for this session/);
assert.equal(stale.byId["repair-storage"].hidden, true, "a valid newer list must not offer reset");
stale.list.children[1].children[1].dispatch("click");
assert.equal(storage.get(storageKey), JSON.stringify([two, one]), "stale Remove must preserve the other instance's bytes");
newer.list.children[1].children[1].dispatch("click");
assert.equal(storage.get(storageKey), JSON.stringify([two]), "a fresh writer can save then remove in the same session");
assert.equal(fixture().list.children.length, 1, "restart sees the persisted list");
console.log("ModTube TV app logic passed with fake DOM/storage/Tizen handoff. No hardware or playback tested.");
