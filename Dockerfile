FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY curriculum ./curriculum
COPY MISSION.md LESSON-GUIDE.md ./
COPY learning-records ./learning-records
ENV DATA_DIR=/data SENSEI_DIR=/srv
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
