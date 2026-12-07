"""Opt-in: add the bundled fictional poster only to known, unillustrated demo events."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from database import connect, initialise, log


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',type=Path,required=True)
    parser.add_argument('--apply',action='store_true',help='Without this flag, only list eligible events.')
    args=parser.parse_args()
    if not args.db.is_file():parser.error('Existing database not found; no new database will be created.')
    if not args.apply:
        db=connect(args.db)
        columns={r['name'] for r in db.execute('PRAGMA table_info(events)')}
        if 'poster_url' not in columns:
            db.close();parser.error('Run the upgraded launcher first to migrate the database.')
    else:
        initialise(args.db,seed=False);db=connect(args.db)
    titles=['Riverside Arts Festival','City Charity Run','Community Skills Workshop','Festival Crew Completion']
    rows=db.execute("SELECT e.id,e.title FROM events e JOIN users u ON u.id=e.owner_id WHERE u.email='jerry@example.test' AND e.title IN (?,?,?,?) AND e.poster_url='' AND NOT EXISTS(SELECT 1 FROM event_media WHERE event_id=e.id)",titles).fetchall()
    for row in rows:print(f"{row['id']}: {row['title']}")
    if args.apply:
        db.execute('BEGIN IMMEDIATE')
        try:
            for row in rows:
                db.execute("UPDATE events SET poster_url='/static/contractor-events.webp' WHERE id=?",(row['id'],))
                log(db,None,'demo_poster_attached',row['id'],'Bundled fictional demonstration poster; no real event photo')
            db.commit()
        except Exception:
            db.rollback();raise
    print(f"{'Updated' if args.apply else 'Eligible'}: {len(rows)} events; existing posters and non-demo events untouched.")
    db.close()


if __name__=='__main__':main()
