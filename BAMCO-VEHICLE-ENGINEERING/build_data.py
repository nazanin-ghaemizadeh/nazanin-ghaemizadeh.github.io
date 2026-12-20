"""Generate production-part master with row-level provenance and non-destructive crosswalk."""
import json,re,unicodedata,collections,pathlib,openpyxl,sys
from difflib import SequenceMatcher
base=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '../upload')
out=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else '.')
out.mkdir(parents=True,exist_ok=True)
def txt(x):
 if x is None:return ''
 if isinstance(x,float) and x.is_integer():return str(int(x))
 return str(x).strip()
def norm(s):
 return re.sub(r'[\W_]+',' ',unicodedata.normalize('NFKC',txt(s)).lower().translate(str.maketrans('يكۀة','یکهه'))).strip()
def code(x):return txt(x).upper().replace(' ','')
def stem(c):return re.sub(r'(?:/SA|/CP|/CKD|-L00)+$','',c)
def val(x):return x if isinstance(x,(int,float)) else txt(x)
def dump(f,x): (out/f).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')),encoding='utf8')
mods=openpyxl.load_workbook(base/'ماژول بندی1.xlsx',data_only=True,read_only=True)
names={}; systems={}; m=0
for row in list(mods['Owner List (2)'].values)[2:]:
 for o in (0,4):
  if isinstance(row[o],int): names[row[o]]=txt(row[o+1])
for i,r in enumerate(mods['ماژول بندی'].values,1):
 if i==1:continue
 if r[1]:
  m=next((k for k,v in names.items() if norm(v)==norm(r[1])),int(r[0]) if r[0] else m+1)
  if txt(r[1])=='÷':m=6
 if isinstance(r[2],int):
  s=r[2];systems[s]={'id':s,'module':m,'name':txt(r[3])}
names[8]='قطعات استاندارد'
print('taxonomy',names,len(systems),collections.Counter(x['module'] for x in systems.values()))
assert len(names)==8 and len(systems)==75 and all(x['module'] in names for x in systems.values())
module_rows=[]; m=s=0
for i,r in enumerate(mods['ماژول بندی'].values,1):
 if i==1:continue
 if isinstance(r[2],int):s=r[2]
 if not r[7]:continue
 module_rows.append(dict(row=i,system=s,level2=txt(r[4]),code=code(r[7]),en=txt(r[5]),fa=txt(r[6]),hall=txt(r[8]),qty=val(r[9]),standard_name=txt(r[10]),standard_code=txt(r[11])))
idx=collections.defaultdict(list); bystem=collections.defaultdict(list); byname=collections.defaultdict(list)
for r in module_rows:
 idx[r['code']].append(r);bystem[stem(r['code'])].append(r)
 for field in ('fa','en'):
  if norm(r[field]):byname[(field,norm(r[field]))].append(r)
prod=openpyxl.load_workbook(base/'BOM.xlsx',data_only=True,read_only=True).active
items={}
for i,r in enumerate(prod.values,1):
 if i<3:continue
 if not r[4]:continue
 c=code(r[4]);p=items.setdefault(c,dict(code=c,fa=[],en=[],uses=[],quality=[]))
 for field,col in [('fa',6),('en',5)]:
  if txt(r[col]) and txt(r[col]) not in p[field]:p[field].append(txt(r[col]))
 p['uses'].append(dict(row=i,serial=val(r[0]),manufacturer=txt(r[1]),hall=txt(r[2]),bom=val(r[3]),qty=val(r[7]),line=txt(r[8]),station=txt(r[9]),lineAddress=txt(r[10]),warehouse=txt(r[11]),pallet=txt(r[12]),capacity=val(r[13]),activity=txt(r[14]),operation=txt(r[15]),unit=txt(r[16]),sap=txt(r[17]),alternative=txt(r[18]),fa=txt(r[6]),en=txt(r[5])))
reg=openpyxl.load_workbook(base/'BOM-x3-ed)(1).xlsx',data_only=True,read_only=True)
for sx,sh in enumerate(reg):
 for i,r in enumerate(sh.values,1):
  if i<6:continue
  c=code(r[5 if sx==0 else 6])
  if c not in items:continue
  q={'row':i,'sheet':sh.title.strip(),'supplier':txt(r[3 if sx==0 else 4]),'fa':txt(r[2 if sx==0 else 3]),'en':txt(r[4 if sx==0 else 5]),'mandatory':txt(r[6 if sx==0 else 7]),'recommended':txt(r[7 if sx==0 else 8]),'national':txt(r[8 if sx==0 else 9]),'noStandard':txt(r[9 if sx==0 else 10]),'certificate':txt(r[10 if sx==0 else 11]),'note':txt(r[12])}
  items[c]['quality'].append(q)
def unique(rows):return list({r['row']:r for r in rows}.values())
def possible(rows):return sorted({r['system'] for r in rows})
def sim(a,b):
 if not a or not b:return 0
 if a==b:return 1
 return SequenceMatcher(None,a,b).ratio()
# Suggestions are not confirmation. Exact identifier matches don't imply current applicability.
for c,p in items.items():
 exact=idx[c]; suggestions=[];rows=[];status='unmatched'; chosen=None
 if exact and len(possible(exact))==1:
  chosen=exact[0]['system'];status='exact';rows=exact
 elif exact:
  rows=exact;status='ambiguous'
 else:
  namesets=[]
  for field in ('en','fa'):
   found=unique([r for name in p[field] if len(norm(name))>3 for r in byname[(field,norm(name))]])
   if found:namesets.append(found)
  if len(namesets)==2:
   intersection=set(possible(namesets[0])) & set(possible(namesets[1]))
   candidates=unique([r for group in namesets for r in group if r['system'] in intersection]) if intersection else unique([r for g in namesets for r in g])
  else:candidates=namesets[0] if namesets else []
  st=bystem[stem(c)] if stem(c)!=c or stem(c) in bystem else []
  if st and candidates:
   inter=set(possible(st))&set(possible(candidates))
   if inter:candidates=unique([r for r in st+candidates if r['system'] in inter])
  elif st:candidates=st
  if candidates:
   rows=candidates
   if len(possible(rows))==1:chosen=rows[0]['system'];status='suggested'
   else:status='ambiguous'
  else:
   # conservative fuzzy matching: keep best candidate only if name strong and margin over other systems
   best={}
   pen=[norm(x) for x in p['en'] if len(norm(x))>=9];pfa=[norm(x) for x in p['fa'] if len(norm(x))>=7]
   for r in module_rows:
    re_n,rf_n=norm(r['en']),norm(r['fa'])
    a=max((sim(x,re_n) for x in pen),default=0);b=max((sim(x,rf_n) for x in pfa),default=0)
    score=max(a,b) if min(a,b)>=.52 else max(a,b)*.92
    if score>=.83 and score>best.get(r['system'],(0,None))[0]:best[r['system']]=(score,r)
   ranked=sorted(best.values(),key=lambda x:-x[0])
   if ranked:
    rows=[r for sc,r in ranked[:4]]
    if ranked[0][0]>=.92 and (len(ranked)==1 or ranked[0][0]-ranked[1][0]>=.06):
     chosen=ranked[0][1]['system'];status='suggested'
    else:status='ambiguous'
 p['system']=chosen;p['status']=status
 p['mapping']=[{k:r[k] for k in ('row','system','code','fa','en','level2','standard_name','standard_code')} for r in unique(rows)[:15]]
 p['candidates']=possible(rows)
 p['fa']=p['fa'] or ['بدون شرح فارسی'];p['en']=p['en'] or ['']
# Document catalog includes only metadata; no raw manuals or firmware contents shipped.
docs=[{'id':'PROD','title':'BOM.xlsx','type':'BOM تولید','desc':'شماره فنی، مصرف، ایستگاه، پالت، آدرس خط و انبار','scope':'مبنای قطعات واقعی تولید'},
{'id':'MOD','title':'ماژول بندی1.xlsx','type':'طبقه‌بندی','desc':'۸ مگاماژول، ۷۵ زیرسیستم و ارجاع شماره فنی','scope':'طبقه‌بندی مرجع؛ تطبیق‌های غیرقطعی نیازمند بازبینی'},
{'id':'REG','title':'BOM-x3-ed)(1).xlsx','type':'BOM استاندارد','desc':'تأمین‌کننده و وضعیت استاندارد / گواهی','scope':'فقط تطبیق شماره فنی دقیق؛ اعتبار گواهی بررسی نشده'},
{'id':'MM','title':'2022 Maintenance Manual for NX21.pdf','type':'راهنمای تعمیرات','desc':'فصل‌های سیستم‌های خودرو و اطلاعات عیب‌یابی','scope':'مرجع آتی؛ تطابق با پیشرانه جدید باید بررسی شود'},
{'id':'WD','title':'2022NX21-J1 Circuit Diagram.pdf','type':'نقشه الکتریکی','desc':'سیم‌کشی، فیوزها، رله‌ها و کانکتورها','scope':'مرجع آتی مشروط به تطبیق پیکربندی'},
{'id':'BODY','title':'2022Body Repair Technological Manual.pdf','type':'تعمیر بدنه','desc':'ساختار بدنه و نقاط مرجع','scope':'مرجع ساختار بدنه'},
{'id':'USER','title':'User Manual.pdf','type':'راهنمای کاربر','desc':'عملکردها و مشخصات عمومی خودرو','scope':'مرجع عملکرد'},
{'id':'CAN','title':'GEELY CAN Matrix V1.5 (2019)','type':'شبکه','desc':'تعاریف پیام و سیگنال EMS','scope':'تطبیق نسخه لازم است'},
{'id':'A2L','title':'AL1T07D100.a2l / AL1T07D130 HEX','type':'پیشرانه جدید','desc':'تعریف پارامترها و داده کالیبراسیون؛ فایل‌های خام در سامانه منتشر نشده‌اند','scope':'فازهای بعدی'}]
p_list=sorted(items.values(),key=lambda p:p['code'])
for j in range(0,len(p_list),100):dump(f'parts-{j//100+1:02}.json',p_list[j:j+100])
stats=collections.Counter(p['status'] for p in p_list)
meta={'version':1,'vehicle':'BAC X3 PRO','configuration':'NX21 / C15 + CVT18 — پیشرانه جدید (تطبیق پیکربندی نیازمند تأیید)','modules':[{'id':k,'name':v} for k,v in sorted(names.items())],'systems':list(systems.values()),'files':[f'parts-{j//100+1:02}.json' for j in range(0,len(p_list),100)],'docs':docs,'stats':{'rows':sum(len(p['uses']) for p in p_list),'parts':len(p_list),'mappings':dict(stats),'qualityMatches':sum(bool(p['quality']) for p in p_list),'moduleRows':len(module_rows)},'notes':['BOM تولید تنها مرجع شماره فنی موجود در تولید است.','تطبیق پیشنهادی معادل تأیید مهندسی نیست؛ شماره فنی مرجع هیچ‌گاه جایگزین شماره فنی تولید نمی‌شود.','سیستم‌های بدون قطعه به معنای عدم نصب قطعی نیستند.','سوابق مصرف تکراری با ایستگاه‌های مستقل حفظ شده‌اند.','اطلاعات گواهینامه اسناد ورودی است، نه تأیید اعتبار فعلی.']}
dump('catalog.json',meta)
print(json.dumps(meta['stats'],ensure_ascii=False));print('files',len(meta['files']))
for k in sorted(names):print(k,names[k],sum(p['system'] in [s for s,x in systems.items() if x['module']==k] for p in p_list))
assert meta['stats']['rows']==1032 and len(items)==836
assert len(set(p['code'] for p in p_list))==len(p_list)
