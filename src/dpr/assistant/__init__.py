"""Propose a COUNT from a bounded intent. Providers never execute SQL or access the host."""
from http.client import HTTPConnection, HTTPException
import json
import re
from typing import Protocol

from dpr.authoring.builder import PROFILES, propose
from dpr.authoring.inputs import check_text, schema
from dpr.contracts import PackageError, check
from dpr.contracts.decoding import unique
from .intent import FIELD, GUIDE, INTENT, VALIDATOR, offline, predicate, record


class Provider(Protocol):
    def generate(self, request: str, table: str, columns: dict[str, str]) -> dict: ...


class Ollama:
    """Opt in to a trusted local model only. No URL, tools, proxies or redirects."""
    def __init__(self, model):
        check(re.fullmatch(r"[a-zA-Z0-9_.:/-]{1,128}", model) and "cloud" not in model.lower(),
              "DPR_OLLAMA_MODEL", "请指定已安装的本机模型")
        self.model = model

    def generate(self, request, table, columns):
        prompt = json.dumps(dict(request=request, table=table, columns=columns), ensure_ascii=False)
        body = dict(model=self.model, stream=False, think=False, format=INTENT,
                    options=dict(temperature=0, num_predict=512),
                    messages=[dict(role="system", content=GUIDE), dict(role="user", content=prompt)])
        conn = HTTPConnection("127.0.0.1", 11434, timeout=60)
        try:
            conn.request("POST", "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
            response = conn.getresponse()
            if response.status != 200:
                raise ValueError
            blob = response.read(65537)
            if len(blob) > 65536:
                raise ValueError
            reply = json.loads(blob, object_pairs_hook=unique)
            if reply["done"] is not True:
                raise ValueError
            return json.loads(reply["message"]["content"], object_pairs_hook=unique)
        finally:
            conn.close()


def assist(model: Provider | None, *, provider, request, ddl, profile):
    check_text(request, "需求", 1024)
    request = request.strip()
    check(request and profile in PROFILES, "需求", "请填写需求并选择沙箱范围")
    table, fields = schema(ddl)
    columns = {name: kind for name, (kind, _) in fields.items()}
    if provider == "rules":
        intent = offline(request, table)
    else:
        check(provider == "model" and model is not None, "模型", "未启用本机模型，可使用离线规则")
        try:
            intent = model.generate(request, table, columns.copy())
        except (OSError, HTTPException, KeyError, TypeError, ValueError, RecursionError):
            raise PackageError("模型不可用或响应异常，请检查本机服务或切换离线规则") from None
        check(VALIDATOR.is_valid(intent) and intent["metric"] != "unsupported",
              "模型", "未生成受支持的计数，请核对需求")
    day, scope = intent["day"], intent["scope"]
    check(columns.get(day) == "DATE" and columns.get(scope) == "TEXT",
          "映射", "需要 DATE 日期列和 TEXT 范围列")
    terms = [f"{day} = :day", f"{scope} = :scope"]
    terms.extend(predicate(t, columns, day, scope) for t in intent["filters"])
    sql = f"SELECT COUNT(*) AS {intent['metric']} FROM {table}\nWHERE " + "\n  AND ".join(terms)
    return propose(sql, ddl, profile, intent["unique"])
