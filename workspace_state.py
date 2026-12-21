"""Aggregate the workspace dashboard response."""
from flask import jsonify
from study_hunger import hunger_state


def register_workspace_state(app, db, rows, today, student_state, appearance_state, pet_state, cosmetic_state, daily_plan):
    @app.get("/api/state")
    def state():
        profile = rows("SELECT * FROM profile")[0]
        university = profile["university"]
        pet = pet_state()
        return jsonify(profile=profile, student=student_state(), appearance=appearance_state(), sources=rows("SELECT id,title,url,demo FROM sources WHERE url IN (SELECT source_url FROM source_universities WHERE university=?)", (university,)),
                       events=rows("SELECT events.*, (SELECT substr(body,1,240) FROM sources WHERE url=events.source) AS source_excerpt FROM events WHERE source='manual' OR source IS NULL OR source IN (SELECT source_url FROM source_universities WHERE university=?) ORDER BY day", (university,)), activity=rows("SELECT * FROM activity ORDER BY id DESC LIMIT 12"),
                       decks=rows("SELECT id,topic,origin,difficulty,generation_mode FROM decks ORDER BY id DESC"),
                       pet=pet, hunger=hunger_state(db()), cosmetics=cosmetic_state(), daily=dict(daily_plan(), todos=rows("SELECT * FROM todo_items WHERE done=0 AND (due='' OR due<=?) ORDER BY CASE priority WHEN 'high' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END,id LIMIT 10", (today().isoformat(),)), exam_tasks=rows('SELECT t.*,p.event_id,e.title AS exam_title FROM exam_tasks t JOIN exam_plans p ON p.id=t.plan_id JOIN events e ON e.id=p.event_id WHERE t.day=? ORDER BY t.id', (today().isoformat(),)),
                       missed_plans=rows('SELECT e.id,e.title FROM exam_plans p JOIN events e ON e.id=p.event_id WHERE e.day>? AND EXISTS(SELECT 1 FROM exam_tasks t WHERE t.plan_id=p.id AND t.day<? AND t.done=0)', (today().isoformat(),today().isoformat()))), mistakes=rows("SELECT * FROM mistakes ORDER BY misses DESC"),
                       weak=rows("SELECT topic,AVG(score) AS score FROM activity WHERE kind='quiz' GROUP BY topic HAVING AVG(score)<0.8 ORDER BY AVG(score)"))

