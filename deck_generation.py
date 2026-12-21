"""Flashcard generation from uploaded material and topic overviews."""
import io
import json
import re
from urllib.error import URLError
from flask import jsonify, request
from PIL import Image, UnidentifiedImageError
import pymupdf

STOP = set("the a an is are to of for in on and what how do i my can need documents when where which does should please about from czy jak jakie jaki jaka kiedy gdzie na do i w z o są potrzebne potrzebuje potrzebuję dokumenty dokumentów jest dla".split())

def register_deck_generation(app, db, rows, ai_available, generate_text, read_ocr):
    @app.post("/api/decks")
    @app.post("/api/decks/preview")
    def deck():
        if request.content_type and request.content_type.startswith("multipart"):
            topic = request.form.get("topic", "").strip()
            language = request.form.get("language","en")
            difficulty = request.form.get("difficulty", "Basic")
            material = request.form.get("text", "").strip()
            uploads = [f for f in request.files.getlist('file') if f.filename]
            photos = [f for f in request.files.getlist('photo') if f.filename]
            if len(uploads) + len(photos) > 20:
                return jsonify(error='Choose up to 20 files in total.'), 400
            if any(len(f.read(12*1024*1024+1)) > 12*1024*1024 for f in uploads + photos):
                return jsonify(error='Each file must be under 12 MB.'), 400
            for f in uploads + photos:
                f.stream.seek(0)
            for upload in uploads:
                try:
                    with pymupdf.open(stream=upload.read(), filetype="pdf") as pdf:
                        parts = []
                        for index, page in enumerate(pdf):
                            text = page.get_text()
                            if not text.strip() and request.form.get("ocr") == "on":
                                if index >= 10:
                                    return jsonify(error="OCR supports up to 10 PDF pages per upload."), 400
                                pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
                                with Image.open(io.BytesIO(pix.tobytes("png"))) as image:
                                    text = read_ocr(image)
                            parts.append(text)
                        material += "\n" + "\n".join(parts)
                except ValueError as exc:
                    return jsonify(error=str(exc)), 400
                except Exception:
                    return jsonify(error="Could not read PDF. Use a text-based PDF or paste text."), 400
            for photo in photos:
                try:
                    with Image.open(photo.stream) as image:
                        material += "\n" + read_ocr(image)
                except ValueError as exc:
                    return jsonify(error=str(exc)), 400
                except (UnidentifiedImageError, OSError):
                    return jsonify(error="Could not read the image."), 400
        else:
            data = request.get_json()
            topic, difficulty, material = data.get("topic", "").strip(), data.get("difficulty", "Basic"), data.get("text", "").strip()
            language = data.get('language','en')
        if difficulty not in ["Basic", "Intermediate", "Advanced"]:
            return jsonify(error="Invalid difficulty."), 400
        origin = "Lecture material" if material.strip() else "Topic overview" if topic else "General knowledge"
        topic = topic or ("Lecture notes" if material.strip() else rows("SELECT major FROM profile")[0]["major"])
        if material.strip():
            count = {"Basic": 4, "Intermediate": 8, "Advanced": 12}[difficulty]
            polish = bool(re.search(r"[ąćęłńóśźż]", material.lower()))
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", material) if len(s.strip()) > 20][:count]
            cards = []
            for sentence in sentences:
                terms = [w for w in re.findall(r"[^\W\d_]+", sentence) if len(w) > 5 and w.lower() not in STOP]
                if terms:
                    term = max(terms, key=len)
                    if difficulty == "Basic":
                        question = ("Uzupełnij zdanie: " if polish else "Complete the sentence: ") + sentence.replace(term, "____", 1)
                        answer = term
                    else:
                        question = (("Wyjaśnij pojęcie: " if polish else "Explain the concept: ") if difficulty == "Intermediate"
                                    else ("Co warto wiedzieć o tym pojęciu? " if polish else "What should you know about this concept? ")) + term
                        answer = sentence
                    cards.append({"question": question, "answer": answer})
        else:
            cards = overview(topic, difficulty)
        mode = 'offline'
        if ai_available():
            try:
                prompt = "Create 6 meaningful flashcards as a JSON array of objects with question and answer strings. Use the interface language " + ('Polish' if language == 'pl' else 'English') + ". Difficulty: " + difficulty + ". "
                prompt += "Use only this lecture material: " + material[:18000] if material else "Topic: " + topic
                generated = generate_text([{"role": "user", "content": prompt}])
                parsed = json.loads(generated.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip())
                if isinstance(parsed, list) and all(isinstance(c, dict) and isinstance(c.get("question"), str) and c['question'].strip() and isinstance(c.get("answer"), str) and c['answer'].strip() for c in parsed) and parsed:
                    cards = parsed[:12]
                    mode = 'ai'
                else:
                    raise ValueError('Invalid cards')
            except (URLError, OSError, KeyError, ValueError, IndexError, TypeError):
                return jsonify(error="AI could not generate flashcards. Check the AI connection and try again.",code='generation_failed'),502
        if not cards:
            return jsonify(error="Add more text to create cards."), 400
        if request.path.endswith('/preview'):
            return jsonify(topic=topic, origin=origin, difficulty=difficulty, cards=cards, mode=mode)
        cur = db().execute("INSERT INTO decks(topic,origin,difficulty,cards,generation_mode) VALUES(?,?,?,?,?)", (topic, origin, difficulty, json.dumps(cards), mode))
        db().execute("INSERT INTO activity(kind,topic) VALUES('deck',?)", (topic,))
        db().commit()
        return jsonify(id=cur.lastrowid, topic=topic, origin=origin, difficulty=difficulty, cards=cards)

    def overview(topic, difficulty):
        # Curated offline examples. Unknown subjects get clearly labelled study prompts.
        library = {
            "database": [
                ("What is a primary key?", "A column or set of columns that uniquely identifies a row."),
                ("What is a foreign key?", "A reference to a key in another table or the same table."),
                ("What is normalization?", "Organizing tables to reduce redundancy and improve data integrity."),
                ("What does a transaction provide?", "A group of operations treated as a unit of work.")],
            "calculus": [
                ("What is a derivative?", "The instantaneous rate of change of a function."),
                ("What does a definite integral represent?", "The signed accumulation of a function over an interval."),
                ("What is the chain rule?", "The derivative of a composition is the outer derivative times the inner derivative."),
                ("What is a limit?", "The value a function approaches as its input approaches a point.")],
            "algorithm": [
                ("What is an algorithm?", "A sequence of steps for solving a problem."),
                ("What does Big O describe?", "An asymptotic upper bound on growth."),
                ("What is binary search?", "Searching sorted data by repeatedly halving the search interval."),
                ("What is a recursive function?", "A function that calls itself on a smaller problem.")],
        }
        if any(s in topic.lower() for s in ["sort", "sortow"]):
            base = [("What does quicksort do?", "It partitions items around a pivot and recursively sorts the partitions."),
                    ("What is merge sort?", "A divide-and-conquer algorithm that merges sorted sublists."),
                    ("What is quicksort's average time complexity?", "O(n log n)."),
                    ("What is quicksort's worst-case time complexity?", "O(n²).")]
            base = base[:{"Basic": 2, "Intermediate": 3, "Advanced": 4}[difficulty]]
            return [{"question": q, "answer": a} for q, a in base]
        for keyword, base in library.items():
            if keyword in topic.lower():
                count = {"Basic": 2, "Intermediate": 3, "Advanced": 4}[difficulty]
                return [{"question": q, "answer": a} for q, a in base[:count]]
        if topic.lower() in ("computer science", "informatyka"):
            return [{"question": q, "answer": a} for q, a in library["algorithm"][:2 if difficulty == "Basic" else 4]]
        prompts = ["Define the central concepts", "Explain a common example", "Describe the main process", "Compare two approaches"]
        return [{"question": p + " in " + topic + ".", "answer": "Study prompt: explain this using your course notes. This offline overview has no verified lecture content."} for p in prompts[:2 if difficulty == "Basic" else 4]]
