FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home operator && mkdir data && chown operator data
COPY resolve resolve
COPY runbooks runbooks
COPY reports reports
COPY .streamlit .streamlit
COPY dashboard.py .
USER operator
CMD ["python","-m","uvicorn","resolve.api:app","--host","0.0.0.0","--port","8710"]
