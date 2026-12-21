"""Cosmo progress, customization and interactions."""
from flask import jsonify, request

from cosmetic_catalog import COSMETICS, COSMETIC_BY_ID
from study_hunger import study_xp


def register_cosmo(app, db, rows):
    def pet_state():
        pet = rows("SELECT * FROM pet WHERE id=1")[0]
        xp = study_xp(db())
        level = 1 + xp // 50
        pet.update(xp=xp, level=level, form="Mini Cosmo" if level < 5 else "Student Cosmo" if level < 10 else "Scholar Cosmo" if level < 20 else "Master Cosmo",
                   unlocked=["lamp", "plant", "globe", "trophy"])
        return pet

    def cosmetic_state():
        balance = db().execute("SELECT COALESCE(SUM(amount),0) FROM study_points").fetchone()[0]
        owned = {r["item"] for r in rows("SELECT item FROM owned_cosmetics")}
        equipped = {r["slot"]: r["item"] for r in rows("SELECT * FROM equipped_cosmetics")}
        return {"balance": balance, "free_testing": True, "equipped": equipped,
                "items": [dict(item, owned=item["cost"] == 0 or item["id"] in owned) for item in COSMETICS]}

    @app.post("/api/cosmetics")
    def customize():
        data = request.get_json()
        item = COSMETIC_BY_ID.get(data.get("item"))
        if not item or data.get("action") not in ("buy", "equip"):
            return jsonify(error="Unknown customization."), 400
        db().execute("BEGIN IMMEDIATE")
        owned = item["cost"] == 0 or db().execute("SELECT 1 FROM owned_cosmetics WHERE item=?", (item["id"],)).fetchone()
        if not owned:
            if data["action"] != "buy":
                return jsonify(error="Unlock this item first."), 400
            balance = db().execute("SELECT COALESCE(SUM(amount),0) FROM study_points").fetchone()[0]
            if balance < item["cost"]:
                return jsonify(error="Not enough study points."), 400
            db().execute("INSERT INTO owned_cosmetics(item) VALUES(?)", (item["id"],))
            db().execute("INSERT INTO study_points(amount,reason) VALUES(?,?)", (-item["cost"], "Cosmetic: " + item["id"]))
        db().execute("UPDATE equipped_cosmetics SET item=? WHERE slot=?", (item["id"], item["slot"]))
        if item["slot"] == "shelf":
            db().execute("UPDATE pet SET decoration=? WHERE id=1", (item["id"],))
        db().commit()
        return jsonify(ok=True)

    @app.post("/api/pet")
    def pet_action():
        data = request.get_json()
        if data.get("action") == "interact":
            # Track interactions for reactions without awarding study XP.
            db().execute("UPDATE pet SET interactions=interactions+1,last_interaction=CURRENT_TIMESTAMP WHERE id=1 AND (last_interaction='' OR julianday('now')-julianday(last_interaction)>=5.0/86400)")
        elif data.get("action") == "decorate":
            decoration = data.get("decoration")
            if decoration not in COSMETIC_BY_ID or COSMETIC_BY_ID[decoration]["slot"] != "shelf":
                return jsonify(error="Unknown decoration."), 400
            db().execute("UPDATE pet SET decoration=? WHERE id=1", (decoration,))
            db().execute("UPDATE equipped_cosmetics SET item=? WHERE slot='shelf'", (decoration,))
        else:
            return jsonify(error="Unknown action."), 400
        db().commit()
        return jsonify(ok=True)





    return pet_state, cosmetic_state
