"""Browser flow uses UI forms; layout checks are real Chromium measurements."""
import datetime as dt
import json
import tempfile
import threading
import traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
from database import initialise, connect, CATEGORIES
from server import build_server
from tests import PASSWORD
from tests_workflows import image_bytes


def run():
    results=[];resources=[];console=[]
    out=Path('test-results');out.mkdir(exist_ok=True)
    def record(name, fn):
        try:
            fn();results.append({'test':name,'status':'passed'})
        except Exception:
            results.append({'test':name,'status':'failed','trace':traceback.format_exc()})
            raise
    def check(value):
        if not value:raise AssertionError('Expected true')
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'browser.sqlite';initialise(path,seed=True,test_password=PASSWORD)
        db=connect(path);server=build_server(path)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True,args=['--no-sandbox'])
                contexts={key:browser.new_context(viewport={'width':1366,'height':900}) for key in ['owner','staff','volunteer','guest']}
                pages={key:context.new_page() for key,context in contexts.items()}
                for page in pages.values():
                    page.on('pageerror',lambda error:console.append(str(error)))
                    page.on('response',lambda response:resources.append({'url':response.url,'status':response.status}) if response.request.resource_type in ['image','stylesheet','script'] else None)
                owner,staff,vol,guest=[pages[k] for k in ['owner','staff','volunteer','guest']]
                def login(page,email):
                    page.goto(base+'/login');page.locator('[name=email]').fill(email);page.locator('[name=password]').fill(PASSWORD)
                    page.get_by_role('button',name='Sign in',exact=True).click();page.wait_for_url('**/dashboard')
                def register():
                    owner.goto(base+'/register');owner.locator('[name=role]').select_option('contractor')
                    for key,value in dict(name='Browser Contractor',organisation_name='Browser Company',company_address='1 Test Street',contact_phone='123456789',email='browser.company@example.test',password=PASSWORD).items():
                        owner.locator(f'[name={key}]').fill(value)
                    owner.locator('[name=role]').select_option('contractor');owner.locator('form.account-form button').click()
                    owner.wait_for_url('**/registration-pending')
                record('browser_contractor_registration',register)
                record('browser_contractor_login',lambda:login(owner,'browser.company@example.test'))
                def submit_evidence():
                    owner.goto(base+'/contractor/evidence')
                    owner.locator('[name=attachment]').set_input_files({'name':'organisation.png','mimeType':'image/png','buffer':image_bytes()})
                    for key,value in dict(organisation_type='Community organisation',registration_number='TEST-001',contact_phone='123456789',note='Fictional organisation evidence for browser testing').items():owner.locator(f'[name={key}]').fill(value)
                    owner.locator('[name=declaration]').check();owner.get_by_role('button',name='Submit for review',exact=True).click();owner.wait_for_url('**/contractor/evidence')
                record('browser_evidence_upload',submit_evidence)
                record('browser_staff_login',lambda:login(staff,'alex@example.test'))
                uid=db.execute("SELECT id FROM users WHERE email='browser.company@example.test'").fetchone()[0]
                def staff_detail():
                    staff.goto(base+'/staff/evidence');staff.get_by_role('link',name='View details',exact=True).click()
                    check('Browser Company' in staff.locator('main').inner_text());check('TEST-001' in staff.locator('main').inner_text())
                record('browser_assigned_evidence_detail',staff_detail)
                def reject():
                    staff.locator('[name=reason]').fill('Please supply a clearer document');staff.get_by_role('button',name='Reject',exact=True).click()
                    check(db.execute('SELECT review FROM users WHERE id=?',(uid,)).fetchone()[0]=='rejected')
                record('browser_evidence_reject',reject)
                record('browser_evidence_resubmit',submit_evidence)
                def approve_contractor():
                    staff.goto(base+f'/staff/contractors/{uid}');staff.locator('form [name=reason]').fill('Clear verified fictional evidence')
                    staff.get_by_role('button',name='Approve',exact=True).click()
                    check(db.execute('SELECT review FROM users WHERE id=?',(uid,)).fetchone()[0]=='approved')
                record('browser_contractor_approval',approve_contractor)
                date=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(days=5)).replace(second=0,microsecond=0)
                def create():
                    owner.goto(base+'/events/new')
                    for key,value in dict(title='Browser Poster Event',location='Test community hall',format='Workshop',safety='Water, first aid and trained staff',shift_role='Welcome crew',capacity='1',starts=date.strftime('%Y-%m-%dT%H:%M'),ends=(date+dt.timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M')).items():owner.locator(f'[name={key}]').fill(value)
                    owner.locator('[name=category]').select_option(CATEGORIES[0])
                    for key in ['poster','promo1']:
                        owner.locator(f'[name={key}]').set_input_files({'name':key+'.png','mimeType':'image/png','buffer':image_bytes()})
                    owner.get_by_role('button',name='Save draft',exact=True).click();owner.wait_for_url('**/dashboard')
                    check(db.execute('SELECT count(*) FROM event_media').fetchone()[0]==2)
                record('browser_create_event_with_two_images',create)
                eid=db.execute('SELECT max(id) FROM events').fetchone()[0]
                def edit():
                    owner.goto(base+'/contractor/events');owner.get_by_role('link',name='Edit details & images',exact=True).click()
                    owner.locator('[name=title]').fill('Browser Poster Event Revised')
                    owner.get_by_role('button',name='Save changes',exact=True).click()
                    check(owner.locator('[name=title]').input_value()=='Browser Poster Event Revised')
                record('browser_edit_event',edit)
                def submit_event():
                    owner.goto(base+'/contractor/events');owner.get_by_role('button',name='Submit for approval',exact=True).click();owner.wait_for_url('**/contractor/events')
                    check('Pending' in owner.locator('main').inner_text())
                record('browser_submit_event',submit_event)
                def approve_event():
                    staff.goto(base+'/staff/events')
                    row=staff.get_by_role('row').filter(has_text='Browser Poster Event Revised')
                    row.get_by_role('link',name='View details').click()
                    check(staff.locator('.media-grid img').count()==2)
                    staff.locator('[name=reason]').fill('Reviewed schedule, safety, images and shifts')
                    staff.get_by_role('button',name='Approve event',exact=True).click();staff.wait_for_url('**/staff/events')
                record('browser_event_staff_detail_and_approve',approve_event)
                def discover():
                    guest.goto(base+'/');guest.locator('[name=q]').fill('Browser Poster Event Revised');guest.locator('form.search button').click()
                    guest.locator(f'a[href="/events/{eid}"]').click()
                    check(guest.locator('h1').inner_text()=='Browser Poster Event Revised')
                    check(guest.locator('.media-grid img').count()==2)
                    for image in guest.locator('.media-grid img').all():check(image.evaluate('(e)=>e.complete && e.naturalWidth>0'))
                record('browser_search_public_event_and_images',discover)
                record('browser_volunteer_login',lambda:login(vol,'tim@example.test'))
                def profile():
                    vol.locator('[name=cv]').fill('Volunteer browser CV')
                    vol.locator('[name=skills]').fill('First aid and registration')
                    vol.locator('[name=experience]').fill('Self-reported experience')
                    vol.get_by_role('button',name='Save profile',exact=True).click();vol.wait_for_url('**/dashboard')
                    check(vol.locator('[name=cv]').input_value()=='Volunteer browser CV')
                record('browser_save_volunteer_profile',profile)
                def apply():
                    vol.goto(base+f'/events/{eid}');vol.get_by_role('button',name='Apply',exact=True).click();vol.wait_for_url('**/dashboard')
                    check('Browser Poster Event Revised' in vol.locator('main').inner_text())
                record('browser_volunteer_application',apply)
                aid=db.execute('SELECT a.id FROM applications a JOIN shifts s ON s.id=a.shift_id WHERE s.event_id=?',(eid,)).fetchone()[0]
                def applicant():
                    owner.goto(base+'/contractor/applications');owner.get_by_role('link',name='View applicant profile',exact=True).click()
                    check('Volunteer browser CV' in owner.locator('main').inner_text());check('First aid' in owner.locator('main').inner_text())
                record('browser_contractor_applicant_profile',applicant)
                def waitlist():
                    owner.goto(base+'/contractor/applications');owner.get_by_role('button',name='Waitlist',exact=True).click()
                    check('Waitlisted' in owner.locator('main').inner_text())
                    vol.goto(base+'/volunteer/applications');check('Waitlisted' in vol.locator('main').inner_text())
                record('browser_waitlisted_status_both_roles',waitlist)
                def accept():
                    owner.get_by_role('button',name='Accept',exact=True).click()
                    check('Accepted' in owner.locator('main').inner_text())
                    vol.goto(base+'/volunteer/applications');check('Accepted' in vol.locator('main').inner_text())
                record('browser_waitlist_promotion',accept)
                def capacity_conflict():
                    login(guest,'sam@example.test')
                    guest.goto(base+f'/events/{eid}');guest.get_by_role('button',name='Apply',exact=True).click();guest.wait_for_url('**/dashboard')
                    owner.goto(base+'/contractor/applications')
                    row=owner.get_by_role('row').filter(has_text='Sam')
                    row.get_by_role('button',name='Accept',exact=True).click()
                    check(owner.locator('h1').inner_text()=='409')
                    check(owner.locator('a[href="/login"]').count()==0)
                    other=db.execute("SELECT a.status FROM applications a JOIN shifts s ON s.id=a.shift_id JOIN users u ON u.id=a.volunteer_id WHERE s.event_id=? AND u.name='Sam'",(eid,)).fetchone()
                    check(other[0]=='pending')
                    guest.get_by_role('button',name='Sign out',exact=True).click();guest.wait_for_url('**/login')
                record('browser_full_capacity_rejected_without_partial_change',capacity_conflict)
                # UI-only interaction ends here; no fixtures modified during the above flow.
                routes={'guest':['/',f'/events/{eid}','/does-not-exist'],'owner':['/dashboard','/contractor/events','/contractor/applications',f'/applications/{aid}/applicant','/events/new','/does-not-exist'],'staff':['/dashboard','/staff/contractors','/staff/evidence',f'/staff/contractors/{uid}','/staff/events',f'/staff/events/{eid}','/staff/accounts','/staff/audit'],'volunteer':['/dashboard','/volunteer/applications','/volunteer/reputation']}
                for width in [1366,375]:
                    for role,urls in routes.items():
                        page=pages[role];page.set_viewport_size({'width':width,'height':900})
                        for i,route in enumerate(urls):
                            def layout(page=page,role=role,route=route,width=width,i=i):
                                response=page.goto(base+route);page.wait_for_load_state('networkidle')
                                check(response.status==(404 if 'does-not' in route else 200))
                                check(page.locator('body').evaluate('(e)=>document.documentElement.scrollWidth<=innerWidth+1'))
                                check(page.locator('h1').count()==1)
                                check(page.locator('aside a[href*="#"]').count()==0)
                                for image in page.locator('img').all():
                                    image.scroll_into_view_if_needed();check(image.evaluate('(e)=>e.complete && e.naturalWidth>0'))
                                if width==1366 and role=='staff' and route==f'/staff/events/{eid}':page.screenshot(path=str(out/'desktop-staff-event.png'),full_page=True)
                                if width==375 and route in ['/staff/evidence',f'/staff/events/{eid}',f'/applications/{aid}/applicant','/events/new']:
                                    page.screenshot(path=str(out/f'mobile-{role}-{i}.png'),full_page=True)
                            record(f'layout_{role}_{width}_{route}',layout)
                record('browser_no_page_script_errors',lambda:check(not console))
                record('browser_no_failed_image_css_script_requests',lambda:check(not [r for r in resources if r['status']>=400]))
                browser.close()
        except Exception:
            for name,page in locals().get('pages',{}).items():
                try:page.screenshot(path=str(out/f'failure-{name}.png'),full_page=True)
                except Exception:pass
        finally:
            server.shutdown();server.server_close();thread.join();db.close()
    data={'browser':'Chromium via Playwright','passed':sum(r['status']=='passed' for r in results),'failed':sum(r['status']=='failed' for r in results),'tests':results,'script_errors':console,'failed_resources':[r for r in resources if r['status']>=400]}
    (out/'browser.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
    print(json.dumps({'passed':data['passed'],'failed':data['failed']}))
    return data['failed']==0


if __name__=='__main__':raise SystemExit(not run())
