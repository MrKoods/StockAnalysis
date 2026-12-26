# Market Odds Desk - container for the scheduled jobs (cloud move is planned; today it runs on a Windows PC under
# Task Scheduler). The model calls go through the Claude Code CLI, so the image installs it; supply credentials at
# run time (an API key with a spend cap via DESK_USE_PLAN=0 + ANTHROPIC_API_KEY), never in the image.
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends git nodejs npm tzdata \
    && npm install -g @anthropic-ai/claude-code \
    && rm -rf /var/lib/apt/lists/*
ENV TZ=America/Los_Angeles

WORKDIR /desk
COPY pyproject.toml README.md ./
COPY desk ./desk
COPY epre ./epre
RUN pip install --no-cache-dir -e ".[mcp]"
COPY . .

# Default: one Scan Operator tick (schedule it every 10 minutes, 05:00-18:50 PT, Mon-Sat)
CMD ["python", "tools/scan_ops.py"]
