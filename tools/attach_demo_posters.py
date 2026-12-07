"""Opt-in: attach bundled photos to the original demo events in an existing database."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from database import connect, initialise, log
from demo_events import DEMO_EVENTS

LEGACY_TITLES = [event.title for event in DEMO_EVENTS[:3]] + [
    'Festival Crew Completion', *(f'Verified Festival {n}' for n in range(1, 10)),
]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',type=Path,required=True)
    parser.add_argument('--apply',action='store_true',help='Without this flag, only list eligible events.')
    args=parser.parse_args()
    if not args.db.is_file():parser.error('Existing database not found; no new database will be created.')
    if args.apply:
        initialise(args.db)
    db=connect(args.db)
    try:
        columns={r['name'] for r in db.execute('PRAGMA table_info(events)')}
        if 'poster_url' not in columns:
            parser.error('Run the upgraded launcher first to migrate the database.')
        if args.apply:
            db.execute('BEGIN IMMEDIATE')
        count=0
        for eid, (legacy_title, event) in enumerate(zip(LEGACY_TITLES, DEMO_EVENTS, strict=True), 1):
            row=db.execute("""
                SELECT e.id FROM events e JOIN users u ON u.id=e.owner_id
                WHERE e.id=? AND e.title=? AND u.email='jerry@example.test'
                AND e.poster_url IN ('','/static/contractor-events.webp')
                AND NOT EXISTS(SELECT 1 FROM event_media WHERE event_id=e.id)
                """,(eid,legacy_title)).fetchone()
            if row is None:
                continue
            print(f'{eid}: {legacy_title}')
            count+=1
            if args.apply:
                db.execute('UPDATE events SET poster_url=? WHERE id=?',(event.poster_url,eid))
                log(db,None,'demo_poster_attached',eid,'Bundled demonstration photo')
        if args.apply:
            db.commit()
        print(f"{'Updated' if args.apply else 'Eligible'}: {count} demo events.")
    finally:
        db.close()


if __name__=='__main__':main()
