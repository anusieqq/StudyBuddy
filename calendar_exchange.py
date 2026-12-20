"""Import and export date-based calendar events as iCalendar files."""
import re
from datetime import date, datetime, timedelta, timezone

from flask import Response, jsonify, request

from exam_plans import infer_event_type

TYPES = ('exam','quiz','scholarship','task','admin','other')


def escape(value):
    return str(value).replace('\\','\\\\').replace('\n','\\n').replace(';','\\;').replace(',','\\,').replace('\r','')


def unescape(value):
    return re.sub(r'\\([nN,;\\])', lambda m: '\n' if m[1].lower() == 'n' else m[1], value)


def fold(line):
    parts, chunk, size = [], '', 0
    for char in line:
        n = len(char.encode('utf-8'))
        if size + n > 75:
            parts.append(chunk)
            chunk, size = ' ', 1
        chunk += char
        size += n
    return '\r\n'.join(parts + [chunk])


def parse_calendar(text):
    lines = re.sub(r'\r?\n[ \t]', '', text).splitlines()
    events, current = [], None
    for line in lines:
        if line.upper() == 'BEGIN:VEVENT':
            current = {}
        elif line.upper() == 'END:VEVENT' and current is not None:
            events.append(current)
            current = None
        elif current is not None and ':' in line:
            key, value = line.split(':',1)
            current[key.split(';',1)[0].upper()] = value
    return events


def register_calendar_exchange(app, db, rows):
    @app.get('/api/calendar/export.ics')
    def export_calendar():
        university = db().execute('SELECT university FROM profile WHERE id=1').fetchone()[0]
        events = rows("""SELECT * FROM events WHERE source='manual' OR source IS NULL OR source IN
                         (SELECT source_url FROM source_universities WHERE university=?) ORDER BY day""", (university,))
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        lines = ['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//StudyBuddy//Student Calendar//EN','CALSCALE:GREGORIAN']
        for event in events:
            start = date.fromisoformat(event['day'])
            lines.extend(['BEGIN:VEVENT',f"UID:studybuddy-{event['id']}@studybuddy.local",f'DTSTAMP:{stamp}',
                          'DTSTART;VALUE=DATE:' + start.strftime('%Y%m%d'),
                          'DTEND;VALUE=DATE:' + (start+timedelta(days=1)).strftime('%Y%m%d'),
                          'SUMMARY:' + escape(event['title']), 'CATEGORIES:' + escape(event['type'] or 'other'), 'END:VEVENT'])
        lines.append('END:VCALENDAR')
        response = Response('\r\n'.join(map(fold,lines))+'\r\n', mimetype='text/calendar')
        response.headers['Content-Disposition'] = 'attachment; filename=studybuddy-calendar.ics'
        return response

    @app.post('/api/calendar/import')
    def import_calendar():
        upload = request.files.get('calendar')
        if not upload or not upload.filename.lower().endswith('.ics'):
            return jsonify(error='Choose an ICS calendar file.'), 400
        raw = upload.read(2*1024*1024+1)
        if len(raw) > 2*1024*1024:
            return jsonify(error='Calendar files must be under 2 MB.'), 400
        try:
            text = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            return jsonify(error='Use a UTF-8 calendar file.'), 400
        if 'BEGIN:VCALENDAR' not in text.upper():
            return jsonify(error='Choose a valid calendar file.'), 400
        imported = skipped = 0
        for event in parse_calendar(text)[:2000]:
            # Recurring events need expansion, which this date-only calendar does not support.
            if 'RRULE' in event or 'RECURRENCE-ID' in event:
                skipped += 1
                continue
            start, title = event.get('DTSTART',''), unescape(event.get('SUMMARY','')).strip()[:140]
            try:
                day = datetime.strptime(start[:8], '%Y%m%d').date().isoformat()
            except ValueError:
                skipped += 1
                continue
            if not title:
                skipped += 1
                continue
            kind = event.get('CATEGORIES','').lower().split(',')[0]
            if kind not in TYPES:
                kind = infer_event_type(title)
            cursor = db().execute("INSERT OR IGNORE INTO events(title,day,source,type) VALUES(?,?,'manual',?)", (title,day,kind))
            imported += int(bool(cursor.rowcount))
            skipped += int(not cursor.rowcount)
        db().commit()
        return jsonify(imported=imported, skipped=skipped)
