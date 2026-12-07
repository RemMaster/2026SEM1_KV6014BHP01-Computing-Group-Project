import logging
import calendar
import datetime as dt
import re
import secrets
import sqlite3
import ssl
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from jinja2 import Environment, FileSystemLoader, select_autoescape
from database import BASE, CATEGORIES, connect, log
from demo_events import DEMO_EVENTS
from security import HASHER, DUMMY, digest, valid_email, valid_password, verify
from uploads import UploadProblem, read_form
from event_rules import release_at, is_public
from event_media import save_images, serve_image
from evidence_routes import evidence_page, evidence_post, evidence_download

ENV=Environment(loader=FileSystemLoader(BASE/'templates'),autoescape=select_autoescape(['html']))
ENV.filters['date']=lambda value: dt.datetime.fromtimestamp(value,dt.timezone.utc).strftime('%d %b %Y %H:%M UTC')
ENV.filters['datetime_local']=lambda value: dt.datetime.fromtimestamp(value,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M') if value else ''
IDLE=1800
ABSOLUTE=28800
STATIC_FILES = {
    '/static/styles.css': ('styles.css', 'text/css; charset=utf-8'),
    '/static/contractor-events.webp': ('contractor-events.webp', 'image/webp'),
    **{event.poster_url: (event.poster_url.removeprefix('/static/'), 'image/webp') for event in DEMO_EVENTS},
}
class Problem(Exception):
    def __init__(self,code,message): self.code,self.message=code,message

class CoreHandler(BaseHTTPRequestHandler):
    server_version='EventcrewLocal/1.0'
    def log_message(self,*args): pass
    def do_GET(self): self.run_request(False)
    def do_POST(self): self.run_request(True)
    def run_request(self,write):
        self.new_cookie=None;self.me=None;self.db=connect(self.server.db_path)
        self.pending_uploads = []
        self.committed_deletions = []
        self.files = {}
        try:
            if self.headers.get('Host','') not in {'127.0.0.1:'+str(self.server.server_port),'localhost:'+str(self.server.server_port)}:
                raise Problem(400,'Invalid host. Use the local URL printed by the launcher.')
            if len(self.path)>4000: raise Problem(414,'Request URL is too long.')
            self.path_only=urlsplit(self.path).path
            self.query=parse_qs(urlsplit(self.path).query,max_num_fields=30)
            if not write and self.path_only.startswith('/static/'):
                item=STATIC_FILES.get(self.path_only)
                if not item: raise Problem(404,'Not found.')
                return self.respond(200,(BASE/'static'/item[0]).read_bytes(),item[1])
            self.load_session();self.form={}
            if write:
                self.form, self.files = read_form(self.headers, self.rfile, max_files=4 if self.path_only == '/events' or re.fullmatch(r'/events/\d+/(edit|media)', self.path_only) else 1)
                if not secrets.compare_digest(self.form.get('csrf','').encode('utf8'),self.session['csrf'].encode('utf8')):
                    log(self.db,self.me['id'] if self.me else None,'csrf_rejected',self.path_only)
                    raise Problem(403,'Invalid or missing CSRF token. Reload the form.')
                origin=self.headers.get('Origin')
                if origin and origin!=('https' if self.server.tls else 'http')+'://'+self.headers['Host']: raise Problem(403,'Cross-origin submission rejected.')
                if self.path_only in {'/login','/register'}:
                    self.rate(self.path_only+':ip:'+self.client_address[0],8,900)
                    if self.path_only=='/login': self.rate('login:account:'+self.form.get('email','').strip().lower(),8,900)
                else: self.rate('write:'+str(self.me['id'] if self.me else self.client_address[0]),40,60)
                self.db.execute('BEGIN IMMEDIATE');location=self.post();self.db.commit()
                self.pending_uploads.clear()
                for path in self.committed_deletions:
                    try: path.unlink(missing_ok=True)
                    except OSError: logging.exception('Committed image cleanup failed')
                self.respond(303,b'',location=location)
            else:
                if not evidence_download(self) and not serve_image(self):
                    template,context=self.get();self.render(template,**context)
        except (BrokenPipeError, ConnectionResetError):
            if self.db.in_transaction: self.db.rollback()
            self.cleanup_uploads()
        except (Problem, UploadProblem) as e:
            if self.db.in_transaction: self.db.rollback()
            self.cleanup_uploads()
            self.render('error.html',code=e.code,message=e.message,status=e.code)
        except (ValueError,UnicodeError):
            if self.db.in_transaction: self.db.rollback()
            self.cleanup_uploads()
            self.render('error.html',code=400,message='Invalid form data.',status=400)
        except Exception:
            logging.exception('Request failed: %s',getattr(self,'path_only','unknown'))
            if self.db.in_transaction: self.db.rollback()
            self.cleanup_uploads()
            self.render('error.html',code=500,message='The operation could not be completed. No partial changes were saved.',status=500)
        finally:
            self.db.close()
            self.cleanup_uploads()
    def cleanup_uploads(self):
        for path in self.pending_uploads:
            try: path.unlink(missing_ok=True)
            except OSError: logging.exception('Rolled-back upload cleanup failed')
        self.pending_uploads.clear()
    def respond(self,status,body,content_type='text/html; charset=utf-8',location=None,extra_headers=None):
        self.send_response(status)
        for k,v in {'Content-Type':content_type,'Content-Length':str(len(body)),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'same-origin','Content-Security-Policy':"default-src 'self'; script-src 'none'; style-src 'self'; img-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"}.items(): self.send_header(k,v)
        if self.server.tls: self.send_header('Strict-Transport-Security','max-age=86400')
        if self.new_cookie is not None: self.send_header('Set-Cookie',self.new_cookie)
        if location: self.send_header('Location',location)
        for name, value in (extra_headers or {}).items():
            self.send_header(name, value)
        self.end_headers();self.wfile.write(body)
    def render(self,template,status=200,**context):
        text=ENV.get_template(template).render(me=self.me,csrf=getattr(self,'session',{}).get('csrf',''),categories=CATEGORIES,active_path=getattr(self,'path_only',''),full_screen_error=template=='error.html' and not self.me,**context)
        self.respond(status,text.encode('utf8'))
    def load_session(self):
        now=time.time();jar=SimpleCookie()
        try:
            jar.load(self.headers.get('Cookie',''));token=jar['ec_session'].value if 'ec_session' in jar else ''
        except Exception: token=''
        row=self.db.execute('SELECT * FROM sessions WHERE token_hash=?',(digest(token),)).fetchone() if token else None
        if row and (now-row['touched']>IDLE or now-row['created']>ABSOLUTE):
            self.db.execute('DELETE FROM sessions WHERE token_hash=?',(row['token_hash'],));row=None
        if row:
            self.session=dict(row)
            if row['user_id']:
                self.me=self.db.execute('SELECT id,name,email,role,status,review,major,cv,skills,experience FROM users WHERE id=?',(row['user_id'],)).fetchone()
                if not self.me or self.me['status']!='active':
                    self.db.execute('DELETE FROM sessions WHERE token_hash=?',(row['token_hash'],));self.me=None;row=None
            if row: self.db.execute('UPDATE sessions SET touched=? WHERE token_hash=?',(now,row['token_hash']))
        if not row: self.new_session(None)
    def new_session(self,user_id):
        token=secrets.token_urlsafe(32);now=time.time()
        self.session={'token_hash':digest(token),'user_id':user_id,'csrf':secrets.token_urlsafe(32),'created':now,'touched':now}
        self.db.execute('INSERT INTO sessions VALUES(?,?,?,?,?)',tuple(self.session.values()))
        self.db.execute('DELETE FROM sessions WHERE touched<? OR created<?',(now-IDLE,now-ABSOLUTE))
        self.new_cookie='ec_session='+token+'; Path=/; HttpOnly; SameSite=Lax; Max-Age=28800'+('; Secure' if self.server.tls else '')
    def rate(self,key,maximum,window):
        now=time.time();bucket=digest(key);self.db.execute('BEGIN IMMEDIATE')
        self.db.execute('DELETE FROM limits WHERE expires<=?',(now,))
        row=self.db.execute('SELECT count FROM limits WHERE bucket=?',(bucket,)).fetchone()
        if row and row['count']>=maximum:
            self.db.commit();log(self.db,None,'rate_limited',self.path_only)
            raise Problem(429,'Too many requests. Please try again later.')
        self.db.execute('INSERT INTO limits VALUES(?,1,?) ON CONFLICT(bucket) DO UPDATE SET count=count+1',(bucket,now+window));self.db.commit()
    def need(self,role=None):
        if not self.me: raise Problem(401,'Please sign in to continue.')
        if role and self.me['role']!=role: raise Problem(403,'Your account does not have permission for this workspace.')
        return self.me
    def owned(self,eid):
        self.need('contractor');e=self.db.execute('SELECT * FROM events WHERE id=?',(eid,)).fetchone()
        if not e or e['owner_id']!=self.me['id']: raise Problem(403,'You do not own this event.')
        return e
    def shift_rows(self,eid):
        return self.db.execute("SELECT s.*,(SELECT count(*) FROM applications a WHERE a.shift_id=s.id AND a.status='accepted') filled FROM shifts s WHERE event_id=? ORDER BY starts",(eid,)).fetchall()
    def upcoming(self):
        now = time.time()
        sql="SELECT e.* FROM events e JOIN users u ON u.id=e.owner_id WHERE e.status='published' AND max(e.publish_at,e.details_at)<=? AND u.status='active' AND u.review='approved' AND EXISTS(SELECT 1 FROM shifts s WHERE s.event_id=e.id AND s.starts>?)";args=[now,now]
        for field,key in [('e.category','category'),('e.format','format')]:
            value=self.query.get(key,[''])[0]
            if value: sql+=' AND '+field+'=?';args.append(value)
        for key in ['q','location']:
            value=self.query.get(key,[''])[0].strip()
            if value: sql+=' AND '+('e.title' if key=='q' else 'e.location')+' LIKE ?';args.append('%'+value+'%')
        sql+=" ORDER BY CASE WHEN EXISTS(SELECT 1 FROM shifts s WHERE s.event_id=e.id AND s.starts>? AND (SELECT count(*) FROM applications a WHERE a.shift_id=s.id AND a.status='accepted') < s.capacity) THEN 0 ELSE 1 END, (SELECT min(starts) FROM shifts s WHERE s.event_id=e.id AND s.starts>?)";args.extend([now,now]);result=[]
        for e in self.db.execute(sql,args):
            record=dict(e);record['cover']=self.db.execute("SELECT id FROM event_media WHERE event_id=? ORDER BY CASE slot WHEN 'poster' THEN 0 ELSE 1 END,id LIMIT 1",(e['id'],)).fetchone();record['shifts']=self.shift_rows(e['id']);record['needs_people']=any(row['starts']>now and row['filled']<row['capacity'] for row in record['shifts']);result.append(record)
        return result
    def get(self):
        p=self.path_only
        page = evidence_page(self)
        if page is not None:
            return page
        if p=='/': return 'home.html',{'events':self.upcoming(),'query':self.query,'now':time.time()}
        if p in {'/login','/register'}: return 'auth.html',{'register':p=='/register'}
        if p=='/guide': return 'guide.html',{}
        if p=='/dashboard':
            me=self.need()
            if me['role']=='volunteer':
                rows=self.db.execute("SELECT a.*,e.title,e.category,e.status event_status,s.role,s.starts,s.ends,t.confirmed_at FROM applications a JOIN shifts s ON s.id=a.shift_id JOIN events e ON e.id=s.event_id LEFT JOIN attendance t ON t.application_id=a.id WHERE a.volunteer_id=? ORDER BY s.starts DESC",(me['id'],)).fetchall()
                now=dt.datetime.now(dt.timezone.utc);year=now.year-1
                start=now.replace(year=year,day=min(now.day,calendar.monthrange(year,now.month)[1])).timestamp()
                counts=self.db.execute("SELECT e.category,count(DISTINCT e.id) n FROM attendance t JOIN applications a ON a.id=t.application_id JOIN shifts s ON s.id=a.shift_id JOIN events e ON e.id=s.event_id WHERE a.volunteer_id=? AND a.status='accepted' AND e.status='published' AND t.confirmed_at IS NOT NULL AND t.confirmed_at<=? AND s.ends BETWEEN ? AND ? GROUP BY e.category",(me['id'],time.time(),start,time.time())).fetchall()
                return 'volunteer.html',{'applications':rows,'counts':counts}
            if me['role']=='contractor':
                rows=self.db.execute("SELECT a.*,s.role,s.ends,s.starts,s.capacity,e.title,u.name,t.confirmed_at FROM applications a JOIN shifts s ON s.id=a.shift_id JOIN events e ON e.id=s.event_id JOIN users u ON u.id=a.volunteer_id LEFT JOIN attendance t ON t.application_id=a.id WHERE e.owner_id=? ORDER BY e.id DESC,a.id",(me['id'],)).fetchall()
                return 'contractor.html',{'events':self.db.execute('SELECT * FROM events WHERE owner_id=? ORDER BY id DESC',(me['id'],)).fetchall(),'applications':rows,'now':time.time()}
            return 'staff.html',{'users':self.db.execute('SELECT id,name,role,status,review FROM users').fetchall(),'audit':self.db.execute('SELECT a.*,u.name FROM audit a LEFT JOIN users u ON u.id=a.actor_id ORDER BY a.id DESC LIMIT 100').fetchall(),'pending':self.db.execute("SELECT count(*) FROM users WHERE role='contractor' AND review='pending'").fetchone()[0]}
        match=re.fullmatch(r'/events/(\d+)',p)
        if match:
            e=self.db.execute('SELECT * FROM events WHERE id=?',(int(match[1]),)).fetchone()
            owner=self.db.execute('SELECT status,review FROM users WHERE id=?',(e['owner_id'],)).fetchone() if e else None
            if not is_public(e,owner): raise Problem(404,'This event is not publicly available.')
            return 'event.html',{'event':e,'shifts':self.shift_rows(e['id']),'now':time.time()}
        if p=='/events/new': self.need('contractor');return 'editor.html',{}
        raise Problem(404,'Page not found.')
    def post(self):
        p,f=self.path_only,self.form
        redirect = evidence_post(self)
        if redirect is not None:
            return redirect
        if p=='/register':
            name=f.get('name','').strip();email=f.get('email','').strip().lower();role=f.get('role','');company_address=f.get('company_address','').strip();organisation_name=f.get('organisation_name','').strip();contact_phone=f.get('contact_phone','').strip()
            if not name or len(name)>80 or not valid_email(email) or role not in {'volunteer','contractor'}: raise Problem(400,'Enter a valid name, email and public account role. Staff cannot self-register.')
            if role=='contractor' and (not organisation_name or not company_address or not contact_phone or any(len(v)>180 for v in [organisation_name,company_address,contact_phone])): raise Problem(400,'Contractors must provide an organisation name, company address and contact phone.')
            if not valid_password(f.get('password','')): raise Problem(400,'Use 12–128 characters including uppercase, lowercase, a number and a symbol.')
            try: uid=self.db.execute('INSERT INTO users(name,email,password_hash,role,major,created_at) VALUES(?,?,?,?,?,?)',(name,email,HASHER.hash(f['password']),role,int(role=='volunteer'),time.time())).lastrowid
            except sqlite3.IntegrityError: raise Problem(400,'Unable to create this account. Try another address or sign in.')
            log(self.db,uid,'registered',role,('Organisation: '+organisation_name+'; address provided; phone provided') if role=='contractor' else '');return '/login'
        if p=='/login':
            email=f.get('email','').strip().lower();row=self.db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone();password=f.get('password','')
            ok=verify(row['password_hash'] if row else DUMMY,password) if len(password)<=128 else False
            if not ok or not row or row['status']!='active':
                log(self.db,None,'login_failed','authentication');self.db.commit()
                raise Problem(401,'Email or password is incorrect, or the account is unavailable.')
            self.db.execute('DELETE FROM sessions WHERE token_hash=?',(self.session['token_hash'],));self.new_session(row['id']);log(self.db,row['id'],'login_success','session');return '/dashboard'
        if p=='/logout':
            me=self.need();self.db.execute('DELETE FROM sessions WHERE token_hash=?',(self.session['token_hash'],));log(self.db,me['id'],'logout','session');self.new_session(None);return '/login'
        if p=='/events':
            me=self.need('contractor');values=[f.get(k,'').strip() for k in ['title','category','format','location','safety']]
            if any(not v or len(v)>500 for v in values) or values[1] not in CATEGORIES: raise Problem(400,'Fill all event fields using a listed category (maximum 500 characters per field).')
            description=f.get('description','').strip()
            if len(description)>500: raise Problem(400,'Event description must be at most 500 characters.')
            now=time.time(); publish_at=self.optional_time(f.get('publish_at',''),now); details_at=self.optional_time(f.get('details_at',''),publish_at); poster_url=f.get('poster_url','').strip();
            if len(poster_url)>500 or (poster_url and not poster_url.startswith(('https://','http://'))): raise Problem(400,'Poster URL must be an http or https address of at most 500 characters.')
            eid=self.db.execute("INSERT INTO events(owner_id,title,category,format,location,safety,description,status,created_at,publish_at,details_at,poster_url) VALUES(?,?,?,?,?,?,?,'draft',?,?,?,?)",(me['id'],*values,description,now,publish_at,details_at,poster_url)).lastrowid
            self.add_shift(eid,f);save_images(self,eid);log(self.db,me['id'],'event_drafted',eid);return '/dashboard'
        match=re.fullmatch(r'/events/(\d+)/(submit|shifts)',p)
        if match:
            eid=int(match[1]);e=self.owned(eid)
            if e['status'] not in {'draft','rejected'}: raise Problem(409,'Only draft or rejected events can be modified and submitted.')
            if match[2]=='shifts': self.add_shift(eid,f);log(self.db,self.me['id'],'shift_added',eid)
            else:
                if self.me['review']!='approved': raise Problem(403,'Contractor verification is required before submitting an event.')
                if self.db.execute('SELECT count(*) FROM shifts WHERE event_id=? AND starts<=?',(eid,time.time())).fetchone()[0]: raise Problem(409,'All shifts must start in the future.')
                self.db.execute("UPDATE events SET status='pending',submitted_at=?,review_reason='' WHERE id=?",(time.time(),eid));log(self.db,self.me['id'],'event_submitted',eid)
            return '/dashboard'
        match=re.fullmatch(r'/shifts/(\d+)/apply',p)
        if match:
            me=self.need('volunteer');sh=self.db.execute("SELECT s.*,e.status,e.publish_at,e.details_at,u.status owner_status,u.review FROM shifts s JOIN events e ON e.id=s.event_id JOIN users u ON u.id=e.owner_id WHERE s.id=?",(int(match[1]),)).fetchone()
            if not sh or sh['status']!='published' or sh['owner_status']!='active' or sh['review']!='approved' or max(sh['publish_at'],sh['details_at'])>time.time() or sh['starts']<=time.time(): raise Problem(409,'This shift is not open for applications.')
            try: self.db.execute('INSERT INTO applications(shift_id,volunteer_id) VALUES(?,?)',(sh['id'],me['id']))
            except sqlite3.IntegrityError: raise Problem(409,'You have already applied to this shift. Reapplication is not implemented in this batch.')
            log(self.db,me['id'],'applied',sh['id']);return '/dashboard'
        match=re.fullmatch(r'/applications/(\d+)/(withdraw|accepted|waitlisted|rejected|confirm|reverse)',p)
        if match:
            me=self.need();aid=int(match[1]);action=match[2]
            a=self.db.execute("SELECT a.*,s.capacity,s.starts,s.ends,e.owner_id,e.status event_status,u.status volunteer_status,t.confirmed_at FROM applications a JOIN shifts s ON s.id=a.shift_id JOIN events e ON e.id=s.event_id JOIN users u ON u.id=a.volunteer_id LEFT JOIN attendance t ON t.application_id=a.id WHERE a.id=?",(aid,)).fetchone()
            if not a: raise Problem(404,'Application not found.')
            if action=='withdraw':
                if me['role']!='volunteer' or a['volunteer_id']!=me['id']: raise Problem(403,'You cannot withdraw another account’s application.')
                if a['confirmed_at'] or a['status'] not in {'pending','accepted','waitlisted'}: raise Problem(409,'This application cannot be withdrawn.')
                self.db.execute("UPDATE applications SET status='withdrawn' WHERE id=?",(aid,))
            else:
                self.need('contractor')
                if a['owner_id']!=me['id'] or me['review']!='approved': raise Problem(403,'Only the approved event owner can perform this action.')
                if action=='reverse':
                    reason=self.reason()
                    if not a['confirmed_at']: raise Problem(409,'Attendance is not confirmed.')
                    self.db.execute('UPDATE attendance SET confirmed_at=NULL WHERE application_id=?',(aid,));log(self.db,me['id'],'attendance_reversed',aid,reason);return '/dashboard'
                if a['event_status']!='published' or a['volunteer_status']!='active': raise Problem(409,'The event or volunteer is unavailable.')
                if action=='confirm':
                    if a['status']!='accepted' or a['ends']>time.time() or a['confirmed_at']: raise Problem(409,'Only a completed, accepted, unconfirmed shift can be confirmed.')
                    self.db.execute('INSERT INTO attendance VALUES(?,?,?) ON CONFLICT(application_id) DO UPDATE SET confirmed_at=excluded.confirmed_at,confirmer_id=excluded.confirmer_id',(aid,time.time(),me['id']))
                else:
                    if a['status'] not in {'pending','waitlisted'} or a['starts']<=time.time(): raise Problem(409,'This application is no longer awaiting a recruitment decision.')
                    if action=='accepted' and self.db.execute("SELECT count(*) FROM applications WHERE shift_id=? AND status='accepted'",(a['shift_id'],)).fetchone()[0]>=a['capacity']: raise Problem(409,'This shift is full. Keep the applicant waitlisted.')
                    self.db.execute('UPDATE applications SET status=? WHERE id=?',(action,aid))
            log(self.db,me['id'],action,aid);return '/dashboard'
        match=re.fullmatch(r'/staff/events/(\d+)/(approve|reject)',p)
        if match:
            staff=self.need('staff');eid=int(match[1]);decision=match[2];reason=self.reason()
            event=self.db.execute("SELECT * FROM events WHERE id=? AND status='pending'",(eid,)).fetchone()
            if not event: raise Problem(409,'This event is no longer awaiting review.')
            if decision=='approve':
                owner=self.db.execute('SELECT status,review FROM users WHERE id=?',(event['owner_id'],)).fetchone()
                if owner['status']!='active' or owner['review']!='approved': raise Problem(409,'The contractor must be active and approved before publication.')
                if not self.db.execute('SELECT 1 FROM shifts WHERE event_id=? AND starts>?',(eid,time.time())).fetchone(): raise Problem(409,'No future shifts remain. Reject the event and ask the contractor to update its schedule.')
            status='published' if decision=='approve' else 'rejected'
            self.db.execute("UPDATE events SET status=?,reviewed_at=?,reviewer_id=?,review_reason=? WHERE id=?",(status,time.time(),staff['id'],reason,eid))
            log(self.db,staff['id'],'event_'+decision,eid,reason)
            if decision=='approve' and release_at(event)<=time.time(): log(self.db,staff['id'],'event_publication_notified',eid,'Listing is now public')
            return '/staff/events'
        match=re.fullmatch(r'/staff/users/(\d+)/ban',p)
        if match:
            me=self.need('staff');reason=self.reason();target=int(match[1]);row=self.db.execute("SELECT * FROM users WHERE id=? AND role!='staff'",(target,)).fetchone()
            if not row or row['status']=='banned': raise Problem(409,'This account cannot be banned.')
            self.db.execute("UPDATE users SET status='banned' WHERE id=?",(target,));self.db.execute('DELETE FROM sessions WHERE user_id=?',(target,));log(self.db,me['id'],'user_banned',target,reason);return '/dashboard'
        raise Problem(404,'Action not found.')
    def optional_time(self,value,default):
        if not value: return default
        try: return dt.datetime.strptime(value,'%Y-%m-%dT%H:%M').replace(tzinfo=dt.timezone.utc).timestamp()
        except ValueError: raise Problem(400,'Enter valid UTC publication times.')
    def reason(self):
        value=self.form.get('reason','').strip()
        if not value or len(value)>500: raise Problem(400,'A reason of 1–500 characters is required.')
        return value
    def add_shift(self,eid,f):
        if self.db.execute('SELECT count(*) FROM shifts WHERE event_id=?',(eid,)).fetchone()[0]>=20: raise Problem(400,'A draft can contain at most 20 shifts.')
        role=f.get('shift_role','').strip()
        try:
            start=dt.datetime.strptime(f.get('starts',''),'%Y-%m-%dT%H:%M').replace(tzinfo=dt.timezone.utc).timestamp();end=dt.datetime.strptime(f.get('ends',''),'%Y-%m-%dT%H:%M').replace(tzinfo=dt.timezone.utc).timestamp();capacity=int(f.get('capacity','0'))
        except ValueError: raise Problem(400,'Enter valid UTC shift times and an integer capacity.')
        if not role or len(role)>100 or end<=start or not 1<=capacity<=500: raise Problem(400,'Check the role, shift times and capacity (1–500).')
        self.db.execute('INSERT INTO shifts(event_id,role,starts,ends,capacity) VALUES(?,?,?,?,?)',(eid,role,start,end,capacity))
class LocalServer(ThreadingHTTPServer):
    daemon_threads=True
    def get_request(self):
        sock,addr=super().get_request();sock.settimeout(15);return sock,addr

from contractor_review import ContractorReviewMixin
from workflows import WorkflowsMixin


class Handler(WorkflowsMixin, ContractorReviewMixin, CoreHandler):
    review_error = Problem


def build_server(db_path,port=0,cert=None,key=None):
    if bool(cert)!=bool(key): raise ValueError('Both TLS certificate and key are required.')
    server=LocalServer(('127.0.0.1',port),Handler);server.db_path=str(db_path);server.tls=bool(cert)
    if cert:
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.minimum_version=ssl.TLSVersion.TLSv1_2;context.load_cert_chain(cert,key);server.socket=context.wrap_socket(server.socket,server_side=True)
    return server
