"""Opt-in, versioned shard snapshots with atomic index swap and validated reads.

The canonical flat file remains as compatibility export for old direct readers.
Shard files never include session identifiers in filenames.
"""
import hashlib,json,os,uuid,time
from pathlib import Path
def encoded(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def _atomic(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name("."+uuid.uuid4().hex+".tmp")
    try:
        with temp.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)
def build(root,rows):
    refs={}
    for key,value in rows.items():
        if not isinstance(key,str) or not isinstance(value,dict):raise ValueError("invalid shard entry")
        raw=encoded(value); kid=hashlib.sha1(key.encode()).hexdigest(); digest=hashlib.sha256(raw).hexdigest()
        path=root/kid[:2]/kid/(digest+".json")
        if not path.exists():_atomic(path,raw)
        refs[key]=digest
    new={'_schema':2,'mode':'verified-shards','sessions':refs}
    idx=root/'index.json'
    old=json.loads(idx.read_bytes()) if idx.exists() else {}
    if old==new:return
    if old.get('mode')=='verified-shards':
        
        retired={k:v for k,v in old['sessions'].items() if refs.get(k)!=v}
        if retired:_atomic(root/'retired'/(str(time.time_ns())+'.json'),encoded(retired))
    _atomic(idx,encoded(new))
    for ledger in (root/'retired').glob('*.json'):
        if ledger.is_symlink() or time.time()-ledger.stat().st_mtime<86400:continue
        try:
            entries=json.loads(ledger.read_bytes())
            for k,v in entries.items():
                if refs.get(k)==v or len(v)!=64 or any(c not in '0123456789abcdef' for c in v):continue
                kid=hashlib.sha1(k.encode()).hexdigest()
                (root/kid[:2]/kid/(v+'.json')).unlink(missing_ok=True)
            ledger.unlink()
        except (ValueError,TypeError,OSError):continue
def load(root):
    idx=json.loads((root/'index.json').read_bytes())
    if idx.get("mode")!="verified-shards" or idx.get("_schema")!=2:raise ValueError("invalid shard index")
    out={}
    for key,digest in idx['sessions'].items():
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):raise ValueError("invalid shard digest")
        kid=hashlib.sha1(key.encode()).hexdigest();raw=(root/kid[:2]/kid/(digest+".json")).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("shard checksum mismatch")
        obj=json.loads(raw)
        if not isinstance(obj,dict):raise ValueError("invalid shard")
        out[key]=obj
    return out
