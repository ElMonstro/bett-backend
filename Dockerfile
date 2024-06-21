# Build Stage
FROM python:3.12.2-slim-bullseye as builder

# Setup Variables
ARG APP_HOME=/src
ARG BUILD_ENVIRONMENT=production

# Setup Working Wirectory
WORKDIR ${APP_HOME}

# Set Environmebt Variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Install Build Time Dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    build-essential libpq-dev

# Install Dependencies
COPY ./requirements .

RUN pip wheel --no-cache-dir --no-deps --wheel-dir ${APP_HOME}/wheels -r ${BUILD_ENVIRONMENT}.txt


# Final Stage
FROM python:3.12.2-slim-bullseye as final

# Setup Variables
ARG APP_HOME=/src
ARG BUILD_ENVIRONMENT=production

# Setup working directory
WORKDIR ${APP_HOME}

# Install Psycopg Dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    libpq-dev \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install Dependencies using wheel
COPY --from=builder ${APP_HOME}/wheels /wheels
RUN pip install --no-cache /wheels/*

# Copy Source Code
COPY . ${APP_HOME}

# Copy Entrypoint
COPY ./entrypoint /entrypoint
RUN sed -i 's/\r$//g' /entrypoint && chmod +x /entrypoint

# Entrypoint
ENTRYPOINT ["/entrypoint"]
