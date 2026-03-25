FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
COPY mcp_broker/ ./mcp_broker/
RUN pip install -e .
EXPOSE 7860
CMD ["python", "-m", "mcp_broker"]

