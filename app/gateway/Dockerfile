FROM nginx:stable-alpine
# The base image lags behind Alpine's security fixes; the Python services do the same.
RUN apk upgrade --no-cache && rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/barbershop.conf
EXPOSE 8000
