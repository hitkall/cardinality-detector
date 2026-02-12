"""Minimal mock Prometheus server for demo purposes."""

import json
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

METRICS = [
    "http_requests_total",
    "http_request_duration_seconds_bucket",
    "http_request_duration_seconds_count",
    "http_request_duration_seconds_sum",
    "http_request_errors_total",
    "node_cpu_seconds_total",
    "node_memory_MemTotal_bytes",
    "node_memory_MemAvailable_bytes",
    "node_disk_io_time_seconds_total",
    "container_cpu_usage_seconds_total",
    "container_memory_usage_bytes",
    "go_goroutines",
    "go_gc_duration_seconds",
    "process_cpu_seconds_total",
    "process_resident_memory_bytes",
    "up",
    "scrape_duration_seconds",
    "scrape_samples_scraped",
    "old_unused_metric_v1",
    "legacy_batch_job_duration",
    "temp_debug_counter",
    "test_experiment_gauge",
]

# Simulate series counts - some are "exploders"
SERIES_COUNTS = {
    "http_requests_total": 45000,
    "http_request_duration_seconds_bucket": 120000,
    "http_request_duration_seconds_count": 5000,
    "http_request_duration_seconds_sum": 5000,
    "http_request_errors_total": 800,
    "node_cpu_seconds_total": 256,
    "node_memory_MemTotal_bytes": 64,
    "node_memory_MemAvailable_bytes": 64,
    "node_disk_io_time_seconds_total": 128,
    "container_cpu_usage_seconds_total": 15000,
    "container_memory_usage_bytes": 15000,
    "go_goroutines": 30,
    "go_gc_duration_seconds": 30,
    "process_cpu_seconds_total": 30,
    "process_resident_memory_bytes": 30,
    "up": 50,
    "scrape_duration_seconds": 50,
    "scrape_samples_scraped": 50,
    "old_unused_metric_v1": 10,
    "legacy_batch_job_duration": 5,
    "temp_debug_counter": 3,
    "test_experiment_gauge": 2,
}

LABELS_FOR_METRIC = {
    "http_requests_total": {"method": ["GET", "POST", "PUT", "DELETE", "PATCH"],
                            "path": [f"/api/v{i}/{svc}/{action}" for i in range(1,4) for svc in ["users","orders","products","auth","billing","notifications","search","inventory"] for action in ["list","get","create","update","delete"]],
                            "status": ["200", "201", "204", "301", "400", "401", "403", "404", "500", "502", "503"],
                            "service": ["gateway", "backend", "worker", "scheduler"]},
    "http_request_duration_seconds_bucket": {"method": ["GET", "POST", "PUT", "DELETE"],
                                              "path": [f"/api/v1/{s}" for s in ["users","orders","products","auth","billing","search"]],
                                              "le": ["0.005","0.01","0.025","0.05","0.1","0.25","0.5","1","2.5","5","10","+Inf"],
                                              "service": ["gateway", "backend", "worker"]},
    "container_cpu_usage_seconds_total": {"pod": [f"pod-{i}" for i in range(500)],
                                          "namespace": ["default","kube-system","monitoring","production","staging"],
                                          "container": ["app","sidecar","init"]},
}


def make_series(metric_name, count):
    """Generate fake series for a metric."""
    return [{"__name__": metric_name, "instance": f"host-{i}:9090", "job": "mock"} for i in range(count)]


class MockPrometheusHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # suppress logs

    def _json(self, data, status="success"):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"status": status, "data": data}).encode())

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        # GET /api/v1/label/__name__/values
        if path == "/api/v1/label/__name__/values":
            self._json(METRICS)

        # GET /api/v1/label/{name}/values
        elif path.startswith("/api/v1/label/") and path.endswith("/values"):
            label = path.split("/")[4]
            match = params.get("match[]", [None])[0]
            if match and match in LABELS_FOR_METRIC and label in LABELS_FOR_METRIC[match]:
                self._json(LABELS_FOR_METRIC[match][label])
            elif label == "job":
                self._json(["mock", "prometheus", "node-exporter"])
            elif label == "instance":
                self._json([f"host-{i}:9090" for i in range(50)])
            else:
                self._json([f"val-{i}" for i in range(10)])

        # GET /api/v1/series
        elif path == "/api/v1/series":
            match = params.get("match[]", ["up"])[0]
            count = min(SERIES_COUNTS.get(match, 10), 500)  # cap response size
            self._json(make_series(match, count))

        # GET /api/v1/query
        elif path == "/api/v1/query":
            query = params.get("query", [""])[0]
            if "count" in query:
                total = sum(SERIES_COUNTS.values())
                self._json({"resultType": "vector", "result": [{"metric": {}, "value": [time.time(), str(total)]}]})
            elif "changes" in query:
                # For unused detection: return 0 for "old/legacy/temp/test" metrics
                metric = query
                for m in METRICS:
                    if m in query:
                        metric = m
                        break
                val = "0" if any(x in metric for x in ["old_", "legacy_", "temp_", "test_"]) else "5"
                self._json({"resultType": "vector", "result": [{"metric": {}, "value": [time.time(), val]}]})
            else:
                # Return sample series for the queried metric
                for m in METRICS:
                    if m in query:
                        labels = {"__name__": m, "job": "mock", "instance": "host-0:9090"}
                        if m in LABELS_FOR_METRIC:
                            for k, vs in LABELS_FOR_METRIC[m].items():
                                labels[k] = vs[0]
                        self._json({"resultType": "vector", "result": [{"metric": labels, "value": [time.time(), "42"]}]})
                        return
                self._json({"resultType": "vector", "result": []})

        # GET /api/v1/query_range
        elif path == "/api/v1/query_range":
            query = params.get("query", [""])[0]
            now = time.time()
            if "count" in query:
                # Return total series over time, slightly growing
                total = sum(SERIES_COUNTS.values())
                values = [[now - 3600*i, str(int(total - i*200))] for i in range(24, -1, -1)]
                self._json({"resultType": "matrix", "result": [{"metric": {}, "values": values}]})
            elif "changes" in query:
                for m in METRICS:
                    if m in query:
                        val = "0" if any(x in m for x in ["old_", "legacy_", "temp_", "test_"]) else "3"
                        values = [[now - 3600*i, val] for i in range(24, -1, -1)]
                        self._json({"resultType": "matrix", "result": [{"metric": {}, "values": values}]})
                        return
                self._json({"resultType": "matrix", "result": []})
            else:
                self._json({"resultType": "matrix", "result": []})

        # GET /api/v1/status/tsdb
        elif path == "/api/v1/status/tsdb":
            total = sum(SERIES_COUNTS.values())
            top = sorted(SERIES_COUNTS.items(), key=lambda x: -x[1])[:10]
            self._json({
                "headStats": {"numSeries": total, "numLabelPairs": 850, "chunkCount": total * 3, "minTime": int((time.time()-86400)*1000), "maxTime": int(time.time()*1000)},
                "seriesCountByMetricName": [{"name": n, "value": str(c)} for n, c in top],
                "labelValueCountByLabelName": [{"name": "path", "value": "120"}, {"name": "pod", "value": "500"}, {"name": "instance", "value": "50"}],
                "memoryInBytesByLabelName": [{"name": "__name__", "value": "12000"}],
                "seriesCountByLabelValuePair": [{"name": f"job=mock", "value": str(total)}],
            })

        # GET /api/v1/targets/metadata
        elif path == "/api/v1/targets/metadata":
            meta = {}
            for m in METRICS:
                if "duration" in m or "seconds" in m:
                    meta[m] = [{"type": "histogram" if "bucket" in m else "counter", "help": f"Duration metric {m}", "unit": "seconds"}]
                elif "total" in m:
                    meta[m] = [{"type": "counter", "help": f"Counter metric {m}", "unit": ""}]
                elif "bytes" in m:
                    meta[m] = [{"type": "gauge", "help": f"Gauge metric {m}", "unit": "bytes"}]
                else:
                    meta[m] = [{"type": "gauge", "help": f"Metric {m}", "unit": ""}]
            self._json(meta)

        else:
            self.send_response(404)
            self.end_headers()


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 19090), MockPrometheusHandler)
    print("Mock Prometheus running on http://127.0.0.1:19090")
    server.serve_forever()
