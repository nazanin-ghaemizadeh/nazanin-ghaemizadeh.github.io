'use strict';
const persianNumber = value => value.toLocaleString('fa-IR');
const date = document.querySelector('#today');
if (date) date.textContent = new Intl.DateTimeFormat('fa-IR', {dateStyle:'long', timeZone:'Asia/Tehran'}).format(new Date());
const table = document.querySelector('#rows');
if (table) {
  const get = id => document.getElementById(id);
  const normal = s => s.toLowerCase().replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/[\u200c\s]+/g,' ').replace(/[۰-۹]/g,c=>String(c.charCodeAt(0)-1776)).replace(/[٠-٩]/g,c=>String(c.charCodeAt(0)-1632)).trim();
  const urls = new URL(location.href), versionView = urls.searchParams.get('view') === 'versions';
  if (versionView) {
    document.querySelector('h1').textContent='بانک تغییرات استانداردها';
    document.querySelector('.head p').textContent='مقرره را انتخاب کنید تا سوابق نسخه‌ها و اصلاحیه‌ها با تاریخ و منبع رسمی آن‌ها نمایش داده شوند.';
    document.title='بانک تغییرات استانداردها | خودروسازان بم';
  }
  const rows = [...table.querySelectorAll('.regrow')];
  const label = new Map(rows.map(el=>[el,normal(el.querySelector('summary').textContent+' '+el.dataset.categories)]));
  const q=get('q'), category=get('category'), sort=get('sort'), empty=get('empty'), results=get('results');
  q.value=urls.searchParams.get('q') || '';
  category.value=urls.searchParams.get('category')||'';
  sort.value=urls.searchParams.get('sort')==='fa'?'fa':'number';
  function applyFilters() {
    const term=normal(q.value);
    const numeric=term.match(/^(?:un\s*)?r?\s*([0-9]+)(?:\s*-?\s*(h))?$/);
    let total=0;
    for(const el of rows) {
      const n=el.dataset.number.toLowerCase(), exact=numeric?Number(numeric[1])+(numeric[2]?'-h':''):null;
      const match=(!category.value||el.dataset.categories.split('|').includes(category.value)) && (numeric?n===exact:label.get(el).includes(term));
      el.hidden=!match;
      if(match)total++;
    }
    results.textContent=persianNumber(total)+' عنوان';
    empty.hidden=total!==0;
    const url=new URL(location.href);
    for(const [k,v] of [['q',q.value],['category',category.value],['sort',sort.value==='fa'?'fa':'']]) {
      if(v)url.searchParams.set(k,v); else url.searchParams.delete(k);
    }
    history.replaceState(null,'',url);
  }
  function order(){
    const ordered=sort.value==='fa'?[...rows].sort((a,b)=>a.querySelector('strong').textContent.localeCompare(b.querySelector('strong').textContent,'fa')):rows;
    table.append(...ordered);
  }
  let data;
  async function showVersions(el){
    const btn=el.querySelector('.versions-toggle'), section=el.querySelector('.versions');
    btn.setAttribute('aria-expanded','true');section.hidden=false;
    if(section.dataset.ready)return;
    section.textContent='در حال خواندن نسخه‌ها…';
    try {
      data ||= fetch('./versions.json').then(r=>{if(!r.ok)throw Error();return r.json()}).catch(err=>{data=null;throw err});
      const list=(await data).filter(v=>v.r===el.id);
      const content=document.createDocumentFragment();
      for(const v of list) {
        const line=document.createElement('div'), a=document.createElement('a'), time=document.createElement('bdi');
        line.className='version-row';a.href=v.source;a.target='_blank';a.rel='noopener noreferrer';a.textContent=v.name+' ↗';time.textContent=v.date||'—';line.append(a,time);content.append(line);
      }
      section.replaceChildren(content);
      if(!list.length)section.textContent='سابقه‌ای در این فهرست ثبت نشده است.';
      section.dataset.ready='true';
    } catch {section.textContent='دریافت سوابق ممکن نشد. برای تلاش دوباره، فهرست نسخه‌ها را ببندید و باز کنید.'}
  }
  for(const row of rows) {
    const btn=row.querySelector('.versions-toggle'), box=row.querySelector('.versions');
    btn.addEventListener('click',()=>{if(box.hidden)showVersions(row);else{box.hidden=true;btn.setAttribute('aria-expanded','false')}});
    if(versionView)row.addEventListener('toggle',()=>{if(row.open)showVersions(row)});
  }
  q.addEventListener('input',applyFilters); category.addEventListener('change',applyFilters);
  sort.addEventListener('change',()=>{order();applyFilters()});
  get('print').addEventListener('click',()=>window.print());
  order();applyFilters();
  if(location.hash){const row=rows.find(el=>'#'+el.id===location.hash);if(row&&!row.hidden){row.open=true;row.scrollIntoView()}}
}
