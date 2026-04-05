
"""
SRE Diagnostics Activity
Autonomous health checking for the Mnemos Platform.
"""
import urllib.request
import socket
from temporalio import activity

SERVICES = {
    "postgres":      {"host": "localhost", "port": 18030, "type": "tcp"},
    "dragonflydb":   {"host": "localhost", "port": 18000, "type": "tcp"},
    "redis":         {"host": "localhost", "port": 18010, "type": "tcp"},
    "neo4j_http":    {"host": "localhost", "port": 18060, "type": "http", "path": "/"},
    "weaviate_http": {"host": "localhost", "port": 18050, "type": "http", "path": "/v1/.well-known/ready"},
    "mongodb":       {"host": "localhost", "port": 18070, "type": "tcp"},
    "nats_api":      {"host": "localhost", "port": 18020, "type": "tcp"},
    "clickhouse":    {"host": "localhost", "port": 18090, "type": "http", "path": "/ping"},
    "temporal_ui":   {"host": "localhost", "port": 8233, "type": "http", "path": "/"},
}

def check_port(host, port):
    try:
        s = socket.create_connection((host, port), timeout=2)
        s.close()
        return "up"
    except:
        return "down"

def check_http(url):
    try:
        r = urllib.request.urlopen(url, timeout=5)
        if r.status == 200:
            return "up"
    except:
        pass
    return "down"

@activity.defn(name="sre_check_infrastructure")
async def sre_check_infrastructure() -> dict:
    """Scan the platform and return a health report."""
    report = {"services": {}}
    for name, cfg in SERVICES.items():
        if cfg["type"] == "tcp" or name == "nats_api":
            report["services"][name] = check_port(cfg["host"], cfg["port"])
        elif cfg["type"] == "http":
            url = f"http://{cfg['host']}:{cfg['port']}{cfg.get('path', '/')}"
            report["services"][name] = check_http(url)
            
    up_count = sum(1 for v in report["services"].values() if v == "up")
    total = len(report["services"])
    report["summary"] = f"{up_count}/{total} services operational."
    report["score"] = int((up_count / total) * 100)
    return report
