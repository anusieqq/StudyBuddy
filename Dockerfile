FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py career.py ./
COPY templates ./templates
COPY static ./static
ENV STUDYBUDDY_DB=/data/studybuddy.sqlite
ENV PORT=5000
ENV HOST=0.0.0.0
EXPOSE 5000
VOLUME ["/data"]
CMD ["python", "app.py"]
