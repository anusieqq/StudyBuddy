"""Student profile state and active programme selection."""

def student_helpers(db, rows):
    def student_state():
        details = rows('SELECT first_name,last_name,email,bio,interests,photo_version,photo IS NOT NULL AS has_photo,active_study FROM student_details WHERE id=1')[0]
        details['studies'] = rows('SELECT * FROM student_studies ORDER BY id')
        return details

    def set_active_study(study_id):
        study = db().execute('SELECT * FROM student_studies WHERE id=?', (study_id,)).fetchone()
        if not study:
            return False
        db().execute('UPDATE student_details SET active_study=? WHERE id=1', (study_id,))
        db().execute('UPDATE profile SET university=?,major=?,year=?,subjects=? WHERE id=1',
                     (study['university'], study['major'], study['year'], study['subjects']))
        return True

    return student_state, set_active_study
