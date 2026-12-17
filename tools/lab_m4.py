"""Disposable local integration environments. No external database arguments."""
import argparse
import asyncio
from contextlib import contextmanager
from dataclasses import replace
import json
import os
from pathlib import Path
import secrets
import selectors
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from unittest.mock import patch

import pymysql
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from dpr.demo import EXAMPLES_BY_NAME, bundled, init_demo
from dpr.doris import Doris
from dpr.executor import execute
from dpr.host import Host
from dpr.loader import PackageError
from dpr.remote import MySQL
from dpr.service import Service
from tools.demo_m2 import post

MYSQL = "mysql@sha256:a3dff78d876222746a0bacc36dd7e4bf9e673c85fb7ee0d12ed25bd32c43c19b"


def require(value, reason):
    if not value:
        raise AssertionError(reason)


def docker(*args, **kwargs):
    return subprocess.check_output(["docker", *args], text=True, **kwargs).strip()


def local():
    endpoints = [docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}")]
    if os.environ.get("DOCKER_HOST"):
        endpoints.append(os.environ["DOCKER_HOST"])
    require(all(e.startswith("unix:///") for e in endpoints), "local Docker socket required")


@contextmanager
def container(image, port, options, args, env=None):
    local()
    name = "dpr-m4-" + secrets.token_hex(6)
    cmd = ["run", "-d", "--rm", "--name", name]
    if port:
        cmd += ["-p", f"127.0.0.1::{port}"]
    docker(*cmd, *options, image, *args, env=env)
    try:
        bound = int(docker("port", name, f"{port}/tcp").split(":")[-1]) if port else None
        yield name, bound
    finally:
        if docker("ps", "-aq", "--filter", f"name=^/{name}$"):
            docker("rm", "-f", "-v", name)


def connect(port, user, password):
    return pymysql.connect(host="127.0.0.1", port=port, user=user, password=password,
                           autocommit=True, connect_timeout=3, read_timeout=12)


def wait_for(fn, seconds=90):
    start = monotonic()
    while monotonic() - start < seconds:
        try:
            result = fn()
            if result:
                return result
        except pymysql.Error:
            pass
        sleep(.4)
    raise TimeoutError("local database did not become ready")


@contextmanager
def host_for(kind, port, password, product):
    with TemporaryDirectory() as tmp, patch.dict(os.environ, DPR_LAB_PASSWORD=password):
        home = Path(tmp) / "host"
        token = secrets.token_urlsafe(32)
        init_demo(home, token)
        plan, _ = bundled(product)
        example = EXAMPLES_BY_NAME[product]
        path = home / "host.json"
        config = json.loads(path.read_text())
        source = config["sources"][plan.connection]
        del source["path"]
        source.update(driver=kind, database="dpr_lab", port=port, user="dpr_reader")
        path.write_text(json.dumps(config))
        host = Host(home)
        sha = host.catalog.install(home / "candidates" / example.directory)["sha256"]
        params = {plan.day: "2026-12-16", plan.scope: example.scenarios[0]}
        require(host.trial(sha, params, example.principal)["status"] == "OK", "trial")
        host.approve(sha)
        host.activate(sha)
        yield host, Service(home), token, host.resolve(product), params, example.principal, sha


def check(reply, status, data=None):
    require(reply["status"] == status and ("data" in reply) == (status == "OK")
            and reply.get("data") == data, f"expected {status}, got {reply['status']} at {reply.get('stage')}")


def clients(home, token, plan, params, expected):
    command = [sys.executable, "-m", "dpr", "--home", str(home)]
    env = {"PYTHONPATH": str(ROOT / "src"), "DPR_TOKEN": token,
           "DPR_LAB_PASSWORD": os.environ["DPR_LAB_PASSWORD"]}
    with subprocess.Popen(command + ["serve", "--port", "0"], env={**os.environ, **env},
                          stdout=subprocess.PIPE, text=True) as proc:
        try:
            with selectors.DefaultSelector() as sel:
                sel.register(proc.stdout, selectors.EVENT_READ)
                require(sel.select(12), "HTTP startup timeout")
            url = json.loads(proc.stdout.readline())["url"]
            check(post(url, token, plan.name, params), "OK", expected)
        finally:
            proc.terminate()

    async def rpc():
        server = StdioServerParameters(command=command[0], args=command[1:] + ["mcp"], env=env)
        async with stdio_client(server) as streams, ClientSession(*streams) as client:
            await client.initialize()
            result = await client.call_tool("query_product", {"product_id": plan.name, "parameters": params})
            check(json.loads(result.content[0].text), "OK", expected)

    asyncio.run(asyncio.wait_for(rpc(), 25))
    print("PASS REST and MCP on lab binding")


def measure(query, expected):
    timings = []
    errors = 0
    for _ in range(20):
        start = monotonic()
        result = query()
        timings.append((monotonic() - start) * 1000)
        errors += result.get("data") != expected or result["status"] != "OK"
    print(f"n=20 p95_ms={sorted(timings)[18]:.2f} unexpected_failures={errors}/20")
    require(not errors, "unexpected benchmark failure")


def mysql():
    root, password = secrets.token_hex(24), secrets.token_hex(24)
    with network() as net, container(MYSQL, 3306, net + ["-e", "MYSQL_ROOT_PASSWORD", "-e", "MYSQL_ROOT_HOST=%"],
                   ["--performance-schema=ON"], dict(os.environ, MYSQL_ROOT_PASSWORD=root)) as (_, port):
        with wait_for(lambda: connect(port, "root", root)) as admin, admin.cursor() as c:
            def scalar(sql):
                c.execute(sql)
                return c.fetchone()[0]

            print("MySQL", scalar("SELECT VERSION()"), "InnoDB")
            c.execute("UPDATE performance_schema.setup_consumers SET ENABLED='YES' "
                      "WHERE NAME='events_transactions_current'")
            c.execute("CREATE DATABASE dpr_lab CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin")
            c.execute("USE dpr_lab")
            c.execute("CREATE TABLE project_daily(snapshot_date DATE,dept_id VARCHAR(24),project_id VARCHAR(32),"
                      "status VARCHAR(20),planned_end_date DATE) ENGINE=InnoDB")
            c.execute("CREATE TABLE batch(snapshot_date DATE,dept_id VARCHAR(24),state VARCHAR(20),"
                      "expected_rows BIGINT) ENGINE=InnoDB")
            c.execute("INSERT INTO project_daily VALUES ('2026-12-16','D01','A','ACTIVE','2026-12-10'),"
                      "('2026-12-16','D01','B','ACTIVE','2026-12-15'),"
                      "('2026-12-16','d01','C','ACTIVE','2026-12-15'),"
                      "('2026-12-16','D01 ','D','ACTIVE','2026-12-15')")
            c.execute("INSERT INTO batch VALUES ('2026-12-16','D01','READY',2),"
                      "('2026-12-16','D06','READY',0),('2026-12-16','D03','READY',1)")
            c.execute("CREATE USER 'dpr_reader'@'%%' IDENTIFIED BY %s", (password,))
            for table in ("project_daily", "batch"):
                c.execute(f"GRANT SELECT ON dpr_lab.{table} TO 'dpr_reader'@'%'")
            with connect(port, "dpr_reader", password) as reader, reader.cursor() as cur:
                try:
                    cur.execute("DELETE FROM dpr_lab.batch WHERE 1=0")
                except pymysql.Error as exc:
                    require(exc.args[0] == 1142, "expected SELECT-only grants")
                else:
                    raise AssertionError("reader has write access")
            def exceeded():
                return int(scalar("SELECT VARIABLE_VALUE FROM performance_schema.global_status "
                                  "WHERE VARIABLE_NAME='MAX_EXECUTION_TIME_EXCEEDED'"))

            c.executemany("INSERT INTO batch VALUES ('2026-12-16','D02','READY',%s)", [(0,)] * 256)
            with host_for("mysql", port, password, "project.overdue_count") as ctx:
                host, service, token, plan, params, principal, sha = ctx

                def query(scope="D01"):
                    return service.call(token, "query", plan.name, dict(params, dept=scope))

                original = MySQL.read
                committed = False

                def interleave(session, sql, values, deadline):
                    nonlocal committed
                    rows = original(session, sql, values, deadline)
                    if sql == plan.manifest and not committed:
                        c.execute("SELECT ACCESS_MODE,ISOLATION_LEVEL FROM "
                                  "performance_schema.events_transactions_current JOIN "
                                  "performance_schema.threads USING(THREAD_ID) "
                                  "WHERE PROCESSLIST_USER='dpr_reader' AND STATE='ACTIVE'")
                        require(c.fetchall() == (("READ ONLY", "REPEATABLE READ"),), "unsafe transaction mode")
                        admin.begin()
                        c.execute("INSERT INTO project_daily VALUES ('2026-12-16','D01','NEW','ACTIVE','2026-12-14')")
                        c.execute("UPDATE batch SET expected_rows=3 WHERE dept_id='D01'")
                        admin.commit()
                        committed = True
                    return rows

                with patch.object(MySQL, "read", interleave):
                    check(query(), "OK", {"overdue_count": 2})
                require(committed, "writer did not run")
                check(query(), "OK", {"overdue_count": 3})
                check(query("D06"), "OK", {"overdue_count": 0})
                duplicate = query("D02")
                check(duplicate, "CHECK_FAILED")
                require(duplicate["rule"] == "manifest", "conflicting manifests must block")
                check(query("D04"), "NOT_READY")
                check(query("D03"), "CHECK_FAILED")
                with patch.object(Host, "acquire", side_effect=AssertionError):
                    check(query("D09"), "FORBIDDEN")
                print("PASS consistent snapshot 2 -> 3, exact scope, zero, missing, mismatch, denied, write denied")

                def slow(session, sql, values, deadline):
                    return session.select("SELECT SUM(LENGTH(t0.project_id)) FROM " + " CROSS JOIN ".join(
                        f"project_daily t{i}" for i in range(16)), (), deadline)

                def idle():
                    return scalar("SELECT COUNT(*) FROM information_schema.PROCESSLIST WHERE USER='dpr_reader'") == 0

                with patch.object(MySQL, "read", slow):
                    start = monotonic()
                    before = exceeded()
                    result = execute(replace(plan, timeout=.5), lambda t: host.acquire(plan, t),
                                     params, principal, host.today)
                    check(result, "TIMEOUT")
                    elapsed = monotonic() - start
                    require(elapsed < 1.5, "deadline exceeded")
                    wait_for(idle, 3)
                    require(scalar("SELECT COUNT(*) FROM performance_schema.events_statements_summary_by_digest "
                                   "WHERE SCHEMA_NAME='dpr_lab' AND DIGEST_TEXT LIKE '%CROSS JOIN%' "
                                   "AND SUM_ERRORS>0"), "no server cancellation evidence")
                    require(exceeded() == before + 1, "server timeout counter did not increase")
                    print(f"PASS timeout_ms={elapsed*1000:.1f}, MAX_EXECUTION_TIME_EXCEEDED +1, reader sessions=0")
                check(query(), "OK", {"overdue_count": 3})
                clients(host.catalog.home, token, plan, params, {"overdue_count": 3})
                measure(query, {"overdue_count": 3})
                wait_for(idle, 3)
                print("MySQL rows_examined for fact-count statements (sum, calls):")
                c.execute("SELECT SUM(SUM_ROWS_EXAMINED),SUM(COUNT_STAR) FROM "
                          "performance_schema.events_statements_summary_by_digest WHERE SCHEMA_NAME='dpr_lab' "
                          "AND DIGEST_TEXT LIKE '%overdue_count%' AND DIGEST_TEXT NOT LIKE 'EXPLAIN%'")
                rows, count = c.fetchone()
                require(rows and count, "scan evidence")
                print(int(rows), int(count))
                c.execute("GRANT UPDATE ON dpr_lab.batch TO 'dpr_reader'@'%'")
                check(query(), "SOURCE_UNAVAILABLE")
                c.execute("REVOKE UPDATE ON dpr_lab.batch FROM 'dpr_reader'@'%'")
                check(query(), "OK", {"overdue_count": 3})
                c.execute("ALTER TABLE batch ENGINE=MyISAM")
                check(query(), "SOURCE_UNAVAILABLE")
                try:
                    host.activate(sha)
                except PackageError:
                    print("PASS engine drift blocks activation and query")
                else:
                    raise AssertionError("unsafe activation")



FE = "apache/doris@sha256:6a1f8f68a88832ecacc9990819f6fddeaa8292870d57df5496b09021ebdcc079"
BE = "apache/doris@sha256:c781022ca4cd36df3907bc040399c88edd051a9edc9bf8b6e44ebd5893451d96"


@contextmanager
def network():
    local()
    name = "dpr-net-" + secrets.token_hex(6)
    docker("network", "create", name)
    try:
        yield ["--network", name]
    finally:
        docker("network", "rm", name)


# Only start this forwarder after the FE accounts are initialized. Port 9030 is
# never published. The pinned FE image includes both Python and the SQL client.
FORWARD = """
import select, socket, socketserver

class Relay(socketserver.BaseRequestHandler):
    def handle(self):
        with socket.create_connection((socket.gethostbyname(socket.gethostname()), 9030), 5) as upstream:
            peers = {self.request: upstream, upstream: self.request}
            while True:
                ready, _, _ = select.select(list(peers), [], [], 90)
                if not ready:
                    return
                for source in ready:
                    data = source.recv(65536)
                    if not data:
                        return
                    peers[source].sendall(data)

socketserver.ThreadingTCPServer(("0.0.0.0", 19030), Relay).serve_forever()
"""


def bootstrap_fe(name):
    client = ["docker", "exec", "-i", name, "mysql", "--protocol=TCP", "-h127.0.0.1", "-P9030", "-uroot"]

    def sql(text):
        return subprocess.run(client, input=text, text=True, timeout=8,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0

    wait_for(lambda: sql("SELECT 1;"))
    root = secrets.token_hex(24)
    for account, password in (("admin", secrets.token_hex(24)), ("root", root)):
        require(sql(f"SET PASSWORD FOR '{account}'@'%' = PASSWORD('{password}');"), "FE bootstrap failed")
    docker("exec", "-d", name, "python3", "-c", FORWARD)
    return root


@contextmanager
def cluster():
    start_fe = """set -e
sed -i 's/8192m/1024m/g' fe/conf/fe.conf
echo 'default_replication_num = 1' >> fe/conf/fe.conf
echo "skip_localhost_auth_check = false" >> fe/conf/fe.conf
exec fe/bin/start_fe.sh --console"""
    start_be = """set -e
# Docker Desktop lab only. Never modify host sysctls for these tiny fixtures.
test "$(cat /proc/sys/vm/max_map_count)" -ge 262144
test "$(ulimit -n)" -ge 65536
export SKIP_CHECK_ULIMIT=true
echo 'mem_limit = 2048m' >> be/conf/be.conf
exec be/bin/start_be.sh --console"""
    with network() as net, container(FE, 19030, net + ["--entrypoint", "bash"],
                                     ["-c", start_fe]) as (fe, port):
        root = bootstrap_fe(fe)
        with wait_for(lambda: connect(port, "root", root)) as admin, admin.cursor() as c:
            c.execute("SELECT @@version_comment")
            print(c.fetchone()[0])
            with container(BE, None, net + ["--entrypoint", "bash", "--ulimit", "nofile=65536:65536"],
                           ["-c", start_be]) as (be, _):
                ip = docker("inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", be)
                c.execute("ALTER SYSTEM ADD BACKEND %s", (ip + ":9050",))

                def ready():
                    require(docker("ps", "-q", "--filter", f"name=^/{be}$"), "local BE stopped")
                    c.execute("SHOW BACKENDS")
                    for row in c.fetchall():
                        item = dict(zip([col[0] for col in c.description], row))
                        if str(item["Alive"]).lower() == "true":
                            return item["Version"]
                version = wait_for(ready)
                print("BE", version)
                require(version == "doris-2.1.9-rc02-3390475e02", "wrong BE version")
                yield c, port, fe


def doris():
    password = secrets.token_hex(24)
    with cluster() as (c, port, fe):
        for account in ("root", "admin"):
            try:
                with connect(port, account, ""):
                    raise AssertionError("empty privileged credential accepted for " + account)
            except pymysql.Error as exc:
                require(exc.args[0] == 1045, "expected authentication rejection")
        print("PASS both default privileged accounts reject empty passwords")
        c.execute("CREATE DATABASE dpr_lab")
        c.execute("USE dpr_lab")
        c.execute("""CREATE TABLE dpr_batch (
            pass_date DATE NOT NULL, station_id VARCHAR(24) NOT NULL, dpr_kind VARCHAR(2) NOT NULL,
            event_id VARCHAR(32) NULL, publication VARCHAR(24) NULL, total BIGINT NULL
        ) ENGINE=OLAP DUPLICATE KEY(pass_date,station_id,dpr_kind)
        DISTRIBUTED BY HASH(station_id) BUCKETS 1 PROPERTIES ("replication_num"="1")""")
        c.execute("""INSERT INTO dpr_batch VALUES
          ('2026-12-16','S001','M',NULL,'PUBLISHED',3),('2026-12-16','S001','D','A',NULL,NULL),
          ('2026-12-16','S001','D','B',NULL,NULL),('2026-12-16','S001','D','C',NULL,NULL),
          ('2026-12-16','S002','M',NULL,'PUBLISHED',0),
          ('2026-12-16','S003','M',NULL,'PUBLISHED',2),('2026-12-16','S003','D','X',NULL,NULL),
          ('2026-12-16','S004','M',NULL,'PUBLISHED',2),('2026-12-16','S004','D','Y',NULL,NULL),
          ('2026-12-16','S004','D','Y',NULL,NULL),('2026-12-16','S006','M',NULL,'LOADING',1),
          ('2026-12-16','S007','M',NULL,'PUBLISHED',0),('2026-12-16','S007','M',NULL,'PUBLISHED',1),
          ('2026-12-16','S009','M',NULL,'PUBLISHED',1),('2026-12-16','S009','D','Z',NULL,NULL)""")
        c.execute("CREATE USER 'dpr_reader'@'%%' IDENTIFIED BY %s", (password,))
        c.execute("GRANT SELECT_PRIV ON dpr_lab.dpr_batch TO 'dpr_reader'@'%'")
        with connect(port, "dpr_reader", password) as db, db.cursor() as cur:
            try:
                cur.execute("INSERT INTO dpr_lab.dpr_batch SELECT * FROM dpr_lab.dpr_batch WHERE 1=0")
            except pymysql.Error as exc:
                require("denied" in str(exc).lower() or "privilege" in str(exc).lower(), "unexpected insert error")
            else:
                raise AssertionError("reader has write access")
        with host_for("doris", port, password, "traffic.station_daily_volume") as ctx:
            host, service, token, plan, params, _, sha = ctx

            def query(scope="S001"):
                return service.call(token, "query", plan.name, dict(params, station_id=scope))

            check(query(), "OK", {"vehicle_count": 3})
            check(query("S002"), "OK", {"vehicle_count": 0})
            for scope, rule in [("S003", "reconcileEvents"), ("S004", "distinctEvents"), ("S007", "manifest")]:
                reply = query(scope)
                check(reply, "CHECK_FAILED")
                require(reply["rule"] == rule, "wrong blocking rule")
            for scope in ("S005", "S006"):
                check(query(scope), "NOT_READY")
            with patch.object(Host, "acquire", side_effect=AssertionError):
                check(query("S009"), "FORBIDDEN")
            read = Doris.read

            def after_scan(session, sql, values, deadline):
                result = read(session, sql, values, deadline)
                if sql == plan.manifest:
                    c.execute("INSERT INTO dpr_batch VALUES ('2026-12-16','S003','D','LATE',NULL,NULL)")
                return result

            with patch.object(Doris, "read", after_scan):
                check(query("S003"), "CHECK_FAILED")
            check(query("S003"), "OK", {"vehicle_count": 2})
            print("PASS in-flight late arrival, duplicate, conflicting manifests, zero, missing, loading, denied, write denied")
            clients(host.catalog.home, token, plan, params, {"vehicle_count": 3})
            measure(query, {"vehicle_count": 3})

            def idle():
                c.execute("SHOW PROCESSLIST")
                return not any("dpr_reader" in row for row in c.fetchall())
            wait_for(idle, 6)
            print("PASS reader sessions=0")
            scan_evidence(fe)
            c.execute("GRANT LOAD_PRIV ON dpr_lab.dpr_batch TO 'dpr_reader'@'%'")
            check(query(), "SOURCE_UNAVAILABLE")
            try:
                host.activate(sha)
            except PackageError:
                print("PASS unsafe grants block activation and query")
            else:
                raise AssertionError("unsafe activation")
            c.execute("REVOKE LOAD_PRIV ON dpr_lab.dpr_batch FROM 'dpr_reader'@'%'")
            check(query(), "OK", {"vehicle_count": 3})
            c.execute("DROP TABLE dpr_batch")
            c.execute("""CREATE TABLE dpr_batch (
                pass_date DATE NOT NULL, station_id VARCHAR(24) NOT NULL, dpr_kind VARCHAR(2) NOT NULL,
                event_id VARCHAR(32) NULL, publication VARCHAR(24) NULL, total BIGINT NULL
            ) ENGINE=OLAP UNIQUE KEY(pass_date,station_id,dpr_kind) COMMENT "DUPLICATE KEY"
            DISTRIBUTED BY HASH(station_id) BUCKETS 1 PROPERTIES ("replication_num"="1")""")
            c.execute("GRANT SELECT_PRIV ON dpr_lab.dpr_batch TO 'dpr_reader'@'%'")
            check(query(), "SOURCE_UNAVAILABLE")
            try:
                host.activate(sha)
            except PackageError:
                print("PASS incompatible table model blocks activation and query")
            else:
                raise AssertionError("unsafe table accepted")


def scan_evidence(fe):
    import re

    def counts():
        audit = docker("exec", fe, "bash", "-c",
                       "grep -i 'AS dpr_manifests' fe/log/fe.audit.log | grep -iv explain | tail -20")
        rows = re.findall(r"ScanRows=(\d+)", audit)
        if len(rows) == 20:
            return list(map(int, rows))
    rows = wait_for(counts, 12)
    require(sum(rows) > 0, "missing Doris scan counts")
    print(f"FE audit scan_rows={sum(rows)} for {len(rows)} statements")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=["mysql", "doris", "all"], default="all", nargs="?")
    target = parser.parse_args().target
    if target in ("mysql", "all"):
        mysql()
    if target in ("doris", "all"):
        doris()
    print("PASS M4", target)
