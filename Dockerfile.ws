FROM semantic-adaptive-v2:local
USER root
COPY wheelhouse/rtc /tmp/rtc-wheels
RUN pip install --no-cache-dir --no-index --find-links=/tmp/rtc-wheels av==16.1.0 && rm -rf /tmp/rtc-wheels
WORKDIR /app
COPY --chown=10001:10001 experiment_v05 ./experiment_v05
COPY --chown=10001:10001 experiment_v07 ./experiment_v07
USER 10001:10001
EXPOSE 8091
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8091/api/status',timeout=2)"
CMD ["python","-m","experiment_v07.server","--host","0.0.0.0","--port","8091"]
