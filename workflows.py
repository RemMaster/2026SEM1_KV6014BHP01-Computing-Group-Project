import datetime as dt
import re
import time
from database import CATEGORIES, log
from event_rules import display_status, release_at
from event_media import save_images, media_folder


class WorkflowsMixin:
    def error(self, code, message):
        from server import Problem
        return Problem(code, message)

    def event_context(self, event):
        owner = self.db.execute('SELECT * FROM users WHERE id=?', (event['owner_id'],)).fetchone()
        return {'event': event, 'owner': owner, 'display_status': display_status(event, owner), 'release_at': release_at(event), 'shifts': self.shift_rows(event['id']), 'media': self.db.execute('SELECT * FROM event_media WHERE event_id=? ORDER BY id', (event['id'],)).fetchall(), 'now': time.time()}

    def decorate_events(self, events):
        result = []
        for event in events:
            item = dict(event)
            owner = self.db.execute('SELECT status,review FROM users WHERE id=?', (event['owner_id'],)).fetchone()
            item['display_status'] = display_status(event, owner)
            item['release_at'] = release_at(event)
            result.append(item)
        return result

    def get(self):
        p = self.path_only
        match = re.fullmatch(r'/events/(\d+)/(preview|edit)', p)
        if match:
            self.need()
            event = self.db.execute('SELECT * FROM events WHERE id=?', (int(match[1]),)).fetchone()
            if not event or not (self.me['role'] == 'staff' and match[2] == 'preview' or self.me['role'] == 'contractor' and self.me['id'] == event['owner_id']):
                raise self.error(403, 'Only the event owner or staff can view a private preview.')
            if match[2] == 'edit' and event['status'] not in {'draft', 'rejected'}:
                raise self.error(409, 'Only draft or rejected events may be edited.')
            return ('editor.html' if match[2] == 'edit' else 'event.html'), {**self.event_context(event), 'preview': True, 'editing': match[2] == 'edit'}
        match = re.fullmatch(r'/applications/(\d+)/applicant', p)
        if match:
            self.need('contractor')
            application = self.db.execute('SELECT a.*,e.owner_id,e.title,e.category,s.role,s.starts,s.ends FROM applications a JOIN shifts s ON s.id=a.shift_id JOIN events e ON e.id=s.event_id WHERE a.id=?', (int(match[1]),)).fetchone()
            if not application or application['owner_id'] != self.me['id']:
                raise self.error(403, 'Only the owner of the applied event can view this applicant.')
            volunteer = self.db.execute('SELECT id,name,email,cv,skills,experience FROM users WHERE id=?', (application['volunteer_id'],)).fetchone()
            counts = self.db.execute("SELECT e.category,count(DISTINCT e.id) n FROM applications a JOIN shifts s ON s.id=a.shift_id JOIN events e ON e.id=s.event_id JOIN attendance t ON t.application_id=a.id WHERE a.volunteer_id=? AND a.status='accepted' AND e.status='published' AND s.ends<=? AND t.confirmed_at IS NOT NULL AND t.confirmed_at<=? GROUP BY e.category", (volunteer['id'], time.time(), time.time())).fetchall()
            return 'applicant_detail.html', {'application': application, 'volunteer': volunteer, 'counts': counts, 'total': sum(row['n'] for row in counts)}
        match = re.fullmatch(r'/staff/contractors/(\d+)', p)
        if match:
            self.need('staff')
            user = self.db.execute("SELECT * FROM users WHERE id=? AND role='contractor'", (int(match[1]),)).fetchone()
            if not user:
                raise self.error(404, 'Contractor not found.')
            # Preserve the existing assigned-reviewer privacy boundary.
            evidence = self.db.execute('SELECT * FROM contractor_evidence WHERE owner_id=? AND reviewer_id=? ORDER BY id DESC', (user['id'], self.me['id'])).fetchall()
            return 'staff_contractor_detail.html', {'contractor': user, 'evidence': evidence}
        match = re.fullmatch(r'/staff/events/(\d+)', p)
        if match:
            self.need('staff')
            event = self.db.execute('SELECT * FROM events WHERE id=?', (int(match[1]),)).fetchone()
            if not event:
                raise self.error(404, 'Event not found.')
            return 'staff_event_detail.html', self.event_context(event)
        if p in {'/staff/accounts', '/staff/audit'}:
            self.need('staff')
            return 'staff.html', {**self.review_context(), 'section': 'accounts' if p.endswith('accounts') else 'audit'}
        if p in {'/contractor/events', '/contractor/applications', '/volunteer/applications', '/volunteer/reputation'}:
            self.need('contractor' if p.startswith('/contractor') else 'volunteer')
            saved = self.path_only
            self.path_only = '/dashboard'
            try:
                template, context = self.get()
            finally:
                self.path_only = saved
            context['section'] = p.rsplit('/', 1)[1]
            return template, context
        template, context = super().get()
        if p == '/dashboard' and self.me['role'] == 'contractor':
            context['events'] = self.decorate_events(context['events'])
        if p == '/staff/events':
            context['events'] = self.decorate_events(context['events'])
        if re.fullmatch(r'/events/\d+', p):
            context.update(self.event_context(context['event']))
        if p == '/staff/evidence' and self.me['role'] == 'staff':
            template = 'staff_evidence_list.html'
        return template, context

    def editable(self, eid):
        event = self.owned(eid)
        if event['status'] not in {'draft', 'rejected'}:
            raise self.error(409, 'Only draft or rejected events may be edited.')
        return event

    def post(self):
        p, f = self.path_only, self.form
        if p == '/volunteer/profile':
            self.need('volunteer')
            values = [f.get(key, '').strip() for key in ['cv', 'skills', 'experience']]
            if any(len(value) > limit for value, limit in zip(values, [6000, 1500, 4000])):
                raise self.error(400, 'CV: 6000 characters, skills: 1500, experience: 4000 maximum.')
            self.db.execute('UPDATE users SET cv=?,skills=?,experience=? WHERE id=?', (*values, self.me['id']))
            log(self.db, self.me['id'], 'profile_updated', self.me['id'])
            return '/dashboard'
        match = re.fullmatch(r'/events/(\d+)/(edit|media)', p)
        if match:
            eid = int(match[1]); event = self.editable(eid)
            if match[2] == 'edit':
                values = [f.get(k, '').strip() for k in ['title', 'category', 'format', 'location', 'safety']]
                if any(not v or len(v) > 500 for v in values) or values[1] not in CATEGORIES:
                    raise self.error(400, 'Fill the event fields using a listed category (maximum 500 characters).')
                description = f.get('description', event['description']).strip()
                if len(description) > 500:
                    raise self.error(400, 'Event description must be at most 500 characters.')
                publish = self.optional_time(f.get('publish_at', ''), event['publish_at'])
                details = self.optional_time(f.get('details_at', ''), event['details_at'])
                # Legacy external image URL is retained, but uploads are preferred.
                self.db.execute('UPDATE events SET title=?,category=?,format=?,location=?,safety=?,description=?,publish_at=?,details_at=? WHERE id=?', (*values, description, publish, details, eid))
            save_images(self, eid)
            log(self.db, self.me['id'], 'event_updated', eid)
            return f'/events/{eid}/edit'
        match = re.fullmatch(r'/events/(\d+)/media/(\d+)/delete', p)
        if match:
            eid, mid = map(int, match.groups()); self.editable(eid)
            row = self.db.execute('SELECT * FROM event_media WHERE id=? AND event_id=?', (mid, eid)).fetchone()
            if not row:
                raise self.error(404, 'Image not found.')
            self.db.execute('DELETE FROM event_media WHERE id=?', (mid,))
            self.committed_deletions.append(media_folder(self.server.db_path) / row['storage_key'])
            log(self.db, self.me['id'], 'event_image_deleted', mid)
            return f'/events/{eid}/edit'
        match = re.fullmatch(r'/events/(\d+)/shifts/(\d+)/edit', p)
        if match:
            eid, sid = map(int, match.groups()); self.editable(eid)
            shift = self.db.execute('SELECT * FROM shifts WHERE id=? AND event_id=?', (sid, eid)).fetchone()
            if not shift:
                raise self.error(404, 'Shift not found.')
            try:
                start = dt.datetime.strptime(f.get('starts',''), '%Y-%m-%dT%H:%M').replace(tzinfo=dt.timezone.utc).timestamp()
                end = dt.datetime.strptime(f.get('ends',''), '%Y-%m-%dT%H:%M').replace(tzinfo=dt.timezone.utc).timestamp()
                capacity = int(f.get('capacity','0'))
            except ValueError:
                raise self.error(400, 'Enter valid UTC shift times and capacity.')
            role = f.get('shift_role','').strip()
            filled = self.db.execute("SELECT count(*) FROM applications WHERE shift_id=? AND status='accepted'", (sid,)).fetchone()[0]
            if not role or len(role)>100 or end<=start or not max(1,filled)<=capacity<=500:
                raise self.error(400, 'Check role, dates and capacity; capacity cannot be below accepted applicants.')
            self.db.execute('UPDATE shifts SET role=?,starts=?,ends=?,capacity=? WHERE id=?', (role,start,end,capacity,sid))
            log(self.db,self.me['id'],'shift_updated',sid)
            return f'/events/{eid}/edit'
        location = super().post()
        if p == '/register' and f.get('role') == 'contractor':
            self.db.execute('UPDATE users SET organisation_name=?,company_address=?,contact_phone=? WHERE email=?', (f['organisation_name'].strip(), f['company_address'].strip(), f['contact_phone'].strip(), f['email'].strip().lower()))
        if re.fullmatch(r'/events/\d+/(submit|shifts)', p):
            return f"/events/{p.split('/')[2]}/edit" if p.endswith('/shifts') else '/contractor/events'
        if re.fullmatch(r'/applications/\d+/(withdraw|accepted|waitlisted|rejected|confirm|reverse)', p):
            return '/volunteer/applications' if p.endswith('/withdraw') else '/contractor/applications'
        return location
