FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-pol && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py career.py ai_config.py exam_plans.py organizer.py media.py companion.py tutor.py source_search.py calendar_exchange.py learning_insights.py deck_tools.py ./
COPY student_routes.py campus_routes.py calendar_routes.py deck_generation.py ./
COPY course_studio.py ./
COPY course_quizzes.py ./
COPY study_ideas.py ./
COPY content_translation.py ./
COPY study_hunger.py ./
COPY database.py demo_data.py cosmetic_catalog.py cosmo_routes.py appearance_routes.py study_routes.py ./
COPY ai_provider.py student_data.py campus_content.py workspace_state.py ./
COPY templates ./templates
COPY static ./static
ENV STUDYBUDDY_DB=/data/studybuddy.sqlite
ENV PORT=5000
ENV HOST=0.0.0.0
EXPOSE 5000
VOLUME ["/data"]
CMD ["python", "app.py"]
