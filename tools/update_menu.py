#!/usr/bin/env python3
"""Оновлює дані страв у index.html з сайту miasorub.ua (WooCommerce Store API).

Запуск із кореня проєкту:  python3 tools/update_menu.py
Сети й мега-бокси (масив SETS в index.html) заповнені вручну: якщо на сайті
змінився їхній склад або ціна, онови SETS руками.
"""
import json,re,html,urllib.request,pathlib
API="https://miasorub.ua/ternopil/wp-json/wc/store/v1/products?per_page=100&page={}"
ROOT=pathlib.Path(__file__).resolve().parent.parent

def fetch():
    d=[]
    for page in range(1,10):
        req=urllib.request.Request(API.format(page),headers={"User-Agent":"Mozilla/5.0"})
        chunk=json.load(urllib.request.urlopen(req,timeout=30))
        if not chunk: break
        d+=chunk
    return d

def clean(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s or ''))).strip()

def normalize(d):
    out=[]
    for p in d:
        pr=p['prices']; mu=pr.get('currency_minor_unit',2)
        price=int(pr['price'])/10**mu if pr.get('price') else None
        out.append(dict(id=p['id'],name=clean(p['name']),cats=[clean(c['name']) for c in p['categories']],
          price=price,short=clean(p['short_description']),desc=clean(p['description']),
          img=(p['images'][0]['thumbnail'] if p['images'] else ''),
          attrs={clean(a['name']):[clean(t['name']) for t in a['terms']] for a in p.get('attributes',[])},
          instock=p.get('is_in_stock'), type=p['type']))
    return out

def build(src):
    GROUP={"М'ясні страви":'meat',"Мариноване м'ясо":'raw','Гарніри':'garnish','Салати':'salad','Соуси':'sauce','Додатки':'extra','Напої':'drink'}
    SUBS=['Свинина','Птиця','Телятина','Мікс','Риба']
    items=[]
    for o in src:
        c=o['cats']
        if any(x in c for x in ['Безкоштовні позиції','Подарунки','Сети','MEGA BOX','Ланчі']): continue
        g=next((GROUP[x] for x in c if x in GROUP),None)
        if not g: print('skip',o['name']); continue
        d=o['desc'] or o['short']
        full=d+' '+o['short']
        m=re.search(r'кКал:\s*([\d\s]+)',d); kcal=int(m.group(1).replace(' ','')) if m else None
        m2=re.search(r'Енергетична цінність:\s*(\d+)',d)
        if m2: kcal=int(m2.group(1))
        def num(lbl):
            m=re.search(lbl+r'[^\d]{0,6}([\d.,]+)',d); return float(m.group(1).replace(',','.')) if m else None
        p,f,cb=num('Білки'),num('Жири'),num('Вуглеводи')
        m=re.search(r'Алерген[и]?:\s*([^📊⚠]+)',d)
        al=None
        if m:
            t=re.sub(r'\(.*?\)','',m.group(1)).strip().rstrip('.')
            al=sorted({a.strip().lower() for a in t.split(',') if a.strip()})
        unit=''
        s=o['short']+' '+d
        if g=='meat':
            m=re.search(r'(?:за|на)\s*(\d+)\s*г',s); unit=f'за {m.group(1)} г' if m else ''
            if 'Вага порції' in s or '320 г готового' in s: unit='за порцію 320 г'
        elif g=='garnish' and 'Ціна за 100 г' in s: unit='за 100 г (сира вага)'
        # flavor text: strip boilerplate
        fl=re.split(r'📊|⚠️|Білки|Енергетична|Ціна (?:вказана|за)|Інгредієнти|Мінімальн',d)[0].strip(' .')
        if len(fl)<15: fl=o['short'] if not o['short'].startswith('Ціна') else ''
        m=re.search(r'Інгредієнти:\s*([^.]+)',d); ingr=m.group(1).strip() if m else ''
        m=re.search(r'Мінімальн\w+ (?:вага )?замовлення\s*[–-]?\s*(?:від )?(\d+)\s*г',d); minw=int(m.group(1)) if m else None
        name=o['name'].replace('Свинної','свинної').replace('Ошийка','ошийка')
        if g=='raw': name=name
        items.append(dict(id=o['id'],name=name,g=g,sub=next((x for x in c if x in SUBS),''),price=o['price'],unit=unit,
            desc=fl,ingr=ingr,kcal=kcal,p=p,f=f,c=cb,al=al,new='Новинки' in c,minw=minw))
    return items

if __name__=="__main__":
    items=build(normalize(fetch()))
    idx=ROOT/"index.html"; s=idx.read_text(encoding="utf-8")
    line="const RAW_ITEMS = "+json.dumps(items,ensure_ascii=False)+";"
    s2,n=re.subn(r"^const RAW_ITEMS = \[.*\];$",lambda m:line,s,count=1,flags=re.M)
    assert n==1,"RAW_ITEMS line not found"
    idx.write_text(s2,encoding="utf-8")
    print(f"Оновлено {len(items)} позицій у index.html. Не забудь змінити CACHE у sw.js, щоб телефони підтягнули нову версію.")
