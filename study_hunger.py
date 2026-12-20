"""Daily, persistent progress for Cosmo's study hunger."""
from datetime import date

XP = {'review':10, 'duel':20, 'mission':15, 'lesson':15, 'exam-task':10, 'exam-quiz':15}


def study_xp(connection):
    baseline = connection.execute('SELECT amount FROM study_xp_baseline WHERE id=1').fetchone()[0]
    return baseline + sum(XP.get(row['kind'], 0) * row['count'] for row in connection.execute(
        'SELECT kind,COUNT(*) AS count FROM study_hunger_events GROUP BY kind'))


def initialize_study_xp(connection):
    """Preserve historical learning progress once, excluding pet interactions."""
    if connection.execute('SELECT 1 FROM study_xp_baseline WHERE id=1').fetchone():
        return
    queries = [
        ("SELECT COUNT(*) FROM activity WHERE kind='quiz'", 20),
        ("SELECT COUNT(*) FROM (SELECT DISTINCT day,deck_id FROM card_review_log)", 10),
        ("SELECT COUNT(*) FROM learning_sessions WHERE finished=1 AND kind!='boss'", 15),
        ("SELECT COUNT(*) FROM course_lessons WHERE read=1", 15),
        ("SELECT COUNT(*) FROM exam_tasks WHERE done=1", 10),
        ("SELECT COUNT(*) FROM exam_day_content WHERE score IS NOT NULL", 15),
    ]
    amount = sum(connection.execute(sql).fetchone()[0] * points for sql, points in queries)
    connection.execute('INSERT INTO study_xp_baseline(id,amount) VALUES(1,?)', (amount,))


def record_study(connection, kind, reference):
    connection.execute('INSERT OR IGNORE INTO study_hunger_events(day,kind,reference) VALUES(?,?,?)',
                       (date.today().isoformat(), kind, str(reference)[:160]))


def hunger_state(connection):
    today = date.today().isoformat()
    count = connection.execute('SELECT COUNT(*) FROM study_hunger_events WHERE day=?', (today,)).fetchone()[0]
    return {'day':today, 'segments':min(3, count), 'goal':3}
