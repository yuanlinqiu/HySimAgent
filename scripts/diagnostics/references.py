"""Read public knowledge pages independently of Run evidence; never execute page contents."""
import hashlib
import ipaddress
import re
import socket
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
from .catalog import read_json, write_json

def _public(url):
    parts = urlsplit(url)
    if parts.scheme != 'https' or not parts.hostname or parts.username or parts.password or parts.port not in (None,443):
        raise ValueError('Public HTTPS URL without credentials is required')
    if len(url)>2048:
        raise ValueError('Reference URL too long')
    for row in socket.getaddrinfo(parts.hostname,443,type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(row[4][0]).is_global:
            raise ValueError('Private/local reference destinations are unavailable')

class Redirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _public(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch(url, output_root, offset=0, max_chars=12000):
    if type(offset) is not int or offset<0 or type(max_chars) is not int or not 1<=max_chars<=20000:
        raise ValueError('Invalid reference page')
    key=hashlib.sha256(url.encode()).hexdigest()[:24]
    path=Path(output_root)/key/'reference.json'
    if path.is_file():
        saved=read_json(path)
    else:
        _public(url)
        # Do not inherit internal proxies; recheck the destination on every redirect.
        from urllib.request import ProxyHandler
        request=Request(url,headers={'User-Agent':'VIC-HydroAgent-diagnostic-reference/1.0'})
        with build_opener(ProxyHandler({}),Redirects()).open(request,timeout=20) as response:
            media=response.headers.get_content_type()
            if media not in ('text/plain','text/html','application/json','text/markdown'):
                raise ValueError('This reference tool reads text/web pages; use a readable official text version')
            data=response.read(2*1024*1024+1)
            if len(data)>2*1024*1024: raise ValueError('Reference page exceeds text budget')
            text=data.decode(response.headers.get_content_charset() or 'utf-8',errors='replace')
            final_url=response.geturl()
        if media=='text/html':
            text=re.sub(r'<(script|style)\b[^>]*>.*?</\1>', '', text,flags=re.I|re.S)
            text=unescape(re.sub(r'<[^>]+>', ' ', text))
            text=re.sub(r'[ \t]+',' ',text)
        saved=dict(url=url,final_url=final_url,retrieved_utc=datetime.now(timezone.utc).isoformat(),
                   content_sha256=hashlib.sha256(data).hexdigest(),text=text,
                   source_type='external_knowledge_not_run_evidence',reference_id=key)
        write_json(path,saved)
    return {**{k:v for k,v in saved.items() if k!='text'},'text':saved['text'][offset:offset+max_chars],
            'offset':offset,'total_chars':len(saved['text']),'truncated':offset+max_chars<len(saved['text']),
            'record_path':str(path)}
