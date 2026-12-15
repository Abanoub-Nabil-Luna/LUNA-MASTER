"""Pure view-model utilities for VEIO project workspace cards and filters."""
from __future__ import annotations
from datetime import datetime

STATUS_LABELS_AR={"active":"نشط","paused":"متوقف مؤقتًا","archived":"مؤرشف"}
STATUS_LABELS_EN={"active":"Active","paused":"Paused","archived":"Archived"}
FILTERS=("all","active","paused","archived")
FILTER_LABELS_AR={"all":"الكل",**STATUS_LABELS_AR}
FILTER_LABELS_EN={"all":"All",**STATUS_LABELS_EN}
_AR=str.maketrans("0123456789","٠١٢٣٤٥٦٧٨٩")

def _parse(value):
    if not value: return None
    try: d=datetime.fromisoformat(str(value).replace("Z","+00:00"))
    except (TypeError,ValueError): return None
    return d.replace(tzinfo=None) if d.tzinfo else d

def relative_time(value,rtl=True,now=None):
    d=_parse(value)
    if d is None: return ""
    days=((now or datetime.utcnow())-d).days
    if days<=0: return "اليوم" if rtl else "Today"
    if days==1: return "أمس" if rtl else "Yesterday"
    if days<30: return (f"منذ {days} أيام".translate(_AR) if rtl else f"{days} days ago")
    months=days//30
    if months<12: return (f"منذ {months} شهر".translate(_AR) if rtl else f"{months} mo ago")
    years=months//12
    return (f"منذ {years} سنة".translate(_AR) if rtl else f"{years} yr ago")

def _count(ar,en,n,rtl):
    s=f"{n} {ar if rtl else en}"
    return s.translate(_AR) if rtl else s

def card_model(project,rtl=True,now=None):
    status=str(project.get("status") or "active")
    labels=STATUS_LABELS_AR if rtl else STATUS_LABELS_EN
    desc=" ".join(str(project.get("description") or "").split())
    if len(desc)>140: desc=desc[:137].rstrip()+"…"
    return {"id":str(project.get("id","")),"name":str(project.get("name") or ""),
            "description":desc,"status":status,"status_label":labels.get(status,status),
            "facts":[_count("محادثة","chats",len(project.get("conversation_ids") or ()),rtl),
                     _count("ملف","files",len(project.get("attachments") or ()),rtl),
                     _count("رابط","links",len(project.get("links") or ()),rtl)],
            "tags":[str(x) for x in (project.get("tags") or ())][:3],
            "updated":relative_time(project.get("last_opened_at") or project.get("updated_at"),rtl,now),
            "initial":(str(project.get("name") or "?").strip()[:1] or "?").upper()}

def filter_projects(projects,query="",status="all"):
    needle=" ".join(str(query or "").split()).casefold()
    rows=[]
    for p in projects or ():
        if status!="all" and str(p.get("status"))!=status: continue
        hay=" ".join([str(p.get("name","")),str(p.get("description","")),
                      " ".join(str(t) for t in p.get("tags") or ())]).casefold()
        if needle and needle not in hay: continue
        rows.append(p)
    rows.sort(key=lambda p:({"active":0,"paused":1,"archived":2}.get(str(p.get("status")),3),
                           str(p.get("last_opened_at") or p.get("updated_at") or "")))
    # Preserve status groups while sorting newest first within each group.
    groups={s:[] for s in ("active","paused","archived")}
    for row in rows: groups.setdefault(str(row.get("status")),[]).append(row)
    return [row for status_key in ("active","paused","archived") for row in
            sorted(groups.get(status_key,[]),key=lambda p:str(p.get("last_opened_at") or p.get("updated_at") or ""),reverse=True)]

def validate_name(name,max_chars=120):
    value=str(name or "").strip()
    if not value: return "اكتب اسمًا للمشروع."
    if len(value)>max_chars: return f"الاسم أطول من {max_chars} حرفًا."
    return None

def parse_tags(raw):
    result=[]
    for part in str(raw or "").replace("،",",").split(","):
        tag=part.strip()
        if tag and tag not in result: result.append(tag[:100])
    return result[:40]

def grid_columns(width,card_min=300,spacing=14):
    return 1 if width<=0 else max(1,min(4,(width+spacing)//(card_min+spacing)))
