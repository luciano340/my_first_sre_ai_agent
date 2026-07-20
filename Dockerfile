FROM python:3.12.3-alpine3.18

RUN apk update \
    && apk --no-cache --update add build-base

WORKDIR /app
COPY app/ .
RUN pip install -r requirements.txt

EXPOSE 8000
CMD ["python", "-m" , "producer"]